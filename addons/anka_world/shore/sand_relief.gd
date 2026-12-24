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
	# Points of a line along the beach on the ground plane, such as the road
	# behind it, from one end to the other. A scanned square then follows it,
	# tracks and all, and shows no even repeat. Bends up to 80 degrees off the
	# straight line between its ends. A PackedVector2Array. None: as drawn.
	"shore": null,
	# Metres of beach that show one copy of the square before the next.
	"trade": 6.0,
}
# Process frames a draw is given before it is read back.
const DRAW_FRAMES := 2
# Points of the shore the shader holds.
const SHORE := 64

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
var _shore := {}


## Overrides for setup() out of a folder of measured relief. `size` texels
## across the trodden square at most, half of that across the rippled one.
static func scanned(folder: String, shore := PackedVector2Array([Vector2.ZERO, Vector2.RIGHT]), size := 2048) -> Dictionary:
	var sheet = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	if not sheet is Dictionary:
		push_error("No measured sand in " + folder)
		return {}
	var out := {"shore": shore, "trade": sheet.trodden.metres * 0.4}
	for row in [["trodden", "tread", size], ["rippled", "ripple", size / 2]]:
		var image := Image.new()
		if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(folder.path_join(row[0] + ".webp.bin"))) != OK:
			push_error("No %s sand in %s" % [row[0], folder])
			return {}
		image.convert(Image.FORMAT_R8)
		while image.get_width() > maxi(row[2], 16): image.shrink_x2()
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
	_shore = along(profile.shore) if profile.shore else {}
	if _shore.is_empty() and profile.shore: push_error("The shore turns back on itself")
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
	material.set_shader_parameter("anka_sand_shore_count", 0 if _shore.is_empty() else SHORE)
	if _shore.is_empty(): return
	material.set_shader_parameter("anka_sand_shore", _shore.points)
	material.set_shader_parameter("anka_sand_way", _shore.way)


## The line at even steps along the straight way between its ends, as
## sand.gdshaderinc takes it. Empty where it turns back on itself.
static func along(line: PackedVector2Array) -> Dictionary:
	if line.size() < 2 or line[0].is_equal_approx(line[-1]): return {}
	var way := (line[-1] - line[0]).normalized()
	for i in line.size() - 1:
		if (line[i + 1] - line[i]).normalized().dot(way) < 0.17: return {}
	var from := line[0].dot(way)
	var step := (line[-1].dot(way) - from) / (SHORE - 1)
	var at := PackedVector2Array()
	var i := 0
	for k in SHORE:
		var q := from + k * step
		while i < line.size() - 2 and line[i + 1].dot(way) < q: i += 1
		var a := line[i].dot(way)
		at.append(line[i].lerp(line[i + 1], clampf((q - a) / (line[i + 1].dot(way) - a), 0.0, 1.0)))
	var points := PackedVector4Array()
	for k in SHORE:
		var t := (at[k + 1] - at[k - 1]) / 2.0 if k > 0 and k < SHORE - 1 else at[1] - at[0] if k == 0 else at[k] - at[k - 1]
		points.append(Vector4(at[k].x, at[k].y, t.x, t.y))
	return {"points": points, "way": Vector4(way.x, way.y, from, 1.0 / step)}


## Where the line of along() is and its direction, at q metres along the
## straight way between its ends, as anka_sand_line() of the shader has it.
static func line(shore: Dictionary, q: float) -> Array[Vector2]:
	var x := clampf((q - shore.way.z) * shore.way.w, 0.0, SHORE - 1.001)
	var i := int(x)
	var f := x - i
	var here: Vector4 = shore.points[i]
	var there: Vector4 = shore.points[i + 1]
	var chord := Vector2(there.x - here.x, there.y - here.y)
	var a := Vector2(here.z, here.w) - chord
	var b := Vector2(there.z, there.w) - chord
	var bow := (1.0 - f) * a - f * b
	return [Vector2(here.x, here.y) + f * (chord + (1.0 - f) * bow), (chord + (1.0 - 2.0 * f) * bow - f * (1.0 - f) * (a + b)).normalized()]


## A place as the shore sees it: how far along the straight way it faces the
## line, and how far off the line it lies, as anka_sand_lay() has it.
static func facing(shore: Dictionary, at: Vector2) -> Vector2:
	var way := Vector2(shore.way.x, shore.way.y)
	var q := at.dot(way)
	for i in 2:
		var here := line(shore, q)
		q = clampf(q, shore.way.z, shore.way.z + (SHORE - 1) / shore.way.w) + (at - here[0]).dot(here[1]) * here[1].dot(way)
	var on := line(shore, q)
	return Vector2(q, on[1].cross(at - on[0]))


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
