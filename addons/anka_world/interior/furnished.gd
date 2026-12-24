extends Node3D
## A place that tools/interior made: the model, what stops a walker, the floors, and its baked light.
##
## `open()` reads NAME.json and NAME.glb beside it. Then `data` goes to handling/handling.gd, `blocks` to it
## and to walking/ground.gd, `floors` to ground.gd and `data.grid` to walker.gd. This node may stand anywhere
## and turned, but not scaled, and holds the camera too.
const Baked := preload("baked.gdshader")

## The file as it is, with `node`, `at` and so on as plain arrays.
var data := {}
var model: Node3D
## Name to {at, size, kind}, with vectors. handling.gd moves the doors in it.
var blocks := {}
var floors := []
var worn := []


func open(path: String) -> bool:
	var read = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not read is Dictionary or read.get("schema") != "anka.interior/1":
		push_error("%s is not a place of tools/interior" % path)
		return false
	model = _model(path.get_base_dir().path_join(read.model))
	if model == null:
		push_error("%s has no model %s" % [path, read.model])
		return false
	add_child(model)
	data = read
	for id in data.blocks:
		var b: Dictionary = data.blocks[id].duplicate()
		b.at = _vector(b.at)
		b.size = _vector(b.size)
		blocks[id] = b
	for f in data.floors:
		floors.append({"id": f.id, "min_x": f.min[0], "max_x": f.max[0], "min_z": f.min[1], "max_z": f.max[1], "y": f.y, "sound": f.sound})
	if data.has("light"): _wear(path.get_base_dir().path_join(data.light.folder))
	return true


## How strong sky and lamps are, linear. Without baked light it does nothing.
func light(sky: Color, lamps: Color) -> void:
	for m: ShaderMaterial in worn:
		m.set_shader_parameter("sky_light", Vector3(sky.r, sky.g, sky.b))
		m.set_shader_parameter("lamp_light", Vector3(lamps.r, lamps.g, lamps.b))


func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func _model(path: String) -> Node3D:
	if path.begins_with("res://") and ResourceLoader.exists(path): return load(path).instantiate()
	# A file that was never imported, such as one that was made a moment ago.
	var reader := GLTFDocument.new()
	var state := GLTFState.new()
	if not FileAccess.file_exists(path) or reader.append_from_file(path, state) != OK: return null
	return reader.generate_scene(state)


func _page(path: String) -> Texture2D:
	if path.begins_with("res://") and ResourceLoader.exists(path): return load(path)
	return ImageTexture.create_from_image(Image.load_from_file(path))


func _wear(folder: String) -> void:
	var pages := []
	for i in data.light.scales.size():
		pages.append([_page(folder.path_join("light%d.png" % i)), _page(folder.path_join("tint%d.png" % i)), _vector(data.light.scales[i])])
	var known := {}
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if not data.light.pages.has(String(node.name)): continue
		var page: int = data.light.pages[String(node.name)]
		for i in node.mesh.get_surface_count():
			var plain: BaseMaterial3D = node.mesh.surface_get_material(i)
			if not data.finishes.get(plain.resource_name, {}).get("baked", false): continue
			var key := [plain.resource_name, page]
			if not known.has(key):
				var m := ShaderMaterial.new()
				m.shader = Baked
				m.set_shader_parameter("tint", plain.albedo_color)
				if plain.albedo_texture: m.set_shader_parameter("picture", plain.albedo_texture)
				m.set_shader_parameter("light_page", pages[page][0])
				m.set_shader_parameter("tint_page", pages[page][1])
				m.set_shader_parameter("light_scale", pages[page][2])
				known[key] = m
				worn.append(m)
			node.set_surface_override_material(i, known[key])
