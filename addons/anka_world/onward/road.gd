extends Node3D
## A road longer than one place: stretches out of tools/landscape/onward.py, one after another, without a stop between them. The one where somebody is and those next to it are there. The
## others are read when one comes near, on another thread, and let go again.
##
## Numbers of 32 bits are good to a millimetre for some 8 km. So every stretch has a zero of its own, and that of the world is the zero of the stretch where somebody is. Whoever drives over
## the end of one is in the next: the whole world moves back by `by`, a whole number of metres, everything in one frame, and nothing in the picture changes.
##
##   road.look = {...}                                            # see stretch.gd, take(), and `plants` and `hills` below
##   add_child(road)
##   road.open("res://data/road.json", "res://data/stretches")
##   road.start("bixby", at)                                      # behind a curtain
##   road.moved.connect(func(by): walker.body += by; ...)         # everything of the game's own that has a place
##   func _process(dt):
##       ...                                                      # somebody walks or drives
##       road.cross(body)                                         # before the camera gets its place
##       road.follow(dt, camera.position)
##
## road.here is the stretch where somebody is: its town, footing and lanes are those to walk and drive on. ride.carry_over(road.here.town, by, ...) takes a car and all traffic along.
##
## In `look` besides: plants {"folder", "scrub": [kinds], "trees": [kinds], "near": {} and "far": {} as profiles of thicket.gd for the two}, and
##                    for a wood with something below its trees "under": [kinds], "close": {} its profile
##                    hills [{"file": "res://data/far", "at": [x, z]}], made by tools/landscape/far.py without `frame`, on a grid that ends at whole 64 metres of the road's map,
##                    and those that stretches bring as far.json in their folder. The nearest is drawn. The next is read while one drives and takes its place once it is whole

signal moved(by: Vector3)
signal came(stretch: Node3D)
signal left(id: String)

const Stretch := preload("stretch.gd")
const Grown := preload("grown.gd")
const Land := preload("../landscape/land.gd")
const Surface := preload("../landscape/ground.gd")
const Thicket := preload("../planting/thicket.gd")
const Threads := preload("../threads.gd")
## Metres over the end from which on somebody is in the next stretch, so that nobody who stands on the line goes to and fro.
const PAST := 16.0

## Metres to a stretch from which on it is fetched, and let go.
var fetch := 3000.0
var drop := 4200.0
## Metres by which other hills have to be nearer than those that are there.
var hold := 1500.0
var look := {}
## What tools/landscape/onward.py listed.
var list: Array = []
var folder := ""
var here: Stretch
## All that are there, by id.
var stretches := {}
var _lit := []
## Where the world's zero lies on the road's map.
var origin := Vector2i.ZERO
var grown := Grown.new()
var scrub: Thicket
var trees: Thicket
## Ferns and their like, or null.
var under: Thicket
var _planted: Array[Thicket] = []
var hills: Land
## Whatever shows a pattern that lies still in the world and is not a stretch's own: finishes, bridges and what the game adds.
var materials: Array[ShaderMaterial] = []
var _all_hills := []
var _hills_at := {}
# Those that come next: read on another thread, then drawn piece by piece where nobody sees them.
var _hills_next := {}
var _hills_task := -1
var _hills_box := [{}]
var _hills_new: Land
var _task := -1
var _coming := {}
var _box := [{}]
var _hidden := {}
# Of all seas, or waves would break off at the line between two.
var _clock := 0.0


func open(path: String, from: String) -> bool:
	var got = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not got is Array or got.is_empty():
		push_error("No road in " + path)
		return false
	# Those that are there. A list may name one more, which nobody has made yet.
	list = got
	for i in got.size():
		if FileAccess.file_exists(from.path_join(got[i].id + "/town/town.json")): continue
		list = got.slice(0, i)
		break
	if list.is_empty():
		push_error("No stretch of it in " + from)
		return false
	# It goes on from there, but not yet.
	if list[-1].get("ends", []).size() > mini(list.size() - 1, 1): list[-1].open = list[-1].ends[-1]
	folder = from
	# Beside those of the game a stretch may bring some, with its own middle.
	_all_hills = look.get("hills", []).duplicate()
	for one in list:
		if FileAccess.file_exists(from.path_join(one.id + "/far.json")): _all_hills.append({"file": from.path_join(one.id + "/far"), "at": one.at})
	for some in [look.get("finishes", {}), look.get("bridges", {})]:
		for mat in some.values():
			if mat is ShaderMaterial: materials.append(mat)
	if look.has("plants"):
		scrub = _plant("scrub", "near", {"shade": 50.0})
		trees = _plant("trees", "far", {"near": 40.0, "mid": 150.0, "far": 4500.0, "band": 12.0, "tile": 192.0, "step": 8.0, "breeze": 0.08, "far_shadows": true})
		# Small things: beyond some dozen metres the ground itself has their green.
		if look.plants.has("under"): under = _plant("under", "close", {"near": 9.0, "mid": 26.0, "far": 80.0, "band": 4.0, "tile": 24.0, "step": 2.0, "breeze": 0.02, "shade": 16.0})
		look.scrub = scrub.profile.far
	return true


func _plant(what: String, how: String, usual: Dictionary) -> Thicket:
	var out := Thicket.new()
	add_child(out)
	out.open(look.plants.folder, usual.merged(look.plants.get(how, {}), true))
	_planted.append(out)
	grown.kinds[what] = look.plants[what]
	out.take(grown, what, look.plants[what])
	var mat := out.afar()
	if look.has("bind"): look.bind.call(mat)
	mat.set_shader_parameter("anka_air_share", 1.0)
	return out


func row(id: String) -> Dictionary:
	for one in list:
		if one.id == id: return one
	return {}


## There, with all that is in sight, at once, or without the stretches further off than `within` metres: see fill(). False if there is no such stretch or it cannot be read, and then nothing
## has changed.
func start(id: String, at: Vector3, within := INF) -> bool:
	_wait()
	var one := row(id)
	if one.is_empty():
		push_error("The road has no stretch called " + id)
		return false
	# Nothing moves before it is there.
	if not stretches.has(id) and not _join(Stretch.read(folder.path_join(id), one, look)):
		push_error("The stretch called %s cannot be read" % id)
		return false
	here = stretches[id]
	_move_to(here.at)
	fill(at, within)
	return true


## All that can be seen from there, behind a curtain: also the stretches next to it, as far as `fetch` or `within` says. Others come while somebody is there already, as they do on the way.
func fill(at: Vector3, within := INF) -> void:
	_wait()
	while _next(at, minf(fetch, within)): _wait()
	for one in stretches.values(): one.fill(at)
	for one in _hidden.values(): _show(one)
	_hidden.clear()
	_lay_hills(at)
	if hills: hills.fill(at)
	for thicket in _planted: thicket.fill(at)


## Every frame, with the eye's place in the world.
func follow(dt: float, eye: Vector3) -> void:
	if _task >= 0 and WorkerThreadPool.is_task_completed(_task): _wait()
	for id in stretches.keys():
		var one: Stretch = stretches[id]
		if one.sea: one.sea.clock = _clock
		if one != here and one.away(eye) > drop: _leave(id)
		else: one.follow(dt, eye)
	for id in _hidden.keys():
		if _hidden[id].complete(eye):
			_show(_hidden[id])
			_hidden.erase(id)
			break
	_clock += dt
	if _task < 0: _next(eye)
	if _all_hills: _follow_hills(eye)
	for thicket in _planted: thicket.follow(eye)


## Whether somebody has gone over an end by now, into the next stretch. If so, everything has moved, and `moved` has told by how much.
func cross(body: Vector3) -> bool:
	if here == null or here.away(body) < PAST: return false
	for go in 2:
		for one: Stretch in stretches.values():
			if one == here or one.away(body) > 0.0: continue
			# Somebody was faster than the threads. A pause is better than no ground.
			if _hidden.has(one.id):
				one.fill(body)
				_hidden.erase(one.id)
				_show(one)
			var by := Vector3(origin.x - one.at.x, 0, origin.y - one.at.y)
			here = one
			_move_to(one.at)
			moved.emit(by)
			return true
		if _task < 0: break
		_wait()
	return false


## The stretch that is there and whose own ground a point in the world lies on, or null.
func whose(at: Vector3) -> Stretch:
	for one: Stretch in stretches.values():
		if one.box().has_point(Vector2(at.x, at.z)): return one
	return null


## Whether a car of half that size has room in a pose, for ride.restore(). Where nobody knows the ground now it may stay as it is.
func clear(pose: Transform3D, half: Vector2) -> bool:
	var one := whose(pose.origin)
	return one == null or one.town.footing.body_clear(pose.translated(-one.position), half)


# How high the streets are there, also on a bridge. NAN where the stretch is not there.
func _street(x: float, z: float) -> float:
	var one := whose(Vector3(x, 0, z))
	return NAN if one == null else one.town.footing.base(x - one.position.x, z - one.position.z)


## The ground in the world, where any stretch that is there knows it.
func height_at(x: float, z: float) -> float:
	var p := Vector2(x, z)
	var best: Stretch = here
	if not here.box().has_point(p):
		for one: Stretch in stretches.values():
			if one.box().has_point(p): best = one
	return best.land.height_at(x - best.position.x, z - best.position.z)


## The shore of all that is there, for audio/coast_sound.gd: {level, shore}.
func shore() -> Dictionary:
	var out := {"level": look.get("sea", {}).get("level", 0.0), "shore": []}
	for one: Stretch in stretches.values():
		for piece in one.shore.get("shore", []):
			var p := Vector2(piece[0], piece[1])
			if not one.own.has_point(p) and stretches.values().any(func(o): return o != one and o.box().has_point(p + Vector2(one.position.x, one.position.z))): continue
			out.shore.append([piece[0] + one.position.x, piece[1] + one.position.z, piece[2], piece[3]])
	return out


## The waterfalls of all that is there, each once, for audio/fall_sound.gd, in the metres of the world.
func falls() -> Array:
	var out := []
	for one: Stretch in stretches.values():
		# What nobody sees yet is told with `came`.
		if not one.visible: continue
		var there := func(p: Array) -> Array: return [p[0] + one.position.x, p[1], p[2] + one.position.z] + p.slice(3)
		for fall in one.falls:
			if not fall.visible: continue
			var row: Dictionary = fall.row.duplicate()
			row.path = row.path.map(there)
			row.run = row.get("run", []).map(there)
			out.append(row)
	return out


# Of two that claim one fall the first on the road has it, and before both of them whoever is seen already.
func _once() -> void:
	var seen := {}
	var there := list.filter(func(row): return stretches.has(row.id)).map(func(row): return stretches[row.id])
	for one: Stretch in there.filter(func(o): return o.visible) + there.filter(func(o): return not o.visible):
		one.claim()
		for fall in one.falls:
			if seen.has(fall.id): fall.visible = false
			elif fall.visible: seen[fall.id] = true


## The place to drive to for whoever goes on: a little way into the stretch after this one, or with -1 before it. In the last one it is where the road ends for now, and INF before the first.
func onward(step := 1) -> Vector3:
	var i := list.find_custom(func(one): return one.id == here.id)
	var to := i + step
	if i < 0 or to < 0 or list[i].get("on", []).is_empty(): return Vector3.INF
	var on: Array = list[i].on
	var p: Array = on[0] if step < 0 else on[-1]
	var at := Vector3(p[0], 0, p[1])
	return Vector3(at.x, here.land.height_at(at.x, at.z), at.z)


## How the houses of all stretches are lit, also of those that come later: stretch.gd, light().
func light(outside: Vector3, sun: Vector3, lit: float) -> void:
	_lit = [outside, sun, lit]
	for one: Stretch in stretches.values(): one.light(outside, sun, lit)


func _exit_tree() -> void:
	if _task >= 0:
		Threads.finish(_task)
		_task = -1
		for bridge in _box[0].get("bridges", []): bridge.free()
	if _hills_task >= 0:
		Threads.finish(_hills_task)
		_hills_task = -1
	Threads.settle()


# The nearest one that is missing is read on another thread. False if none is.
func _next(eye: Vector3, near := fetch) -> bool:
	if _task >= 0: return true
	var best := {}
	for one in list:
		if stretches.has(one.id): continue
		var from := Vector2(one.at[0] - origin.x, one.at[1] - origin.y)
		var low := from + Vector2(one.own[0], one.own[1])
		var high := from + Vector2(one.own[2], one.own[3])
		var p := Vector2(eye.x, eye.z)
		var away := p.distance_to(p.clamp(low, high))
		if away < near:
			near = away
			best = one
	if best.is_empty(): return false
	_coming = best
	var box := [{}]
	_box = box
	var path := folder.path_join(best.id)
	var how := look
	_task = Threads.loading(func(): box[0] = Stretch.read(path, best, how))
	return true


func _wait() -> void:
	if _task < 0: return
	Threads.finish(_task)
	_task = -1
	var fine := _join(_box[0])
	_box = [{}]
	if fine: return
	push_error("The stretch called %s cannot be read. The road ends before it" % _coming.id)
	var bad := list.find_custom(func(one): return one.id == _coming.id)
	var mine := list.find_custom(func(one): return here != null and one.id == here.id)
	list = list.slice(bad + 1) if bad < mine else list.slice(0, bad)
	if list.is_empty(): return
	var last: Dictionary = list[0] if bad < mine else list[-1]
	if last.get("ends", []).is_empty(): return
	last.open = last.ends[0] if bad < mine else last.ends[-1]
	if stretches.has(last.id):
		stretches[last.id].end_at(int(last.open))
		_share_out()


func _join(got: Dictionary) -> bool:
	var one := Stretch.new()
	add_child(one)
	if not one.take(got, look):
		one.free()
		return false
	one.lie(origin)
	stretches[one.id] = one
	if _lit: one.light(_lit[0], _lit[1], _lit[2])
	one.town.footing.elsewhere = _street
	# Nobody sees it before its ground is whole.
	one.visible = false
	_hidden[one.id] = one
	return true


func _show(one: Stretch) -> void:
	one.visible = true
	_share_out()
	for thicket in _planted: thicket.forget(one.box())
	came.emit(one)


func _leave(id: String) -> void:
	var box: Rect2 = stretches[id].box()
	stretches[id].queue_free()
	stretches.erase(id)
	_hidden.erase(id)
	_share_out()
	for thicket in _planted: thicket.forget(box)
	left.emit(id)


# Who draws which water, where hills give way, and who tells what grows.
func _share_out() -> void:
	_once()
	var seen := stretches.values().filter(func(one): return one.visible)
	for one: Stretch in seen:
		if one.sea == null: continue
		var box := one.box()
		var low := -Vector2.INF
		var high := Vector2.INF
		for side in one.ends:
			# Where another begins there. Beyond the last one it is all one sea.
			if not seen.any(func(o): return o != one and _meet(box, o.box(), side)): continue
			match side:
				0: low.x = box.position.x
				1: low.y = box.position.y
				2: high.x = box.end.x
				3: high.y = box.end.y
		one.sea.keep_to(low, high)
	if hills: _give_way()
	# Whoever asks on another thread keeps the list as it was.
	var next := Grown.new()
	next.kinds = grown.kinds
	for one: Stretch in seen:
		if one.growth: next.parts.append([one.growth, Vector2(one.position.x, one.position.z), one.own])
	grown = next
	for thicket in _planted: thicket.ask(grown)


static func _meet(a: Rect2, b: Rect2, side: int) -> bool:
	match side:
		0: return is_equal_approx(a.position.x, b.end.x)
		1: return is_equal_approx(a.position.y, b.end.y)
		2: return is_equal_approx(a.end.x, b.position.x)
		_: return is_equal_approx(a.end.y, b.position.y)


func _give_way() -> void:
	var boxes := []
	for one: Stretch in stretches.values():
		if one.visible and boxes.size() < 4: boxes.append(Vector4(one.box().position.x, one.box().position.y, one.box().end.x, one.box().end.y))
	hills.material.set_shader_parameter("gives", boxes.size())
	hills.material.set_shader_parameter("gives_cell", hills.cell)
	while boxes.size() < 4: boxes.append(Vector4.ZERO)
	hills.material.set_shader_parameter("gives_way", boxes)


# The hills whose middle is nearest. They reach out 24 km, so one lot does for half a dozen stretches.
func _nearest_hills(eye: Vector3) -> Dictionary:
	var best := {}
	var near := INF
	for one in _all_hills:
		var away := Vector2(one.at[0] - origin.x - eye.x, one.at[1] - origin.y - eye.z).length()
		# Those that are there stay until others are a good deal nearer.
		if one == _hills_at: away -= hold
		if away < near:
			near = away
			best = one
	return best


# At once, behind a curtain.
func _lay_hills(eye: Vector3) -> void:
	# Others may be on their way to where somebody was a moment ago.
	_forget_hills()
	while true:
		var best := _nearest_hills(eye)
		if best.is_empty() or best == _hills_at: return
		var one := _build_hills(best, _read_hills(best.file))
		if one == null: continue
		one.fill(eye)
		_show_hills(one, best)
		return


# While somebody drives. The old ones stay until the new ones are whole.
func _follow_hills(eye: Vector3) -> void:
	if hills: hills.follow(eye)
	if _hills_new:
		# Whoever turned back meanwhile keeps what is there.
		if _nearest_hills(eye) != _hills_next:
			_forget_hills()
			return
		_hills_new.follow(eye)
		if not _hills_new.complete(): return
		var whole := _hills_new
		_hills_new = null
		_show_hills(whole, _hills_next)
	elif _hills_task >= 0:
		if not WorkerThreadPool.is_task_completed(_hills_task): return
		Threads.finish(_hills_task)
		_hills_task = -1
		_hills_new = _build_hills(_hills_next, _hills_box[0])
		_hills_box = [{}]
		if _hills_new: _hills_new.visible = false
	# One thing at a time: a stretch is wanted sooner.
	elif _task < 0:
		var best := _nearest_hills(eye)
		if best.is_empty() or best == _hills_at: return
		_hills_next = best
		var box := [{}]
		_hills_box = box
		var file: String = best.file
		# No mesh is made there, so it may run beside others without a screen, too.
		_hills_task = WorkerThreadPool.add_task(func(): box[0] = _read_hills(file))


static func _read_hills(file: String) -> Dictionary:
	var sheet = JSON.parse_string(FileAccess.get_file_as_string(file + ".json"))
	if not sheet is Dictionary or not sheet.get("file") is String: return {}
	var number := func(v) -> bool: return (v is float or v is int) and is_finite(v)
	for key in ["cell", "x", "z", "columns", "rows", "unit", "first"]:
		if not number.call(sheet.get(key)): return {}
	if sheet.cell <= 0 or sheet.columns < 2 or sheet.rows < 2: return {}
	# Where its photograph lies: from where, and how far.
	var frame = sheet.get("frame")
	if not frame is Array or frame.size() != 4 or not frame.all(number) or frame[2] <= 0 or frame[3] <= 0: return {}
	var read := Land.Heights.read(sheet, file.get_base_dir())
	if read.is_empty(): return {}
	var photo := Surface.picture(file + ".webp")
	return {"frame": sheet.frame, "read": read, "photo": photo} if photo else {}


func _build_hills(which: Dictionary, got: Dictionary) -> Land:
	if got.is_empty():
		push_error("The hills %s cannot be read" % which.file)
		# Nobody asks for them again and again. Those that are there have to do, or the next nearest.
		_all_hills = _all_hills.filter(func(one): return one != which)
		return null
	var one := Land.new()
	add_child(one)
	one.material = Surface.surface(look.scans, got.photo, Rect2(0, 0, 1, 1), look.ground)
	one.material.set_shader_parameter("scrub", Vector2(1.0, 2.4))
	if look.has("bind"): look.bind.call(one.material)
	one.material.set_shader_parameter("anka_air_share", 1.0)
	one.set_meta("frame", got.frame)
	_put_hills(one, which)
	one.take(got.read)
	return one


func _show_hills(one: Land, which: Dictionary) -> void:
	if hills: hills.queue_free()
	hills = one
	_hills_at = which
	hills.visible = true
	_give_way()


func _forget_hills() -> void:
	if _hills_task >= 0: Threads.finish(_hills_task)
	_hills_task = -1
	_hills_box = [{}]
	if _hills_new: _hills_new.queue_free()
	_hills_new = null


func _put_hills(one: Land, which: Dictionary) -> void:
	one.position = Vector3(which.at[0] - origin.x, 0, which.at[1] - origin.y)
	var frame: Array = one.get_meta("frame")
	one.material.set_shader_parameter("photo_frame", Vector4(frame[0] + one.position.x, frame[1] + one.position.z, 1.0 / frame[2], 1.0 / frame[3]))
	one.material.set_shader_parameter("anka_origin", Vector2(origin))


func _move_to(to: Vector2i) -> void:
	var by := Vector3(origin.x - to.x, 0, origin.y - to.y)
	origin = to
	for one in stretches.values(): one.lie(origin)
	for mat in materials: mat.set_shader_parameter("anka_origin", Vector2(origin))
	if hills:
		_put_hills(hills, _hills_at)
		_give_way()
	if _hills_new: _put_hills(_hills_new, _hills_next)
	for thicket in _planted: thicket.carry_over(by, Vector2(origin))
	_share_out()
