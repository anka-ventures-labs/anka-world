extends Node3D
## A waterfall, as tools/landscape/falls.py reckoned it: a jet or a curtain that breaks up while it falls, the ring where it lands and what runs off.
##
##   var fall := Fall.new()
##   add_child(fall)
##   fall.setup(row, ground)     # a row of "falls" in falls.json. ground: anything with height_at(x, z)
##   for mat in fall.materials: rig.bind(mat); mat.set_shader_parameter("anka_air_share", 1.0)
##   fall.show_at(dt)            # every frame in which somebody may see it
##
## The way of the water, how broad it is and how dense come out of the tool, which has them from gravity, the flow and a survey. What is invented here is the pattern in it.
## Two or three draws, no particles, nothing that remembers: a fall that nobody looks at costs nothing.

const JET := preload("fall.gdshader")
const FOOT := preload("fall_foot.gdshader")
## Metres from which on nobody sees it.
const SEEN := 3000.0
# Panes across the strip.
const PANES := 4
const RINGS := 6
const SPOKES := 24
# Metres over the ground, for what lies on it.
const LAID := 0.05
# Metres to the side in the first second, and with its square.
const UNREST := 0.05
# Metres up for each metre outwards.
const CLIMB := 0.22
# Metres that the strip goes on into the ground, or one would see between it and the ring.
const INTO := 0.4

var id := ""
var row := {}
## Where it leaves the edge and where it lands, in the metres of its parent.
var lip := Vector3.ZERO
var foot := Vector3.ZERO
var materials: Array[ShaderMaterial] = []
var _clock := 0.0


func setup(from: Dictionary, ground: Object) -> bool:
	var path: Array = from.get("path", [])
	if path.size() < 3:
		push_error("A waterfall without a way: " + str(from.get("id", "?")))
		return false
	row = from
	id = from.id
	name = id
	lip = Vector3(path[0][0], path[0][1], path[0][2])
	foot = Vector3(path[-1][0], path[-1][1], path[-1][2])
	# Small numbers, and a middle by which it is sorted among other things that one can see through.
	position = foot
	var salt := float(absi(hash(id)) % 97)
	var broad := 0.0
	for p in path: broad = maxf(broad, p[4])
	_draw(_jet(path), JET, {"salt": salt, "unrest": UNREST}, broad * 0.75 + UNREST * path[-1][3] ** 2 + 1.0)
	_draw(_pool(from, ground), FOOT, {"salt": salt, "pool": from.pool}, 1.0)
	return true


# `out`: metres that the shader moves its points beyond their own box.
func _draw(mesh: Mesh, shader: Shader, told: Dictionary, out: float) -> void:
	if mesh == null: return
	var mat := ShaderMaterial.new()
	mat.shader = shader
	for key in told: mat.set_shader_parameter(key, told[key])
	var one := MeshInstance3D.new()
	one.mesh = mesh
	one.material_override = mat
	one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	one.visibility_range_end = SEEN
	one.extra_cull_margin = out
	add_child(one)
	materials.append(mat)


## The strip: its points lie in the middle of the fall, and the shader moves them to its sides.
func _jet(path: Array) -> ArrayMesh:
	var way := Vector3(foot.x - lip.x, 0, foot.z - lip.z)
	way = way.normalized() if way.length() > 0.01 else Vector3.RIGHT
	var across := Vector3(-way.z, 0, way.x)
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var falls := PackedFloat32Array()
	var sizes := PackedFloat32Array()
	var index := PackedInt32Array()
	for i in path.size():
		var p := Vector3(path[i][0], path[i][1], path[i][2])
		var a: Array = path[maxi(i - 1, 0)]
		var b: Array = path[mini(i + 1, path.size() - 1)]
		var down := Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalized()
		# A thread is as deep as it is wide. A curtain is not, and spreads as it falls.
		var deep := minf(path[i][4], 0.35 + 0.03 * (lip.y - p.y))
		var at := p - foot - (Vector3(0, INTO, 0) if i == path.size() - 1 else Vector3.ZERO)
		for k in PANES + 1:
			points.append(at)
			normals.append(across)
			uv.append(Vector2(float(k) / PANES, float(i) / (path.size() - 1)))
			falls.append_array([down.x, down.y, down.z, path[i][3]])
			sizes.append_array([path[i][4], deep, path[i][5], 0.0])
			if i == 0 or k == 0: continue
			var n := i * (PANES + 1) + k
			index.append_array([n - PANES - 2, n - PANES - 1, n, n - PANES - 2, n, n - 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_CUSTOM0] = falls
	arrays[Mesh.ARRAY_CUSTOM1] = sizes
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
	return mesh


## The ring and the sheet that runs off, laid on the ground.
func _pool(from: Dictionary, ground: Object) -> ArrayMesh:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var what := PackedVector2Array()
	var index := PackedInt32Array()
	# Water that lands in water lies on that, however deep it is. The tool says so.
	# And it climbs no wall: from the middle at `mid`, `off` metres away, it rises no more than CLIMB allows. Rock that is steeper hides it.
	var lay := func(x: float, z: float, low: float, mid: float, off: float) -> Vector3: return Vector3(x, clampf(ground.height_at(x, z) + LAID, low, mid + LAID + CLIMB * off), z) - foot
	var level := foot.y + LAID if from.get("in_water", false) else -INF
	var mid := foot.y if from.get("in_water", false) else float(ground.height_at(foot.x, foot.z))
	for r in RINGS + 1:
		for s in SPOKES:
			var off := Vector2.from_angle(TAU * s / SPOKES) * float(from.pool) * r / RINGS
			points.append(lay.call(foot.x + off.x, foot.z + off.y, level, mid, off.length()))
			uv.append(off)
			what.append(Vector2(1, 0))
			if r == 0: continue
			var a := r * SPOKES + s
			var b := r * SPOKES + (s + 1) % SPOKES
			index.append_array([a - SPOKES, a, b, a - SPOKES, b, b - SPOKES])
	var run: Array = from.get("run", [])
	var gone := 0.0
	for i in run.size():
		var p := Vector2(run[i][0], run[i][2])
		var a := Vector2(run[maxi(i - 1, 0)][0], run[maxi(i - 1, 0)][2])
		var b := Vector2(run[mini(i + 1, run.size() - 1)][0], run[mini(i + 1, run.size() - 1)][2])
		var side := (b - a).normalized().orthogonal()
		gone += p.distance_to(a)
		# It spreads until it is as wide as the ring, and then goes on.
		var half := float(from.pool) * lerpf(0.45, 0.8, minf(gone / (4.0 * float(from.pool)), 1.0))
		for k in 5:
			var q := p + side * half * (k / 2.0 - 1.0)
			points.append(lay.call(q.x, q.y, -INF, ground.height_at(p.x, p.y), p.distance_to(q)))
			uv.append(Vector2(gone, k / 2.0 - 1.0))
			what.append(Vector2(0, smoothstep(0.0, 1.0, gone) * (1.0 - smoothstep(0.8, 1.0, float(i) / (run.size() - 1)))))
			if i == 0 or k == 0: continue
			var n := points.size() - 1
			index.append_array([n - 6, n - 5, n, n - 6, n, n - 1])
	normals.resize(points.size())
	normals.fill(Vector3.UP)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = what
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Goes on by `dt` seconds.
func show_at(dt: float) -> void:
	# After an hour a float knows no thousandths of a second. Nobody sees the moment at which it begins again.
	_clock = fposmod(_clock + dt, 3600.0)
	for mat in materials: mat.set_shader_parameter("clock", _clock)
