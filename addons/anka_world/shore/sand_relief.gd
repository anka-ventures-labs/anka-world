extends Node
## Relief for loose dry sand: where feet have churned it and where the wind
## has rippled it.
##
## Two squares that repeat are drawn once on the graphics card when the
## node is set up, read back, given mipmaps and handed to every material
## bound here. sand.gdshaderinc turns them into slope, height, shade and
## openness for a ground shader. Nothing is stored on disk and nothing is
## drawn again. Without a graphics card (a headless run) the squares are
## level, which is what such a run can inspect anyway.
##
## Better than drawn: measured. scanned() takes both squares from a folder
## of relief that tools/measuring/relief.py read out of scans, such as
## assets/sand/beach.
## No dependency on a game, its data or its origin.

const Bake := preload("bake.gd")
const DEFAULTS := {
	"version": 1,
	# Trodden sand: texels across, metres across, runs of steps laid down.
	"tread_size": 1024,
	"tread_tile": 9.6,
	"trails": 340,
	"tread_seed": 7,
	# Share of runs that follow the square's x axis and how far they stray.
	"along_share": 0.55,
	"along_spread": 0.5,
	# Wind ripples: texels across, metres across, crests across the square
	# and their height in metres from the mean.
	"ripple_size": 512,
	"ripple_tile": 2.4,
	"ripple_waves": 32,
	"ripple_height": 0.0045,
	"ripple_seed": 3,
	# Metres of height the blue channel spans, centred on the surface.
	"height_range": 0.16,
	# 1: a short search toward the sun for cast shade and a shift of the
	# lookup for depth. 0: slope and openness alone.
	"detail": 1.0,
	# Measured heights in place of the drawn squares: a grey picture whose
	# range is `*_span` metres. scanned() fills these in.
	"tread_heights": null,
	"tread_span": 0.16,
	"ripple_heights": null,
	"ripple_span": 0.16,
	# The way a beach is walked and driven, on the ground plane. Both copies
	# of a scanned square then lie along it, tracks and all.
	"along": Vector2.ZERO,
	# Metres over which the two copies of the tread square trade places.
	"trade": 2.6,
}
# Process frames a draw is given before it is read back.
const DRAW_FRAMES := 2

var profile: Dictionary
## True once both squares are in every bound material.
var baked := false
## Milliseconds spent reading the squares back and building mipmaps.
var bake_ms := 0.0
var tread: Texture2D
var ripple: Texture2D

var _views: Array[SubViewport] = []
var _followers: Array[ShaderMaterial] = []
var _waited := 0


## Overrides for setup() out of a folder of measured relief. `size` texels
## across the trodden square at most, half of that across the rippled one.
static func scanned(folder: String, along := Vector2.RIGHT, size := 2048) -> Dictionary:
	var sheet = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	if not sheet is Dictionary:
		push_error("No measured sand in " + folder)
		return {}
	var out := {"along": along.normalized(), "trade": sheet.trodden.metres * 0.4}
	for row in [["trodden", "tread", size], ["rippled", "ripple", size / 2]]:
		var image := Image.new()
		if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(folder.path_join(row[0] + ".webp.bin"))) != OK:
			push_error("No %s sand in %s" % [row[0], folder])
			return {}
		image.convert(Image.FORMAT_R8)
		while image.get_width() > row[2]: image.shrink_x2()
		out[row[1] + "_heights"] = ImageTexture.create_from_image(image)
		out[row[1] + "_span"] = sheet[row[0]].range
		out[row[1] + "_tile"] = sheet[row[0]].metres
		out[row[1] + "_size"] = image.get_width()
	return out


func setup(overrides: Dictionary = {}) -> void:
	profile = DEFAULTS.merged(overrides, true)
	assert(profile.version == 1)
	# Trains of whole waves fit the square; their spread stays inside it.
	assert(profile.ripple_waves >= 8)
	# A run of six steps must stay under half the tread square.
	assert(profile.tread_tile >= 5.0)
	tread = _level()
	ripple = _level()
	if DisplayServer.get_name() == "headless":
		baked = true
		return
	if profile.tread_heights: _views.append(_measured("tread", 0.0))
	else: _views.append(Bake.stage(self, preload("sand_tread.gdshader"), profile.tread_size, {
		"tile": profile.tread_tile, "trails": profile.trails, "seed": profile.tread_seed,
		"height_range": profile.height_range, "along_share": profile.along_share,
		"along_spread": profile.along_spread, "texel": 1.0 / profile.tread_size,
	}, true))
	if profile.ripple_heights: _views.append(_measured("ripple", profile.ripple_height))
	else: _views.append(Bake.stage(self, preload("sand_ripple.gdshader"), profile.ripple_size, {
		"tile": profile.ripple_tile, "waves": profile.ripple_waves, "seed": profile.ripple_seed,
		"height": profile.ripple_height, "height_range": profile.height_range,
		"texel": 1.0 / profile.ripple_size,
	}, true))


func _measured(square: String, crest: float) -> SubViewport:
	return Bake.stage(self, preload("sand_heights.gdshader"), profile[square + "_size"], {
		"heights": profile[square + "_heights"], "span": profile[square + "_span"], "tile": profile[square + "_tile"],
		"height_range": profile.height_range, "texel": 1.0 / profile[square + "_size"], "crest": crest,
	}, true)


# A level square: no slope, mean height, open sky, no crest.
func _level() -> ImageTexture:
	var image := Image.create(4, 4, false, Image.FORMAT_RGBAH)
	image.fill(Color(0.5, 0.5, 0.5, 1.0))
	return ImageTexture.create_from_image(image)


## Keep a material that includes sand.gdshaderinc in step.
func bind(material: ShaderMaterial) -> void:
	if not _followers.has(material):
		_followers.append(material)
	_publish(material)


func _publish(material: ShaderMaterial) -> void:
	material.set_shader_parameter("anka_sand_tread", tread)
	material.set_shader_parameter("anka_sand_ripple", ripple)
	material.set_shader_parameter("anka_sand_frame", Vector4(
			1.0 / profile.tread_tile, 1.0 / profile.ripple_tile, profile.height_range,
			profile.detail if baked else 0.0))
	material.set_shader_parameter("anka_sand_trade", profile.trade)
	if profile.along == Vector2.ZERO: return
	# From the ground to a square whose x axis is `along`, and the same the
	# other way round and a little smaller for the second copy.
	var way: Vector2 = profile.along.normalized()
	var lay := Vector4(way.x, -way.y, way.y, way.x)
	material.set_shader_parameter("anka_sand_first", lay)
	material.set_shader_parameter("anka_sand_second", lay * -1.07)


## Every frame until settling() is false. Reads the squares back once the
## graphics card has drawn them.
func update() -> void:
	if baked or profile.is_empty():
		return
	_waited += 1
	if _waited <= DRAW_FRAMES:
		return
	var began := Time.get_ticks_usec()
	var squares: Array[ImageTexture] = []
	for view in _views:
		# Sixteen bits a channel only where a drawn slope goes past one in one.
		var square := Bake.read(view, Image.FORMAT_RGBA8 if profile[["tread", "ripple"][squares.size()] + "_heights"] else -1)
		if square == null:
			# Not drawn yet. Asked for again; look in a frame or two.
			_waited = 0
			return
		squares.append(square)
	tread = squares[0]
	ripple = squares[1]
	for view in _views:
		view.queue_free()
	_views.clear()
	baked = true
	bake_ms = (Time.get_ticks_usec() - began) / 1000.0
	for material in _followers:
		_publish(material)


## True while the squares are still to be drawn or read back.
func settling() -> bool:
	return not baked


## What was baked, for tests and evidence. Blocks on the graphics card.
## across: shrink the square to at most this many texels first (0 keeps
## it), which is quick and still resolves a footprint.
## slope: mean of red and green as slopes, which a square that repeats
## brings to zero. steepest: the greatest slope. relief: the spread of
## heights in metres. open: least alpha.
func measure(texture: Texture2D, across := 0) -> Dictionary:
	var image := texture.get_image()
	var format := image.get_format()
	if image.has_mipmaps():
		image.clear_mipmaps()
	image.convert(Image.FORMAT_RGBAF)
	while across > 0 and image.get_width() > across:
		image.shrink_x2()
	var data := image.get_data().to_float32_array()
	var sum := Vector2.ZERO
	var low := INF
	var high := -INF
	var open := INF
	var steep := 0.0
	var count := data.size() / 4
	for i in count:
		var slope := Vector2(data[i * 4], data[i * 4 + 1]) * 2.0 - Vector2.ONE
		sum += slope
		low = minf(low, data[i * 4 + 2])
		high = maxf(high, data[i * 4 + 2])
		open = minf(open, data[i * 4 + 3])
		steep = maxf(steep, maxf(absf(slope.x), absf(slope.y)))
	return {
		"size": texture.get_width(), "format": format, "measured": image.get_width(),
		"slope": [sum.x / count, sum.y / count], "steepest": steep,
		"relief": (high - low) * profile.height_range, "open": open,
	}


func stats() -> Dictionary:
	return {
		"baked": baked, "bake_ms": bake_ms,
		"tread_size": tread.get_width(), "ripple_size": ripple.get_width(),
		"tread_tile": profile.tread_tile, "ripple_tile": profile.ripple_tile,
		"detail": profile.detail,
	}
