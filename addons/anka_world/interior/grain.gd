extends RefCounted
## Tileable relief for moulded and stitched interior surfaces.
##
## Soft-touch plastic and coated fabric carry a pebble grain that breaks a
## highlight into a sheen. Without it a panel reads as polished plastic.
## Made from cell noise, so there is nothing to license or ship.

static var _made := {}


## A normal map whose cells are `cells` to a side, with mipmaps. As it
## shrinks its normals average out; interiors read that as roughness.
static func pebble(cells := 48, depth := 2.6, seed := 5) -> ImageTexture:
	var key := "%d/%.2f/%d" % [cells, depth, seed]
	if _made.has(key): return _made[key]
	const SIZE := 512
	var noise := FastNoiseLite.new()
	noise.seed = seed
	noise.noise_type = FastNoiseLite.TYPE_CELLULAR
	noise.frequency = float(cells) / SIZE
	noise.cellular_jitter = 0.9
	noise.cellular_distance_function = FastNoiseLite.DISTANCE_EUCLIDEAN
	noise.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	noise.fractal_type = FastNoiseLite.FRACTAL_NONE
	var height := noise.get_seamless_image(SIZE, SIZE)
	# Broad pads and narrow valleys, not cones.
	var bytes := height.get_data()
	for i in bytes.size():
		bytes[i] = int(255.0 * smoothstep(0.0, 0.42, bytes[i] / 255.0))
	height = Image.create_from_data(SIZE, SIZE, false, Image.FORMAT_L8, bytes)
	height.convert(Image.FORMAT_RGBA8)
	height.bump_map_to_normal_map(depth)
	height.generate_mipmaps()
	_made[key] = ImageTexture.create_from_image(height)
	return _made[key]
