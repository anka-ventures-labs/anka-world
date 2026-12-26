extends RefCounted
## Buses that go round from stop to stop in the traffic, and stand at each for a while.
##
##   buses.setup(traffic, kind, stops, 5, 14.0, 7)     # kind as for traffic.gd, stops [{"lane", "s", "at": [x, z]}] in their order
##   buses.unseen = main.unseen
##   buses.step(dt)                                    # every frame, before traffic.step()
##
## A row of `stops` names a lane and the metres on it. `at` is checked against it, since lanes get other numbers in a new town.

const Traffic := preload("traffic.gd")

## {"v": the vehicle, "next": which stop it goes to, "stands": seconds left, "over": how many stops after it cannot be reached and are left out}
var all: Array[Dictionary] = []
var stops: Array = []
var stands := 14.0
## How long the doors take, and how long they are shut before it leaves. `doors` of its vehicle runs from 0, shut, to 1. fleet.gd shows it.
const SWING := 1.6
const SHUT := 1.0
# Lanes looked at in a frame on the search for the next stop, half a millisecond.
const LOOKS := 90
var unseen := func(_at: Vector3) -> bool: return true
## Seconds after which one that is shut in turns up at its next stop, if nobody looks.
var patience := 60.0
var traffic: Traffic


func setup(among: Traffic, said: Dictionary, along: Array, count: int, stands_: float, seed_ := 1) -> bool:
	traffic = among
	stops = along
	stands = stands_
	all.clear()
	var kind := Traffic.kind(said.merged({"as": "bus"}))
	for stop in stops:
		stop.lane = int(stop.lane)
		# Seen from above: a stop has no height, and streets do.
		var on: Vector3 = traffic.net.point(stop.lane, stop.s) if stop.lane < traffic.net.lanes.size() else Vector3.INF
		if not Vector2(on.x, on.z).distance_to(Vector2(stop.at[0], stop.at[1])) <= 2.0:
			push_error("These stops belong to another town")
			return false
	var random := RandomNumberGenerator.new()
	random.seed = seed_
	for i in count:
		var at := i * stops.size() / count
		var v := traffic.add(kind, stops[at].lane, stops[at].s, PackedInt32Array([stops[at].lane]))
		if v.is_empty(): continue
		v.stop = stops[at].s
		v.v = 0.0
		# Long enough to find its way.
		all.append({"v": v, "next": at, "stands": maxf(random.randf() * stands, minf(4.0, stands))})
	return true


func _after(bus: Dictionary) -> int: return (bus.next + 1 + bus.get("over", 0)) % stops.size()


## The stops that no bus of this width gets to from the one before, for whoever sets them down: lanes too narrow for it, for instance. Takes some 60 ms for each of them in a large town.
func out_of_reach(kind: Dictionary) -> PackedInt32Array:
	var out := PackedInt32Array()
	for i in stops.size():
		if traffic.net.route(stops[posmod(i - 1, stops.size())].lane, stops[i].lane, kind.width, "bus").is_empty(): out.append(i)
	return out


func step(dt: float) -> void:
	for bus in all:
		var v: Dictionary = bus.v
		var on: Dictionary = stops[bus.next]
		if v.get("still", 0.0) > patience and v.lane != on.lane and unseen.call(traffic.pose(v).origin) and unseen.call(Vector3(on.at[0], 0, on.at[1])):
			# Shut in by something that will not go, such as a car left in the street.
			traffic.remove(v)
			var again := traffic.add(v.kind, on.lane, on.s, PackedInt32Array([on.lane]))
			if again.is_empty():
				v.erase("gone")
				traffic.vehicles.append(v)
			else:
				again.merge({"stop": on.s, "v": 0.0}, true)
				bus.v = again
			continue
		var there: bool = not v.away and not v.loose and v.v <= 0.1 and v.lane == on.lane and v.s >= on.s - 4.0
		v.doors = move_toward(v.get("doors", 0.0), 1.0 if there and bus.stands > SWING + SHUT and stands - bus.stands > 0.8 else 0.0, dt / SWING)
		if not there: continue
		bus.stands -= dt
		# It looks for its way while it stands, a little in each frame.
		if not bus.has("asks"): bus.asks = traffic.net.seek(v.lane, stops[_after(bus)].lane, v.kind.width, "bus")
		bus.asks.go_on(LOOKS)
		if bus.stands > 0.0: continue
		if not bus.asks.done: continue
		var way: PackedInt32Array = bus.asks.way
		var here: bool = bus.asks.from == v.lane
		bus.erase("asks")
		if way.is_empty() and here:
			# No street that takes a bus leads there. It stays a moment longer and looks for the stop after.
			bus.over = (bus.get("over", 0) + 1) % maxi(1, stops.size() - 1)
			bus.stands = 1.0
			continue
		# Somebody may have parked in it meanwhile. Then it looks once more.
		if not here or not Array(way).all(func(id): return traffic.net.takes(id, v.kind.width, "bus")):
			bus.stands = 1.0
			continue
		bus.stands = stands
		bus.next = _after(bus)
		bus.over = 0
		var to: Dictionary = stops[bus.next]
		# Nothing that it was let into on its old way may stay taken.
		for id in v.holds.duplicate(): traffic._release(v, id)
		v.route = way
		v.merge({"to": to.lane, "to_s": to.s, "stop": INF, "plan": PackedInt32Array()}, true)
		traffic.choose(v)
