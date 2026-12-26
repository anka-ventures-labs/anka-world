extends Node3D
## A car park, a forecourt or a yard that tools/streets/lot.py laid out: its ground, where one can walk and drive on it, and the cars that stand there.
##
##   var lot := Lot.new()
##   add_child(lot)
##   lot.finishes = {"asphalt": {"colour": Color("77756f"), "scan": scans, "name": "asphalt_02"}, "white": {"colour": Color("d8d6cd"), "worn": 0.5}}
##   lot.open("res://data/lot/lot.json")
##   var cars := lot.parked(7, 0.6, models)                  # who stands where, always the same for the same number
##   walker.y = lot.height(x, z)                             # NAN beside it
##
## A finish without words gets a plain colour.

const Look := preload("lot.gdshader")
const Paint := preload("lot_paint.gdshader")
const PLAIN := {
	"asphalt": {"colour": Color("7d7a73")}, "road": {"colour": Color("5e5e5c")}, "concrete": {"colour": Color("a19c91"), "joints": Vector2(4.5, 0)},
	"paving": {"colour": Color("b0aa9d"), "joints": Vector2(1.5, 1.5)}, "kerb": {"colour": Color("aaa498")}, "kerb red": {"colour": Color("9b3b33")},
	"white": {"colour": Color("d9d7cf"), "worn": 0.45}, "blue": {"colour": Color("3f7fb5"), "worn": 0.5}, "red": {"colour": Color("a63a32"), "worn": 0.4},
	"yellow": {"colour": Color("d0a33a"), "worn": 0.45},
}

# Metres.
const PIECE := 250.0

## By finish: `colour`, `scan` {"grain", "relief": Texture2D, "metres"}, `depth`, `rough`, `strength`, `worn` for paint, `joints`. Or a Material.
var finishes := {}
## How far away it is drawn.
var reach := 900.0
var stalls: Array = []
## What the plan puts there: lamps, bins, walls. Each has `kind`, `at`, `nose`, a wall also `end`, and whatever else the plan says of it. `place` tells where one stands.
var things: Array = []
var materials: Array[ShaderMaterial] = []
var bounds := AABB()
var _ground: TriangleMesh
var _meshes: Array = []
var _drawn: Array[Node] = []
var _rings := {}
var _boxes := {}
var _round := {}
# Which outlines come near a square of ten metres. Beside a whole street there are many, and a point lies near one or two.
var _cells := {}
const CELL := 10.0


## False if there is nothing to read. Whatever lay here before goes.
func open(path: String) -> bool:
	if not read(path): return false
	draw()
	return true


## Only what one stands on and where one may go, without a picture: for a game that runs without one, or before there is one. `draw` adds it.
func read(path: String) -> bool:
	var plan = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not plan is Dictionary or not plan.has("meshes"):
		push_error("No lot in " + path)
		return false
	var soil := PackedVector3Array()
	for row in plan.meshes:
		if row.kind != "ground": continue
		# Counter-clockwise there, clockwise here.
		for i in range(0, row.index.size(), 3):
			for k in [0, 2, 1]:
				var p: Array = row.at[int(row.index[i + k])]
				soil.append(Vector3(p[0], p[1], p[2]))
	bounds = AABB(soil[0], Vector3.ZERO) if soil else AABB()
	for p in soil: bounds = bounds.expand(p)
	_ground = TriangleMesh.new()
	_ground.create_from_faces(soil)
	for which in ["walk", "drive", "ground"]:
		_rings[which] = []
		_round[which] = []
		_cells[which] = {}
		var box := Rect2()
		for ring in plan[which]:
			var points := PackedVector2Array()
			for p in ring: points.append(Vector2(p[0], p[1]))
			_rings[which].append(points)
			var own := Rect2(points[0], Vector2.ZERO)
			for p in points: own = own.expand(p)
			own = own.grow(0.01)
			for i in range(floori(own.position.x / CELL), floori(own.end.x / CELL) + 1):
				for j in range(floori(own.position.y / CELL), floori(own.end.y / CELL) + 1): _cells[which].get_or_add(Vector2i(i, j), []).append(_round[which].size())
			_round[which].append(own)
			box = own if box == Rect2() else box.merge(own)
		_boxes[which] = box
	stalls = plan.stalls
	things = plan.get("things", [])
	_meshes = plan.meshes
	return true


## Set `finishes` before.
func draw() -> void:
	for node in _drawn:
		remove_child(node)
		node.queue_free()
	_drawn.clear()
	materials.clear()
	for row in _meshes:
		var look := _finish(row.finish, row.kind == "paint")
		var parts := _parts(row)
		for i in parts.size():
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = parts[i].at
			arrays[Mesh.ARRAY_NORMAL] = parts[i].out
			arrays[Mesh.ARRAY_TEX_UV] = parts[i].lay
			arrays[Mesh.ARRAY_COLOR] = parts[i].shade
			arrays[Mesh.ARRAY_INDEX] = parts[i].index
			var mesh := ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			var node := MeshInstance3D.new()
			node.name = "%s_%s%s" % [row.kind, row.finish.replace(" ", "_"), "" if i == 0 else "_%d" % i]
			node.mesh = mesh
			node.material_override = look
			node.visibility_range_end = reach
			# Flat ground throws no shadow worth its price.
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(node)
			_drawn.append(node)


# A mesh as it is drawn. What is longer than a piece comes in squares of one: how far away something is counts from its middle, and the yards of a whole street would go out while one stands in the first.
func _parts(row: Dictionary) -> Array:
	var box := Rect2(row.at[0][0], row.at[0][2], 0, 0)
	for p in row.at: box = box.expand(Vector2(p[0], p[2]))
	var whole := maxf(box.size.x, box.size.y) <= PIECE
	var parts := {}
	for i in range(0, row.index.size(), 3):
		# Counter-clockwise there, clockwise here.
		var corners := [int(row.index[i]), int(row.index[i + 2]), int(row.index[i + 1])]
		var first: Array = row.at[corners[0]]
		var key := Vector2i.ZERO if whole else Vector2i(floori(first[0] / PIECE), floori(first[2] / PIECE))
		if not parts.has(key): parts[key] = {"at": PackedVector3Array(), "out": PackedVector3Array(), "lay": PackedVector2Array(), "shade": PackedColorArray(), "index": PackedInt32Array(), "known": {}}
		var part: Dictionary = parts[key]
		for k in corners:
			if not part.known.has(k):
				part.known[k] = part.known.size()
				part.at.append(Vector3(row.at[k][0], row.at[k][1], row.at[k][2]))
				part.out.append(Vector3(row.normal[k][0], row.normal[k][1], row.normal[k][2]))
				part.lay.append(Vector2(row.lay[k][0], row.lay[k][1]))
				# Halved, or a light patch would not fit into a colour.
				part.shade.append(Color(row.tone[k] * 0.5, 0, 0))
			part.index.append(part.known[k])
	return parts.values()


func _finish(name: String, paint: bool) -> Material:
	var wish = finishes.get(name, PLAIN.get(name, {}))
	if wish is Material: return wish
	var mat := ShaderMaterial.new()
	mat.shader = Paint if paint else Look
	mat.resource_name = name
	mat.set_shader_parameter("colour", wish.get("colour", Color(0.5, 0.5, 0.5)))
	mat.set_shader_parameter("worn", wish.get("worn", 0.4 if paint else 0.0))
	mat.set_shader_parameter("rough", wish.get("rough", 0.8 if paint else 0.92))
	mat.set_shader_parameter("strength", wish.get("strength", 0.35 if paint else 1.0))
	mat.set_shader_parameter("joints", wish.get("joints", Vector2.ZERO))
	var scan: Dictionary = wish.get("scan", {})
	if scan.has("grain"):
		mat.set_shader_parameter("grain", scan.grain)
		mat.set_shader_parameter("mean", scan.get("mean", mean_of(scan.grain)))
		mat.set_shader_parameter("metres", scan.get("metres", 2.0))
	if scan.has("relief"): mat.set_shader_parameter("relief", scan.relief)
	mat.set_shader_parameter("depth", wish.get("depth", 1.0) if scan.has("relief") else 0.0)
	if paint: mat.render_priority = 1
	materials.append(mat)
	return mat


## A picture's mean colour, linear.
static func mean_of(picture: Texture2D) -> Vector3:
	var small := picture.get_image().duplicate() as Image
	if small.is_compressed(): small.decompress()
	small.clear_mipmaps()
	small.convert(Image.FORMAT_RGB8)
	small.resize(16, 16, Image.INTERPOLATE_TRILINEAR)
	var sum := Vector3.ZERO
	for y in 16:
		for x in 16:
			var one := small.get_pixel(x, y).srgb_to_linear()
			sum += Vector3(one.r, one.g, one.b)
	return (sum / 256.0).max(Vector3.ONE * 0.001)


## Where a thing stands, its front towards -Z.
static func place(thing: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, atan2(-thing.nose[0], -thing.nose[1])), Vector3(thing.at[0], thing.at[1], thing.at[2]))


## Height of the ground in this node's own frame, NAN beside it.
func height(x: float, z: float) -> float:
	if _ground == null or not _cells.ground.has(Vector2i(floori(x / CELL), floori(z / CELL))): return NAN
	# Between two triangles a ray may slip through. One a centimetre beside it does not.
	for aside in [Vector3.ZERO, Vector3(0.007, 0, 0.004), Vector3(-0.004, 0, 0.007), Vector3(-0.007, 0, -0.004), Vector3(0.004, 0, -0.007)]:
		var hit := _ground.intersect_ray(Vector3(x, bounds.end.y + 1.0, z) + aside, Vector3.DOWN)
		if hit: return hit.position.y
	return NAN


## Whether a circle lies on ground to walk on, or to drive on. Where it does, `height` has an answer.
func walks(x: float, z: float, radius := 0.0) -> bool:
	return _inside("walk", Vector2(x, z), radius)


func drives(x: float, z: float, radius := 0.0) -> bool:
	return _inside("drive", Vector2(x, z), radius)


func _inside(which: String, at: Vector2, radius: float) -> bool:
	if not _boxes.has(which) or not _boxes[which].has_point(at): return false
	var odd := false
	for k in _cells[which].get(Vector2i(floori(at.x / CELL), floori(at.y / CELL)), []):
		if _round[which][k].has_point(at) and Geometry2D.is_point_in_polygon(at, _rings[which][k]): odd = not odd
	# The outline is a little wider than what is drawn, and rounder.
	if not odd or is_nan(height(at.x, at.y)): return false
	if radius <= 0.0: return true
	for i in range(floori((at.x - radius) / CELL), floori((at.x + radius) / CELL) + 1):
		for j in range(floori((at.y - radius) / CELL), floori((at.y + radius) / CELL) + 1):
			for k in _cells[which].get(Vector2i(i, j), []):
				if not _round[which][k].grow(radius).has_point(at): continue
				var ring: PackedVector2Array = _rings[which][k]
				var from := ring[ring.size() - 1]
				for to in ring:
					if Geometry2D.get_closest_point_to_segment(at, from, to).distance_squared_to(at) < radius * radius: return false
					from = to
	return true


## How a body with its feet at `at` stands: the ground's height and slope under its four wheels, turned by `yaw`, its nose along -Z. `base` is half of its wheelbase and track.
func stand(at: Vector3, yaw: float, base := Vector2(1.4, 0.8)) -> Transform3D:
	var turn := Basis(Vector3.UP, yaw)
	var feet := []
	for corner in [Vector3(-base.y, 0, -base.x), Vector3(base.y, 0, -base.x), Vector3(-base.y, 0, base.x), Vector3(base.y, 0, base.x)]:
		var p: Vector3 = at + turn * corner
		var y := height(p.x, p.z)
		feet.append(Vector3(p.x, at.y if is_nan(y) else y, p.z))
	var ahead: Vector3 = (feet[0] + feet[1] - feet[2] - feet[3]).normalized()
	var right: Vector3 = (feet[1] + feet[3] - feet[0] - feet[2]).normalized()
	var up := right.cross(ahead).normalized()
	return Transform3D(Basis(up.cross(-ahead).normalized(), up, -ahead).orthonormalized(), Vector3(at.x, (feet[0].y + feet[1].y + feet[2].y + feet[3].y) / 4.0, at.z))


## Who stands there: [{"stall", "at": Transform3D, "model"}, ...], the same for the same `seed`. `full` is the share of stalls taken. Each of `models` is {"length", "width"} and may say `share`,
## how common it is. Some stand the other way round, none exactly in the middle.
func parked(luck_of: int, full: float, models: Array, how := {}) -> Array:
	var rows := []
	var total := 0.0
	for model in models: total += model.get("share", 1.0)
	for i in stalls.size():
		var luck := RandomNumberGenerator.new()
		luck.seed = hash([luck_of, i])
		# Asked in the same order whatever comes of it, so that a fuller lot keeps those who are there.
		var taken := luck.randf() < full
		var pick := luck.randf() * total
		var backwards: bool = luck.randf() < how.get("backwards", 0.12)
		var off := Vector3(luck.randfn(0.0, 0.10), 0, luck.randfn(0.0, 0.16))
		var turn := luck.randfn(0.0, 0.022)
		var stall: Dictionary = stalls[i]
		if stall.get("closed", false) or not taken: continue
		var model := 0
		while model < models.size() - 1 and pick >= models[model].get("share", 1.0):
			pick -= models[model].get("share", 1.0)
			model += 1
		var yaw := atan2(-stall.nose[0], -stall.nose[1]) + turn + (PI if backwards else 0.0)
		off = off.clamp(Vector3(-0.22, 0, -0.35), Vector3(0.22, 0, 0.35))
		var middle := Vector3(stall.at[0], stall.at[1], stall.at[2]) + Basis(Vector3.UP, yaw) * off
		rows.append({"stall": i, "at": stand(middle, yaw), "model": model})
	return rows
