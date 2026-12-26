extends Node3D
## People who cross a road at its crossings: they come along the pavement, press the button, wait, look, walk over and go their way. Only where somebody is near enough to see them.
##
##   crossers.setup([{"id": "pier", "sides": [side, side]}], "res://assets/people/lookout", ["f03", "m04"], floor_)
##       side: {"wait": point at the kerb, "ways": [[wait, corner, ..., where they come from], ...]}
##   crossers.shows = func(id): return [clock.walk(), clock.left()]
##   crossers.cars = func(id): return [[metres from the first side, metres until its nose is there, metres a second], ...]
##       or [metres from the first side, 0, metres a second, its Transform3D with -Z where it drives to, half its breadth and length as Vector2], which holds for any angle
##   crossers.open = func(a, b): return whether one can walk straight from a to b                     # masts and walls: each keeps to their own line beside the way
##   crossers.asked.connect(func(id): clocks[id].call_())
##   crossers.prepare()                                        # while the game loads
##   crossers.step(delta, camera, busy)                         # every drawn frame. `busy` from 0 at night to 1
##
## Nobody walks before a car that can no longer stop: they wait at the kerb, stop before its lane, or make haste out of it. Where there is no light, `shows` says ["walk", 99.0].
## Whoever finds a car standing in their way turns back after a while, whoever finds the player there goes round them, and who waits too long goes home. The other half is for who
## has the cars: ask under() before one moves, stop for on(), and keep the light red as long as on() has somebody (signal_clock.gd, `held`).

signal asked(id: String)
const Walking := preload("walking.gd")
# From a car's nose, which `cars` gives, to its tail.
const LONG := 4.8
const BROAD := 1.0
# Beside each other and not in each other: metres from the middle of a crossing.
const LANES := [0.0, 0.8, -0.8, 1.3, -1.3]
const DEFAULTS := {
	# How near the eye has to be to a crossing for somebody to be there, and from where on nobody sees anybody come or go.
	"near": 170.0, "unseen": 110.0,
	# At one crossing at once, and seconds from one to the next when it is busy.
	"most": 3, "every": 22.0,
	# A car that would have to brake harder than this does not stop, metres a second squared.
	"brakes": 3.0,
	# On a pavement everybody keeps this far from its middle, on their own right (-1: on their left), so that two who meet pass each other.
	"keep": 0.3, "right": 1.0,
	# Seconds before a car that stands in the way, before the player on the road, and at a light that does not come.
	"turns": 2.5, "rounds": 1.0, "waits": 110.0,
	# So long somebody stands at the end of their way who cannot go because one looks at them. Then they come back.
	"lingers": 9.0,
}
var profile := {}
var shows := Callable()
var cars := Callable()
var open := Callable()
## Who else is about, as points: nobody walks into the player.
var others := PackedVector3Array()
var people: Array[Dictionary] = []
var _places := {}
var _folder := ""
var _who: Array = []
var _floor := Callable()
var _spare: Array = []
var _dice := RandomNumberGenerator.new()
# Which of the ways is open to whom, once it has been asked.
var _known := {}


func setup(places: Array, folder: String, who: Array, floor_ := Callable(), more := {}, number := 1) -> void:
	profile = DEFAULTS.merged(more, true)
	_folder = folder
	_who = who
	_floor = floor_
	_dice.seed = hash(number)
	for place in places:
		var a: Vector3 = place.sides[0].wait
		var b: Vector3 = place.sides[1].wait
		_places[place.id] = {"id": place.id, "sides": place.sides, "middle": (a + b) * 0.5, "wide": Vector2(a.x - b.x, a.z - b.z).length(), "next": 0.0, "awake": false}


## Reads everybody and asks for every way, some 25 ms for each of them, which would be seen as a jerk when somebody first comes. After `open` is set.
func prepare() -> void:
	for who in _who:
		var body := _body(who)
		if body: _spare.append(body)
	for id in _places:
		for side in 2: for lane in LANES: for coming in [true, false]: _open(_places[id], side, lane, coming)


## Everybody goes at once: after a jump to another place, or on a new day.
func clear() -> void:
	for one in people: _away(one)
	people.clear()
	for id in _places: _places[id].awake = false


## Whoever is walking or standing on the road at that crossing, or about to: [metres from the first side, whether they go away from it, where that is].
func on(id: String) -> Array:
	return people.filter(func(one): return one.id == id and one.doing == "cross").map(func(one): return [_across(one), one.side == 0, one.body.at()])


## Whether somebody waits there to be let over.
func waits(id: String) -> bool:
	return people.any(func(one): return one.id == id and one.doing == "wait")


## Whether a walker of radius r would walk into one of them. Who is in one already may go away from them.
func blocked(at: Vector3, r: float, before := Vector3.INF) -> bool:
	return people.any(func(one):
		var p: Vector3 = one.body.at()
		var gap := Vector2(p.x - at.x, p.z - at.z).length()
		return absf(p.y - at.y) < 1.5 and gap < r + 0.22 and gap <= Vector2(p.x - before.x, p.z - before.z).length())


## Whether one of them is within a body that long and wide about its middle, a car's. `before` is where the car is now: it may drive off somebody, and not further into them.
func under(body: Transform3D, half: Vector2, before = null) -> bool:
	return people.any(func(one):
		var deep := _deep(one.body.at(), body, half)
		return deep > 0.0 and (before == null or deep > maxf(_deep(one.body.at(), before, half), 0.0) + 0.0001))


static func _deep(at: Vector3, body: Transform3D, half: Vector2) -> float:
	var p := at * body
	return minf(half.x + 0.2 - absf(p.x), half.y + 0.2 - absf(p.z)) if absf(p.y) < 2.0 else -1.0


func step(dt: float, camera: Camera3D, busy := 1.0) -> void:
	var eye := camera.global_position
	for id in _places:
		var place: Dictionary = _places[id]
		var far := eye.distance_to(place.middle)
		if far > profile.near + 30.0 and place.awake:
			place.awake = false
			for one in people: if one.id == id: _away(one)
			people = people.filter(func(one): return one.id != id)
		if far > profile.near or busy <= 0.0: continue
		if not place.awake:
			# Whoever comes by finds a day that has been going on: some wait already, some are on their way.
			place.awake = true
			place.next = _dice.randf() * profile.every
			for i in profile.most - 1:
				if _dice.randf() < 0.7 * busy: _come(place, camera, true)
		place.next -= dt * busy
		if place.next <= 0.0:
			place.next = profile.every * _dice.randf_range(0.5, 1.6)
			if _of(id) < profile.most: _come(place, camera, false)
	for one in people: _live(one, dt, camera)
	people = people.filter(func(one): return one.doing != "gone")


func _of(id: String) -> int:
	return people.reduce(func(n, one): return n + int(one.id == id and not (one.doing == "leave" and one.stood > profile.lingers)), 0)


func _seen(at: Vector3, camera: Camera3D) -> bool:
	return camera.global_position.distance_to(at) < profile.unseen and (camera.is_position_in_frustum(at) or camera.is_position_in_frustum(at + Vector3.UP * 1.7))


func _come(place: Dictionary, camera: Camera3D, begun: bool) -> void:
	var used: Array = people.filter(func(one): return one.id == place.id).map(func(one): return one.lane)
	var side := _dice.randi() % 2
	var found := []
	for lane in LANES:
		if lane in used or _open(place, 1 - side, lane, false).is_empty(): continue
		found = _open(place, side, lane, true).map(func(k): return [lane, k])
		if found: break
	if found.is_empty(): return
	var choice: Array = found[_dice.randi() % found.size()]
	var way: Array = place.sides[side].ways[choice[1]]
	if not begun and _seen(way[-1], camera): return
	var taken: Array = people.map(func(one): return one.who)
	var free: Array = _who.filter(func(name): return not name in taken)
	if free.is_empty(): return
	var who: String = free[_dice.randi() % free.size()]
	var body := _body(who)
	if body == null: return
	add_child(body)
	var one := {"id": place.id, "who": who, "body": body, "side": side, "lane": choice[0], "doing": "come", "delay": 0.0, "stood": 0.0, "brisk": _dice.randf_range(0.95, 1.08)}
	var points := _arrival(place, side, way, one.lane)
	body.pace = one.brisk
	body.position = points[0]
	if not body.go(points):
		_away(one)
		return
	if begun: body.skip(_dice.randf_range(0.3, 1.3) * body.left())
	people.append(one)


func _body(who: String) -> Walking:
	for old in _spare:
		if old.get_meta("who") == who:
			_spare.erase(old)
			return old
	var body := Walking.new()
	body.name = who
	body.set_meta("who", who)
	if not body.open(_folder.path_join(who), _dice.randi()) or not body.can_walk():
		body.free()
		return null
	body.floor_ = _floor
	body.habits = {"stand": 3, "look": 2, "look2": 1}
	body.visibility_range_end = profile.near + 40.0
	return body


## The way over from that side, one metre long.
func _over(place: Dictionary, side: int) -> Vector3:
	return ((place.sides[1 - side].wait - place.sides[side].wait) * Vector3(1, 0, 1)).normalized()


# Everybody keeps their own line beside the middle one. At a kerb that is along it.
func _way(place: Dictionary, side: int, way: Array, lane: float, coming := false) -> PackedVector3Array:
	var aside := _over(place, 0).cross(Vector3.UP) * lane
	var last: Vector3 = ((way[-1] - way[-2]) * Vector3(1, 0, 1)).normalized() * (-1.0 if coming else 1.0)
	var right: Vector3 = last.cross(Vector3.UP) * float(profile.keep) * float(profile.right)
	var out := PackedVector3Array()
	for i in way.size(): out.append(way[i] + (aside if i == 0 else right))
	# Who waits further along turns off there and does not go back.
	return out


func _arrival(place: Dictionary, side: int, way: Array, lane: float) -> PackedVector3Array:
	var points := _way(place, side, way, lane, true)
	points.reverse()
	# The last step is towards the road, so that they face it.
	var wait := points[-1]
	points[-1] = wait - _over(place, side) * 0.7
	points.append(wait)
	return points


# Which of a side's ways somebody can take who keeps to that line, by number: from there to the kerb, or over the road and away.
func _open(place: Dictionary, side: int, lane: float, coming: bool) -> Array:
	var key := [place.id, side, lane, coming]
	if not _known.has(key):
		var ways: Array = place.sides[side].ways
		_known[key] = range(ways.size()).filter(func(k):
			if coming: return _free(_arrival(place, side, ways[k], lane))
			# From over there.
			return _free(PackedVector3Array([_way(place, 1 - side, place.sides[1 - side].ways[0], lane)[0]]) + _way(place, side, ways[k], lane)))
	return _known[key]


func _free(points: PackedVector3Array) -> bool:
	if open.is_valid():
		for i in points.size() - 1: if not open.call(points[i], points[i + 1]): return false
	return true


# Over the road and away on the other side, from where they stand.
func _over_and_on(one: Dictionary, place: Dictionary, first := PackedVector3Array()) -> bool:
	var ways := _open(place, 1 - one.side, one.lane, false)
	if ways.is_empty(): return false
	var points := PackedVector3Array([one.body.at()])
	points.append_array(first)
	one.end = [1 - one.side, ways[_dice.randi() % ways.size()]]
	points.append_array(_way(place, one.end[0], place.sides[one.end[0]].ways[one.end[1]], one.lane))
	return one.body.go(points)


# Back to the side that they came from, which is the one they go to from now on.
func _back(one: Dictionary, place: Dictionary) -> void:
	one.side = 1 - one.side
	var over := _over(place, one.side)
	if _over_and_on(one, place, PackedVector3Array([one.body.at() + over.cross(Vector3.UP) * 0.35 - over * 0.2])): one.stood = 0.0
	else: one.side = 1 - one.side


# Round whoever stands before them on the road, on the side with more room, and on as before.
func _round(one: Dictionary) -> void:
	var body: Walking = one.body
	var here := body.at()
	var ahead := body.ahead()
	var right := ahead.cross(Vector3.UP)
	var side := -1.0 if (_met(body) - here).dot(right) > 0.0 else 1.0
	for k in [side, -side]:
		var points := PackedVector3Array([here, here + ahead * 0.15 + right * k * 0.6, here + ahead + right * k * 0.95, here + ahead * 2.1 + right * k * 0.95])
		points.append_array(body.rest(2.3).slice(1))
		if _free(points) and body.go(points):
			one.stood = 0.0
			return


func _across(one: Dictionary) -> float:
	var place: Dictionary = _places[one.id]
	return (one.body.at() - place.sides[0].wait).dot(_over(place, 0))


func _live(one: Dictionary, dt: float, camera: Camera3D) -> void:
	var body: Walking = one.body
	var place: Dictionary = _places[one.id]
	var says: Array = shows.call(one.id) if shows.is_valid() else ["walk", 99.0]
	var before := _met(body) if one.doing != "wait" else Vector3.INF
	var met := before != Vector3.INF
	one.stood = 0.0 if body.walks() else one.stood + dt
	match one.doing:
		"come":
			if met: _halt(one)
			elif not body.walks() and not _on(one):
				one.doing = "wait"
				one.stood = 0.0
				one.delay = _dice.randf_range(0.4, 1.5)
				asked.emit(one.id)
		"wait":
			if says[0] != "walk": one.delay = maxf(one.delay, _late(one))
			else:
				one.delay -= dt
				if one.delay <= 0.0 and not _danger(one, place, 0.0) and _over_and_on(one, place):
					one.doing = "cross"
					one.stood = 0.0
			if one.doing == "wait":
				# Who pressed and was passed over presses again.
				if says[0] == "wait" and _dice.randf() < dt * 0.1: asked.emit(one.id)
				if one.stood > profile.waits: _home(one, place)
		"cross":
			var gone: float = _across(one) if one.side == 0 else place.wide - _across(one)
			var danger := _danger(one, place, gone)
			if gone > place.wide - 0.2: one.doing = "leave"
			if body.walks():
				if danger == 1 or met: _halt(one)
				var short: bool = says[0] == "wait" or (says[0] == "hurry" and says[1] * body.speed() < place.wide - gone)
				body.pace = 1.45 if danger == 2 else (1.25 if short else one.brisk)
			elif danger != 1 and not met: _on(one)
			elif met and danger != 1 and one.stood > profile.rounds and one.stood < profile.rounds + profile.turns: _round(one)
			elif one.stood > profile.rounds + profile.turns or (not met and one.stood > profile.turns): _back(one, place)
		"leave":
			body.pace = one.brisk
			if met: _halt(one)
			elif not body.walks() and not _on(one):
				if not _seen(body.position, camera):
					one.doing = "gone"
					_away(one)
					return
				if one.stood > profile.lingers: _again(one, place)
	body.step(dt)


func _halt(one: Dictionary) -> void:
	if one.body.walks(): one.halted = true
	one.body.halt()


# On with the way that they were stopped on, if they were.
func _on(one: Dictionary) -> bool:
	return one.has("halted") and one.erase("halted") and one.body.go(one.body.rest())


# They have waited long enough.
func _home(one: Dictionary, place: Dictionary) -> void:
	var ways := _open(place, one.side, one.lane, false)
	if ways.is_empty(): return
	one.end = [one.side, ways[_dice.randi() % ways.size()]]
	var points := _way(place, one.side, place.sides[one.side].ways[one.end[1]], one.lane)
	points[0] = one.body.at()
	if one.body.go(points): one.doing = "leave"


func _again(one: Dictionary, place: Dictionary) -> void:
	var used: Array = people.filter(func(other): return other.id == one.id and other != one).map(func(other): return other.lane)
	for lane in [one.lane] + LANES:
		if lane in used or not one.end[1] in _open(place, one.end[0], lane, true) or _open(place, 1 - one.end[0], lane, false).is_empty(): continue
		var points := _arrival(place, one.end[0], place.sides[one.end[0]].ways[one.end[1]], lane)
		points[0] = one.body.at()
		if not one.body.go(points): continue
		one.lane = lane
		one.side = one.end[0]
		one.stood = 0.0
		one.doing = "come"
		return


# Where somebody stands before them, or INF.
func _met(body: Walking) -> Vector3:
	var here := body.at()
	var ahead := body.ahead()
	for p in others:
		var to := (p - here) * Vector3(1, 0, 1)
		if to.length() < 1.1 and to.dot(ahead) > 0.2 and absf(to.dot(ahead.cross(Vector3.UP))) < 0.5 and absf(p.y - here.y) < 1.5: return p
	return Vector3.INF


# Nobody sets out in the same instant as the sign changes, and nobody like the next one.
func _late(one: Dictionary) -> float:
	return 0.4 + 0.25 * absf(one.lane)


# 1 to stand still before a car that will not stop, 2 to make haste out of its lane, 0 to go on.
func _danger(one: Dictionary, place: Dictionary, gone: float) -> int:
	if not cars.is_valid(): return 0
	var pace: float = one.body.speed() * one.body.pace
	var out := 0
	for car in cars.call(one.id):
		var lane: float = car[0] if one.side == 0 else place.wide - car[0]
		var nose: float = car[1]
		var tail := LONG
		if car.size() > 4:
			# To where this one crosses its lane, for not every road is crossed at a right angle.
			tail = car[4].y * 2.0
			nose = (one.body.at() + _over(place, one.side) * (lane - gone) - car[3].origin).dot(-car[3].basis.z) - car[4].y
		if car[2] < 0.3:
			# It stands. Nobody can go through it, and nobody sets out towards it either.
			if car.size() > 4:
				if _through(one, place, gone, car[3], car[4]): return 1
				continue
			var ahead: float = lane - BROAD - gone
			if nose < 1.7 and nose > -tail - 1.7 and ahead > 0.0 and (gone < 0.5 or ahead < 1.6): return 1
			continue
		if lane + BROAD + 0.4 < gone or nose < -tail - 0.8: continue
		if car[2] * car[2] / (2.0 * maxf(nose - 3.0, 0.1)) < profile.brakes: continue
		var begins: float = (lane - BROAD - 0.6 - gone) / pace
		var ends: float = (lane + BROAD + 0.4 - gone) / pace
		if (nose - 4.0) / car[2] > ends + 0.5 or (nose + tail + 0.8) / car[2] < begins: continue
		if begins > -0.1: return 1
		out = 2
	return out


# Whether their way leads into a body that stands there: all of it while they are at the kerb, and the next steps later.
func _through(one: Dictionary, place: Dictionary, gone: float, body: Transform3D, half: Vector2) -> bool:
	var here: Vector3 = one.body.at()
	var points: PackedVector3Array = PackedVector3Array([here, here + _over(place, one.side) * place.wide]) if gone < 0.5 else one.body.rest()
	var left := 99.0 if gone < 0.5 else 1.8
	var now := _deep(here, body, half)
	for i in points.size() - 1:
		var long: float = points[i].distance_to(points[i + 1])
		for k in ceili(minf(long, left) / 0.25) + 1:
			var deep := _deep(points[i].move_toward(points[i + 1], minf(k * 0.25, left)), body, half)
			if deep > -0.1 and deep > now + 0.01: return true
		left -= long
		if left <= 0.0: break
	return false


func _away(one: Dictionary) -> void:
	if one.body.get_parent() == self: remove_child(one.body)
	_spare.append(one.body)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE: for body in _spare: body.free()
