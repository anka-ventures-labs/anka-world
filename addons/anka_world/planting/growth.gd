extends RefCounted
## What tools/landscape/growth.py found in a survey, as sources for thicket.gd: its trees, each where it stands, and a bush for each cell of the scrub.
##
##   var growth := Growth.new()
##   growth.open("res://data/growth.json", land)      # anything with height_at(x, z). It is asked on other threads: landscape/land.gd lends the heights alone, which outlast it
##   scrub.take(growth, "scrub", growth.low)
##   trees.take(growth, "trees", growth.tall)
##   ferns.take(growth, "under", growth.shaded)      # what grows below the trees, if the plan asked for it

var tall: Array = []
var low: Array = []
var shaded: Array = []
var count := 0
## The file beside it that tells what the ground is like under trees, for landscape/ground.gd, or "".
var below := ""
var _ground: Object
var _at := Vector2.ZERO
var _step := 1.0
var _columns := 0
var _rows := 0
var _high := PackedByteArray()
var _tone := PackedByteArray()
var _trees := PackedFloat32Array()
var _cover := PackedByteArray()
var _cover_high := Vector2(0.4, 0.9)
var _blocks := {}

# Metres to a side of the squares by which trees are found.
const Underfoot := preload("../underfoot.gd")
const BLOCK := 64.0
const TREE := 6
# Metres of climb on a metre. Along a steeper face leaves would be drawn out like threads.
const STEEPEST := 1.8


func open(path: String, ground: Object) -> bool:
	var sheet = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not sheet is Dictionary or sheet.get("version") not in [1.0, 2.0]:
		push_error("No growth of version 1 or 2 in " + path)
		return false
	var data := FileAccess.get_file_as_bytes(path.get_base_dir().path_join(sheet.file)).decompress(int(sheet.bytes), FileAccess.COMPRESSION_DEFLATE)
	_columns = int(sheet.columns)
	_rows = int(sheet.rows)
	var cells := _columns * _rows
	var half := (_columns / 2) * (_rows / 2) * 4
	count = int(sheet.trees)
	var trees_end := cells + half + count * TREE * 4
	shaded = sheet.get("under", [])
	if data.size() != trees_end + (half / 4 if shaded else 0):
		push_error("%s is not what %s says" % [sheet.file, path])
		return false
	_ground = Underfoot.grid(ground)
	_at = Vector2(sheet.at[0], sheet.at[1])
	_step = sheet.step
	_high = data.slice(0, cells)
	_tone = data.slice(cells, cells + half)
	_trees = data.slice(cells + half, trees_end).to_float32_array()
	_cover = data.slice(trees_end)
	if sheet.has("under_high"): _cover_high = Vector2(sheet.under_high[0], sheet.under_high[1])
	# Version 1 has crowns as broad as they are counted from above. Since 2 the tool makes them ready, so that what it keeps out of the lanes stays out.
	if sheet.version == 1.0:
		for i in range(0, _trees.size(), TREE): _trees[i + 3] = maxf(_trees[i + 3] * 1.15, _trees[i + 2] * 0.22)
	tall = sheet.kinds
	low = sheet.scrub
	below = sheet.get("floor", "")
	_blocks.clear()
	for i in range(0, _trees.size(), TREE):
		var key := Vector2i(floori(_trees[i] / BLOCK), floori(_trees[i + 1] / BLOCK))
		if not _blocks.has(key): _blocks[key] = PackedInt32Array()
		_blocks[key].append(i)
	return true


## The ground that the survey covers, to the outer edges of its cells.
func ground() -> Rect2: return Rect2(_at - Vector2.ONE * _step * 0.5, Vector2(_columns, _rows) * _step)


## From the first tree to the last, whether or not there is any scrub.
func span() -> Rect2:
	if _blocks.is_empty(): return Rect2()
	var out := Rect2(Vector2(_blocks.keys()[0]) * BLOCK, Vector2.ONE * BLOCK)
	for key: Vector2i in _blocks: out = out.merge(Rect2(Vector2(key) * BLOCK, Vector2.ONE * BLOCK))
	return out


## How high the scrub stands there, in metres.
func height(x: float, z: float) -> float:
	var i := floori((x - _at.x) / _step + 0.5)
	var j := floori((z - _at.y) / _step + 0.5)
	return _high[j * _columns + i] * 0.02 if i >= 0 and j >= 0 and i < _columns and j < _rows else 0.0


# Many threads ask these two at once: see threads.gd about types.
func trees(part: Rect2) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for bx in range(floori(part.position.x / BLOCK), floori(part.end.x / BLOCK) + 1):
		for bz in range(floori(part.position.y / BLOCK), floori(part.end.y / BLOCK) + 1):
			for i: int in _blocks.get(Vector2i(bx, bz), []):
				var x := _trees[i]
				var z := _trees[i + 1]
				if not part.has_point(Vector2(x, z)): continue
				# On a slope the foot stands a little in the ground.
				var y: float = _ground.height_at(x, z)
				out.append_array([_trees[i + 4], x, y - 0.02 * _trees[i + 2] - 0.1, z, fposmod(x * 1.7 + z * 2.3, TAU), _trees[i + 2], _trees[i + 3], _trees[i + 5]])
	return out


func scrub(part: Rect2) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	# Cells whose middle lies in the square, so that each belongs to one.
	var i0 := maxi(ceili((part.position.x - _at.x) / _step), 0)
	var j0 := maxi(ceili((part.position.y - _at.y) / _step), 0)
	var i1 := mini(ceili((part.end.x - _at.x) / _step), _columns)
	var j1 := mini(ceili((part.end.y - _at.y) / _step), _rows)
	var half := _columns / 2
	for j in range(j0, j1):
		for i in range(i0, i1):
			var high := _high[j * _columns + i] * 0.02
			if high <= 0.0: continue
			var dice := hash(Vector2i(i, j))
			var a := (dice & 1023) / 1023.0
			var b := ((dice >> 10) & 1023) / 1023.0
			var c := ((dice >> 20) & 1023) / 1023.0
			var x := _at.x + (i + (a - 0.5) * 0.95) * _step
			var z := _at.y + (j + (b - 0.5) * 0.95) * _step
			var t := (mini(j >> 1, _rows / 2 - 1) * half + mini(i >> 1, half - 1)) * 4
			var kind := 1.0 if low.size() > 1 and c * 255.0 < _tone[t + 3] else 0.0
			high *= 0.8 + 0.45 * fposmod(a * 7.0 + b, 1.0)
			var wide := maxf(high * 1.5, 2.1) * (0.85 + 0.4 * fposmod(b * 5.0 + c, 1.0))
			# On a slope it lies along the ground: slopes().
			var y: float = _ground.height_at(x, z)
			out.append_array([kind, x, y - 0.12 * high - 0.05, z, c * TAU, high, wide,
				_tone[t] * 65536.0 + _tone[t + 1] * 256.0 + _tone[t + 2]])
	return out


## Ferns and their like below the trees, up to one on a square metre. They keep their own green, since a photograph has only the crowns above them.
func under(part: Rect2) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	if _cover.is_empty(): return out
	var wide := 2.0 * _step
	var half := _columns / 2
	# So many to a side of a cell.
	var many := maxi(roundi(wide), 1)
	var from := _at - Vector2.ONE * _step * 0.5
	var low_ := Vector2i(((part.position - from) / wide).floor()).max(Vector2i.ZERO)
	var high_ := Vector2i(((part.end - from) / wide).ceil()).min(Vector2i(half, _rows / 2))
	for j in range(low_.y, high_.y):
		for i in range(low_.x, high_.x):
			var cover := _cover[j * half + i]
			if cover == 0: continue
			for k in many * many:
				var dice := hash(Vector3i(i, j, k))
				if (dice & 255) >= cover: continue
				var a := ((dice >> 8) & 255) / 255.0
				var b := ((dice >> 16) & 255) / 255.0
				var c := ((dice >> 24) & 255) / 255.0
				var x := from.x + (i + (k % many + 0.05 + 0.9 * a) / many) * wide
				var z := from.y + (j + (k / many + 0.05 + 0.9 * b) / many) * wide
				if not part.has_point(Vector2(x, z)): continue
				# In the middle of a drift they stand higher than at its edge.
				var high := lerpf(_cover_high.x, _cover_high.y, c * (0.5 + 0.5 * cover / 255.0))
				var y: float = _ground.height_at(x, z)
				# As broad as they are made.
				out.append_array([float((dice >> 8) % shaded.size()), x, y - 0.04 * high, z, fposmod(a * 5.0 + b * 3.0, 1.0) * TAU, high, 0.0, -1.0])
	return out


## How the ground climbs under each of those rows, a metre to the east and a metre to the south, over the breadth of the plant. Nothing for trees, which stand upright.
func slopes(what: StringName, rows: PackedFloat32Array) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	if what == &"trees": return out
	out.resize(rows.size() / 4)
	for i in range(0, rows.size(), 8):
		var x := rows[i + 1]
		var z := rows[i + 3]
		var half := maxf(0.4 * maxf(rows[i + 5], rows[i + 6]), 0.25)
		var east: float = _ground.height_at(x + half, z)
		var west: float = _ground.height_at(x - half, z)
		var south: float = _ground.height_at(x, z + half)
		var north: float = _ground.height_at(x, z - half)
		var climb := Vector2(east - west, south - north).limit_length(STEEPEST * 2.0 * half) / (2.0 * half)
		out[i / 4] = climb.x
		out[i / 4 + 1] = climb.y
	return out


## Where a bird would sit in that square: on top of a "tree" or of the "scrub", or on "either".
func perches(part: Rect2, on := "either") -> PackedVector3Array:
	var out := PackedVector3Array()
	for rows in [trees(part) if on != "scrub" else PackedFloat32Array(), scrub(part) if on != "tree" else PackedFloat32Array()]:
		for i in range(0, rows.size(), 8):
			var top := Vector3(rows[i + 1], rows[i + 2] + rows[i + 5], rows[i + 3])
			# A bush may lean out of the square, and a low one on a steep slope ends below the ground beside it.
			if part.has_point(Vector2(top.x, top.z)) and top.y > _ground.height_at(top.x, top.z) + 0.3: out.append(top)
	return out


## How much there is around a spot for the wind to go through, from 0 to 1: all of it when plants stand two metres high on average.
func leafy(at: Vector3, wide := 12.0) -> float:
	var sum := 0.0
	for i in range(-2, 3):
		for j in range(-2, 3): sum += minf(height(at.x + i * wide * 0.5, at.z + j * wide * 0.5), 3.0)
	var reach := wide * 1.5
	for bx in range(floori((at.x - reach) / BLOCK), floori((at.x + reach) / BLOCK) + 1):
		for bz in range(floori((at.z - reach) / BLOCK), floori((at.z + reach) / BLOCK) + 1):
			for i: int in _blocks.get(Vector2i(bx, bz), []):
				# Those at the brink count little, so that nothing jumps at a step.
				sum += _trees[i + 2] * 2.5 * maxf(1.0 - Vector2(_trees[i] - at.x, _trees[i + 1] - at.z).length() / reach, 0.0)
	return clampf(sum / 50.0, 0.0, 1.0)
