extends RefCounted
## The ground of a town in the colours of the real one, from a table of data and packed scans.
##
##   var paving := Paving.new()
##   paving.open("res://assets/scans", rows, maps)      # see README.md for the rows and maps
##   town.materials["road"] = paving.material("road")
##   town.materials["line_centre"] = paving.material("road", Color("c79a2a"), 0.7)
##   town.materials["ground"] = paving.material("")     # the map says which row, spot by spot

const SHADER := preload("laid.gdshader")
const MOST := 16
var names := PackedStringArray()
var _shared := {}
var _made: Array[ShaderMaterial] = []


static func linear(v: Array) -> Vector3:
	var c := Color(v[0], v[1], v[2]).srgb_to_linear()
	return Vector3(c.r, c.g, c.b)


static func scan(path: String) -> Image:
	var image := Image.new()
	if image.load_jpg_from_buffer(FileAccess.get_file_as_bytes(path)) != OK:
		push_error("Unreadable scan " + path)
		return null
	image.generate_mipmaps()
	return image


static func map(path: String) -> ImageTexture:
	var image := Image.new()
	if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(path)) != OK: return null
	return ImageTexture.create_from_image(image)


## `rows` is {name: {scan, metres, low, high, ...}} in the order that the land map counts in. `maps` holds land, near and town.
func open(folder: String, rows: Dictionary, maps := {}) -> bool:
	if rows.size() > MOST:
		push_error("More than %d kinds of ground" % MOST)
		return false
	var layers := PackedStringArray()
	var images: Array[Image] = []
	var lay := PackedVector4Array()
	var low := PackedVector3Array()
	var high := PackedVector3Array()
	var look := PackedVector4Array()
	var joint := PackedVector4Array()
	var stone := PackedVector4Array()
	var bands := PackedVector4Array()
	var band_tones := PackedVector3Array()
	names = PackedStringArray(rows.keys())
	for name in rows:
		var row: Dictionary = rows[name]
		var layer := layers.find(row.scan)
		if layer < 0:
			layer = layers.size()
			layers.append(row.scan)
			var image := scan(folder.path_join(row.scan + ".scan.bin"))
			if image == null: return false
			images.append(image)
		lay.append(Vector4(layer, row.metres, row.get("contrast", 1.0), row.get("relief", 1.0)))
		low.append(linear(row.low))
		high.append(linear(row.high))
		var rough: Array = row.get("rough", [0.85, 0.95])
		look.append(Vector4(rough[0], rough[1], row.get("patches", 0.12), 1.0 if row.get("street", false) else 0.0))
		var j: Array = row.get("joint", [0, 0, 0, 0])
		joint.append(Vector4(j[0], j[1], j[2], j[3]))
		var s: Array = row.get("stone", [0.6, 0.6, 0.6, 0.0])
		stone.append(Vector4(s[0], s[1], s[2], s[3]))
		for one in row.get("bands", []):
			bands.append(Vector4(lay.size() - 1, one[0], one[1], one[3]))
			band_tones.append(linear(one[2]))
	if bands.size() > 4: push_error("More than four bands")
	bands.resize(4)
	band_tones.resize(4)
	var array := Texture2DArray.new()
	if array.create_from_images(images) != OK:
		push_error("Scans of one table must be of one size")
		return false
	while lay.size() < MOST:
		for list in [lay, look, joint, stone]: list.append(Vector4.ZERO)
		for list in [low, high]: list.append(Vector3.ZERO)
	_shared = {"scans": array, "lay": lay, "low": low, "high": high, "look": look, "joint": joint, "stone": stone, "bands": bands, "band_tones": band_tones}
	for key in maps: _shared[key] = maps[key]
	return true


## Lets the shader draw paving along kerbs and walls and lawn beyond it, where the land map says 255.
func split(paved: String, lawn: String, edge: String, from_kerb: float, from_wall: float) -> void:
	_shared.split = Vector2(from_kerb, from_wall)
	_shared.split_rows = Vector3i(names.find(paved), names.find(lawn), names.find(edge))


func material(name: String, paint := Color.BLACK, left := 0.0) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = SHADER
	for key in _shared: mat.set_shader_parameter(key, _shared[key])
	mat.set_shader_parameter("row", names.find(name) if name else -1)
	var c := paint.srgb_to_linear()
	mat.set_shader_parameter("paint", Vector4(c.r, c.g, c.b, left))
	_made.append(mat)
	return mat


## All finishes of a town in one mesh with one material, for town.gd: town.together = paving.together({"road": ["road"], "ground": [""],
## "line_centre": ["road", Color("c79a2a"), 0.7]}). Each row is what material() takes.
func together(finishes: Dictionary) -> Dictionary:
	var mat := material("")
	var paints := PackedVector4Array([Vector4.ZERO])
	var marks := {}
	for finish in finishes:
		var said: Array = finishes[finish]
		var at := 0
		if said.size() > 1:
			var c: Color = said[1].srgb_to_linear()
			var coat := Vector4(c.r, c.g, c.b, said[2])
			at = paints.find(coat)
			if at < 0:
				at = paints.size()
				paints.append(coat)
		marks[finish] = Color8(names.find(said[0]) + 1 if said[0] else 0, at, 0, 0)
	if paints.size() > 8: push_error("More than seven paints")
	paints.resize(8)
	mat.set_shader_parameter("marked", true)
	mat.set_shader_parameter("paints", paints)
	return {"material": mat, "marks": marks}


func weather(wet: float) -> void:
	for mat in _made: mat.set_shader_parameter("wet", wet)
