extends Node3D
## People who cross a road at its crossings: they come along the pavement, press the button, wait, look, walk over and go their way. Only where somebody is near enough to see them.
##
##   crossers.setup([{"id": "pier", "sides": [side, side]}], "res://assets/people/lookout", ["f03", "m04"], floor_)
##       side: {"wait": point at the kerb, "ways": [[wait, corner, ..., where they come from], ...]}
##   crossers.shows = func(id): return [clock.walk(), clock.left()]
##   crossers.cars = func(id): return [[metres from the first side, metres until its nose is there, metres a second], ...]
##   crossers.asked.connect(func(id): clocks[id].call_())
##   crossers.step(delta, camera, busy)                         # every drawn frame. `busy` from 0 at night to 1
##
## Nobody walks before a car that can no longer stop: they wait at the kerb, stop before its lane, or make haste out of it. Where there is no light, `shows` says ["walk", 99.0].

signal asked(id: String)
const Walking := preload("walking.gd")
# From a car's nose, which `cars` gives, to its tail.
const LONG := 4.8
const DEFAULTS := {
	# How near the eye has to be to a crossing for somebody to be there, and from where on nobody sees anybody come or go.
	"near": 170.0, "unseen": 110.0,
	# At one crossing at once, and seconds from one to the next when it is busy.
	"most": 3, "every": 22.0,
	# A car that would have to brake harder than this does not stop, metres a second squared.
	"brakes": 3.0,
	# On a pavement everybody keeps this far from its middle, on their own right (-1: on their left), so that two who meet pass each other.
	"keep": 0.3, "right": 1.0,
}
var profile := {}
var shows := Callable()
var cars := Callable()
## Who else is about, as points: nobody walks into the player.
var others := PackedVector3Array()
var people: Array[Dictionary] = []
var _places := {}
var _folder := ""
var _who: Array = []
var _floor := Callable()
var _spare: Array = []
var _dice := RandomNumberGenerator.new()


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


## Everybody goes at once: after a jump to another place, or on a new day.
func clear() -> void:
	for one in people: _away(one)
	people.clear()
	for id in _places: _places[id].awake = false


## Whoever is walking or standing on the road at that crossing, or about to: [metres from the first side, whether they go away from it].
func on(id: String) -> Array:
	return people.filter(func(one): return one.id == id and one.doing == "cross").map(func(one): return [_across(one), one.side == 0])


## Whether somebody waits there to be let over.
func waits(id: String) -> bool:
	return people.any(func(one): return one.id == id and one.doing == "wait")


## Whether a walker of radius r would walk into one of them. Who is in one already may go away from them.
func blocked(at: Vector3, r: float, before := Vector3.INF) -> bool:
	return people.any(func(one):
		var p: Vector3 = one.body.at()
		var gap := Vector2(p.x - at.x, p.z - at.z).length()
		return absf(p.y - at.y) < 1.5 and gap < r + 0.22 and gap <= Vector2(p.x - before.x, p.z - before.z).length())


## Whether one of them is within a body that long and wide about its middle, a car's.
func under(body: Transform3D, half: Vector2) -> bool:
	return people.any(func(one):
		var p: Vector3 = one.body.at() * body
		return absf(p.x) < half.x + 0.2 and absf(p.z) < half.y + 0.2)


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
	return people.reduce(func(n, one): return n + int(one.id == id), 0)


func _seen(at: Vector3, camera: Camera3D) -> bool:
	return camera.global_position.distance_to(at) < profile.unseen and (camera.is_position_in_frustum(at) or camera.is_position_in_frustum(at + Vector3.UP * 1.7))


func _come(place: Dictionary, camera: Camera3D, begun: bool) -> void:
	var side := _dice.randi() % 2
	var ways: Array = place.sides[side].ways
	var way: Array = ways[_dice.randi() % ways.size()]
	var from: Vector3 = way[-1]
	if not begun and _seen(from, camera): return
	var taken: Array = people.map(func(one): return one.who)
	var free: Array = _who.filter(func(name): return not name in taken)
	if free.is_empty(): return
	var who: String = free[_dice.randi() % free.size()]
	var body: Walking = null
	for old in _spare: if old.name.begins_with(who): body = old
	if body: _spare.erase(body)
	else:
		body = Walking.new()
		body.name = who
		if not body.open(_folder.path_join(who), _dice.randi()) or not body.can_walk():
			body.free()
			return
		body.floor_ = _floor
		body.habits = {"stand": 3, "look": 2, "look2": 1}
		body.visibility_range_end = profile.near + 40.0
	add_child(body)
	# Beside each other and not in each other.
	var used: Array = people.filter(func(one): return one.id == place.id).map(func(one): return one.lane)
	var lanes: Array = [0.0, 0.8, -0.8, 1.3, -1.3].filter(func(lane): return not lane in used)
	var one := {"id": place.id, "who": who, "body": body, "side": side, "lane": lanes[0] if lanes else 0.0, "doing": "come", "delay": 0.0, "brisk": _dice.randf_range(0.95, 1.08)}
	var points := _way(place, side, way, one.lane, true)
	points.reverse()
	# The last step is towards the road, so that they face it.
	var wait := points[-1]
	points[-1] = wait - _over(place, side) * 0.7
	points.append(wait)
	body.pace = one.brisk
	body.position = points[0]
	if not body.go(points):
		_away(one)
		return
	if begun: body.skip(_dice.randf_range(0.3, 1.3) * body.left())
	people.append(one)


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


func _across(one: Dictionary) -> float:
	var place: Dictionary = _places[one.id]
	return (one.body.at() - place.sides[0].wait).dot(_over(place, 0))


func _live(one: Dictionary, dt: float, camera: Camera3D) -> void:
	var body: Walking = one.body
	var place: Dictionary = _places[one.id]
	match one.doing:
		"come":
			if not body.walks() and not one.get("met", false):
				one.doing = "wait"
				one.delay = _dice.randf_range(0.4, 1.5)
				asked.emit(one.id)
		"wait":
			var says: Array = shows.call(one.id) if shows.is_valid() else ["walk", 99.0]
			if says[0] != "walk": one.delay = maxf(one.delay, _late(one))
			else:
				one.delay -= dt
				if one.delay <= 0.0 and not _danger(one, place, 0.0):
					var ways: Array = place.sides[1 - one.side].ways
					var over := PackedVector3Array([body.at()])
					over.append_array(_way(place, 1 - one.side, ways[_dice.randi() % ways.size()], one.lane))
					if body.go(over): one.doing = "cross"
			# Who pressed and was passed over presses again.
			if says[0] == "wait" and _dice.randf() < dt * 0.1: asked.emit(one.id)
		"cross":
			var gone: float = _across(one) if one.side == 0 else place.wide - _across(one)
			if gone > place.wide - 0.2: one.doing = "leave"
			var danger := _danger(one, place, gone)
			if body.walks():
				if danger == 1: body.halt()
				var says: Array = shows.call(one.id) if shows.is_valid() else ["walk", 99.0]
				var short: bool = says[0] == "wait" or (says[0] == "hurry" and says[1] * body.speed() < place.wide - gone)
				body.pace = 1.45 if danger == 2 else (1.25 if short else one.brisk)
			elif danger != 1: body.go(body.rest())
		"leave":
			body.pace = one.brisk
			if not body.walks() and not one.get("met", false) and not _seen(body.position, camera):
				one.doing = "gone"
				_away(one)
				return
	if one.doing != "cross" and others and _met(body):
		if body.walks():
			one.met = true
			body.halt()
	elif one.get("met", false) and not body.walks():
		one.met = false
		body.go(body.rest())
	body.step(dt)


# Somebody stands before them.
func _met(body: Walking) -> bool:
	var here := body.at()
	var ahead := -body.basis.z
	for p in others:
		var to := (p - here) * Vector3(1, 0, 1)
		if to.length() < 1.1 and to.dot(ahead) > 0.2 and absf(to.dot(body.basis.x)) < 0.5 and absf(p.y - here.y) < 1.5: return true
	return false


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
		if lane + 1.4 < gone or car[1] < -LONG - 0.8: continue
		if car[2] < 0.3:
			# It stands. Across the stripes nobody can go through it.
			if car[1] < 0.8 and lane - 1.2 > gone and lane - gone < 2.6: return 1
			continue
		if car[2] * car[2] / (2.0 * maxf(car[1] - 3.0, 0.1)) < profile.brakes: continue
		var begins: float = (lane - 1.6 - gone) / pace
		var ends: float = (lane + 1.4 - gone) / pace
		if (car[1] - 4.0) / car[2] > ends + 0.5 or (car[1] + LONG + 0.8) / car[2] < begins: continue
		if begins > -0.1: return 1
		out = 2
	return out


func _away(one: Dictionary) -> void:
	if one.body.get_parent() == self: remove_child(one.body)
	_spare.append(one.body)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE: for body in _spare: body.free()
