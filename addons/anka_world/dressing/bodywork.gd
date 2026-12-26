extends RefCounted
## Finishes and moves a car body. The model is one glTF file whose nodes are
## named <part>_<finish>, such as door-fl_paint, all in the body's own metres:
## X right, Y up, -Z forward, origin on the ground. A sheet names what each
## part does and what each finish is. See PLAYBOOK.md, "Cars from photographs".

const Paint := preload("paint.gdshader")
const Glazing := preload("glazing.gdshader")
const Trim := preload("trim.gdshader")
const Lamp := preload("lamp.gdshader")
const Print := preload("print.gdshader")
const Upholstery := preload("upholstery.gdshader")

## part -> its nodes
var parts := {}
## finish -> its material
var finishes := {}
var sheet: Dictionary


## Read a model file. Lighter copies of each mesh are made for distance.
static func read(path: String) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var error := doc.append_from_buffer(FileAccess.get_file_as_bytes(path), "", state)
	assert(error == OK, path)
	for entry in state.get_meshes():
		entry.mesh.generate_lods(25.0, 60.0, [])
	return doc.generate_scene(state)


## May be called again for another model of the same car, such as its cabin.
func setup(root: Node3D, plan: Dictionary) -> void:
	sheet = plan
	for node in root.find_children("*", "MeshInstance3D", true, false):
		var name := String(node.name)
		var part := name.get_slice("_", 0)
		var finish := name.get_slice("_", 1)
		assert(sheet.finishes.has(finish), "No finish called " + finish)
		if not parts.has(part): parts[part] = []
		parts[part].append(node)
		if not finishes.has(finish): finishes[finish] = _finish(finish, sheet.finishes[finish])
		node.material_override = finishes[finish]
		var kind: String = sheet.finishes[finish].kind
		if kind == "trim" and sheet.finishes[finish].has("sidewall"):
			var wheel: Dictionary = sheet.get("parts", {}).get(part, {})
			if wheel.get("role") == "wheel" and wheel.get("radius", 0.0) > 0.0:
				# Coordinates are in the car frame, before the wheel turns.
				var tyre: ShaderMaterial = finishes[finish].duplicate()
				tyre.set_shader_parameter("axle", Vector3(wheel.pivot[1], wheel.pivot[2], wheel.radius))
				node.material_override = tyre
		if kind == "glass":
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func node(part: String, finish: String) -> MeshInstance3D:
	for item in parts.get(part, []):
		if String(item.name).get_slice("_", 1) == finish: return item
	return null


func _finish(finish: String, row: Dictionary) -> Material:
	var mat := ShaderMaterial.new()
	mat.shader = {"paint": Paint, "trim": Trim, "glass": Glazing, "lamp": Lamp, "print": Print, "inside": Upholstery}[row.kind]
	for key in row:
		if key in ["kind", "lamp"]: continue
		var value = row[key]
		if key == "picture": continue
		if key == "scan":
			mat.set_shader_parameter(key, scan(value))
			continue
		if value is String: value = Color(value)
		elif value is Array: value = Vector2(value[0], value[1])
		mat.set_shader_parameter(key, value)
	if row.kind == "print": mat.set_shader_parameter("picture", picture(finish, row.picture))
	return mat


## Pictures of a place's own by finish, in place of those that lie in `picture_folder`.
var pictures := {}
var picture_folder := ""


func picture(finish: String, file: String) -> Texture2D:
	if pictures.has(finish): return pictures[finish]
	var image := Image.new()
	var error := image.load_webp_from_buffer(FileAccess.get_file_as_bytes(picture_folder.path_join(file)))
	assert(error == OK, "No picture called " + file)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## Where scanned reliefs are kept, one <name>.scan.bin each, by
## tools/scan_pack.py. Read once and shared.
var scan_folder := ""
var _scans := {}


func scan(id: String) -> Texture2D:
	if not _scans.has(id):
		var image := Image.new()
		var error := image.load_jpg_from_buffer(FileAccess.get_file_as_bytes(scan_folder.path_join(id + ".scan.bin")))
		assert(error == OK, "No scan called " + id)
		image.generate_mipmaps()
		_scans[id] = ImageTexture.create_from_image(image)
	return _scans[id]


func weather(wet: float) -> void:
	_share("wet", wet, ["paint", "glass"])


## A side window, 0 shut to 1 fully down. `finish` is that pane's own.
func window(finish: String, open: float) -> void:
	finishes[finish].set_shader_parameter("open", open)


## How bright a lamp is, times a white card in the same light.
func light(finish: String, power: float, colour := Color.WHITE) -> void:
	if not finishes.has(finish): return
	finishes[finish].set_shader_parameter("power", power)
	finishes[finish].set_shader_parameter("glow", colour)


func _share(key: String, value: float, kinds: Array) -> void:
	for finish in finishes:
		if sheet.finishes[finish].kind in kinds: finishes[finish].set_shader_parameter(key, value)
