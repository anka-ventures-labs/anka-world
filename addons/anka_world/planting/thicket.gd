extends "grove.gd"
## Plants by the hundred thousand, such as the scrub on a hillside, grown around the eye as it moves. The forms and materials are those of grove.gd, but nothing is
## kept that is out of sight: a function tells what stands in a square of ground, on other threads, whenever that square comes near.
##
##   var scrub := Thicket.new()
##   add_child(scrub)
##   scrub.open("res://assets/plants", {"far": 400.0})
##   scrub.take(growth, "scrub", ["coyote", "sage"])      # see growth.gd: scrub(Rect2) -> PackedFloat32Array
##   scrub.follow(camera.position)            # every frame
##   scrub.carry_over(by)                     # when the whole world moves under the eye, as onward/road.gd does. Whole tiles only: see fits()
##   scrub.forget(Rect2(...))                 # there is something else to tell about that ground
##
## A row is ROW floats: number of the kind, x, y, z, turn, height and breadth in metres, and its tone in sRGB as 65536 r + 256 g + b with bytes, or -1.
## If whoever tells of them also has slopes(what, rows) -> PackedFloat32Array, with how the ground climbs to the east and to the south under each row, or nothing, then plants lie along it.

const Threads := preload("../threads.gd")
const ROW := 8
# "shade": metres to which plants throw shade, more than `near` and `mid` at most, whichever form is drawn there. None beyond, and so no "far_shadows".
# Without it each form throws its own as far as it is drawn.
const SCRUB := {"near": 24.0, "mid": 80.0, "far": 420.0, "band": 6.0, "tile": 48.0, "step": 4.0, "breeze": 0.06, "tasks": 6}

var kinds: Array = []
var _from: Object
var _what: StringName
var _tiles := {}
var _look: ShaderMaterial
var _shapes := []
var _task := -1
var _batch: Array = []
var _made: Array = []
var _sort := -1
var _sorting := []
var _gathered := Vector3.INF
var _pane: ArrayMesh
var _shown := 0


func open(folder: String, more := {}) -> bool:
	if not super.open(folder, SCRUB.merged(more, true)): return false
	if profile.has("shade"):
		profile.shade = clampf(profile.shade, profile.near, profile.mid)
		profile.far_shadows = false
		if profile.shade <= profile.near: profile.mid_shadows = false
	return true


func _shade() -> float: return profile.get("shade", profile.near)


func clear() -> void:
	_rest()
	for tile in _tiles.values():
		if tile.node: tile.node.free()
	super()
	_from = null
	kinds = []
	_tiles = {}
	_shapes = []
	_sorting = []
	_gathered = Vector3.INF
	_pane = null
	_look = null
	_shown = 0


# Until nobody else works for it. What they made is dropped.
func _rest() -> void:
	if _task >= 0: WorkerThreadPool.wait_for_group_task_completion(_task)
	if _sort >= 0: WorkerThreadPool.wait_for_task_completion(_sort)
	_task = -1
	_sort = -1


## Whether the world can move by that much without anything being grown anew.
func fits(by: Vector3) -> bool:
	return is_zero_approx(fposmod(by.x + 0.5, profile.tile) - 0.5) and is_zero_approx(fposmod(by.z + 0.5, profile.tile) - 0.5)


## Everything moves by that much, the function that tells what stands somewhere as well. `origin` as in origin.gdshaderinc.
func carry_over(by: Vector3, origin := Vector2.ZERO) -> void:
	_wait()
	for mat in _materials: mat.set_shader_parameter("anka_origin", origin)
	if not fits(by):
		push_error("Plants cannot move by %s: their tiles are %.0f m wide" % [by, profile.tile])
		return
	var on := Vector2i(roundi(by.x / profile.tile), roundi(by.z / profile.tile))
	var tiles := {}
	for key in _tiles:
		var tile: Dictionary = _tiles[key]
		tile.base += by
		if tile.node: tile.node.position = tile.base
		tiles[key + on] = tile
	_tiles = tiles
	for kind in _kinds.values():
		for node in kind.forms + kind.shades: node.position += by
	if _gathered.is_finite(): _gathered += by


## What stands there is asked for again.
func forget(part: Rect2) -> void:
	_wait()
	var size: float = profile.tile
	for key in _tiles.keys():
		if Rect2(Vector2(key) * size, Vector2.ONE * size).intersects(part): _let_go(key)


func _let_go(key: Vector2i) -> void:
	if _tiles[key].node: _tiles[key].node.queue_free()
	_shown -= _tiles[key].rows.size() / ROW
	_tiles.erase(key)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE: _rest()


## Whose method tells what stands in a square, and the kinds that its rows count. It is called on other threads. Other plants than before begin anew,
## with materials that want their light and air again.
func take(from: Object, what: StringName, names: Array) -> void:
	if _pane: clear()
	_from = from
	_what = what
	kinds = names


## Somebody else tells from now on, of the same kinds. What has been told already stays: see forget().
func ask(from: Object) -> void:
	_wait()
	_from = from


## The material of all that stands far off, for whoever adds air to it.
func afar() -> ShaderMaterial:
	if _pane == null: _begin()
	return _look


func _begin() -> void:
	_pane = _panes()
	_look = _material(preload("far.gdshader"), profile.mid, profile.far)
	var seen := picture(_folder.path_join("far.bin"))
	_look.set_shader_parameter("map", seen)
	_look.set_shader_parameter("faces", picture(_folder.path_join("far_n.bin")))
	_look.set_shader_parameter("cells", Vector2(book.far.across * 3, book.far.down))
	_look.set_shader_parameter("level", 0.62)
	var image := seen.get_image()
	for kind in kinds:
		_open_kind(kind)
		var variants := []
		var mean := Vector3.ZERO
		for v in book.plants[kind].variants:
			variants.append([int(v.far), float(v.side), float(v.height), 2.0 * float(v.reach)])
			mean += _mean(image, int(v.far)) / book.plants[kind].variants.size()
		_shapes.append({"variants": variants, "mean": mean})
		for many in _kinds[kind].forms + _kinds[kind].shades:
			many.multimesh.use_custom_data = true
			many.multimesh.custom_aabb = AABB(-Vector3.ONE * profile.mid * 2.0, Vector3.ONE * profile.mid * 4.0)
	for mat in _materials: mat.set_shader_parameter("toned", true)


# What a plant's picture looks like on the whole, linear.
func _mean(image: Image, n: int) -> Vector3:
	var size: int = book.far.cell
	var across: int = book.far.across
	var part := image.get_region(Rect2i(n % across * 3 * size, n / across * size, size, size))
	var sum := Vector3.ZERO
	var all := 0.0
	for y in range(0, size, 4):
		for x in range(0, size, 4):
			var c := part.get_pixel(x, y)
			if c.a < 0.5: continue
			c = c.srgb_to_linear()
			sum += Vector3(c.r, c.g, c.b)
			all += 1.0
	return (sum / maxf(all, 1.0)).max(Vector3.ONE * 0.004)


## Every drawn frame.
func follow(eye: Vector3) -> void:
	if _from == null: return
	if _pane == null: _begin()
	for mat in _materials: mat.set_shader_parameter("eye", eye)
	if _task >= 0 and WorkerThreadPool.is_group_task_completed(_task): _show()
	if _sort >= 0 and WorkerThreadPool.is_task_completed(_sort): _lay_near()
	if _task < 0: _ask(eye)
	# What stands near is sorted anew when the eye has moved, or more of it has grown.
	if _sort < 0 and eye.distance_to(_gathered) > profile.step:
		_gathered = eye
		var rows := []
		var reach: float = profile.mid + profile.step
		for key in _tiles:
			if _tiles[key].rows.size() and _away(key, eye) < reach: rows.append([_tiles[key].rows, _tiles[key].base, _tiles[key].climbs])
		var how := profile
		var shapes := _shapes
		var out := [{}]
		_sorting = out
		_sort = WorkerThreadPool.add_task(func(): out[0] = _gather(rows, eye, how, shapes))


## All that is in sight, at once: for a first picture, behind a curtain.
func fill(eye: Vector3) -> void:
	if _from == null: return
	_wait()
	_gathered = Vector3.INF
	follow(eye)
	while _task >= 0:
		_show()
		_ask(eye)
	if _sort >= 0: _lay_near()
	_gathered = Vector3.INF
	follow(eye)
	_lay_near()


func _wait() -> void:
	if _task >= 0: _show()
	if _sort >= 0: _lay_near()


func _exit_tree() -> void:
	_wait()
	Threads.settle()


func _away(key: Vector2i, eye: Vector3) -> float:
	var size: float = profile.tile
	var low := Vector2(key) * size
	var at := Vector2(eye.x, eye.z)
	return at.distance_to(at.clamp(low, low + Vector2.ONE * size))


func _ask(eye: Vector3) -> void:
	var size: float = profile.tile
	for key in _tiles.keys():
		if _away(key, eye) > profile.far + size * 2.0:
			_let_go(key)
	var n := ceili(profile.far / size)
	var middle := Vector2i(floori(eye.x / size), floori(eye.z / size))
	var wanted := []
	for i in range(-n, n + 1):
		for j in range(-n, n + 1):
			var key := middle + Vector2i(i, j)
			if not _tiles.has(key):
				var away := _away(key, eye)
				if away < profile.far: wanted.append([away, key])
	if wanted.is_empty(): return
	wanted.sort_custom(func(a, b): return a[0] < b[0])
	# Godot refuses to free whoever has a method running on another thread. So those get all that they need, and nothing of this node.
	var batch := wanted.slice(0, profile.tasks).map(func(w): return w[1])
	var made := []
	made.resize(batch.size())
	var from := _from
	var what := _what
	var shapes := _shapes
	var across: int = book.far.across
	_batch = batch
	_made = made
	_task = WorkerThreadPool.add_group_task(func(k): made[k] = _grow(batch[k], size, from, what, shapes, across), batch.size())


# Many threads at once run this and what it calls: see threads.gd about types.
static func _grow(key: Vector2i, size: float, from: Object, what: StringName, shapes: Array, across: int) -> Dictionary:
	var rows: PackedFloat32Array = from.call(what, Rect2(Vector2(key) * size, Vector2.ONE * size))
	var climbs: PackedFloat32Array = from.call(&"slopes", what, rows) if from.has_method(&"slopes") else PackedFloat32Array()
	if climbs.size() != rows.size() / ROW * 2: climbs = PackedFloat32Array()
	var out := PackedFloat32Array()
	out.resize(rows.size() / ROW * 16)
	var low := Vector3.INF
	var high := -Vector3.INF
	var n := 0
	for i in range(0, rows.size(), ROW):
		var shape: Dictionary = shapes[int(rows[i])]
		var variant: Array = shape.variants[_variant(rows[i + 1], rows[i + 3], shape.variants.size())]
		_pose(out, n, rows, i, variant)
		if climbs: _lean(out, n, climbs[i / ROW * 2], climbs[i / ROW * 2 + 1])
		var tint := _tint(rows[i + 7], shape.mean)
		out[n + 12] = variant[0]
		out[n + 13] = variant[1]
		out[n + 14] = across
		out[n + 15] = floorf(minf(tint.x * 128.0, 255.0)) * 65536.0 + floorf(minf(tint.y * 128.0, 255.0)) * 256.0 + floorf(minf(tint.z * 128.0, 255.0))
		var at := Vector3(rows[i + 1], rows[i + 2], rows[i + 3])
		var tall: float = variant[2]
		var reach: float = variant[3]
		var broad := rows[i + 6] if rows[i + 6] > 0.0 else rows[i + 5] / tall * reach
		var side := Vector3(broad, broad * (absf(climbs[i / ROW * 2]) + absf(climbs[i / ROW * 2 + 1])) if climbs else 0.0, broad)
		low = low.min(at - side)
		high = high.max(at + side + Vector3(0, rows[i + 5] * 1.1, 0))
		n += 16
	return {"rows": rows, "climbs": climbs, "far": out, "box": AABB(low, high - low) if n else AABB()}


static func _variant(x: float, z: float, many: int) -> int: return posmod(hash(Vector2i(roundi(x * 10.0), roundi(z * 10.0))), many)


static func _pose(out: PackedFloat32Array, n: int, rows: PackedFloat32Array, i: int, variant: Array) -> void:
	var reach: float = variant[3]
	var tall: float = variant[2]
	# 0 for as broad as it is made.
	var wide := rows[i + 6] / reach if rows[i + 6] > 0.0 else rows[i + 5] / tall
	var c := cos(rows[i + 4]) * wide
	var s := sin(rows[i + 4]) * wide
	out[n] = c
	out[n + 2] = s
	out[n + 3] = rows[i + 1]
	out[n + 5] = rows[i + 5] / tall
	out[n + 7] = rows[i + 2]
	out[n + 8] = -s
	out[n + 10] = c
	out[n + 11] = rows[i + 3]


# Along a slope that climbs so much to the east and to the south. What is upright stays so. Up and down the slope it gets narrower on the map, halfway to as long as it was, or its leaves would be drawn out.
static func _lean(out: PackedFloat32Array, n: int, east: float, south: float) -> void:
	var steep := east * east + south * south
	if steep < 1e-6: return
	var less := (pow(1.0 + steep, -0.25) - 1.0) / steep
	for k in [0, 2]:
		var up := less * (east * out[n + k] + south * out[n + k + 8])
		out[n + k] += up * east
		out[n + k + 8] += up * south
	out[n + 4] = east * out[n] + south * out[n + 8]
	out[n + 6] = east * out[n + 2] + south * out[n + 10]


# A plant keeps some of its own green: a photograph has the ground between its leaves as well.
static func _tint(tone: float, mean: Vector3) -> Vector3:
	if tone < 0.0: return Vector3.ONE
	var all := int(tone)
	var c := Color8(all >> 16, (all >> 8) & 255, all & 255).srgb_to_linear()
	return Vector3.ONE.lerp(Vector3(c.r, c.g, c.b) / mean, 0.65).clamp(Vector3.ONE * 0.45, Vector3.ONE * 1.2)


func _show() -> void:
	WorkerThreadPool.wait_for_group_task_completion(_task)
	_task = -1
	for k in _batch.size():
		var made: Dictionary = _made[k]
		var tile := {"rows": made.rows, "climbs": made.climbs, "node": null, "base": Vector3.ZERO}
		_tiles[_batch[k]] = tile
		if made.far.is_empty(): continue
		_shown += made.rows.size() / ROW
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.use_custom_data = true
		many.custom_aabb = made.box
		many.mesh = _pane
		many.instance_count = made.far.size() / 16
		many.buffer = made.far
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.material_override = _look
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if profile.get("far_shadows", false) else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		tile.node = node
		# New ones near the eye have to show in the forms for near as well.
		if _away(_batch[k], _gathered) < profile.mid: _gathered = Vector3.INF


static func _gather(tiles: Array, eye: Vector3, how: Dictionary, shapes: Array) -> Dictionary:
	var lists := {}
	var step: float = how.step
	var near: float = how.near
	var from: float = near - float(how.band) - step
	var mid := float(how.mid) + step
	var shade := float(how.get("shade", near)) + step
	near += step
	for tile: Array in tiles:
		var rows: PackedFloat32Array = tile[0]
		var base: Vector3 = tile[1]
		var climbs: PackedFloat32Array = tile[2]
		for i in range(0, rows.size(), ROW):
			var d := (Vector3(rows[i + 1], rows[i + 2], rows[i + 3]) + base).distance_to(eye)
			if d > mid: continue
			var k := int(rows[i])
			var shape: Dictionary = shapes[k]
			var v := _variant(rows[i + 1], rows[i + 3], shape.variants.size())
			var row := PackedFloat32Array()
			row.resize(16)
			_pose(row, 0, rows, i, shape.variants[v])
			if climbs: _lean(row, 0, climbs[i / ROW * 2], climbs[i / ROW * 2 + 1])
			row[3] += base.x
			row[7] += base.y
			row[11] += base.z
			var tint := _tint(rows[i + 7], shape.mean)
			row[12] = tint.x
			row[13] = tint.y
			row[14] = tint.z
			if d < near: _add(lists, Vector3i(k, v, 0), row)
			if d > from: _add(lists, Vector3i(k, v, 1), row)
			if d < shade: _add(lists, Vector3i(k, v, 2), row)
	return lists


static func _add(lists: Dictionary, key: Vector3i, row: PackedFloat32Array) -> void:
	if not lists.has(key): lists[key] = []
	lists[key].append(row)


func _lay_near() -> void:
	WorkerThreadPool.wait_for_task_completion(_sort)
	_sort = -1
	for k in kinds.size():
		var kind: Dictionary = _kinds[kinds[k]]
		for f in kind.forms.size():
			var rows: Array = _sorting[0].get(Vector3i(k, f / 2, f % 2), [])
			_put(kind.forms[f], rows)
			if f % 2 == 0: _put(kind.shades[f / 2], _sorting[0].get(Vector3i(k, f / 2, 2), []))


static func _put(node: MultiMeshInstance3D, rows: Array) -> void:
	node.position = Vector3.ZERO
	var all := PackedFloat32Array()
	for row in rows: all.append_array(row)
	var many := node.multimesh
	node.visible = not rows.is_empty()
	many.instance_count = rows.size()
	if rows.is_empty(): return
	many.custom_aabb = AABB(Vector3(all[3], all[7], all[11]) - Vector3.ONE * 300.0, Vector3.ONE * 600.0)
	many.buffer = all


func counts() -> Dictionary:
	var out := super.counts()
	out.plants = _shown
	return out
