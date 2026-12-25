extends MeshInstance3D
## The sea of an open coast, over a surveyed seabed.
##
##   var sea := Sea.new()
##   add_child(sea)
##   sea.setup(0.9, land.picture(), land.frame())       # still water, heights of land and bed in metres, and where that picture lies
##   sea.blow(6.0, Vector2(1, 0.3))                      # wind in metres a second, and the way the swell runs
##   sea.show_at(dt, camera.global_position)            # every frame
##
## One round sheet of water moves with the eye, fine near it and coarse at the horizon. Along a road each stretch has a sea of its own over its own bed, and `keep_to` says how much
## of the water is whose.

const Look := preload("sea.gdshader")
const RINGS := 150
const SPOKES := 192
const HORIZON := 290000.0
## Points along the side of the square of wind sea.
const SQUARE := 256

var level := 0.0
var water := ShaderMaterial.new()
var clock := 0.0
static var _round: ArrayMesh
static var _ripples: ImageTexture


func setup(still: float, bed: Texture2D, frame: Rect2, photo: Texture2D = null, photo_frame := Rect2(0, 0, 1, 1)) -> void:
	level = still
	# The same for every sea.
	if _round == null: _round = _sheet()
	mesh = _round
	if _ripples == null: _ripples = ripples()
	water.shader = Look
	material_override = water
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 8.0
	position.y = level
	water.set_shader_parameter("level", level)
	water.set_shader_parameter("ripples", _ripples)
	water.set_shader_parameter("bed", bed)
	water.set_shader_parameter("bed_frame", _corner(frame))
	if photo:
		water.set_shader_parameter("photo", photo)
		water.set_shader_parameter("photo_frame", _corner(photo_frame))


func blow(wind: float, way: Vector2, high := 1.2, long := 95.0) -> void:
	water.set_shader_parameter("wind", wind)
	water.set_shader_parameter("swell_way", way.normalized())
	water.set_shader_parameter("swell", high)
	water.set_shader_parameter("swell_length", long)


## How the swell bends over this bed, from tools/landscape/swell.py: its picture of seconds and where that lies. `blow` has to say the same way and length as there.
func bend(late: Texture2D, frame: Rect2) -> void:
	water.set_shader_parameter("late", late)
	water.set_shader_parameter("late_frame", _corner(frame))
	water.set_shader_parameter("bends", 1.0)


## What tools/landscape/swell.py wrote into a folder: {"late", "frame", "way", "length"}, or {} if there is none or it is broken.
static func bent(folder: String) -> Dictionary:
	var path := folder.path_join("swell.json")
	if not FileAccess.file_exists(path): return {}
	var row: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not row is Dictionary or row.get("version") != 1: return {}
	for what in ["x", "z", "cell", "length", "columns", "rows", "bytes"]: if not row.get(what) is float: return {}
	if not row.get("way") is Array or row.way.size() != 2 or not row.way.all(func(v): return v is float): return {}
	# Every number in JSON is a float here. Half a column is none.
	for what in ["columns", "rows", "bytes"]: if row[what] != floorf(row[what]): return {}
	if row.cell <= 0.0 or minf(row.columns, row.rows) < 1.0 or maxf(row.columns, row.rows) > 16384.0 or int(row.columns) * int(row.rows) * 4 != int(row.bytes) or not FileAccess.file_exists(folder.path_join("swell.bin")): return {}
	var raw := FileAccess.get_file_as_bytes(folder.path_join("swell.bin")).decompress(int(row.bytes), FileAccess.COMPRESSION_DEFLATE)
	if raw.size() != int(row.bytes): return {}
	var image := Image.create_from_data(int(row.columns), int(row.rows), false, Image.FORMAT_RF, raw)
	# A point of the grid is the middle of a point of the picture.
	return {"late": ImageTexture.create_from_image(image), "frame": Rect2(row.x - row.cell * 0.5, row.z - row.cell * 0.5, row.columns * row.cell, row.rows * row.cell),
		"way": Vector2(row.way[0], row.way[1]).normalized(), "length": float(row.length)}


## Whether that was reckoned for this swell.
static func fits(swell: Dictionary, way: Vector2, long: float) -> bool: return not swell.is_empty() and swell.way.is_equal_approx(way.normalized()) and is_equal_approx(swell.length, long)


## Water only from there to there in the world. INF for as far as one sees.
func keep_to(low: Vector2, high: Vector2) -> void:
	low = low.max(-Vector2.ONE * 1e9)
	high = high.min(Vector2.ONE * 1e9)
	water.set_shader_parameter("part", Vector4(low.x, low.y, high.x, high.y))


func show_at(dt: float, eye: Vector3) -> void:
	clock += dt
	water.set_shader_parameter("clock", clock)
	# In steps, so that the points of the sheet do not swim over the waves.
	global_position = Vector3(snappedf(eye.x, 4.0), global_position.y, snappedf(eye.z, 4.0)) if is_inside_tree() else Vector3(snappedf(eye.x, 4.0), position.y, snappedf(eye.z, 4.0))


static func _corner(r: Rect2) -> Vector4:
	return Vector4(r.position.x, r.position.y, 1.0 / r.size.x, 1.0 / r.size.y)


static func _sheet() -> ArrayMesh:
	var at := PackedVector3Array([Vector3.ZERO])
	var index := PackedInt32Array()
	for i in RINGS:
		# Each ring is wider than the last by the same share.
		var r := 1.5 * (pow(HORIZON / 1.5, float(i) / (RINGS - 1)))
		for k in SPOKES: at.append(Vector3(cos(TAU * k / SPOKES) * r, 0, sin(TAU * k / SPOKES) * r))
	for k in SPOKES: index.append_array([0, 1 + k, 1 + (k + 1) % SPOKES])
	for i in RINGS - 1:
		var a := 1 + i * SPOKES
		for k in SPOKES:
			var l := (k + 1) % SPOKES
			index.append_array([a + k, a + SPOKES + k, a + l, a + l, a + SPOKES + k, a + SPOKES + l])
	var normals := PackedVector3Array()
	normals.resize(at.size())
	normals.fill(Vector3.UP)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = index
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return made


## One square of wind sea that repeats: slopes in red and green around a half, height in blue. The same every time.
static func ripples() -> ImageTexture:
	var random := RandomNumberGenerator.new()
	random.seed = 7
	var n := SQUARE
	var high := PackedFloat32Array()
	var dx := PackedFloat32Array()
	var dz := PackedFloat32Array()
	for a: PackedFloat32Array in [high, dx, dz]: a.resize(n * n)
	var wide := TAU / n
	var turns := PackedFloat32Array()
	turns.resize(n)
	for i in n: turns[i] = sin(i * wide)
	for w in 48:
		var long := pow(2.0, random.randf_range(1.0, 5.2))
		var turn := random.randfn(0.0, 0.75)
		var kx := roundi(cos(turn) * long)
		var kz := roundi(sin(turn) * long)
		if kx == 0 and kz == 0: continue
		var k := Vector2(kx, kz).length()
		var size := pow(k, -1.35)
		var phase := random.randi_range(0, n - 1)
		var at := 0
		for j in n:
			var row := phase + kz * j
			for i in n:
				var s := turns[posmod(row + kx * i, n)]
				var c := turns[posmod(row + kx * i + n / 4, n)]
				# Crests are sharper than troughs.
				high[at] += size * (s + 0.25 * s * s)
				dx[at] += size * kx * c
				dz[at] += size * kz * c
				at += 1
	var image := Image.create(n, n, false, Image.FORMAT_RGB8)
	var most := 0.0
	var top := 0.0
	for i in n * n:
		most += dx[i] * dx[i] + dz[i] * dz[i]
		top += high[i] * high[i]
	var slope := 0.12 / sqrt(most / (n * n) * 0.5)
	var tall := 0.17 / sqrt(top / (n * n))
	for i in n * n:
		image.set_pixel(i % n, i / n, Color(clampf(0.5 + dx[i] * slope, 0, 1), clampf(0.5 + dz[i] * slope, 0, 1), clampf(0.45 + high[i] * tall, 0, 1)))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
