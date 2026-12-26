extends Node3D
## Vehicles some way off: all of one folder are one draw, each with its own paint, lamps and number. For streets/fleet.gd.
##
##   distant.add("res://assets/cars/van")                       # far.glb.bin by tools/vehicles/far.py, or drawn by hand
##   distant.begin()
##   distant.put("res://assets/cars/van", at, Color("#804020"), distant.LIT.on | distant.LIT.slow)
##   distant.finish()
##
## A car a hundred metres off is a few pixels high: `put` it as PLAIN, and it is drawn with a fraction of its triangles. As SHADE only its shadow is there, for a whole
## car that throws none of its own: hundreds of thousands of triangles are a lot for a shadow.

const Look := preload("distant.gdshader")
const Plate := preload("distant_plate.gdshader")
enum {FINE, PLAIN, SHADE}
const LIT := {"on": 1, "slow": 2, "left": 4, "right": 8, "beam": 16}
const KINDS := {"paint": 1, "glass": 2}
# Finishes of kind "lamp", by the start of their names.
const LAMPS := {"drl": 3, "beam": 8, "reverse": 9, "tail": 4, "turn-l": 5, "turn-r": 6, "brake": 7}
# Combined indicator and running/tail lamp. Test the corner before the shorter turn-r prefix.
const COMBINED := {"turn-fl": 12, "turn-fr": 13, "turn-rl": 14, "turn-rr": 15}
const CELL := Vector2i(128, 64)
const ACROSS := 8

var models := {}
var _plates := MultiMeshInstance3D.new()
var _cells := {}
var _signs := []


func _init() -> void:
	_plates.multimesh = MultiMesh.new()
	_plates.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_plates.multimesh.use_custom_data = true
	_plates.multimesh.mesh = QuadMesh.new()
	_plates.material_override = ShaderMaterial.new()
	_plates.material_override.shader = Plate
	_plates.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_plates.custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)
	add_child(_plates)


## False if that folder has no far copy.
func add(folder: String) -> bool:
	if models.has(folder): return true
	var file := folder.path_join("far.glb.bin")
	if not FileAccess.file_exists(file): return false
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	var node := MultiMeshInstance3D.new()
	node.multimesh = MultiMesh.new()
	node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	node.multimesh.use_custom_data = true
	node.multimesh.use_colors = RenderingServer.get_current_rendering_method() == "gl_compatibility"
	node.multimesh.mesh = whole(file, sheet)
	node.material_override = ShaderMaterial.new()
	node.material_override.shader = Look
	# They are where their transforms say, which the engine would have to add up each frame.
	node.custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)
	add_child(node)
	models[folder] = {"node": node, "rows": [], "sheet": sheet}
	return true


# Made when the first one is wanted, the plain one in some hundredths of a second.
func _other(folder: String, how: int) -> Dictionary:
	var key := folder + (" plain" if how == PLAIN else " shade")
	if not models.has(key):
		var near: MultiMeshInstance3D = models[folder].node
		var node := near.duplicate()
		node.multimesh = MultiMesh.new()
		node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		node.multimesh.use_custom_data = true
		node.multimesh.use_colors = RenderingServer.get_current_rendering_method() == "gl_compatibility"
		var file := folder.path_join("plain.glb.bin")
		if how == PLAIN:
			node.multimesh.mesh = whole(file, models[folder].sheet) if FileAccess.file_exists(file) else simplified(near.multimesh.mesh)
		else:
			node.multimesh.mesh = near.multimesh.mesh
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if how == PLAIN else GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		add_child(node)
		models[key] = {"node": node, "rows": []}
	return models[key]


## The same mesh with about `share` of its triangles, on the same corners.
static func simplified(mesh: ArrayMesh, share := 0.1) -> ArrayMesh:
	var arrays := mesh.surface_get_arrays(0)
	var maker := ImporterMesh.new()
	maker.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, "", mesh.surface_get_format(0))
	maker.generate_lods(60.0, 25.0, [])
	var want: float = arrays[Mesh.ARRAY_INDEX].size() * share
	var best: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for i in maker.get_surface_lod_count(0):
		var some := maker.get_surface_lod_indices(0, i)
		if some.size() < best.size() and some.size() > want * 0.7: best = some
	arrays[Mesh.ARRAY_INDEX] = best
	return _surface(arrays)


## The pictures that plates may show, for `sign_`.
func plates(pictures: Array) -> void:
	_cells.clear()
	if pictures.is_empty(): return
	var down := ceili(pictures.size() / float(ACROSS))
	var page := Image.create(CELL.x * ACROSS, CELL.y * down, false, Image.FORMAT_RGB8)
	for i in pictures.size():
		var one: Image = (pictures[i].get_image() if pictures[i] is Texture2D else pictures[i]).duplicate()
		one.clear_mipmaps()
		one.convert(Image.FORMAT_RGB8)
		one.resize(CELL.x, CELL.y, Image.INTERPOLATE_LANCZOS)
		page.blit_rect(one, Rect2i(Vector2i.ZERO, CELL), Vector2i(i % ACROSS, i / ACROSS) * CELL)
		_cells[pictures[i]] = Color(i % ACROSS, i / ACROSS, 0, 0)
	page.generate_mipmaps()
	_plates.material_override.set_shader_parameter("plates", ImageTexture.create_from_image(page))
	_plates.material_override.set_shader_parameter("cells", Vector2(ACROSS, down))


static func lamp_kind(finish: String, own_turns: Array) -> int:
	for corner in COMBINED:
		if finish.begins_with(corner):
			if corner[5] in own_turns: return 5 if corner[6] == "l" else 6
			return COMBINED[corner]
	for name in LAMPS:
		if finish.begins_with(name): return LAMPS[name]
	return 0


## Every part and finish of a file in one surface, for distant.gdshader.
static func whole(path: String, sheet: Dictionary) -> ArrayMesh:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var error := doc.append_from_buffer(FileAccess.get_file_as_bytes(path), "", state)
	assert(error == OK, path)
	var root := doc.generate_scene(state)
	var at := PackedVector3Array()
	var out := PackedVector3Array()
	var shade := PackedColorArray()
	var looks := PackedByteArray()
	var index := PackedInt32Array()
	for part: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var finish := String(part.name).get_slice("_", 1)
		var row: Dictionary = sheet.finishes.get(finish, {"kind": "trim"})
		if row.kind == "inside": continue
		var kind: int = KINDS.get(row.kind, 0)
		# Only the finish called paint takes the car's own colour. A white roof stays white.
		if row.kind == "paint" and finish != "paint": kind = 10
		if row.kind == "lamp":
			kind = lamp_kind(finish, sheet.get("lights", {}).get("own_turns", []))
		# Clear covers of lamps would hide them.
		if row.kind == "glass" and (row.get("lamp", false) or row.get("passes", 0.0) > 0.8): continue
		var arrays := part.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var seen = arrays[Mesh.ARRAY_COLOR]
		var own := Color(row.get("pigment", "#202020")) if row.get("pigment", "#202020") is String else Color(0.1, 0.1, 0.1)
		var look := PackedByteArray([roundi(row.get("rough", 0.5) * 255), roundi(row.get("metal", 0.0) * 255), kind, roundi(row.get("flake", 0.0) * 255)])
		var from := at.size()
		at.append_array(points)
		out.append_array(arrays[Mesh.ARRAY_NORMAL])
		for i in points.size():
			own.a = seen[i].r if seen else 1.0
			shade.append(own)
			looks.append_array(look)
		for i in arrays[Mesh.ARRAY_INDEX]: index.append(from + i)
	root.free()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = out
	arrays[Mesh.ARRAY_COLOR] = shade
	arrays[Mesh.ARRAY_CUSTOM0] = looks
	arrays[Mesh.ARRAY_INDEX] = index
	return _surface(arrays)


# On Compatibility the packed material lost its lamp and paint channels in a
# MultiMesh. Expand only there, keeping the compact layout on Vulkan and Metal.
static func _surface(arrays: Array) -> ArrayMesh:
	var format := Mesh.ARRAY_CUSTOM_RGBA8_UNORM
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		format = Mesh.ARRAY_CUSTOM_RGBA_FLOAT
		if arrays[Mesh.ARRAY_CUSTOM0] is PackedByteArray:
			var values := PackedFloat32Array()
			for byte in arrays[Mesh.ARRAY_CUSTOM0]: values.append(byte / 255.0)
			arrays[Mesh.ARRAY_CUSTOM0] = values
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, format << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return mesh


## Every drawn frame: begin, put and sign_ all that are there, finish.
func begin() -> void:
	for folder in models: models[folder].rows.clear()
	_signs.clear()


## `lamps` adds up what is lit, of LIT. `how` is FINE, PLAIN or SHADE.
func put(folder: String, at: Transform3D, paint: Color, lamps := 0, how := FINE) -> void:
	(_other(folder, how) if how else models[folder]).rows.append([at, paint, lamps])


## A plate with its middle at `at`, its face towards +Z.
func sign_(at: Transform3D, size: Vector2, picture) -> void:
	if _cells.has(picture): _signs.append([at.scaled_local(Vector3(size.x, size.y, 1.0)), _cells[picture]])


func finish() -> void:
	for folder in models:
		var rows: Array = models[folder].rows
		var to := _room(models[folder].node.multimesh, rows.size())
		for i in rows.size():
			var coat: Color = rows[i][1].srgb_to_linear()
			coat.a = rows[i][2]
			to.set_instance_transform(i, rows[i][0])
			# Compatibility multiplies the vertex colour by the instance tint.
			if to.use_colors: to.set_instance_color(i, Color.WHITE)
			to.set_instance_custom_data(i, coat)
	var to := _room(_plates.multimesh, _signs.size())
	for i in _signs.size():
		to.set_instance_transform(i, _signs[i][0])
		to.set_instance_custom_data(i, _signs[i][1])


# Room for more is made in steps, since it empties the buffer.
static func _room(of: MultiMesh, count: int) -> MultiMesh:
	if of.instance_count < count: of.instance_count = count + 8
	of.visible_instance_count = count
	return of
