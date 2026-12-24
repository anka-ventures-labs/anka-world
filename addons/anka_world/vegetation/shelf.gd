extends RefCounted
## Plants out of a folder: leaves cut from photographs by tools/sprigs.py and
## how each kind is put together from them, such as assets/plants/beach.
##
##   var shelf := Shelf.new(folder)
##   for id in shelf.kinds: stand.add_kit(id, shelf.meshes(id), shelf.material())
##   stand.add_plants(&"sea_rocket", shelf.plant(&"sea_rocket", at, seed))
##
## `kinds` holds, for each, the radius and height it grows to in metres, from
## the smallest to the largest.

const Kit := preload("kit.gd")
const Look := preload("plant.gdshader")

var kinds := {}
var atlas: Texture2D
## Who took the photographs. CC BY asks that the game says so.
var credits: Array = []
var _sprigs := {}
var _aspect := 1.0
var _material: ShaderMaterial


func _init(folder: String) -> void:
	var sheet = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	var how = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("kits.json")))
	var image := Image.new()
	if not sheet is Dictionary or not how is Dictionary or image.load_webp_from_buffer(FileAccess.get_file_as_bytes(folder.path_join("atlas.webp.bin"))) != OK:
		push_error("No plants in " + folder)
		return
	image.generate_mipmaps()
	atlas = ImageTexture.create_from_image(image)
	credits = sheet.credits
	_sprigs = sheet.plants
	_aspect = float(sheet.size[0]) / sheet.size[1]
	kinds = how


## One mesh for each of its seeds.
func meshes(id: StringName) -> Array:
	var kind: Dictionary = kinds[id]
	return kind.seeds.map(func(seed_): return Kit.build(recipe(id, int(seed_))))


func recipe(id: StringName, seed_: int) -> Dictionary:
	var sprigs := []
	var from := {}
	for name in _sprigs:
		from[name] = range(sprigs.size(), sprigs.size() + _sprigs[name].size())
		sprigs.append_array(_sprigs[name])
	return {"plate": [0.0, 0.0, 1.0, 1.0], "sprigs": sprigs, "seed": seed_,
		"layers": kinds[id].layers.map(func(row): return row.merged({"sprigs": from[row.of], "width": _aspect}))}


## The leaves as photographed. The same one for every kind.
func material() -> ShaderMaterial:
	if _material == null:
		_material = ShaderMaterial.new()
		_material.shader = Look
		var look := {"atlas": atlas, "cutoff": 0.4, "leaf_tone": Vector2(0.8, 1.05), "sway": 0.012, "flutter": 0.6, "drape": 1.0}
		for key in look: _material.set_shader_parameter(key, look[key])
	return _material


## A record for stand.gd, its size and turn drawn from `seed_`.
func plant(id: StringName, at: Vector3, seed_: int) -> PackedFloat32Array:
	var dice := RandomNumberGenerator.new()
	dice.seed = seed_
	var kind: Dictionary = kinds[id]
	# Most are small, a few have been there for years.
	var grown := pow(dice.randf(), 1.6)
	var tone := dice.randf_range(0.86, 1.1)
	return PackedFloat32Array([at.x, at.y, at.z,
		lerpf(kind.height[0], kind.height[1], clampf(grown + dice.randf_range(-0.15, 0.15), 0.0, 1.0)),
		lerpf(kind.radius[0], kind.radius[1], grown), dice.randf() * TAU,
		tone * dice.randf_range(0.96, 1.04), tone, tone * dice.randf_range(0.94, 1.03), 0.0])
