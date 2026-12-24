extends RefCounted
## People who walk along the footways of a map, near whoever looks. No drawing and no nodes: people/crowd.gd draws them.
##
##   var strollers := Strollers.new()
##   strollers.setup(paths, town.footing, 7)             # paths: {"lines": [{"kind": "sidewalk", "points": [x, z, ...]}]}, split where they meet
##   strollers.fill(camera.position)
##   strollers.step(dt, camera.position, traffic)        # traffic may be null
##   crowd.show_people(camera.position, strollers.people)
##
## They keep to a side, go round each other and round what `blocked` says is taken, wait at a crossing (`kind` "crossing") for a gap in
## the traffic, and then the traffic waits for them: give it `on_the_road()`.

const CELL := 32.0
const FLUSH := 1
const RAISED := 2
## Metres from the eye, and seconds between two paces that are worked out there. In between they go on as they went, so that nobody jerks: `at` and `phase` are for drawing, `body` is where they were last put.
const PACES := [[10.0, 0.0], [30.0, 0.06], [INF, 0.13]]

var count := 40
## How far from the eye they turn up and leave.
var near := 30.0
var far := 130.0
## Characters to pick from, shares of those who stand about or walk in twos, and tints for the clothes.
var cast := 1
var standing := 0.12
var pairs := 0.25
var tints: Array = []
## Metres to the next one with the same face when somebody turns up, as long as there are faces enough.
var apart := 30.0
## Whoever else is there out of the same cast, such as those who sit or ride: rows of { who, at }.
var others := func() -> Array: return []
var pace := Vector2(0.95, 1.4)
## Metres that one round of the walk moves character i: people/crowd.gd, travel().
var travel := func(_who: int) -> float: return 1.3
## Whether a point is taken by something else, such as a parked car.
var blocked := func(_at: Vector3) -> bool: return false
var unseen := func(_at: Vector3) -> bool: return true
var people: Array[Dictionary] = []
var lines: Array[Dictionary] = []
var ground
var _random := RandomNumberGenerator.new()
var _cells := {}
var _ends := {}
var _good := {}
# How far along a line has been looked through.
var _half := {}
## How many paces were worked out, for a test.
var walked := 0
var _frame := 0
var _made := 0


func setup(paths: Dictionary, on, seed_ := 1) -> void:
	ground = on
	_random.seed = seed_
	people.clear()
	lines.clear()
	_cells.clear()
	_ends.clear()
	_good.clear()
	_half.clear()
	for row in paths.lines:
		var p := PackedVector2Array()
		var s := PackedFloat32Array([0.0])
		for i in range(0, row.points.size(), 2): p.append(Vector2(row.points[i], row.points[i + 1]))
		for i in range(1, p.size()): s.append(s[i - 1] + p[i].distance_to(p[i - 1]))
		if p.size() < 2 or s[-1] < 0.3: continue
		var id := lines.size()
		lines.append({"p": p, "s": s, "kind": row.kind, "width": row.get("width", 2.0)})
		for end in [p[0], p[-1]]:
			var key := _key(end)
			if not _ends.has(key): _ends[key] = []
			_ends[key].append(id)
		var at := 0.0
		while at < s[-1]:
			var q := point(id, at)
			var cell := Vector2i(floori(q.x / CELL), floori(q.y / CELL))
			if not _cells.has(cell): _cells[cell] = []
			_cells[cell].append([id, at])
			at += 6.0


static func _key(p: Vector2) -> Vector2i: return Vector2i(roundi(p.x * 2.0), roundi(p.y * 2.0))


func length(id: int) -> float: return lines[id].s[-1]


func point(id: int, s: float) -> Vector2:
	var a: PackedFloat32Array = lines[id].s
	var i := clampi(a.bsearch(s) - 1, 0, a.size() - 2)
	return lines[id].p[i].lerp(lines[id].p[i + 1], clampf((s - a[i]) / maxf(a[i + 1] - a[i], 1e-5), 0, 1))


func way(id: int, s: float) -> Vector2:
	var a: PackedFloat32Array = lines[id].s
	var i := clampi(a.bsearch(s) - 1, 0, a.size() - 2)
	return (lines[id].p[i + 1] - lines[id].p[i]).normalized()


## Whether one can walk along it: the map draws some paths through houses and ponds.
func walkable(id: int) -> bool:
	while not _good.has(id): _walk_along(id, 1000)
	return _good[id]


# The next so many places on it. A path through a park has two hundred, which took 16 ms in the frame in which somebody was to turn up there.
func _walk_along(id: int, places: int) -> void:
	var s: float = _half.get(id, 0.0)
	for i in places:
		if s >= length(id) or not _stands(point(id, s)):
			_good[id] = s >= length(id)
			_half.erase(id)
			return
		s += 1.5
	_half[id] = s


# The point to walk to: on the line, and to their side of it.
func _goal(one: Dictionary, s: float) -> Vector2:
	var d: Vector2 = way(one.line, s) * one.sense
	return point(one.line, s) + Vector2(-d.y, d.x) * one.side


func _one(eye: Vector3, low: float, high: float, hidden: bool) -> bool:
	for go in 10:
		var out := sqrt(lerpf(low * low, high * high, _random.randf()))
		var q := eye + Vector3(out, 0, 0).rotated(Vector3.UP, _random.randf() * TAU)
		var spots: Array = _cells.get(Vector2i(floori(q.x / CELL), floori(q.z / CELL)), [])
		if spots.is_empty(): continue
		var spot: Array = spots[_random.randi() % spots.size()]
		if lines[spot[0]].kind == "crossing": continue
		if hidden and not _good.has(spot[0]):
			# Nobody is waited for. Whoever turns up in the next frame may find it looked through.
			_walk_along(spot[0], 12)
			return false
		if not walkable(spot[0]): continue
		var at := point(spot[0], spot[1])
		var there := Vector3(at.x, 0, at.y)
		if hidden and not unseen.call(there) or blocked.call(there): continue
		if Vector2(there.x - eye.x, there.z - eye.z).length() < low: continue
		var two := _random.randf() < pairs
		var first := _person(spot, _random.randf_range(-0.2, 0.7))
		people.append(first)
		if two and people.size() < count:
			var second := _person(spot, first.side + 0.62)
			second.merge({"sense": first.sense, "pace": first.pace, "clip": first.clip, "with": first.id}, true)
			second.body = _down(_goal(second, second.s))
			second.at.origin = second.body
			people.append(second)
		return true
	return false


func _person(spot: Array, side: float) -> Dictionary:
	_made += 1
	var one := {"id": _made, "line": spot[0], "s": spot[1], "sense": 1.0 if _random.randf() < 0.5 else -1.0, "side": side, "own": side, "pace": _random.randf_range(pace.x, pace.y), "who": _who(_goal_of(spot)),
		"clip": "idle" if _random.randf() < standing else "walk", "phase": _random.randf(), "helmet": false, "wait": 0.0, "speed": 0.0, "blocked": false, "late": 0.0, "glide": Vector3.ZERO, "off": Vector3.ZERO, "slip": 0.0, "beat": 0.0,
		"tint": tints[_random.randi() % tints.size()] if tints else Color(1, 1, 1, 0)}
	one.body = _down(_goal(one, one.s))
	var d: Vector2 = way(one.line, one.s) * one.sense
	one.yaw = atan2(-d.x, -d.y)
	if one.clip == "idle": one.yaw += _random.randf_range(-1.6, 1.6)
	one.at = Transform3D(Basis(Vector3.UP, one.yaw), one.body)
	one.stepped = one.phase
	return one


func _goal_of(spot: Array) -> Vector2: return point(spot[0], spot[1])


# Somebody whose double is far off, and of those whoever is seen least at the moment. With more people than faces there is always a double somewhere. It should not be in the same look.
func _who(at: Vector2) -> int:
	var seen := PackedInt32Array()
	seen.resize(cast)
	var near := PackedFloat32Array()
	near.resize(cast)
	near.fill(INF)
	for one in people:
		seen[one.who] += 1
		near[one.who] = minf(near[one.who], at.distance_to(Vector2(one.body.x, one.body.z)))
	for one in others.call():
		if one.who < cast: near[one.who] = minf(near[one.who], at.distance_to(Vector2(one.at.origin.x, one.at.origin.z)))
	var far := range(cast).filter(func(i): return near[i] >= apart)
	if far.is_empty():
		var best := 0
		for i in cast: if near[i] > near[best]: best = i
		return best
	var least: int = far.map(func(i): return seen[i]).min()
	var free := far.filter(func(i): return seen[i] == least)
	return free[_random.randi() % free.size()]


func _down(p: Vector2) -> Vector3:
	var y: float = ground.floor_height_at(Vector3(p.x, 0, p.y))
	return Vector3(p.x, 0.0 if is_nan(y) else y, p.y)


func fill(eye: Vector3) -> void:
	_leave(eye, true)
	for i in count * 5:
		if people.size() >= count: return
		_one(eye, 6.0, far, false)


func _leave(eye: Vector3, at_once: bool) -> void:
	for i in range(people.size() - 1, -1, -1):
		var p: Vector3 = people[i].body
		if Vector2(p.x - eye.x, p.z - eye.z).length() > far + 15.0 and (at_once or unseen.call(p)): people.remove_at(i)


func step(dt: float, eye: Vector3, traffic = null) -> void:
	_frame += 1
	if ground.has_method("sort_blocks"): ground.sort_blocks()
	_leave(eye, false)
	if people.size() < count: _one(eye, near, far, true)
	for i in people.size():
		var one := people[i]
		if one.clip == "idle" and one.wait == 0.0:
			one.phase = fmod(one.phase + dt / 12.0, 1.0)
			continue
		if (_frame + i) % 6 == 0: _think(one, traffic)
		one.late += dt
		var away := Vector2(one.body.x - eye.x, one.body.z - eye.z).length_squared()
		var rests := 0.0
		for row in PACES:
			if away < row[0] * row[0]:
				rests = row[1]
				break
		one.off *= exp(-3.5 * dt)
		one.slip *= exp(-3.5 * dt)
		var there: Vector3 = one.body + one.glide * one.late + one.off
		var round_ := fposmod(one.stepped + one.beat * one.late + one.slip, 1.0)
		# Not all in one frame.
		if one.late >= rests * (0.75 + (one.id % 8) * 0.06):
			var from: Vector3 = one.body
			one.phase = one.stepped
			_walk(one, one.late)
			walked += 1
			one.glide = (one.body - from) / one.late
			one.beat = fposmod(one.phase - one.stepped, 1.0) / one.late
			one.stepped = one.phase
			one.late = 0.0
			# Whoever has turned meanwhile is a little beside where he was thought to be, and comes round.
			one.off = there - one.body
			one.slip = fposmod(round_ - one.stepped + 0.5, 1.0) - 0.5
		one.at.origin = there
		one.phase = round_


# Six times slower than the walking: who is in the way, and what traffic there is.
func _think(one: Dictionary, traffic) -> void:
	var d: Vector2 = way(one.line, one.s) * one.sense
	var on: Dictionary = lines[one.line]
	var left: float = length(one.line) - one.s if one.sense > 0.0 else one.s
	one.blocked = false
	# About to step off the kerb.
	if left < 1.0 and on.kind != "crossing":
		if not one.has("next"): one.next = _onward(one)
		if one.next.line >= 0 and lines[one.next.line].kind == "crossing" and traffic and not _gap(one, traffic):
			one.blocked = true
			return
	var goal: float = one.own
	var here := Vector2(one.body.x, one.body.z)
	for other in people:
		if other.id == one.id or other.id == one.get("with", -1) or other.get("with", -1) == one.id: continue
		var off := Vector2(other.body.x, other.body.z) - here
		var ahead := off.dot(d)
		if ahead < -0.2 or ahead > 2.6: continue
		var across := off.dot(Vector2(-d.y, d.x))
		if absf(across) > 0.62: continue
		# Whoever comes towards somebody goes to the right, and whoever is slower is passed.
		goal = one.side + (0.75 if other.sense * way(other.line, other.s).dot(d) < 0.0 or across <= 0.0 else -0.75)
	for metres in [0.7, 1.5]:
		var p: Vector2 = here + d * metres
		if not blocked.call(Vector3(p.x, one.body.y, p.y)): continue
		for side in [0.9, -0.9, 1.7, -1.7, 2.5, -2.5]:
			var q: Vector2 = p + Vector2(-d.y, d.x) * side
			if blocked.call(Vector3(q.x, one.body.y, q.y)) or not _stands(q): continue
			goal = one.side + side
			break
	one.goal = clampf(goal, -3.0, 3.0)


func _stands(p: Vector2) -> bool:
	return ground.kind(p.x, p.y) in [FLUSH, RAISED] and ground.hit(Vector3(p.x, 0, p.y), Vector3(p.x, 0, p.y), 0.25) < 0


# Time enough to cross before the next one comes. Nobody waits longer than eight seconds: then one walks slowly, and they drive round.
func _gap(one: Dictionary, traffic) -> bool:
	if one.wait > 8.0: return true
	var middle := point(one.next.line, length(one.next.line) * 0.5)
	var takes: float = length(one.next.line) / one.pace
	for v in traffic.vehicles:
		if v.away or v.v < 0.8: continue
		var p: Transform3D = traffic.pose(v)
		var off := Vector3(middle.x, p.origin.y, middle.y) - p.origin
		if off.length() < v.v * minf(takes, 4.0) + 4.0 and off.dot(-p.basis.z) > 0.0: return false
	return true


func _onward(one: Dictionary) -> Dictionary:
	var end: Vector2 = lines[one.line].p[-1] if one.sense > 0.0 else lines[one.line].p[0]
	var ways := []
	for id in _ends.get(_key(end), []):
		if id == one.line or not walkable(id): continue
		ways.append({"line": id, "sense": 1.0 if _key(lines[id].p[0]) == _key(end) else -1.0})
	# Straight on is likelier than round the corner.
	if ways.size() > 1:
		var d: Vector2 = way(one.line, one.s) * one.sense
		ways.sort_custom(func(a, b): return _turned(a, d) > _turned(b, d))
		if _random.randf() < 0.6: return ways[0]
	return ways[_random.randi() % ways.size()] if ways else {"line": -1, "sense": -one.sense}


func _turned(to: Dictionary, d: Vector2) -> float:
	return way(to.line, 0.0 if to.sense > 0.0 else length(to.line)).dot(d) * to.sense


func _walk(one: Dictionary, dt: float) -> void:
	var want: float = 0.0 if one.blocked else one.pace
	one.speed = move_toward(one.speed, want, dt * 1.8)
	one.wait = one.wait + dt if one.blocked else maxf(0.0, one.wait - dt)
	one.clip = "walk" if one.speed > 0.12 else "idle"
	one.side = move_toward(one.side, one.get("goal", one.own), dt * 0.55)
	if one.clip == "idle":
		one.phase = fmod(one.phase + dt / 12.0, 1.0)
		one.wait = maxf(one.wait, 0.01)
		return
	var here := Vector2(one.body.x, one.body.z)
	# They walk after a point that keeps less than a pace ahead, so corners are round.
	while _goal(one, one.s).distance_to(here) < 0.75:
		one.s += 0.15 * one.sense
		if one.s > length(one.line) or one.s < 0.0:
			var next: Dictionary = one.next if one.has("next") else _onward(one)
			one.erase("next")
			if next.line < 0:
				# A dead end: turn round.
				one.sense = -one.sense
				one.s = clampf(one.s, 0.0, length(one.line))
			else:
				one.line = next.line
				one.sense = next.sense
				one.s = 0.0 if next.sense > 0.0 else length(next.line)
			break
	var to := _goal(one, one.s) - here
	if to.length() < 0.02: return
	one.yaw = lerp_angle(one.yaw, atan2(-to.x, -to.y), 1.0 - exp(-6.0 * dt))
	# Nobody walks sideways.
	var go: Vector2 = Vector2(-sin(one.yaw), -cos(one.yaw)) * one.speed * dt * maxf(0.15, Vector2(-sin(one.yaw), -cos(one.yaw)).dot(to.normalized()))
	var next_: Vector2 = here + go
	if not _stands(next_):
		# Back onto the line itself, which was looked at beforehand.
		one.goal = 0.0
		next_ = here.move_toward(point(one.line, clampf(one.s, 0.0, length(one.line))), one.speed * dt)
	var y := _down(next_).y
	one.body = Vector3(next_.x, lerpf(one.body.y, y, 1.0 - exp(-14.0 * dt)), next_.y)
	one.phase = fmod(one.phase + go.length() / maxf(travel.call(one.who), 0.3), 1.0)
	one.at = Transform3D(Basis(Vector3.UP, one.yaw), one.body)


## For the traffic: those who are on a crossing, or below the kerb where the map draws a path over a street and no crossing.
func on_the_road() -> Array:
	var out := []
	for one in people:
		if one.speed > 0.1 and (lines[one.line].kind == "crossing" or ground.kind(one.body.x, one.body.z) == FLUSH): out.append({"at": one.body, "radius": 0.35, "velocity": -one.at.basis.z * one.speed})
	return out
