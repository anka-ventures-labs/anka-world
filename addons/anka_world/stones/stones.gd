extends Node3D
## Scanned stones laid where a place has them: a bank of boulders, single ones on a beach, rocks in the shallows.
##
##   var stones := Stones.new()
##   add_child(stones)
##   stones.open("res://assets/stones/boulders")
##   stones.lay(rows, func(x, z): return ground_height(x, z), {"tones": [Color("a89a86")]})
##
## A row is [x, z, length, breadth, height, turn] in metres and radians, as tools/measuring/stones.py measures them from a laser survey. The
## scan nearest in shape takes that size. Rows measured together keep their places, and nothing about them is drawn by chance but the scan's
## side and its tone, which come from where the stone lies.

const SHADER := preload("stone.gdshader")
const DEFAULTS := {
	# What the place's stones look like, one of these each. Linear mixing between two neighbours.
	"tones": [Color("9c9284"), Color("857a6c"), Color("b3a792")],
	"hue": 0.4,
	# The part of a stone that lies in the ground, as a share of its height. The survey only saw the rest.
	"buried": 0.35,
	# How far a stone leans with the ground under it.
	"lean": 1.0,
	# No scan is drawn out by more than this between its length, breadth and height.
	"stretch": 1.6,
	# Metres of country that are drawn, thinned and hidden as one. A heap is as fine as its nearest stone needs.
	"cell": 14.0,
	# How soon lighter copies are taken, 1 being the engine's own pace. That goes by the length of edges, which says little where a relief
	# picture holds the detail: at 1 a bank of 650 stones cost 5 ms and looked the same.
	"detail": 0.2,
	"reach": 600.0,
	"tide": -1000.0,
	"splash": 0.5,
}

## Where each stone went: [Transform3D, name of its scan].
var laid: Array = []
## What stands in the way: Vector4(x, z, radius, top of it).
var solids: Array[Vector4] = []
var materials: Array[ShaderMaterial] = []
var _kinds := {}
var _folder := ""
# Every instance of this script shares what it has read.
static var _read := {}


## Read a folder made by tools/scan_model.py.
func open(folder: String) -> void:
	_folder = folder
	if _read.has(folder):
		_kinds = _read[folder]
		return
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var error := doc.append_from_buffer(FileAccess.get_file_as_bytes(folder.path_join("body.glb.bin")), "", state)
	assert(error == OK, folder)
	for node in state.get_nodes():
		var source: ImporterMesh = state.get_meshes()[node.mesh].mesh
		var name := String(node.original_name)
		var tool := SurfaceTool.new()
		tool.create_from_arrays(source.get_surface_arrays(0))
		tool.generate_tangents()
		var full := ImporterMesh.new()
		full.add_surface(Mesh.PRIMITIVE_TRIANGLES, tool.commit_to_arrays())
		full.generate_lods(25.0, 60.0, [])
		var size: Array = sheet[name].size
		var tone: Array = sheet[name].tone
		_kinds[name] = {"mesh": full.get_mesh(), "size": Vector3(size[0], size[1], size[2]), "tone": Vector3(tone[0], tone[1], tone[2]),
			"colour": _picture(folder.path_join(name + ".webp.bin")), "relief": _picture(folder.path_join(name + "_relief.jpg.bin"))}
	_read[folder] = _kinds


static func _picture(path: String) -> Texture2D:
	var image := Image.new()
	var data := FileAccess.get_file_as_bytes(path)
	var error := image.load_webp_from_buffer(data) if path.contains(".webp") else image.load_jpg_from_buffer(data)
	assert(error == OK, path)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## Lay rows on `ground`, a Callable that takes x and z and returns a height. `with` changes DEFAULTS.
## Call it again for another heap with other tones.
func lay(rows: Array, ground: Callable, with := {}) -> void:
	var set: Dictionary = DEFAULTS.merged(with, true)
	var made := {}
	var heaps := {}
	for row in rows:
		var kind := nearest(row, set.stretch)
		var at := rest(row, ground, kind, set)
		var luck := RandomNumberGenerator.new()
		luck.seed = hash(Vector2(row[0], row[1]))
		var tones: Array = set.tones
		var pick := luck.randf() * (tones.size() - 1)
		var tone: Color = tones[floori(pick)].srgb_to_linear().lerp(tones[ceili(pick)].srgb_to_linear(), fposmod(pick, 1.0))
		tone *= luck.randf_range(0.88, 1.12)
		var cell := Vector2i(floori(row[0] / set.cell), floori(row[1] / set.cell))
		var key := [cell, kind]
		if not heaps.has(key): heaps[key] = []
		heaps[key].append([at, tone])
		laid.append([at, kind])
		solids.append(Vector4(row[0], row[1], 0.42 * minf(row[2], row[3]) + 0.08 * maxf(row[2], row[3]), at.origin.y + at.basis.y.y * _kinds[kind].size.y))
	for key in heaps:
		var kind: String = key[1]
		if not made.has(kind): made[kind] = _material(kind, set)
		var middle := Vector3((key[0].x + 0.5) * set.cell, 0.0, (key[0].y + 0.5) * set.cell)
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.use_custom_data = true
		many.mesh = _kinds[kind].mesh
		many.instance_count = heaps[key].size()
		for i in many.instance_count:
			var at: Transform3D = heaps[key][i][0]
			at.origin -= middle
			many.set_instance_transform(i, at)
			many.set_instance_custom_data(i, heaps[key][i][1])
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.material_override = made[kind]
		node.position = middle
		node.visibility_range_end = set.reach
		node.lod_bias = set.detail
		add_child(node)


## The scan that has to be pulled about the least to take a row's size.
func nearest(row: Array, stretch: float) -> String:
	var fits := []
	for name in _kinds:
		var s := _scale(row, _kinds[name].size, INF)
		fits.append([maxf(s.x, maxf(s.y, s.z)) / minf(s.x, minf(s.y, s.z)), name])
	fits.sort()
	# Several fit about as well. Neighbours then differ.
	var near := fits.filter(func(f): return f[0] < maxf(fits[0][0] * 1.25, stretch))
	return near[absi(hash(Vector2(row[1], row[0]))) % near.size()][1]


static func _scale(row: Array, size: Vector3, stretch: float) -> Vector3:
	# What the survey saw of the height is what stands out: lay() adds the buried part.
	var s := Vector3(row[2] / size.x, row[4] / size.y, row[3] / size.z)
	var middle := sqrt(s.x * s.z)
	return s.clamp(Vector3.ONE * middle / sqrt(stretch), Vector3.ONE * middle * sqrt(stretch))


## Where one row's stone comes to lie.
func rest(row: Array, ground: Callable, kind: String, set: Dictionary) -> Transform3D:
	var size: Vector3 = _kinds[kind].size
	var whole := row.duplicate()
	whole[4] = row[4] / (1.0 - set.buried)
	var s := _scale(whole, size, set.stretch)
	var x: float = row[0]
	var z: float = row[1]
	var r: float = maxf(0.3, 0.25 * (row[2] + row[3]))
	var up := Vector3(ground.call(x - r, z) - ground.call(x + r, z), 2.0 * r, ground.call(x, z - r) - ground.call(x, z + r)).normalized()
	up = Vector3.UP.slerp(up, set.lean).normalized()
	# Lengthwise, one way or the other.
	var turn: float = row[5] + (PI if hash(Vector2(x, z)) & 1 else 0.0)
	var along := Vector3(cos(turn), 0.0, sin(turn))
	along = (along - up * along.dot(up)).normalized()
	var frame := Basis(along, up, along.cross(up))
	var foot := Vector3(x, ground.call(x, z), z)
	# One that could not be drawn out to its height stands less far out, not on top of the ground.
	var tall := s.y * size.y
	return Transform3D(frame * Basis.from_scale(s), foot - up * (tall - minf(row[4], tall * (1.0 - set.buried))))


func _material(kind: String, set: Dictionary) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = SHADER
	for key in ["colour", "relief", "tone"]: mat.set_shader_parameter(key, _kinds[kind][key])
	for key in ["hue", "tide", "splash"]: mat.set_shader_parameter(key, set[key])
	materials.append(mat)
	return mat


## 0 dry to 1 streaming.
func weather(wet: float) -> void:
	for mat in materials: mat.set_shader_parameter("rain", wet)


## The mesh of one scan, as `laid` names it.
func mesh(kind: String) -> Mesh:
	return _kinds[kind].mesh
