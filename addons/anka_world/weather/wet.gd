extends RefCounted
## Surfaces that get wet and dry again, all together.
##
##   var wet := Wet.new()
##   town.materials = {"road": wet.over(scans.surface("asphalt_02"), {"level": true}), "wall": wet.over(plaster, {"puddles": 0.0})}
##   wet.step(dt, rain)               # every frame, rain from 0 to 1
##
## A shader of a place's own can include wet.gdshaderinc and join with adopt(). Whatever keeps the rain off is a shelter.gd.

const Look := preload("wettable.gdshader")
const Shelter := preload("shelter.gd")

## Seconds until most of a street is wet, and until most of it is dry again. A street takes an hour or more to dry. Few players wait for it.
var soaks := 25.0
var dries := 180.0
var amount := 0.0
var materials: Array[ShaderMaterial] = []
var _time := 0.0
var _roofs: Shelter


## Dry, it looks as the standard material did: its colour, relief, occlusion, roughness and metal. Emission, cut-outs and other extras are left out. `how`: `level` for ground that is only seen from above, which is cheaper to draw, `puddles`
## from 0 to 1, `porous` 0 for what does not darken.
func over(from: StandardMaterial3D, how := {}) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = Look
	mat.resource_name = from.resource_name
	mat.set_shader_parameter("albedo", from.albedo_color)
	mat.set_shader_parameter("texture_albedo", from.albedo_texture)
	mat.set_shader_parameter("texture_normal", from.normal_texture if from.normal_enabled else null)
	mat.set_shader_parameter("texture_arm", _arm(from, mat))
	mat.set_shader_parameter("roughness", from.roughness)
	mat.set_shader_parameter("metallic", from.metallic)
	mat.set_shader_parameter("specular", from.metallic_specular)
	mat.set_shader_parameter("repeats", from.uv1_scale)
	mat.set_shader_parameter("lies", 0 if not from.uv1_triplanar else 2 if how.get("level", false) else 1)
	mat.set_shader_parameter("puddles", how.get("puddles", 1.0))
	mat.set_shader_parameter("porous", how.get("porous", 1.0))
	adopt(mat)
	return mat


# Occlusion, roughness and metal of a scan lie in one picture, and are read as they are. Others are put into one, so that a wet surface needs no more
# reads than a dry one. A missing one is white.
static func _arm(from: StandardMaterial3D, mat: ShaderMaterial) -> Texture2D:
	var maps := [[from.ao_texture if from.ao_enabled else null, from.ao_texture_channel], [from.roughness_texture, from.roughness_texture_channel], [from.metallic_texture, from.metallic_texture_channel]]
	var first: Texture2D = null
	var as_scanned := true
	for i in 3:
		var map: Texture2D = maps[i][0]
		if map and first == null: first = map
		if map == null or map != first or maps[i][1] != i: as_scanned = false
	if first == null or as_scanned: return first
	var size := Vector2i.ONE
	for row in maps:
		if row[0]: size = size.max(Vector2i(row[0].get_size()))
	var out := Image.create(size.x, size.y, false, Image.FORMAT_RGB8)
	out.fill(Color.WHITE)
	var data := out.get_data()
	for i in 3:
		if maps[i][0] == null: continue
		var image: Image = maps[i][0].get_image()
		if image == null:
			# Such as noise that is still being made: take it up once it is there.
			maps[i][0].changed.connect(func(): mat.set_shader_parameter("texture_arm", _arm(from, mat)), CONNECT_ONE_SHOT)
			continue
		if image.is_compressed(): image.decompress()
		image.convert(Image.FORMAT_RGBA8)
		if image.get_size() != size: image.resize(size.x, size.y)
		image.clear_mipmaps()
		var given := image.get_data()
		var channel: int = maps[i][1]
		for p in size.x * size.y:
			var at := p * 4
			data[p * 3 + i] = given[at + channel] if channel < 4 else (given[at] + given[at + 1] + given[at + 2]) / 3
	out = Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGB8, data)
	out.generate_mipmaps()
	return ImageTexture.create_from_image(out)


func adopt(mat: ShaderMaterial) -> void:
	materials.append(mat)
	if _roofs: _roofs.bind(mat)
	mat.set_shader_parameter("wet", amount)


## The roofs under which it stays dry.
func shelter(roofs: Shelter) -> void:
	_roofs = roofs
	for mat in materials: roofs.bind(mat)


func step(dt: float, rain: float, cut := false) -> void:
	_time = fmod(_time + dt, 625.0)      # a whole number of rings
	var was := amount
	amount = rain if cut else lerpf(amount, rain, 1.0 - exp(-dt * 2.3 / (soaks if rain > amount else dries)))
	if absf(amount - rain) < 0.002: amount = rain
	for mat in materials:
		if was != amount: mat.set_shader_parameter("wet", amount)
		if rain > 0.0 or was != amount:
			mat.set_shader_parameter("falling", rain)
			mat.set_shader_parameter("seconds", _time)
