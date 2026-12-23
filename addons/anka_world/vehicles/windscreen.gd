extends RefCounted
## A measured windscreen, for what lies or runs on it. The chart is metres
## across from the middle and metres up the glass, the same in the shaders.

const WiperShader := preload("wiper.gdshader")

var across: int
var up: int
var points := PackedVector3Array()
## Half width at the bottom, half width at the top, height, all on the glass.
var size: Vector3
var field: ImageTexture
var wipers: Array[ShaderMaterial] = []


## `plan` has `across` by `up` points, row by row from the bottom left.
func setup(plan: Dictionary) -> void:
	across = int(plan.across)
	up = int(plan.up)
	var image := Image.create_empty(across, up, false, Image.FORMAT_RGBAF)
	for i in across * up:
		var p := Vector3(plan.points[i * 3], plan.points[i * 3 + 1], plan.points[i * 3 + 2])
		points.append(p)
		image.set_pixel(i % across, i / across, Color(p.x, p.y, p.z))
	field = ImageTexture.create_from_image(image)
	var height := 0.0
	var middle := across / 2
	for j in up - 1: height += points[j * across + middle].distance_to(points[(j + 1) * across + middle])
	size = Vector3(points[across - 1].x, points[across * up - 1].x, height)


## Tell a material that uses glass_space.gdshaderinc about this glass.
func chart(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("glass_field", field)
	mat.set_shader_parameter("glass_size", size)


func point(x: float, y: float) -> Vector3:
	var v := y / size.z
	var u := x / lerpf(size.x, size.y, clampf(v, 0, 1))
	var q := Vector2((u * 0.5 + 0.5) * (across - 1), v * (up - 1))
	var i := clampi(floori(q.x), 0, across - 2)
	var j := clampi(floori(q.y), 0, up - 2)
	var f := q - Vector2(i, j)
	var a := points[j * across + i].lerp(points[j * across + i + 1], f.x)
	return a.lerp(points[(j + 1) * across + i].lerp(points[(j + 1) * across + i + 1], f.x), f.y)


## The glass itself, its UV the chart.
func sheet_mesh() -> ArrayMesh:
	var uv := PackedVector2Array()
	var normals := PackedVector3Array()
	var index := PackedInt32Array()
	for j in up:
		var v := j / float(up - 1)
		for i in across:
			uv.append(Vector2((i / float(across - 1) * 2 - 1) * lerpf(size.x, size.y, v), v * size.z))
			var x := points[j * across + mini(i + 1, across - 1)] - points[j * across + maxi(i - 1, 0)]
			var y := points[mini(j + 1, up - 1) * across + i] - points[maxi(j - 1, 0) * across + i]
			normals.append(y.cross(x).normalized())
			if i and j:
				var a := j * across + i
				index.append_array([a - across - 1, a - 1, a, a - across - 1, a, a - across])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## One wiper. `row` is its spindle (x, y) and where its rubber starts and
## ends, metres out from the spindle.
func wiper(row: Vector4) -> MeshInstance3D:
	var mat := ShaderMaterial.new()
	mat.shader = WiperShader
	chart(mat)
	mat.set_shader_parameter("spindle", Vector2(row.x, row.y))
	wipers.append(mat)
	var node := MeshInstance3D.new()
	node.mesh = _wiper_mesh(row.z, row.w)
	node.material_override = mat
	# Its mesh is drawn flat: say how far it may really reach.
	var box := AABB(points[0], Vector3.ZERO)
	for p in points: box = box.expand(p)
	node.custom_aabb = box.grow(0.15)
	return node


func sweep(angle: float) -> void:
	for mat in wipers: mat.set_shader_parameter("angle", angle)


## A one-piece blade with its lip and spoiler, and the arm that presses on
## its middle.
static func _wiper_mesh(start: float, end: float) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_smooth_group(-1)
	var middle := (start + end) * 0.5
	var blade := []
	for i in 25:
		var t := i / 24.0
		# The ends are lower and narrower.
		var full := lerpf(0.45, 1.0, minf(1.0, minf(t, 1.0 - t) * 6.0))
		blade.append([lerpf(start, end, t), [
			Vector2(-0.0012, 0.0005), Vector2(0.0012, 0.0005), Vector2(0.0016, 0.006), Vector2(0.0085 * full, 0.0075),
			Vector2(0.0070 * full, 0.0105), Vector2(-0.001, 0.0075 + 0.0095 * full), Vector2(-0.0085 * full, 0.0090), Vector2(-0.0016, 0.006)]])
	_loft(tool, blade)
	var hub := []
	for row in [[middle - 0.042, 0.0085], [middle - 0.030, 0.0115], [middle + 0.030, 0.0115], [middle + 0.042, 0.0085]]:
		hub.append([row[0], _box(row[1], 0.008, 0.0225)])
	_loft(tool, hub)
	var arm := []
	for row in [[-0.032, 0.010, 0.004, 0.018], [-0.022, 0.017, 0.004, 0.026], [0.022, 0.017, 0.006, 0.030], [0.070, 0.0125, 0.020, 0.036],
			[middle * 0.55, 0.0095, 0.028, 0.040], [middle - 0.05, 0.0070, 0.026, 0.034], [middle + 0.012, 0.0062, 0.0215, 0.0275]]:
		arm.append([row[0], _box(row[1], row[2], row[3])])
	_loft(tool, arm)
	tool.generate_normals()
	return tool.commit()


static func _box(half: float, low: float, high: float) -> Array:
	var c := minf(half, high - low) * 0.28
	return [Vector2(-half, low), Vector2(half, low), Vector2(half, high - c), Vector2(half - c, high), Vector2(c - half, high), Vector2(-half, high - c)]


static func _loft(tool: SurfaceTool, rows: Array) -> void:
	var at := func(j: int, k: int) -> Vector3:
		var p: Vector2 = rows[j][1][k % rows[j][1].size()]
		return Vector3(rows[j][0], p.x, p.y)
	var n: int = rows[0][1].size()
	for j in rows.size() - 1:
		for k in n:
			_face(tool, at.call(j, k), at.call(j + 1, k + 1), at.call(j + 1, k))
			_face(tool, at.call(j, k), at.call(j, k + 1), at.call(j + 1, k + 1))
	for j in [0, rows.size() - 1]:
		for k in range(1, n - 1):
			var a: Vector3 = at.call(j, k)
			var b: Vector3 = at.call(j, k + 1)
			_face(tool, at.call(j, 0), a if j else b, b if j else a)


# A face without area has no direction, and one such pixel spoils the light
# that the whole picture shares.
static func _face(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3) -> void:
	if (b - a).cross(c - a).length() < 1e-10: return
	for p in [a, b, c]: tool.add_vertex(p)
