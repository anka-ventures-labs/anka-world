extends RefCounted
## A scanned surface at the size it really has, from the folder that tools/polyhaven.py fills.
##
##   var scans := Scanned.open(folder)
##   wall.material_override = scans.surface("white_stucco")
##
## Laid out by place in the world, so walls, kerbs and slabs that meet carry one unbroken surface and
## need no texture layout. For a mesh with a layout of its own in metres, say `laid := true`.

var folder := ""
var rows := {}
var _made := {}


static func open(at: String) -> RefCounted:
	var scans := new()
	scans.folder = at
	var text := FileAccess.get_file_as_string(at.path_join("polyhaven.json"))
	scans.rows = JSON.parse_string(text) if text else {}
	return scans


## `tint` multiplies the scan's own colour, for paint. More than 1 makes it brighter.
## `larger`: drawn at so many times its true size, 1 for that: a wall of cast blocks out of a scan of small ones. A surface at another size than it has is a stand-in, so write it down.
## The same words give the same material, so surfaces that match are drawn together.
func surface(name: String, tint := Color.WHITE, laid := false, larger := 1.0) -> StandardMaterial3D:
	var key := "%s %s %s %s" % [name, var_to_str(tint), laid, larger]      # to_html() ends at 1, and two bright tints would share one
	if _made.has(key): return _made[key]
	if not rows.has(name) or not rows[name].has("metres"):
		push_error("No scanned surface %s in %s" % [name, folder])
		return null
	var mat := StandardMaterial3D.new()
	mat.albedo_color = tint
	mat.albedo_texture = _picture(name, "diff")
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	var relief := _picture(name, "nor_gl")
	if relief:
		mat.normal_enabled = true
		mat.normal_texture = relief
	# Occlusion, roughness and metal share one picture.
	var arm := _picture(name, "arm")
	if arm:
		mat.ao_enabled = true
		mat.ao_texture = arm
		mat.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
		mat.roughness = 1.0
		mat.roughness_texture = arm
		mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
		mat.metallic = 1.0
		mat.metallic_texture = arm
		mat.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
	var size: Array = rows[name].metres
	mat.uv1_scale = Vector3(1.0 / size[0], 1.0 / size[1], 1.0 / size[0]) / larger
	if not laid:
		mat.uv1_triplanar = true
		mat.uv1_world_triplanar = true
		mat.uv1_triplanar_sharpness = 8.0
	_made[key] = mat
	return mat


func _picture(name: String, part: String) -> Texture2D:
	var file := "%s_%s.jpg" % [name, part]
	if not rows[name].files.has(file): return null
	var at := folder.path_join(name).path_join(file)
	if ResourceLoader.exists(at): return load(at)
	push_error("%s is not imported. Run godot --headless --path game --import" % at)
	return null
