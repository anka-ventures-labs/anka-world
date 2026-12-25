extends RefCounted
## Cars parked along the streets of a town: the same ones at every visit, worked out where somebody comes near.
##
##   var parked := Parked.new()
##   parked.setup(town.network(), town.footing, 7, {"residential": 0.35, "service": 0.2}, [{"length": 4.5, "width": 1.85, "share": 1.0, "model": "van"}])
##   parked.follow(camera.position)         # when it returns true, `cars` has changed: [{"id", "lane", "kind", "at": Transform3D, "pick": 0..1}]
##
## They stand half on the pavement, clear of whoever drives in the lane, and away from corners, trees and doors in `clear`. With `on_road` they keep
## all wheels on the road beside the kerb, and none stands where the road is too narrow for that.
##
## Cars that a rule or a list has set beside a road go through make_way(), so that a bus reaches its stop past them as well.

const Underfoot := preload("../underfoot.gd")
# From the middle of a lane to the side of whoever parks beside it: half of a car that drives there, and a hand.
const MOST_CAR := 1.17
const Contact := preload("../vehicles/contact.gd")
const REACH := 260.0
const CELL := 64.0
## Places at the kerb that are looked at in one frame.
const SPOTS := 6

var net
var ground
var cars: Array[Dictionary] = []
var share := {}
var kinds: Array = []
## Metres between the side of a car that drives in the middle of its lane and that of a parked one.
var room := 0.45
var on_road := false
## Where they stand, by kind of street: shares of "road", with all wheels on it along the kerb, "half", with their middle over the kerb, and "up", wholly on the pavement. {"residential": {"road": 0.5, "half": 0.35, "up": 0.15}}.
## They stand on the road only beside lanes that say how much of it is for them: Network.give_way(). Kinds of street without an entry stay as above. Two-wheelers stand on the pavement there.
var ways := {}
## How wide a vehicle still comes past whoever parks here, wherever one as wide could drive before: a bus. Whoever is in its way stands further back, or is not there. 0 for nobody.
var passes := 2.5
## How many of those who park here are in now, 0 to 1, for an hour of the day. Each car has its own patience, so the same ones come and go, and none does before
## one's eyes if `unseen` can say so.
var full := 1.0
var unseen := func(_at: Vector3) -> bool: return true
var _in := {}
# Those that the traffic has not been told of.
var _told := []
## Points that nothing may cover, such as trees, with a radius.
var clear: Array = []
## How likely the kerb changes from taken to free, or back, with each place. With less there are long full rows and long gaps, with 0.6 two or three cars and a gap. The share of the kerb stays.
var mixed := 0.22
## Metres from the ends of a lane that stay free.
var corner := 9.0
var _seed := 1
var _rows := {}
var _near := {}
var _at := Vector3.INF
var _things := {}
var _total := 0.0
var _lanes := {}
var _left: Array = []
# The lane that is being worked out.
var _half := {}
var _new := false


func setup(network, footing, seed_: int, share_: Dictionary, sorts: Array) -> void:
	net = network
	ground = footing
	share = share_
	kinds = sorts
	_seed = seed_
	_total = 0.0
	for k in kinds: _total += k.get("share", 1.0)
	for id in net.lanes.size():
		if net.is_turn(id) or share.get(net.lanes[id].get("kind", ""), 0.0) <= 0.0 or net.length(id) < corner * 2.0 + 6.0: continue
		for s in range(0, int(net.length(id)), 32):
			var p: Vector3 = net.point(id, s)
			var cell := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
			if not _near.has(cell): _near[cell] = {}
			_near[cell][id] = true
	for q in clear:
		var cell := Vector2i(floori(q[0].x / 8.0), floori(q[0].z / 8.0))
		if not _things.has(cell): _things[cell] = []
		_things[cell].append(q)


## Call it every frame. Lanes that nobody has looked at yet are worked out two at a time, so that no frame waits for a whole quarter. With
## `at_once` they all are, behind a curtain.
func follow(eye: Vector3, at_once := false) -> bool:
	if _at.distance_to(eye) >= 24.0 or at_once:
		_at = eye
		_lanes.clear()
		var n := ceili(REACH / CELL)
		var middle := Vector2i(floori(eye.x / CELL), floori(eye.z / CELL))
		for i in range(-n, n + 1):
			for j in range(-n, n + 1): _lanes.merge(_near.get(middle + Vector2i(i, j), {}))
		_left = _lanes.keys().filter(func(id): return not _rows.has(id))
		_new = true
	if not _new: return false
	if at_once:
		for id in _left: row(id)
		_left.clear()
	# A long lane has room for seventy, and each is held against walls, trees and other lanes: 20 ms in one frame.
	var spots := SPOTS
	while _left and spots > 0:
		if _half.is_empty(): _half = _begin(_left[-1])
		spots -= _go_on(_half, spots)
		if not _half.done: continue
		_rows[_half.id] = _half.out
		_half = {}
		_left.pop_back()
	if _left: return false
	_new = false
	cars.clear()
	for id in _lanes:
		for car in _rows[id]:
			if car.at.origin.distance_to(eye) < REACH and stays(car.id, car.at.origin): cars.append(car)
	return true


## What traffic.gd's stand() wants to know: those that were worked out since the last time. The kerb is theirs while they are away as well.
func news() -> Array:
	var out := _told
	_told = []
	return out


## Whether that one is here now.
func stays(id: String, at: Vector3) -> bool:
	# A list, because two words that differ in their last letter alone have nearly the same number, and a whole row left at once.
	var here := absi(hash([id])) % 1009 / 1009.0 < full
	if _in.has(id) and _in[id] != here and not unseen.call(at): return _in[id]
	_in[id] = here
	return here


## Those along one lane.
func row(id: int) -> Array:
	if _rows.has(id): return _rows[id]
	var it: Dictionary = _begin(id) if _half.is_empty() or _half.id != id else _half
	_go_on(it, 1 << 30)
	_rows[id] = it.out
	return it.out


# A lane by its street, where it begins and where it goes, and not by its number: a town that is built anew numbers its lanes anew, and every car had stood elsewhere after one more street.
func _place(id: int) -> int:
	var p: Vector3 = net.point(id, 0.0)
	var way: Vector3 = net.way(id, 0.0)
	return hash([net.lanes[id].get("name", ""), roundi(p.x / 4.0), roundi(p.z / 4.0), roundi(atan2(way.x, way.z) / PI * 4.0)])


func _begin(id: int) -> Dictionary:
	var random := RandomNumberGenerator.new()
	var place := _place(id)
	random.seed = hash([_seed, place])
	var it := {"id": id, "place": place, "out": [], "random": random, "done": false}
	it.s = corner + random.randf() * 4.0
	# Cars stand in groups: near a door that people go to, and none for a while after.
	it.here = random.randf() < share[net.lanes[id].kind]
	return it


# So many places more along that lane. Returns how many it looked at.
func _go_on(it: Dictionary, spots: int) -> int:
	var id: int = it.id
	var out: Array = it.out
	var random: RandomNumberGenerator = it.random
	var full: float = share[net.lanes[id].kind]
	var right: float = 1.0 if net.side == "right" else -1.0
	var s: float = it.s
	var here: bool = it.here
	var looked := 0
	var lane: Dictionary = net.lanes[id]
	var how: Dictionary = ways.get(lane.kind, {})
	# An alley too narrow for them keeps to the rule that needs no strip.
	if how.get("road", 0.0) > 0.0 and not lane.has("strip"): how = {}
	# On a road with cars along one side nobody parks on the other.
	if how and lane.get("strip", -1.0) == 0.0: s = INF
	while s < net.length(id) - corner:
		if looked >= spots:
			it.s = s
			it.here = here
			return looked
		if random.randf() < mixed: here = random.randf() < full
		var pick := random.randf() * _total
		var kind: Dictionary = kinds[-1]
		for k in kinds:
			pick -= k.get("share", 1.0)
			if pick < 0.0:
				kind = k
				break
		var step: float = kind.length + random.randf_range(0.7, 1.8)
		if here and s + kind.length < net.length(id) - corner:
			looked += 1
			var middle: float = s + kind.length * 0.5
			var way: Vector3 = net.way(id, middle)
			var off: float = 0.95 + room + kind.width * 0.5 + random.randf_range(0.0, 0.12)
			var side: Vector3 = way.cross(Vector3.UP) * right
			var fits := true
			var stands := ""
			if how: stands = "up" if kind.get("two_wheels", false) else _stand(how, random.randf())
			if stands:
				var kerb := _kerb(net.point(id, middle), side)
				off = kerb + (-0.12 - kind.width * 0.5 if stands == "road" else 0.12 + kind.width * 0.5 if stands == "up" else 0.0)
				fits = kerb > 0.0 and off - kind.width * 0.5 > MOST_CAR
			elif on_road:
				var kerb := _kerb(net.point(id, middle), side)
				fits = kerb - 0.12 - kind.width > 0.95 + room * 0.5
				off = kerb - 0.12 - kind.width * 0.5
			var p: Vector3 = net.point(id, middle) + side * off
			var flat := Transform3D(Basis.looking_at(way).rotated(Vector3.UP, random.randf_range(-0.02, 0.02)), Vector3(p.x, 0, p.z))
			if fits and passes > 0.0:
				# With all wheels on the road there is nowhere to go back to.
				flat = make_way(net, ground, flat, Vector2(kind.width, kind.length) * 0.5, passes, 0.02 if on_road or stands == "road" else 0.6)
				fits = flat.origin.is_finite()
			# Round a bend its nose or tail may reach over the middle of its own lane.
			if fits:
				var y: float = ground.floor_height_at(flat.origin)
				fits = not net.passing({"pose": Transform3D(flat.basis, Vector3(flat.origin.x, 0.0 if is_nan(y) else y, flat.origin.z)), "half": Vector2(kind.width, kind.length) * 0.5}, MOST_CAR - 0.05 if stands else 0.95).has(id)
			if fits and _free(flat, Vector2(kind.width, kind.length) * 0.5, id) and not _touches(flat, kind, out):
				var at: Transform3D = Underfoot.stand(ground, flat, kind)
				var dice := random.randf()
				# A kerb that runs in under one wheel, as at a corner.
				if not (on_road or stands in ["road", "up"]) or absf(at.basis.x.y) < 0.035:
					out.append({"id": "%d/%d" % [it.place, out.size()], "lane": id, "kind": kind, "flat": flat, "at": at, "pick": dice})
					_told.append({"pose": at, "half": Vector2(kind.width, kind.length) * 0.5})
		s += step
	it.done = true
	return maxi(looked, 1)


static func _stand(how: Dictionary, dice: float) -> String:
	var all := 0.0
	for share_ in how.values(): all += share_
	for name in ["road", "half", "up"]:
		dice -= how.get(name, 0.0) / maxf(all, 1e-6)
		if dice <= 0.0: return name
	return "up"


## Where a car that stands at `at`, half as wide and long as `half`, leaves room in every lane beside it for somebody `wide` metres wide: there, or up to `most` metres back from the lane that it
## reaches into. Only lanes that take one that wide with nobody parked count. An origin of INF if there is no such place, or something else is there.
static func make_way(on, footing, at: Transform3D, half: Vector2, wide := 2.5, most := 1.0) -> Transform3D:
	var none := Transform3D(at.basis, Vector3.INF)
	var there := at
	for i in 5:
		var lack := 0.0
		var by := -1
		# Asked for on the ground: from anywhere else a lane may be one on a bridge.
		var y: float = footing.floor_height_at(there.origin)
		var near: Dictionary = on.passing({"pose": Transform3D(there.basis, Vector3(there.origin.x, there.origin.y if is_nan(y) else y, there.origin.z)), "half": half}, wide * 0.5 + 0.2)
		for id: int in near:
			# What network.gd's takes() asks for, and a finger more.
			var short: float = (wide + 0.3) * 0.5 + 0.01 - near[id]
			if short > lack and on.takes(id, wide, "bus", true):
				lack = short
				by = id
		if by < 0: return there if there == at or footing.body_clear(there, half) else none
		var middle: Vector3 = on.point(by, on.project(by, there.origin).s)
		var out := Vector3(there.origin.x - middle.x, 0, there.origin.z - middle.z)
		if out.length() < 0.05: return none
		there.origin += out.normalized() * (lack + 0.005)
		if there.origin.distance_to(at.origin) > most: return none
	return none


# Metres from the middle of the lane to the kerb, or 0 where there is none.
func _kerb(from: Vector3, side: Vector3) -> float:
	var level: float = ground.floor_height_at(from)
	for i in range(8, 60):
		var y: float = ground.floor_height_at(from + side * i * 0.1)
		if is_nan(y) or y > level + 0.07: return i * 0.1
	return 0.0


# Round a bend the next one may reach into the last.
func _touches(at: Transform3D, kind: Dictionary, row_: Array) -> bool:
	return not row_.is_empty() and Contact.overlap(at, row_[-1].flat, Vector2(kind.width, kind.length) * 0.5, Vector2(row_[-1].kind.width, row_[-1].kind.length) * 0.5).depth > 0.0


func _free(at: Transform3D, half: Vector2, id: int) -> bool:
	if not ground.body_clear(at, half + Vector2(0.15, 0.2)): return false
	var cell := Vector2i(floori(at.origin.x / 8.0), floori(at.origin.z / 8.0))
	var back := at.affine_inverse()
	for i in range(-1, 2):
		for j in range(-1, 2):
			for q in _things.get(cell + Vector2i(i, j), []):
				var p: Vector3 = back * Vector3(q[0].x, at.origin.y, q[0].z)
				if absf(p.x) < half.x + q[1] and absf(p.z) < half.y + q[1]: return false
	# All of it is nearer to its own lane than to any other. So no two streets put a car in one place, in whatever order they are asked, and it
	# stands in nobody else's lane.
	for x in [-1, 1]:
		for z in [-1, 0, 1]:
			var on: Dictionary = net.nearest(at * Vector3(half.x * x, 0, half.y * z), Vector3.ZERO, 8.0)
			if on.is_empty() or on.lane != id: return false
	return true
