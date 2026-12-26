extends RefCounted
## Everything that drives in a town. Vehicles follow lanes and each other, give way at junctions, obey lights and stop for
## whoever stands in the road. Narrow ones find their way past wide ones. Draws nothing: read `pose(vehicle)`, and hide a
## vehicle while it is `away`, on its way from one edge of the town to another.
##
##   var traffic := Traffic.new()
##   traffic.setup(town.network(), 7)
##   traffic.fill(40, [{"length": 4.5, "width": 1.85}, {"length": 1.9, "width": 0.7, "share": 3.0}])
##   traffic.step(dt, [{"at": walker.body, "radius": 0.4}])
##
## A vehicle that is shoved rolls aside, waits a moment and finds its own way back into a lane.

signal turned_up(vehicle: Dictionary)
## It cannot get back into a lane by itself, or has no lane that leads where it wants to go.
signal lost(vehicle: Dictionary)

const Network := preload("network.gd")
const Contact := preload("../vehicles/contact.gd")
const WayBack := preload("../vehicles/way_back.gd")
const Underfoot := preload("../underfoot.gd")
# What a kind may say, and what it is otherwise. `free` is how far it moves sideways within its lane.
const KIND := {"length": 4.5, "width": 1.85, "axles": 2.8, "pull": 1.8, "brake": 2.4, "pace": 1.0, "gap": 1.6, "headway": 1.3, "share": 1.0, "narrow": 1.0}
const HARD := 7.0
const GREEN := 14.0
const AMBER := 3.5
const PATIENCE := 8.0
# Metres from a turn to the tail of whoever has left it, and of whoever has to stop right behind it.
const CLEAR := 3.0
const OUT := 1.5
# How far ahead a way is decided, in metres.
const SIGHT := 60.0
# Seconds a shoved vehicle stands before it drives on, and how often it looks for a way back.
const REST := 1.3
# Seconds before it thinks of another way, and before it leaves the town if nobody looks.
const BALKS := 25.0
const WEARY := 90.0
const TRIES := 4
# Metres from the eye past which somebody is moved on in every third step only, and glides between.
const CALM := 60.0
const NOWHERE := [INF, -1, -1, 0.0, 0.0, 0.0, Vector3.ZERO, 0, Transform3D.IDENTITY]

var net: Network
## Where somebody looks from: streets/fleet.gd says so. INF, and all are moved on in each step.
var eye := Vector3.INF
## How often somebody was moved on, for a test.
var moves := 0
var vehicles: Array[Dictionary] = []
var clock := 0.0
var _frame := 0
## Whether nobody would see something appear there.
var unseen := func(_at: Vector3) -> bool: return true
## What is solid, for vehicles that have left their lane: footing.gd, or whatever answers to WHEELS in underfoot.gd. Without any nothing is.
var ground:
	set(on):
		ground = on
		Underfoot.check(on, Underfoot.WHEELS)
var _random := RandomNumberGenerator.new()
var _on := {}
var _held := {}
# For each sort of vehicle that was ever asked about { kind, ways }: how many good ways on there are from each lane, 0 where it may not go or gets stuck.
var _alive := {}
# The lanes that come in at the edge of the map.
var _doors := PackedInt32Array()
## How often all lanes of the town were looked through for one sort of vehicle, for a test: once each, not again whenever somebody parks.
var searches := 0
var _leading := {}
var _bodies := []
## How often a pose was worked out, for a test.
var poses := 0
var _count := 0
var _thinks := false


func setup(network: Network, seed_ := 1) -> void:
	net = network
	_random.seed = seed_
	for v in vehicles: _let_go(v)
	vehicles.clear()
	_held.clear()
	_alive.clear()
	_doors.clear()
	_leading.clear()
	_on.clear()
	_bodies.clear()
	_count = 0
	_frame = 0
	clock = 0.0


## What never moves and reaches into a lane, such as cars parked beside it: { pose, half } each. Whoever finds no room beside it does not go there any more
## and looks for another way, so a car right in the lane closes it. Before anybody drives if possible: whoever is in such a lane by then is taken away.
## With `more` they come to those that stand already, as when somebody comes into another street of the town.
func stand(bodies: Array, more := false) -> void:
	# The first ones of all come to nobody, which is the same.
	more = more or not net.narrowed
	var less: Dictionary = net.narrow(bodies, more)
	if more and _alive:
		# Most of them stand beside lanes and shut none. Where one does, only that lane and those that lead nowhere else change: a town has thousands.
		var shut := false
		for sort in _alive:
			var known: Dictionary = _alive[sort]
			for id: int in less:
				if known.ways[id] == 0 or net.takes(id, known.kind.width, known.kind.as): continue
				known.ways = _close(known.ways, [id])
				shut = true
		if not shut: return
	else:
		# Now, while a town is made ready, and not in the frame in which somebody first asks.
		for sort in _alive: _alive[sort].ways = _ways(_alive[sort].kind)
	_leading.clear()
	_index()
	for v in vehicles.duplicate():
		if v.away or v.loose: continue
		if ([v.lane] + Array(v.tail) + Array(v.plan)).all(func(id): return net.takes(id, v.kind.width, v.kind.as)): continue
		# The player's car is one of them while it drives by itself. It has to find another way.
		if v.has("to"): _let_go(v)
		else: send_off(v)
	vehicles = vehicles.filter(func(v): return not v.has("gone"))
	_index()


## The same vehicles in the streets of the next place on a long road (onward/road.gd), whose zero lies elsewhere: everything moves by `by`. Whoever drives goes on in the lane that lies where
## its own was, a hand's breadth beside it perhaps, which it eases out, and whoever is in a junction goes on through it with the way that it was let into. Whoever has no lane there coasts and
## looks for one, or is away if nobody sees it. One with a place to go to, `to`, is for its driver to tell where that is now.
func carry_over(network: Network, by: Vector3) -> void:
	var old := net
	var kept := {}
	for v in vehicles:
		if not v.away and not v.loose:
			# Along the lane and not as it lies on the ground, so that a slope does not matter.
			kept[v.id] = {"pose": flat(pose(v)), "way": net.way(v.lane, v.s), "plan": v.plan, "tail": v.tail, "holds": v.holds}
	net = network
	_held.clear()
	_alive.clear()
	_doors.clear()
	_leading.clear()
	_on.clear()
	_bodies.clear()
	for v in vehicles: v.erase("stood")
	var twins := {}
	for v in vehicles:
		v.merge({"holds": PackedInt32Array(), "plan": PackedInt32Array(), "tail": PackedInt32Array(), "route": PackedInt32Array(), "stop": INF, "lead": {"gap": 0.0, "v": 0.0}}, true)
		if v.loose:
			v.loose.pose.origin += by
			v.loose.merge({"back": null, "lane": -1, "held": 0.0}, true)
			continue
		if v.away: continue
		var was: Transform3D = kept[v.id].pose
		was.origin += by
		var lane := -1
		var s := 0.0
		if old.is_turn(v.lane):
			lane = _twin(old, v.lane, by, twins)
			if lane >= 0: s = v.s / old.length(v.lane) * net.length(lane)
		else:
			var at := was.origin
			if ground: at = Underfoot.set_down(ground, at)
			var on := net.nearest(at, kept[v.id].way, 8.0)
			if not on.is_empty() and Vector2(net.point(on.lane, on.s).x - at.x, net.point(on.lane, on.s).z - at.z).length() < 3.0:
				lane = on.lane
				s = on.s
		if lane < 0 or not fits(lane, v.kind):
			if v.has("to") or not unseen.call(was.origin):
				var pace: float = v.v
				_set_loose(v, was)
				v.loose.velocity = kept[v.id].way * pace
				continue
			v.away = true
			v.v = 0.0
			continue
		v.lane = lane
		v.s = s
		# Its way as far as it had decided on one, through the same turns.
		var last := lane
		for id in kept[v.id].plan:
			var next: int = _twin(old, id, by, twins) if old.is_turn(id) else net.lanes[last].next[0] if net.is_turn(last) else -1
			if next < 0 or not net.lanes[last].next.has(next): break
			v.plan.append(next)
			last = next
		choose(v)
		# What it still stands on behind.
		var rear: Vector3 = was.origin + was.basis.z * v.kind.length * 0.5
		var behind: float = v.s - v.kind.length * 0.5 - CLEAR
		last = lane
		while behind < 0.0 and v.tail.size() < 6:
			var best := -1
			var near := INF
			var turn := _twin(old, kept[v.id].tail[v.tail.size()], by, twins) if v.tail.size() < kept[v.id].tail.size() else -1
			if turn >= 0 and net.lanes[turn].next.has(last): best = turn
			for id in net.lanes.size():
				if best == turn and turn >= 0: break
				if not net.lanes[id].next.has(last): continue
				var away: float = net.project(id, rear).away
				if away < near:
					near = away
					best = id
			if best < 0: break
			v.tail.append(best)
			behind += net.length(best)
			last = best
		# And what it was let into.
		for id in kept[v.id].holds:
			var there := _twin(old, id, by, twins)
			if there < 0 or v.holds.has(there) or not (there == v.lane or v.plan.has(there) or v.tail.has(there)): continue
			v.holds.append(there)
			if not _held.has(there): _held[there] = []
			_held[there].append(v)
		var off := was.origin - flat(pose(v)).origin
		off.y = 0.0
		if off.length() < 3.0: v.ease += off
	_index()


# The turn that lies where another network has this one, or -1.
func _twin(old: Network, id: int, by: Vector3, known: Dictionary) -> int:
	if known.has(id): return known[id]
	known[id] = -1
	if not old.is_turn(id): return -1
	var from := old.point(id, 0.0) + by
	var to := old.point(id, old.length(id)) + by
	var near := 2.0
	for i in net.about(from, near):
		if not net.is_turn(i): continue
		var a := net.point(i, 0.0) - from
		var b := net.point(i, net.length(i)) - to
		var away := maxf(Vector2(a.x, a.z).length(), Vector2(b.x, b.z).length())
		if away < near:
			near = away
			known[id] = i
	return known[id]


static func kind(said: Dictionary) -> Dictionary:
	var k := KIND.merged(said, true)
	if not k.has("as"): k.as = "motorcycle" if k.width <= k.narrow else "car"
	return k


## Whether that lane takes it and does not lead into a dead end for good. A kind with `roads`, such as ["tertiary"], keeps to those.
func fits(id: int, k: Dictionary) -> bool:
	var sort := "%s %.2f %s" % [k.as, k.width, k.get("roads", "")]
	if not _alive.has(sort): _alive[sort] = {"kind": k, "ways": _ways(k)}
	return _alive[sort].ways[id] > 0


func _ways(k: Dictionary) -> PackedInt32Array:
	searches += 1
	var ways := PackedInt32Array()
	ways.resize(net.lanes.size())
	var may := PackedByteArray()
	may.resize(net.lanes.size())
	var roads: Array = k.get("roads", [])
	for i in net.lanes.size():
		if net.takes(i, k.width, k.as) and (roads.is_empty() or roads.has(net.lanes[i].get("kind", ""))): may[i] = 1
	var stuck := []
	for i in net.lanes.size():
		if not may[i]: continue
		var row: Dictionary = net.lanes[i]
		# Out of the map there is always a way.
		var n := 1 if row.get("leave", false) else 0
		for next in row.next: n += may[next]
		ways[i] = maxi(n, 1)
		if n == 0: stuck.append(i)
	return _close(ways, stuck)


# Those lanes are shut, and with them all that lead nowhere else.
func _close(ways: PackedInt32Array, shut: Array) -> PackedInt32Array:
	while not shut.is_empty():
		var id: int = shut.pop_back()
		if ways[id] == 0: continue
		ways[id] = 0
		for b in net.before(id):
			if ways[b] == 0: continue
			ways[b] -= 1
			if ways[b] == 0:
				ways[b] = 1
				shut.append(b)
	return ways


## Puts one on a lane, or returns nothing if there is no room or that lane does not take it.
func add(said: Dictionary, lane: int, s: float, route := PackedInt32Array()) -> Dictionary:
	var k := kind(said)
	if not fits(lane, k): return {}
	var v := {"kind": k, "lane": lane, "s": s, "v": net.pace(lane, s) * 0.6, "side": 0.0, "goal": 0.0, "wait": 0.0, "plan": PackedInt32Array(), "holds": PackedInt32Array(),
		"route": route, "stop": INF, "blink": 0, "tail": PackedInt32Array(), "brake": false, "drift": 0.0, "lead": {"gap": 0.0, "v": 0.0}, "push": 0.0, "unseen": 0.0, "away": false, "twist": 0.0, "ease": Vector3.ZERO, "loose": {}, "late": 0.0, "id": _count}
	_index()
	if not _room(v, lane, s): return {}
	choose(v)
	_count += 1
	vehicles.append(v)
	return v


## One that stands anywhere, and drives to its lane first.
## With `to`, a lane, and a place on it in metres it looks for lanes that lead there and stops there.
func add_loose(said: Dictionary, at: Transform3D, speed := 0.0, to := -1, metres := 0.0) -> Dictionary:
	var v := {"kind": kind(said), "lane": 0, "s": 0.0, "v": speed, "side": 0.0, "goal": 0.0, "wait": 0.0, "plan": PackedInt32Array(), "holds": PackedInt32Array(),
		"route": PackedInt32Array(), "stop": INF, "blink": 0, "tail": PackedInt32Array(), "brake": false, "drift": 0.0, "lead": {"gap": INF, "v": 0.0}, "push": 0.0, "unseen": 0.0, "away": false, "twist": 0.0, "ease": Vector3.ZERO, "loose": {}, "late": 0.0, "id": _count}
	if to >= 0: v.merge({"to": to, "to_s": metres})
	_count += 1
	_set_loose(v, at)
	v.loose.rest = REST
	vehicles.append(v)
	return v


func remove(v: Dictionary) -> void:
	_let_go(v)
	for i in vehicles.size():
		if is_same(vehicles[i], v):
			vehicles.remove_at(i)
			return


# It is no longer part of the traffic, whoever still holds it.
func _let_go(v: Dictionary) -> void:
	for id in v.holds.duplicate(): _release(v, id)
	v.gone = true
	# What thinks about its way back asks about the vehicle itself, and neither would ever be freed.
	if v.loose: v.loose.back = null


func fill(count: int, kinds: Array) -> int:
	var total := 0.0
	for k in kinds: total += kind(k).share
	var roads := range(net.lanes.size()).filter(func(id): return not net.is_turn(id) and net.length(id) > 8.0)
	if roads.is_empty(): return 0
	var metres := 0.0
	for id in roads: metres += net.length(id)
	var before := vehicles.size()
	for i in count:
		var pick := _random.randf() * total
		var said: Dictionary = kinds[-1]
		for k in kinds:
			pick -= kind(k).share
			if pick < 0.0:
				said = k
				break
		for go in 20:
			var where := _random.randf() * metres
			for id in roads:
				where -= net.length(id)
				if where < 0.0:
					if fits(id, kind(said)): _index(); add(said, id, clampf(-where, 1.0, net.length(id) - 1.0))
					break
			if vehicles.size() > before + i: break
	_index()
	return vehicles.size() - before


func _index() -> void:
	_on.clear()
	for v in vehicles:
		if v.away or v.loose: continue
		for id in [v.lane] + Array(v.tail):
			if not _on.has(id): _on[id] = []
			_on[id].append(v)


func _room(v: Dictionary, lane: int, s: float) -> bool:
	return not _on.get(lane, []).any(func(o): return not is_same(o, v) and _beside(o, v.side, v.kind.width) and absf(_s_on(o, lane) - s) < (o.kind.length + v.kind.length) * 0.5 + 2.0)


# Where a vehicle is on a lane that it has left with its front only: beyond the end.
func _s_on(v: Dictionary, lane: int) -> float:
	if v.lane == lane: return v.s
	var s: float = v.s
	for id in v.tail:
		s += net.length(id)
		if id == lane: return s
	return INF


# How far off the middle of a lane it can ride.
func _play(v: Dictionary, id: int) -> float:
	return maxf((minf(net.lanes[id].width, net.lanes[id].get("beside", INF)) - v.kind.width) * 0.5 - 0.15, 0.0)


static func _beside(o: Dictionary, side: float, width: float) -> bool:
	return absf(o.side - side) < (o.kind.width + width) * 0.5 + 0.25


## Decides on lanes and turns to come, enough of them to know where the next stretch to stand on is.
func choose(v: Dictionary) -> void:
	var metres := 0.0
	for id in v.plan: metres += net.length(id)
	while metres < SIGHT or (v.plan.size() < 24 and _onward_needed(v)):
		var last: int = v.plan[-1] if not v.plan.is_empty() else v.lane
		var n := _onward(v, last)
		if n < 0: break
		v.plan.append(n)
		metres += net.length(n)
	var turn: String = net.lanes[v.plan[0]].get("turn", "") if not v.plan.is_empty() else ""
	if net.is_turn(v.lane): turn = net.lanes[v.lane].turn
	v.blink = -1 if turn == "left" else 1 if turn == "right" else 0


## Whether paths cross in a turn. Where a street only changes width there is nothing to wait for.
func contested(id: int) -> bool:
	return net.is_turn(id) and (not net.lanes[id].cross.is_empty() or net.lanes[id].phase >= 0)


# The contested turns before the next place to stand, and where in the plan that place begins, or -1. Between two
# junctions close together there is none.
func _standing(v: Dictionary) -> Array:
	var asks := PackedInt32Array()
	var from := 0
	var metres := 0.0
	for i in v.plan.size():
		var id: int = v.plan[i]
		if contested(id):
			if not v.holds.has(id): asks.append(id)
			from = i + 1
			metres = 0.0
		else: metres += net.length(id)
		if not asks.is_empty() and (metres > v.kind.length + v.kind.gap + 1.0 or (net.lanes[id].get("leave", false) and net.lanes[id].next.is_empty())): return [asks, from]
	return [asks, -1]


func _onward_needed(v: Dictionary) -> bool:
	var found := _standing(v)
	return found[1] < 0 and not found[0].is_empty()


func _onward(v: Dictionary, last: int) -> int:
	if net.is_turn(last): return net.lanes[last].next[0]
	var i: int = v.route.find(last)
	if i >= 0: return v.route[i + 1] if i + 1 < v.route.size() else -1
	var ways := []
	var total := 0.0
	for n in net.lanes[last].next:
		var turn: Dictionary = net.lanes[n]
		# Not into an alley that it does not fit, nor round and back while there is another way.
		if not fits(n, v.kind): continue
		# Nobody circles in a car park.
		var weight: float = {"straight": 3.0, "round": 0.01}.get(turn.turn, 1.0) * (0.001 if v.plan.has(n) or v.plan.has(turn.next[0]) or v.tail.has(turn.next[0]) else 1.0)
		ways.append([n, weight])
		total += weight
	var pick := _random.randf() * total
	for w in ways:
		pick -= w[1]
		if pick <= 0.0: return w[0]
	return ways[-1][0] if not ways.is_empty() else -1


## Whether a turn with lights may be entered now.
func green(id: int) -> bool:
	return green_before(id, 0.0)


## The same some seconds ago.
func green_before(id: int, seconds: float) -> bool:
	var phase: int = int(net.lanes[id].get("phase", -1))
	if phase < 0: return true
	var t := fposmod(clock - seconds + int(net.lanes[id].junction) * 5.0, 2.0 * (GREEN + AMBER)) - phase * (GREEN + AMBER)
	return t >= 0.0 and t < GREEN


# May v go into the turn ahead? It asks for the whole way to the next place where it can stand, and holds
# that until its tail is out. So nobody ever stops in the middle of a junction.
func _grant(v: Dictionary, room: float) -> bool:
	var found := _standing(v)
	var asks: PackedInt32Array = found[0]
	if asks.is_empty(): return true
	if _hooked(v): return false
	if found[1] < 0:
		# Nothing but junctions as far as it can see. It takes them one by one.
		asks.resize(1)
		found[1] = v.plan.find(asks[0]) + 1
	# There must be room behind the last one over there, and behind those who are on their way to it.
	var free := INF
	var metres := 0.0
	for id in v.plan.slice(found[1]):
		for o in _on.get(id, []):
			if o.lane == id and o.v < 2.0 and not is_same(o, v) and _beside(o, 0.0 if v.kind.width > v.kind.narrow else v.side, v.kind.width): free = minf(free, metres + o.s - o.kind.length * 0.5)
		metres += net.length(id)
		if free < INF or metres > 40.0: break
	if _room_left(v, v.plan.slice(found[1]), free) < v.kind.length + v.kind.gap - 0.1: return false
	var before := 0.0
	for id in asks:
		if not _free(v, id, room + before): return false
		before += net.length(id) + net.length(net.lanes[id].next[0])
	for id in asks:
		if not _held.has(id): _held[id] = []
		_held[id].append(v)
		v.holds.append(id)
	return true


# Metres to stand on in the lanes behind a junction, once everybody has arrived who is there or was let in before, from
# whatever side. `free` is what the last one that stands there leaves.
func _room_left(v: Dictionary, lanes: Array, free: float) -> float:
	var there := []
	var metres := 0.0
	var ends := false
	for id in lanes:
		if contested(id):
			ends = true
			break
		there.append(id)
		metres += net.length(id)
		# Beyond a fork each goes its own way, and one that cannot get on over there still stands here.
		if metres > v.kind.length + v.kind.gap + 1.0 and net.lanes[id].next.size() > 1 and not net.is_turn(id):
			ends = true
			break
	if there.is_empty(): return INF
	# Out of town nobody queues. Where the plan ends for want of sight, there is room enough.
	if not ends: metres = INF
	var side: float = 0.0 if v.kind.width > v.kind.narrow else v.side
	var beyond := {}
	for o in vehicles:
		if is_same(o, v) or o.away or o.loose or not _beside(o, side, v.kind.width): continue
		var needs: float = o.kind.length + o.kind.gap
		if ends and not there.has(o.lane) and Array(o.tail).any(func(id): return there.has(id)): beyond[o.lane] = maxf(beyond.get(o.lane, 0.0), needs - _to_line(o))
		if there.has(o.lane):
			metres -= needs
			if o.v >= 2.0: free -= needs
		elif Array(o.holds).any(func(id): return there.has(net.lanes[id].next[0])):
			metres -= needs
			free -= needs
	# Whoever has left with its front only, and must stop before its tail is out as well.
	for id in beyond: metres -= maxf(beyond[id], 0.0)
	return minf(metres, free)


# Metres from the start of its lane to where it has to stop next.
func _to_line(v: Dictionary) -> float:
	var metres := net.length(v.lane)
	for id in v.plan:
		if contested(id): return INF if v.holds.has(id) else metres
		metres += net.length(id)
	return INF


func _free(v: Dictionary, id: int, room: float) -> bool:
	if not green(id): return false
	var turn: Dictionary = net.lanes[id]
	for c in turn.cross:
		for o in _held.get(c, []):
			if not is_same(o, v): return false
	var arrive: float = room / maxf(v.v, 2.0)
	var mine: float = turn.rank + floorf(v.wait / PATIENCE)
	for c in turn.cross:
		if not green(c): continue
		var other: Dictionary = net.lanes[c]
		# From the same lane whoever is in front goes first.
		if other.from == turn.from: continue
		for o in _on.get(int(other.from), []):
			if o.lane != int(other.from) or o.plan.is_empty() or o.plan[0] != c or is_same(o, v): continue
			var left: float = net.length(o.lane) - o.s - o.kind.length * 0.5
			# Whoever stands and waits lets the moving ones pass, by rank and then by patience.
			var due: float = left / maxf(o.v, 0.5)
			var theirs: float = other.rank + floorf(o.wait / PATIENCE)
			if theirs > mine and o.v > 0.5 and due < arrive + 3.0 + net.length(id) / 4.0: return false
	return true


# Beside it is somebody whose way crosses its own, as a rider beside a lorry that turns. The narrow one goes first.
func _hooked(v: Dictionary) -> bool:
	for o in _on.get(v.lane, []):
		if is_same(o, v) or o.lane != v.lane or absf(o.s - v.s) > (o.kind.length + v.kind.length) * 0.5 + 1.5 or not _crossing(v, o): continue
		if o.kind.width < v.kind.width or (o.kind.width == v.kind.width and o.s > v.s): return true
	return false


# Two side by side on one lane, whose ways cross at the end of it.
func _crossing(v: Dictionary, o: Dictionary) -> bool:
	if v.plan.is_empty() or o.plan.is_empty() or o.plan[0] == v.plan[0]: return false
	return (_order(o.plan[0]) - _order(v.plan[0])) * (o.side - v.side) < 0.0


# From the leftmost way to the rightmost.
func _order(id: int) -> int:
	return {"left": -1, "right": 1, "round": -2 if net.side == "right" else 2}.get(net.lanes[id].get("turn", ""), 0)


static func _follow(v: Dictionary, want: float, gap: float, lead: float) -> float:
	# The intelligent driver model of Treiber, Hennecke and Helbing (2000).
	var k: Dictionary = v.kind
	var keep: float = k.gap + maxf(0.0, v.v * k.headway + v.v * (v.v - lead) / (2.0 * sqrt(k.pull * k.brake)))
	return k.pull * (1.0 - pow(v.v / maxf(want, 0.1), 4.0) - pow(keep / maxf(gap, 0.05), 2.0))


# { gap, v }: what is ahead at one side of the lane, along the way that v will take.
func _ahead(v: Dictionary, side: float, far: float) -> Dictionary:
	var best := {"gap": INF, "v": 0.0}
	var before: float = -v.s
	for hop in v.plan.size() + 1:
		var id: int = v.plan[hop - 1] if hop else v.lane
		for o in _on.get(id, []):
			if is_same(o, v): continue
			# There may be room side by side here and none where the street gets narrower.
			var mine := side
			var theirs: float = o.side
			for n in [id, v.plan[0] if hop == 0 and before + net.length(id) < 12.0 and not v.plan.is_empty() else id]:
				mine = clampf(mine, -_play(v, n), _play(v, n))
				theirs = clampf(theirs, -_play(o, n), _play(o, n))
			# Nor past somebody who has begun to turn across.
			var turns: bool = hop == 0 and o.lane == v.lane and o.s + o.kind.length * 0.5 > net.length(id) and _crossing(v, o)
			if not turns and absf(mine - theirs) >= (o.kind.width + v.kind.width) * 0.5 + 0.25: continue
			var d: float = before + _s_on(o, id) + o.v * o.late
			# Two at one spot, as at a merge: the lower number goes first.
			if d < 0.0 or (d == 0.0 and o.id > v.id): continue
			var gap: float = d - (o.kind.length + v.kind.length) * 0.5
			if gap < best.gap: best = {"gap": gap, "v": o.v}
		# Who has just taken another turn from the same lane is still in front for a while.
		for sister in net.forks[id]:
			for o in _on.get(sister, []):
				if is_same(o, v): continue
				# At whatever side it is: the two ways cross where they part.
				var rear: float = _s_on(o, sister) + o.v * o.late - o.kind.length * 0.5
				var lies: float = before + rear + o.kind.length * 0.5
				if rear < net.forks[id][sister] + 0.5 and (lies > 0.0 or (lies == 0.0 and o.id < v.id)):
					var gap: float = before + rear - v.kind.length * 0.5
					if gap < best.gap: best = {"gap": gap, "v": o.v}
		before += net.length(id)
		if before > far: break
	return best


func step(dt: float, others := []) -> void:
	dt = minf(dt, 0.1)
	if dt <= 0.0: return
	clock += dt
	_frame += 1
	_index()
	_thinks = false
	_bodies = others.filter(func(o): return o.has("pose"))
	# Whoever drives sees a long body as three round ones. Out of their lanes, vehicles are such bodies too.
	var seen := others.filter(func(o): return not o.has("pose"))
	for o in _bodies: seen.append_array(_round(o.pose, o.half, o.get("velocity", Vector3.ZERO)))
	for v in vehicles:
		if v.loose and not v.away: seen.append_array(_round(v.loose.pose, _half(v), v.loose.velocity))
	for v in vehicles:
		if v.loose and not v.away:
			_stray(v, dt)
			continue
		v.late += dt
		if v.get("calm", false) and (_frame + v.id) % 3: continue
		var late: float = v.late
		v.late = 0.0
		_drive(v, late, seen)
		if v.away: continue
		moves += 1
		if eye == Vector3.INF: v.calm = false
		else:
			var at := net.point(v.lane, v.s)
			v.calm = not v.has("to") and Vector2(at.x - eye.x, at.z - eye.z).length_squared() > CALM * CALM


static func _half(v: Dictionary) -> Vector2:
	return Vector2(v.kind.width, v.kind.length) * 0.5


static func _round(at: Transform3D, half: Vector2, velocity: Vector3) -> Array:
	return [-1, 0, 1].map(func(i): return {"at": at.origin + at.basis.z * i * (half.y - half.x), "radius": half.x, "velocity": velocity})


# How hard to pull or to brake, from everything it sees.
func _judge(v: Dictionary, dt: float, others: Array) -> float:
	var k: Dictionary = v.kind
	var left: float = net.length(v.lane) - v.s
	var far: float = v.v * 3.5 + 18.0
	var want: float = net.pace(v.lane, v.s) * k.pace
	v.lead = _ahead(v, v.side, far)
	var lead: Dictionary = v.lead
	var push := _follow(v, want, lead.gap, lead.v)
	if v.stop < INF: push = minf(push, _follow(v, want, maxf(v.stop - v.s, 0.0) + k.gap, 0.0))
	# Slow down in time for the bends to come.
	var to := left
	for id in v.plan:
		# A turn a kilometre ahead slows nobody down yet.
		if to > far: break
		var pace: float = net.pace(id, 0.0) * k.pace
		if v.v > pace: push = minf(push, -(v.v * v.v - pace * pace) / (2.0 * maxf(to, 1.0)))
		to += net.length(id)
	var ends := left
	var may := true
	for id in v.plan:
		if contested(id):
			# The light may have changed since it was let in, or somebody has come up beside it.
			if v.holds.has(id) and (not green(id) or (id == v.plan[0] and _hooked(v))) and ends - k.length * 0.5 > v.v * v.v / (2.0 * k.brake): _release(v, id)
			if not v.holds.has(id):
				may = false
				break
		ends += net.length(id)
	if not may:
		var line: float = ends - k.length * 0.5
		if line < v.v * v.v / (2.0 * k.brake) + v.v * 0.6 + 4.0:
			if not _grant(v, maxf(line, 0.0)):
				push = minf(push, _follow(v, want, maxf(line, 0.0) + k.gap * 0.6, 0.0))
				if v.v < 0.3:
					v.wait += dt
					# There is no way on, so perhaps another one will do.
					v.balked = v.get("balked", 0.0) + dt
					if v.balked > BALKS and v.route.is_empty() and ends == left: _elsewhere(v)
	elif not _leaves(v): push = minf(push, _follow(v, want, maxf(ends - k.length * 0.5, 0.0), 0.0))
	var here := net.point(v.lane, v.s)
	var path := PackedVector3Array()
	for o in others:
		# Whoever calls may not know how high the ground is.
		var x: float = here.x - o.at.x
		var z: float = here.z - o.at.z
		if x * x + z * z > (far + 4.0) * (far + 4.0): continue
		# Its way is the same for all whom it might meet there.
		if path.is_empty(): path = _path(v, far)
		var gap := _reach(v, o, path)
		if gap < INF: push = minf(push, _follow(v, want, gap, maxf(o.get("velocity", Vector3.ZERO).dot(net.way(v.lane, v.s)), 0.0)))
	return maxf(push, -HARD)


func _drive(v: Dictionary, dt: float, others: Array) -> void:
	if v.away:
		_again(v)
		return
	var k: Dictionary = v.kind
	# Nobody decides sixty times a second: close to somebody thirty times, in free flow fifteen, standing still ten.
	v.unseen += dt
	var looks: bool = (_frame + v.id) % (6 if v.v < 0.1 or v.get("calm", false) else 2 if v.lead.gap < 8.0 else 4) == 0
	if looks:
		v.push = _judge(v, v.unseen, others)
		v.unseen = 0.0
	var push: float = v.push
	var lead: Dictionary = v.lead
	var want: float = net.pace(v.lane, v.s) * k.pace
	# Still half beside its lane.
	if k.width > k.narrow and absf(v.side) > 0.4 and v.v > 3.0: push = minf(push, -1.0)
	v.brake = push < -0.6 or v.v < 0.1
	v.still = v.get("still", 0.0) + dt if v.v < 0.1 else 0.0
	v.bold = 5.0 if v.still > 5.0 else maxf(v.get("bold", 0.0) - dt, 0.0)
	if v.v > 1.0: v.balked = 0.0
	if v.still > WEARY and v.route.is_empty() and v.stop == INF and not v.has("to"):
		_again(v)
		if v.away: return
	v.v = maxf(v.v + push * dt, 0.0)
	if v.v > 0.5 and not net.is_turn(v.lane): v.wait = maxf(v.wait - dt * 4.0, 0.0)
	_filter(v, lead, want, dt, looks)
	var went: float = v.v * dt
	# Whatever the formula says, nobody goes through anybody.
	if lead.gap < INF:
		went = minf(went, maxf(lead.gap - 0.15, 0.0))
		lead.gap -= went
	v.s += went
	v.twist *= exp(-went * 0.35)
	v.ease = v.ease.move_toward(Vector3.ZERO, minf(1.5, v.v * 0.5) * dt)
	while v.s > net.length(v.lane):
		if v.plan.is_empty() or (contested(v.plan[0]) and not v.holds.has(v.plan[0])):
			if v.plan.is_empty() and _leaves(v): _again(v, true)
			else:
				v.s = net.length(v.lane)
				v.v = 0.0
			return
		v.s -= net.length(v.lane)
		v.tail.insert(0, v.lane)
		v.lane = v.plan[0]
		v.plan.remove_at(0)
		if v.get("to", -1) == v.lane: v.stop = v.to_s
		choose(v)
	# The tail is off the lanes behind once it is past them, and clear of a turn a little later.
	var behind: float = v.s - k.length * 0.5
	for i in v.tail.size():
		if behind > (CLEAR if v.v > 0.1 else OUT):
			for id in v.tail.slice(i): _release(v, id)
			v.tail.resize(i)
			break
		behind += net.length(v.tail[i])


# Takes another turn than the one it waited for.
func _elsewhere(v: Dictionary) -> void:
	v.balked = 0.0
	var was: int = v.plan[0]
	var others: Array = Array(net.lanes[v.lane].next).filter(func(id): return id != was and fits(id, v.kind))
	if others.is_empty(): return
	for id in v.holds.duplicate():
		if v.plan.has(id): _release(v, id)
	v.plan = PackedInt32Array([others[_random.randi() % others.size()]])
	choose(v)


func _release(v: Dictionary, id: int) -> void:
	var i: int = v.holds.find(id)
	if i < 0: return
	v.holds.remove_at(i)
	_held[id] = _held[id].filter(func(o): return not is_same(o, v))


func _leaves(v: Dictionary) -> bool:
	var last: int = v.plan[-1] if not v.plan.is_empty() else v.lane
	return v.route.is_empty() and not net.is_turn(last) and net.lanes[last].leave and net.lanes[last].next.is_empty()


# Out at one edge of the town, and in at another where there is room and nobody looks. At the very end of the map it leaves in any
# case, `out`, or a whole town would wait behind it.
func _again(v: Dictionary, out := false) -> void:
	if not v.away:
		if not out and not unseen.call(pose(v).origin): return
		if v.loose: v.loose.back = null
		v.away = true
		v.v = 0.0
	for id in v.holds.duplicate(): _release(v, id)
	v.tail = PackedInt32Array()
	if _doors.is_empty():
		for id in net.lanes.size():
			if net.lanes[id].get("enter", false): _doors.append(id)
	var doors := Array(_doors).filter(func(id): return net.length(id) > v.kind.length + 3.0 and fits(id, v.kind))
	if doors.is_empty(): return
	v.side = 0.0
	var id: int = doors[_random.randi() % doors.size()]
	if not _room(v, id, v.kind.length * 0.5) or not unseen.call(net.point(id, 0.0)): return
	var way := net.way(id, 0.0)
	# Nor onto a car that is not in the traffic, such as the player's, parked there.
	if not _none_there(v, flat(Transform3D(Basis.looking_at(way), net.point(id, v.kind.length * 0.5))), _half(v) + Vector2(0.2, 1.5)): return
	v.merge({"loose": {}, "twist": 0.0, "ease": Vector3.ZERO, "lane": id, "s": v.kind.length * 0.5, "v": net.pace(id, v.kind.length * 0.5) * 0.5, "side": 0.0, "goal": 0.0, "wait": 0.0, "plan": PackedInt32Array(), "lead": {"gap": 0.0, "v": 0.0}, "away": false}, true)
	choose(v)
	if not _on.has(id): _on[id] = []
	_on[id].append(v)
	turned_up.emit(v)


# A narrow one goes round a slower one within the lane.
func _filter(v: Dictionary, lead: Dictionary, want: float, dt: float, looks: bool) -> void:
	var k: Dictionary = v.kind
	var before: float = v.side
	if k.width <= k.narrow:
		var free := _play(v, v.lane)
		if looks and lead.gap < v.v * 2.0 + 6.0 and lead.v < want - 0.8 and absf(v.goal - v.side) < 0.05:
			var best: float = lead.gap + 3.0
			for i in 5:
				var side := lerpf(-free, free, i / 4.0)
				if absf(side - v.side) < 0.2 or not _clear_beside(v, side): continue
				var gap: float = _ahead(v, side, 40.0).gap
				if gap > best:
					best = gap
					v.goal = side
		v.goal = clampf(v.goal, -free, free)
		if v.side == v.goal: pass
		elif _clear_beside(v, v.goal): v.side = move_toward(v.side, v.goal, minf(0.9, v.v * 0.25) * dt)
		else: v.goal = v.side
	elif v.side != 0.0: v.side = move_toward(v.side, 0.0, minf(1.2, v.v * 0.3) * dt)
	v.drift = lerpf(v.drift, (v.side - before) / maxf(v.v * dt, 0.02) if v.v > 0.3 else 0.0, minf(dt * 6.0, 1.0))


func _clear_beside(v: Dictionary, side: float) -> bool:
	var low := minf(side, v.side)
	var high := maxf(side, v.side)
	for id in [v.lane] + Array(v.tail):
		for o in _on.get(id, []):
			if is_same(o, v): continue
			var reach: float = (o.kind.width + v.kind.width) * 0.5 + 0.2
			if o.side < low - reach or o.side > high + reach: continue
			if _beside(o, v.side, v.kind.width) and _s_on(o, id) > _s_on(v, id): continue
			if absf(_s_on(o, id) - _s_on(v, id)) < (o.kind.length + v.kind.length) * 0.5 + 0.6: return false
	return true


# Metres to somebody in the way, or INF.
func _reach(v: Dictionary, o: Dictionary, path: PackedVector3Array) -> float:
	# Whoever stands at the kerb and does not come is passed after a while, slowly and with less room.
	var wide: float = v.kind.width * 0.5 + o.get("radius", 0.4) + (0.15 if v.get("bold", 0.0) > 0.0 else 0.75)
	var velocity: Vector3 = o.get("velocity", Vector3.ZERO)
	var pace: float = maxf(v.v, 1.0)
	var at: Vector3 = o.at
	for d in path.size():
		# Where they are going counts as well.
		var off := path[d] - at - velocity * minf(d / pace, 1.5)
		if off.x * off.x + off.z * off.z < wide * wide: return maxf(d - v.kind.length * 0.5 - o.get("radius", 0.4) - 0.5, 0.0)
	return INF


# Its way ahead, a point for each metre.
func _path(v: Dictionary, far: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	var id: int = v.lane
	var s: float = v.s
	var next := 0
	for d in ceili(far):
		while next < v.plan.size() and s > net.length(id):
			s -= net.length(id)
			id = v.plan[next]
			next += 1
		out.append(net.beside(id, s, v.side))
		s += 1.0
	return out


## A point on the way of a vehicle, some metres ahead of its middle or behind it.
func along(v: Dictionary, metres: float) -> Vector3:
	var id: int = v.lane
	var s: float = v.s + metres
	for b in v.tail:
		if s >= 0.0: break
		id = b
		s += net.length(b)
	for ahead in v.plan:
		if s <= net.length(id): break
		s -= net.length(id)
		id = ahead
	return net.beside(id, s, v.side)


## Where it stands and which way it faces, both axles on its lane.
func pose(v: Dictionary) -> Transform3D:
	if v.loose: return Underfoot.stand(ground, v.loose.pose, v.kind) if ground else v.loose.pose
	# Asked for four times a frame, by whoever draws it, passes it and walks past it. Many stand.
	var next: int = v.plan[0] if not v.plan.is_empty() else -1
	var was: Array = v.get("stood", NOWHERE)
	if was[0] == v.s and was[1] == v.lane and was[2] == next and was[3] == v.side and was[4] == v.drift and was[5] == v.twist and was[6] == v.ease and was[7] == v.tail.size(): return was[8] if v.late == 0.0 or v.v == 0.0 else _glides(was[8], v)
	poses += 1
	var half: float = v.kind.axles * 0.5
	var on: int = v.lane
	var whole: bool = v.s >= half and v.s + half <= net.length(on)
	var front := net.beside(on, v.s + half, v.side) if whole else along(v, half)
	var back := net.beside(on, v.s - half, v.side) if whole else along(v, -half)
	var way := front - back
	if way.length() < 0.01: way = net.way(v.lane, v.s)
	way = way.normalized()
	way = (way + way.cross(Vector3.UP) * clampf(v.drift, -0.3, 0.3)).normalized()
	var out := Transform3D(Basis.looking_at(way).rotated(Vector3.UP, v.twist), (front + back) * 0.5 + v.ease)
	v.stood = [v.s, v.lane, next, v.side, v.drift, v.twist, v.ease, v.tail.size(), out]
	return out if v.late == 0.0 or v.v == 0.0 else _glides(out, v)


static func _glides(at: Transform3D, v: Dictionary) -> Transform3D:
	at.origin -= at.basis.z * (v.v * v.late)
	return at


static func flat(at: Transform3D) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, atan2(at.basis.z.x, at.basis.z.z)), Vector3(at.origin.x, 0, at.origin.z))


## Puts it out of sight at once, behind a dark screen for instance. It turns up again elsewhere.
func send_off(v: Dictionary) -> void:
	for id in v.holds.duplicate(): _release(v, id)
	v.away = true


## The vehicles that this body would touch.
func touched(at: Transform3D, half: Vector2, except := {}) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for v in vehicles:
		if v.away or is_same(v, except): continue
		var there := pose(v)
		if Vector2(there.origin.x - at.origin.x, there.origin.z - at.origin.z).length() > half.length() + _half(v).length(): continue
		if Contact.overlap(at, flat(there), half, _half(v)).depth > 0.0: found.append(v)
	return found


## Something that cannot be stopped comes along `way` and wants this place. The vehicle goes aside or on ahead, with whatever
## is in its own way. False if it is pinned. `blow` comes from Contact.impact.
func shove(v: Dictionary, by: Transform3D, half: Vector2, way: Vector3, pace: float, blow := {}, depth := 0, first := []) -> bool:
	if depth == 0: first = [by, half]
	var mine := _half(v)
	var room := Contact.push_aside(by, way, pace, flat(pose(v)), half, func(p):
		return _solid_free(p, mine) and (depth == 0 or Contact.overlap(p, first[0], mine, first[1]).depth <= 0.0), mine)
	if room.is_empty(): return false
	for o in touched(room.pose, mine, v):
		if depth == 3 or not shove(o, room.pose, mine, room.velocity.normalized(), pace * 0.6, {}, depth + 1, first): return false
	_set_loose(v, room.pose)
	v.loose.velocity = room.velocity
	v.loose.spin = room.spin
	if blow:
		v.loose.velocity = blow.velocity if blow.get("exact", false) else room.velocity * 0.4 + blow.velocity
		if absf(blow.spin) > absf(room.spin): v.loose.spin = blow.spin
	return true


func _solid_free(p: Transform3D, half: Vector2) -> bool:
	return ground == null or ground.body_clear(p, half)


func _set_loose(v: Dictionary, at: Transform3D) -> void:
	for id in v.holds.duplicate(): _release(v, id)
	v.merge({"tail": PackedInt32Array(), "plan": PackedInt32Array(), "side": 0.0, "goal": 0.0, "drift": 0.0, "twist": 0.0, "ease": Vector3.ZERO, "blink": 2, "brake": true,
		"loose": {"pose": flat(at), "velocity": Vector3.ZERO, "spin": 0.0, "rest": 0.0, "back": null, "tries": 0, "held": 0.0, "lane": -1}}, true)


# Out of its lane: rolling, standing, thinking, and on its way back.
func _stray(v: Dictionary, dt: float) -> void:
	var out: Dictionary = v.loose
	var half := _half(v)
	if out.velocity.length() > 0.05:
		if out.velocity.length() > 0.5:
			# What it rolls into is pushed along in turn, but never the one that began it.
			var next := Transform3D(out.pose.basis, out.pose.origin + out.velocity * dt)
			for o in touched(next, half, v): shove(o, next, half, out.velocity.normalized(), out.velocity.length() * 0.8, {}, 2, [_bodies[0].pose, _bodies[0].half] if _bodies else [next, half])
		out.pose = Contact.coast(out.pose, out, dt, func(p): return _solid_free(p, half) and _none_there(v, p, half))
		out.rest = 0.0
		out.back = null
		v.v = 0.0
		return
	out.velocity = Vector3.ZERO
	out.rest += dt
	# `wait`: seconds more, for a wreck. It is over once.
	if out.rest < REST + out.get("wait", 0.0): return
	if out.get("wait", 0.0) > 0.0: out.wait = 0.0
	if out.back == null:
		if _thinks: return
		out.lane = _lane_for(v)
		if out.lane < 0:
			_give_up(v)
			return
		var on := net.project(out.lane, _on_lane(out))
		var low: float = minf(half.y, net.length(out.lane) * 0.5)
		var goal := clampf(on.s + 2.0, low, net.length(out.lane) - low)
		out.back = WayBack.new()
		out.back.start(out.pose, flat(Transform3D(Basis.looking_at(net.way(out.lane, goal)), net.point(out.lane, goal))), 0.6 + 0.3 * out.tries,
			func(p): return _solid_free(p, half), func(p): return not _none_there(v, p, half))
	var back: WayBack = out.back
	if not back.ready:
		# One at a time, or a pile-up would cost a frame.
		if not _thinks: back.think(8)
		_thinks = true
		return
	if back.plan.is_empty():
		var there := net.project(out.lane, _on_lane(out))
		var yaw := angle_difference(atan2(-net.way(out.lane, there.s).x, -net.way(out.lane, there.s).z), out.pose.basis.get_euler().y)
		if there.away < 1.8 and absf(yaw) < 0.4 and _leads(v, out.lane, there.s): _rejoin(v, there, yaw)
		else: _once_more(v)
		return
	var now := back.drive(out.pose, v.v, dt)
	if not _solid_free(now.pose, half) or not _none_there(v, now.pose, half):
		v.v = 0.0
		out.held += dt
		if out.held > 1.5: _once_more(v)
		return
	out.held = 0.0
	out.pose = now.pose
	v.v = now.speed
	v.curve = now.curve


func _once_more(v: Dictionary) -> void:
	v.loose.tries += 1
	v.loose.held = 0.0
	v.loose.back = null
	v.v = 0.0
	# Whoever is in the way may have left a little later.
	v.loose.rest = REST - 0.5 * v.loose.tries
	if v.loose.tries >= TRIES: _give_up(v)


func _give_up(v: Dictionary) -> void:
	v.loose.tries = 0
	v.loose.rest = -4.0
	lost.emit(v)
	if not v.has("to") and unseen.call(v.loose.pose.origin): _again(v)


func _rejoin(v: Dictionary, there: Dictionary, yaw: float) -> void:
	var id: int = v.loose.lane
	var was: Vector3 = v.loose.pose.origin
	v.merge({"loose": {}, "lane": id, "s": there.s, "side": there.off, "twist": yaw, "wait": 0.0, "lead": {"gap": 0.0, "v": 0.0}}, true)
	if v.has("to"):
		v.route = net.route(id, v.to, v.kind.width, v.kind.as)
		v.stop = v.to_s if id == v.to else INF
	choose(v)
	_index()
	# It may still be a little short of the lane's beginning, or both axles do not lie on it yet.
	v.ease = was - flat(pose(v)).origin


func _on_lane(out: Dictionary) -> Vector3:
	var p: Vector3 = out.pose.origin
	return Underfoot.set_down(ground, p) if ground else p


func _none_there(v: Dictionary, p: Transform3D, half: Vector2) -> bool:
	return not _bodies.any(func(o): return Contact.overlap(p, flat(o.pose), half, o.half).depth > 0.0) and touched(p, half, v).is_empty()


# The lane to go back to: near, going its way, and leading to where it wants.
func _lane_for(v: Dictionary) -> int:
	var here := _on_lane(v.loose)
	var way: Vector3 = -v.loose.pose.basis.z
	var found := []
	for id in net.about(here, 24.0):
		if net.is_turn(id) or not fits(id, v.kind): continue
		var on := net.project(id, here)
		if on.away > 24.0: continue
		if _leads(v, id, on.s): found.append([on.away + 5.0 * (1.0 - way.dot(net.way(id, on.s))), id])
	found.sort()
	# The best one twice, then others.
	return found[maxi(0, v.loose.tries - 1) % found.size()][1] if found else -1


# Whether it can get from there to where it wants. Past the place on the same lane it cannot.
func _leads(v: Dictionary, id: int, s: float) -> bool:
	if not v.has("to"): return true
	if id == v.to: return s < v.to_s + 1.0
	var ask := "%d %s %.2f" % [v.to, v.kind.as, v.kind.width]
	if not _leading.has(ask):
		# A handful of goals are asked for again and again.
		if _leading.size() > 48: _leading.clear()
		_leading[ask] = net.leading(v.to, v.kind.width, v.kind.as)
	return _leading[ask].has(id)
