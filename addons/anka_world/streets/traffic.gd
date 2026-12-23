extends RefCounted
## Everything that drives in a town. Vehicles follow lanes and each other, give way at junctions, obey lights and stop for
## whoever stands in the road. Narrow ones find their way past wide ones. Draws nothing: read `pose(vehicle)`, and hide a
## vehicle while it is `away`, on its way from one edge of the town to another.
##
##   var traffic := Traffic.new()
##   traffic.setup(town.network(), 7)
##   traffic.fill(40, [{"length": 4.5, "width": 1.85}, {"length": 1.9, "width": 0.7, "share": 3.0}])
##   traffic.step(dt, [{"at": walker.body, "radius": 0.4}])

signal turned_up(vehicle: Dictionary)

const Network := preload("network.gd")
# What a kind may say, and what it is otherwise. `free` is how far it moves sideways within its lane.
const KIND := {"length": 4.5, "width": 1.85, "axles": 2.8, "pull": 1.8, "brake": 2.4, "pace": 1.0, "gap": 1.6, "headway": 1.3, "share": 1.0, "narrow": 1.0}
const HARD := 7.0
const GREEN := 14.0
const AMBER := 3.5
const PATIENCE := 8.0
const CLEAR := 3.0
# How far ahead a way is decided, in metres.
const SIGHT := 60.0

var net: Network
var vehicles: Array[Dictionary] = []
var clock := 0.0
var _frame := 0
## Whether nobody would see something appear there.
var unseen := func(_at: Vector3) -> bool: return true
var _random := RandomNumberGenerator.new()
var _on := {}
var _held := {}
var _alive := {}


func setup(network: Network, seed_ := 1) -> void:
	net = network
	_random.seed = seed_
	vehicles.clear()
	_held.clear()
	_alive.clear()
	clock = 0.0


static func kind(said: Dictionary) -> Dictionary:
	return KIND.merged(said, true)


## Whether that lane is wide enough and does not lead into a dead end for good.
func fits(id: int, k: Dictionary) -> bool:
	if not _alive.has(k.width):
		var good := {}
		for i in net.lanes.size():
			if net.lanes[i].clear >= k.width + 0.3: good[i] = true
		var fewer := true
		while fewer:
			fewer = false
			for i in good.keys():
				if net.lanes[i].get("leave", false) or Array(net.lanes[i].next).any(func(n): return good.has(n)): continue
				good.erase(i)
				fewer = true
		_alive[k.width] = good
	return _alive[k.width].has(id)


## Puts one on a lane, or returns nothing if there is no room.
func add(said: Dictionary, lane: int, s: float, route := PackedInt32Array()) -> Dictionary:
	var k := kind(said)
	var v := {"kind": k, "lane": lane, "s": s, "v": net.lanes[lane].speed * 0.6, "side": 0.0, "goal": 0.0, "wait": 0.0, "plan": PackedInt32Array(), "holds": PackedInt32Array(),
		"route": route, "stop": INF, "blink": 0, "tail": PackedInt32Array(), "brake": false, "drift": 0.0, "lead": {"gap": 0.0, "v": 0.0}, "push": 0.0, "unseen": 0.0, "away": false, "id": vehicles.size()}
	_index()
	if not _room(v, lane, s): return {}
	choose(v)
	vehicles.append(v)
	return v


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
		if v.away: continue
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
	return maxf((net.lanes[id].width - v.kind.width) * 0.5 - 0.15, 0.0)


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
	if free < INF:
		for o in vehicles:
			if not is_same(o, v) and not o.holds.is_empty() and o.holds[-1] == asks[-1] and o.plan.has(asks[-1]) and _beside(o, v.side, v.kind.width): free -= o.kind.length + o.kind.gap
	if free < v.kind.length + v.kind.gap: return false
	var before := 0.0
	for id in asks:
		if not _free(v, id, room + before): return false
		before += net.length(id) + net.length(net.lanes[id].next[0])
	for id in asks:
		if not _held.has(id): _held[id] = []
		_held[id].append(v)
		v.holds.append(id)
	return true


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
			var d: float = before + _s_on(o, id)
			# Two at one spot, as at a merge: the lower number goes first.
			if d < 0.0 or (d == 0.0 and o.id > v.id): continue
			var gap: float = d - (o.kind.length + v.kind.length) * 0.5
			if gap < best.gap: best = {"gap": gap, "v": o.v}
		# Who has just taken another turn from the same lane is still in front for a while.
		for sister in net.forks[id]:
			for o in _on.get(sister, []):
				if is_same(o, v): continue
				# At whatever side it is: the two ways cross where they part.
				var rear: float = _s_on(o, sister) - o.kind.length * 0.5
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
	for v in vehicles: _drive(v, dt, others)


# How hard to pull or to brake, from everything it sees.
func _judge(v: Dictionary, dt: float, others: Array) -> float:
	var k: Dictionary = v.kind
	var lane: Dictionary = net.lanes[v.lane]
	var left: float = net.length(v.lane) - v.s
	var far: float = v.v * 3.5 + 18.0
	var want: float = lane.speed * k.pace
	v.lead = _ahead(v, v.side, far)
	var lead: Dictionary = v.lead
	var push := _follow(v, want, lead.gap, lead.v)
	if v.stop < INF: push = minf(push, _follow(v, want, maxf(v.stop - v.s, 0.0) + k.gap, 0.0))
	# Slow down in time for the bends to come.
	var to := left
	for id in v.plan:
		var pace: float = net.lanes[id].speed * k.pace
		if v.v > pace: push = minf(push, -(v.v * v.v - pace * pace) / (2.0 * maxf(to, 1.0)))
		to += net.length(id)
		if to > far: break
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
				if v.v < 0.3: v.wait += dt
	elif not _leaves(v): push = minf(push, _follow(v, want, maxf(ends - k.length * 0.5, 0.0), 0.0))
	for o in others:
		var gap := _reach(v, o, far)
		if gap < INF: push = minf(push, _follow(v, want, gap, 0.0))
	return maxf(push, -HARD)


func _drive(v: Dictionary, dt: float, others: Array) -> void:
	if v.away:
		_again(v)
		return
	var k: Dictionary = v.kind
	# Nobody decides sixty times a second: close to somebody thirty times, in free flow fifteen, standing still ten.
	v.unseen += dt
	var looks: bool = (_frame + v.id) % (6 if v.v < 0.1 else 2 if v.lead.gap < 8.0 else 4) == 0
	if looks:
		v.push = _judge(v, v.unseen, others)
		v.unseen = 0.0
	var push: float = v.push
	var lead: Dictionary = v.lead
	var want: float = net.lanes[v.lane].speed * k.pace
	v.brake = push < -0.6 or v.v < 0.1
	v.v = maxf(v.v + push * dt, 0.0)
	if v.v > 0.5 and not net.is_turn(v.lane): v.wait = maxf(v.wait - dt * 4.0, 0.0)
	_filter(v, lead, want, dt, looks)
	var went: float = v.v * dt
	# Whatever the formula says, nobody goes through anybody.
	if lead.gap < INF:
		went = minf(went, maxf(lead.gap - 0.15, 0.0))
		lead.gap -= went
	v.s += went
	while v.s > net.length(v.lane):
		if v.plan.is_empty() or (contested(v.plan[0]) and not v.holds.has(v.plan[0])):
			if v.plan.is_empty() and _leaves(v): _again(v)
			else:
				v.s = net.length(v.lane)
				v.v = 0.0
			return
		v.s -= net.length(v.lane)
		v.tail.insert(0, v.lane)
		v.lane = v.plan[0]
		v.plan.remove_at(0)
		choose(v)
	# The tail is off the lanes behind once it is past them, and clear of a turn a little later.
	var behind: float = v.s - k.length * 0.5
	for i in v.tail.size():
		if behind > CLEAR:
			for id in v.tail.slice(i): _release(v, id)
			v.tail.resize(i)
			break
		behind += net.length(v.tail[i])


func _release(v: Dictionary, id: int) -> void:
	var i: int = v.holds.find(id)
	if i < 0: return
	v.holds.remove_at(i)
	_held[id] = _held[id].filter(func(o): return not is_same(o, v))


func _leaves(v: Dictionary) -> bool:
	var last: int = v.plan[-1] if not v.plan.is_empty() else v.lane
	return v.route.is_empty() and not net.is_turn(last) and net.lanes[last].leave and net.lanes[last].next.is_empty()


# Out at one edge of the town and in at another, where there is room and nobody looks.
func _again(v: Dictionary) -> void:
	for id in v.holds.duplicate(): _release(v, id)
	v.tail = PackedInt32Array()
	v.v = 0.0
	if not v.away:
		v.s = net.length(v.lane)
		if not unseen.call(net.point(v.lane, v.s)): return
		v.away = true
	var doors := range(net.lanes.size()).filter(func(id): return net.lanes[id].get("enter", false) and fits(id, v.kind))
	if doors.is_empty(): return
	v.side = 0.0
	var id: int = doors[_random.randi() % doors.size()]
	if not _room(v, id, v.kind.length * 0.5) or not unseen.call(net.point(id, 0.0)): return
	v.merge({"lane": id, "s": v.kind.length * 0.5, "v": net.lanes[id].speed * 0.5, "side": 0.0, "goal": 0.0, "wait": 0.0, "plan": PackedInt32Array(), "lead": {"gap": 0.0, "v": 0.0}, "away": false}, true)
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
func _reach(v: Dictionary, o: Dictionary, far: float) -> float:
	var here := net.point(v.lane, v.s)
	if here.distance_to(o.at) > far + 4.0: return INF
	var wide: float = v.kind.width * 0.5 + o.get("radius", 0.4) + 0.25
	var d := 0.0
	while d < far:
		var p := along(v, d)
		# Where they are going counts as well.
		var there: Vector3 = o.at + o.get("velocity", Vector3.ZERO) * minf(d / maxf(v.v, 1.0), 1.5)
		if Vector2(p.x - there.x, p.z - there.z).length() < wide + 0.5: return maxf(d - v.kind.length * 0.5 - o.get("radius", 0.4) - 0.5, 0.0)
		d += 1.0
	return INF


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
	return net.point(id, s) + net.way(id, s).cross(Vector3.UP) * v.side


## Where it stands and which way it faces, both axles on its lane.
func pose(v: Dictionary) -> Transform3D:
	var front := along(v, v.kind.axles * 0.5)
	var back := along(v, -v.kind.axles * 0.5)
	var way := front - back
	if way.length() < 0.01: way = net.way(v.lane, v.s)
	way = way.normalized()
	way = (way + way.cross(Vector3.UP) * clampf(v.drift, -0.3, 0.3)).normalized()
	return Transform3D(Basis.looking_at(way), (front + back) * 0.5)
