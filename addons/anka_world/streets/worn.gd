extends RefCounted
## The surface of a real road out of a photograph, as tools/streets/worn.py wrote it: every patch and trench where it is, the lanes darker than the verge.
##
##   var worn := Worn.new()
##   if worn.open("res://data/road/worn.json"): worn.bind(material)
##
## `material` is a ShaderMaterial of a road whose shader includes worn.gdshaderinc and multiplies by anka_worn(vec2(metres along, metres left of the middle)).
## worn_road.gdshader is one that is ready: a scan at its true size, wet when it rains, for a mesh whose UV is just that. The picture is worn.webp beside the
## numbers, or worn.webp.bin where a game keeps its files from being imported.

const HALF := 128.0
var sheet: Texture2DArray
## What the tool wrote: `from`, `long`, `wide`, `step`, `layers`, `pad`, `seen`.
var facts := {}
var _light: Array[Image] = []


func open(path: String) -> bool:
	if not FileAccess.file_exists(path): return false
	var read = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not read is Dictionary or not read.has_all(["from", "long", "wide", "step", "layers", "pad"]): return false
	var base := path.get_basename() + ".webp"
	var bytes := FileAccess.get_file_as_bytes(base if FileAccess.file_exists(base) else base + ".bin")
	var whole := Image.new()
	if bytes.is_empty() or whole.load_webp_from_buffer(bytes) != OK: return false
	whole.convert(Image.FORMAT_L8)
	var many := int(read.layers)
	if many < 1 or whole.get_height() % many: return false
	var layers: Array[Image] = []
	var high := whole.get_height() / many
	for i in many:
		var one := whole.get_region(Rect2i(0, i * high, whole.get_width(), high))
		one.generate_mipmaps()
		layers.append(one)
	var made := Texture2DArray.new()
	if made.create_from_images(layers) != OK: return false
	sheet = made
	facts = read
	_light = layers
	return true


func bind(material: ShaderMaterial, strength := 1.0) -> void:
	if sheet == null: return
	var own := _own()
	material.set_shader_parameter("anka_worn_sheet", sheet)
	material.set_shader_parameter("anka_worn_road", Vector4(facts.from, facts.long, facts.wide, own * facts.step))
	material.set_shader_parameter("anka_worn_layers", Vector3(facts.layers, own / sheet.get_width(), facts.pad / float(sheet.get_width())))
	material.set_shader_parameter("anka_worn_strength", strength)


## The same number that the shader has at a place seen from near by; from far off it takes the mean of more. For sounds, for tyres, and to match a colour beside the road.
func light(along: float, left: float) -> float:
	if sheet == null: return 1.0
	var long: float = facts.long
	var on := fposmod(along - facts.from, 2.0 * long)
	on = minf(on, 2.0 * long - on)
	var each: float = _own() * facts.step
	var layer := mini(int(on / each), int(facts.layers) - 1)
	var one := _light[layer]
	# Between the middles of four pixels, as a texture is read.
	var spot := Vector2(facts.pad + (on - layer * each) / facts.step - 0.5, (facts.wide - left) / facts.step - 0.5)
	spot = spot.clamp(Vector2.ZERO, Vector2(one.get_width() - 1, one.get_height() - 1))
	var x := mini(int(spot.x), one.get_width() - 2)
	var y := mini(int(spot.y), one.get_height() - 2)
	var above := lerpf(one.get_pixel(x, y).r, one.get_pixel(x + 1, y).r, spot.x - x)
	var below := lerpf(one.get_pixel(x, y + 1).r, one.get_pixel(x + 1, y + 1).r, spot.x - x)
	return lerpf(above, below, spot.y - y) * 255.0 / HALF


func _own() -> float: return sheet.get_width() - 2.0 * facts.pad
