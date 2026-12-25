extends RefCounted
## The ground of a town in the colours of the real one, from a table of data and packed scans.
##
##   var paving := Paving.new()
##   paving.open("res://assets/scans", rows, maps)      # see README.md for the rows and maps
##   town.materials["road"] = paving.material("road")
##   town.materials["line_centre"] = paving.material("road", Color("c79a2a"), 0.7)
##   town.materials["ground"] = paving.material("")     # the map says which row, spot by spot

const Pictures := preload("../pictures.gd")
const SHADER := preload("laid.gdshader")
const MOST := 16
## What lies.bin counts, in its order: FINISH of tools/finish/land.py. lies.gdshaderinc has the same for shaders.
const LIES := ["", "road", "pavement", "path", "kerb", "ground", "grass", "wood", "sand", "water", "house"]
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


## The same as a texture of its own.
static func picture(path: String) -> ImageTexture:
	return Pictures.one([path], func(): return scan(path))


## What lies on each square metre of a town, one of LIES in red: the way for a place to ask where its water is. Null, and it says so, for a town dressed before there was such a map.
static func lies(folder: String) -> ImageTexture:
	var path := folder.path_join("lies.bin")
	var image := Image.new()
	if not FileAccess.file_exists(path) or image.load_webp_from_buffer(FileAccess.get_file_as_bytes(path)) != OK:
		push_error("Nobody has written down what lies where in %s: dress the town again (tools/finish)" % folder)
		return null
	image.convert(Image.FORMAT_R8)
	return ImageTexture.create_from_image(image)


## A map of numbers for laid.gdshader. `two`: only the first two of its three are read, and the card need not keep four. Do not lend it to a shader of a place: its channels are what laid.gdshader
## wants today. A place asks lies().
static func map(path: String, two := false) -> ImageTexture:
	var image := Image.new()
	if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(path)) != OK: return null
	if two: image.convert(Image.FORMAT_RG8)
	return ImageTexture.create_from_image(image)


## `drift` of a row, {"tint": [r, g, b], "metres"}, as shaders take it. A place that draws a lawn of its own, from afar for instance, gives it the same.
static func drift_of(row: Dictionary) -> Vector4:
	var said: Dictionary = row.get("drift", {})
	return Vector4(said.tint[0], said.tint[1], said.tint[2], said.metres) if said else Vector4.ZERO


## The map of where lawns drift, as planting/lawn.gd takes it. Empty if open() was given none.
func drifting() -> Dictionary:
	return {"drifts": _shared.drifts, "drifts_town": _shared.town} if _shared.has("drifts") else {}


## `rows` is {name: {scan, metres, low, high, ...}} in the order that the land map counts in. `maps` holds land, near and town.
## `broad` is a scan of many metres, {scan, metres}, for rows that say how strongly it shows (`wide`).
func open(folder: String, rows: Dictionary, maps := {}, broad := {}) -> bool:
	if rows.size() > MOST:
		push_error("More than %d kinds of ground" % MOST)
		return false
	var layers := PackedStringArray()
	# Decoded once, though a row that is evened out asks as well as the card, and not at all if nobody does.
	var read := {}
	var decoded := func(layer: int) -> Image:
		if not read.has(layer): read[layer] = scan(folder.path_join(layers[layer] + ".scan.bin"))
		return read[layer]
	var bring := func(name: String) -> int:
		var layer := layers.find(name)
		if layer >= 0: return layer
		if not FileAccess.file_exists(folder.path_join(name + ".scan.bin")):
			push_error("No scan " + folder.path_join(name + ".scan.bin"))
			return -1
		layers.append(name)
		return layers.size() - 1
	var age := PackedVector4Array()
	var worn := PackedVector4Array()
	var grain := PackedVector4Array()
	var pressed := PackedVector4Array()
	var lay := PackedVector4Array()
	var low := PackedVector3Array()
	var high := PackedVector3Array()
	var look := PackedVector4Array()
	var drift := PackedVector4Array()
	var joint := PackedVector4Array()
	var stone := PackedVector4Array()
	var beside := PackedVector4Array()
	var bands := PackedVector4Array()
	var band_tones := PackedVector3Array()
	names = PackedStringArray(rows.keys())
	for name in rows:
		var row: Dictionary = rows[name]
		var layer: int = bring.call(row.scan)
		if layer < 0: return false
		lay.append(Vector4(layer, row.metres, row.get("contrast", 1.0), row.get("relief", 1.0)))
		low.append(linear(row.low))
		high.append(linear(row.high))
		var rough: Array = row.get("rough", [0.85, 0.95])
		look.append(Vector4(rough[0], rough[1], row.get("patches", 0.12), 1.0 if row.get("street", false) else 0.0))
		drift.append(drift_of(row))
		var second: Dictionary = row.get("second", {})
		var other: int = bring.call(second.scan) if second else 0
		if other < 0: return false
		age.append(Vector4(other, second.get("metres", 0.0), second.get("share", 0.5), second.get("depth", 0.0)))
		worn.append(Vector4(row.get("wide", 0.0) if broad else 0.0, row.get("dirt", 0.0), row.get("tracks", 0.12), row.get("broken", 0.0)))
		var strong: float = row.get("grain", 0.0)
		# Paving that somebody laid from wall to kerb covers the pavement and the paths in it.
		var over := 1.0 if row.get("over", false) else -1.0 if name in ["pavement", "path"] else 0.0
		grain.append(Vector4(strong, _even(decoded.call(layer), strong), _even(decoded.call(other), strong), over) if strong > 0.0 else Vector4(0, 0, 0, over))
		var into: Array = row.get("pressed", [0, 0, 0, 0])
		pressed.append(Vector4(into[0], into[1], into[2], into[3]))
		var j: Array = row.get("joint", [0, 0, 0, 0])
		joint.append(Vector4(j[0], j[1], j[2], j[3]))
		var b: Array = row.get("kerbside", [0, 0, 0])
		beside.append(Vector4(b[0], b[1], b[2], 0.0))
		var s: Array = row.get("stone", [0.6, 0.6, 0.6, 0.0])
		stone.append(Vector4(s[0], s[1], s[2], s[3]))
		for one in row.get("bands", []):
			bands.append(Vector4(lay.size() - 1, one[0], one[1], one[3]))
			band_tones.append(linear(one[2]))
	if bands.size() > 4: push_error("More than four bands")
	bands.resize(4)
	band_tones.resize(4)
	var far: int = bring.call(broad.scan) if broad else 0
	if far < 0: return false
	var paths := Array(layers).map(func(name): return folder.path_join(name + ".scan.bin"))
	var array := Pictures.layers(paths, func():
		var images := range(paths.size()).map(func(i): return decoded.call(i))
		return null if images.has(null) else images)
	if array == null:
		push_error("Scans of one table must be of one size")
		return false
	while lay.size() < MOST:
		for list in [lay, look, drift, joint, stone, beside, age, worn, grain, pressed]: list.append(Vector4.ZERO)
		for list in [low, high]: list.append(Vector3.ZERO)
	_shared = {"scans": array, "lay": lay, "low_tone": low, "high_tone": high, "look": look, "drift": drift, "joint": joint, "stone": stone, "beside": beside, "bands": bands, "band_tones": band_tones, "age": age, "worn": worn, "grain": grain, "pressed": pressed,
		"broad_scan": Vector2(far, broad.get("metres", 0.0))}
	for key in maps: _shared[key] = maps[key]
	return true


# One over the mean of a scan's grain in light, so that a colour stays what was measured however strong the grain is.
static func _even(image: Image, strong: float) -> float:
	var data := image.get_data()
	var wide := image.get_width()
	var step := 3 if image.get_format() == Image.FORMAT_RGB8 else 4
	var sum := 0.0
	var many := 0
	for y in range(0, wide, 13):
		for x in range(0, wide, 13):
			var l := maxf(data[(y * wide + x) * step + 2] / 127.5, 0.02)
			sum += pow(l if l < 1.3 else 1.3 + 0.55 * (1.0 - exp(-(l - 1.3) / 0.55)), 2.2 * strong)
			many += 1
	return many / maxf(sum, 1e-3)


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


## Every material that was made, for a wet.gd, a field or lamps.
func materials() -> Array[ShaderMaterial]: return _made
