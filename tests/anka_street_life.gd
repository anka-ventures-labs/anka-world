extends SceneTree
# Traffic around an eye, cars at the kerb, people on footways, and more cars and riders than can be drawn whole, in the invented towns of tests/streets.py:
# godot --script tests/anka_street_life.gd -- WORK

const Town := preload("res://addons/anka_world/streets/town.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Around := preload("res://addons/anka_world/streets/around.gd")
const Parked := preload("res://addons/anka_world/streets/parked.gd")
const Strollers := preload("res://addons/anka_world/streets/strollers.gd")
const Contact := preload("res://addons/anka_world/vehicles/contact.gd")
const Buses := preload("res://addons/anka_world/streets/buses.gd")
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")
const OWN := "res://assets/cars/volvo_s90"
const CAR := {"length": 4.4, "width": 1.8, "axles": 2.7}
const BIKE := {"length": 1.9, "width": 0.7, "axles": 1.3, "gap": 0.8, "headway": 0.9, "share": 2.0}

var failed := 0


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	print("FAIL ", what)


func _initialize() -> void:
	run.call_deferred(OS.get_cmdline_user_args())


func run(args: PackedStringArray) -> void:
	for name in ["town_right", "town_left"]:
		var town := Town.new()
		root.add_child(town)
		town.open(args[0].path_join(name))
		around(town, name)
		parked(town, name)
		strollers(town, name)
		past_the_parked(town, name)
		round_of_stops(town, name)
		if name == "town_right": crowded(town, args[0])
		on_the_road(town, name, args[0].path_join(name))
		town.free()
	two_colours(args[0])
	built_on_another(args[0])
	standing(args[0])
	mirrored(args[0])
	looked_at(args[0])
	without_copies()
	if failed == 0: print("ANKA STREET LIFE OK")
	quit(mini(failed, 1))


# People park along one kerb, with all wheels on the road, half up or on the pavement, and traffic of both ways still comes past.
func on_the_road(town: Town, name: String, folder: String) -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("network.json")))
	var before = town.network()
	var roads := {}
	for id in before.lanes.size():
		if not before.is_turn(id) and before.length(id) > 50.0: roads[before.lanes[id].road] = roads.get(before.lanes[id].road, []) + [id]
	var beside := PackedInt32Array()
	for ids in roads.values():
		if ids.size() == 2 and before.lanes[ids[0]].width >= 3.4: beside.append(ids[0])
	var net := Town.Network.new()
	var many := Town.Network.give_way(data, beside, 2.1)
	net.setup(data)
	check(many > 0 and many == beside.size(), "%s: %d of %d roads have room for parked cars" % [name, many, beside.size()])
	for id in beside:
		var other: int = roads[before.lanes[id].road].filter(func(k): return k != id)[0]
		for k in [id, other]:
			check(net.point(k, 0.0).distance_to(before.point(k, 0.0)) < 0.01 and net.point(k, INF).distance_to(before.point(k, INF)) < 0.01, "%s: lane %d no longer meets its junctions" % [name, k])
		var s: float = net.length(id) * 0.5
		var gone: float = before.project(id, net.point(id, s)).away
		var apart: float = net.project(other, net.point(id, s)).away
		check(absf(gone - (2.1 + net.lanes[id].width * 0.5 - before.lanes[id].width * 0.5)) < 0.12 and absf(apart - net.lanes[id].width) < 0.3, "%s: lane %d moved by %.2f, and %.2f from the other" % [name, id, gone, apart])
	var traffic := Traffic.new()
	traffic.setup(net, 3)
	traffic.ground = town.footing
	var cars := Parked.new()
	var share := {}
	for lane in net.lanes: share[lane.get("kind", "")] = 0.8
	for kind in share: cars.ways[kind] = {"road": 0.5, "half": 0.35, "up": 0.15}
	cars.passes = 0.0
	cars.setup(net, town.footing, 4, share, [CAR.merged({"width": 1.9}, true)])
	var stood := [0, 0, 0]
	var wrong := 0
	for id in net.lanes.size():
		if net.is_turn(id) or not net.lanes[id].has("strip"): continue
		for car in cars.row(id):
			var up := 0
			for k in 9: up += int(town.footing.floor_height_at(car.flat * Vector3((k / 8.0 - 0.5) * 1.8, 0, 0)) > town.footing.base(car.flat.origin.x, car.flat.origin.z) + 0.06)
			stood[0 if up == 0 else 2 if up == 9 else 1] += 1
			wrong += int(net.lanes[id].strip == 0.0)
	check(wrong == 0 and stood[0] > stood[1] and stood[1] > stood[2] and stood[2] > 0, "%s: on the road, half up and on the pavement stand %s, %d on the wrong side" % [name, stood, wrong])
	traffic.stand(cars.news())
	# Both ways of each such road are open for a car as wide as most.
	for id in net.lanes.size():
		if not net.is_turn(id) and net.lanes[id].has("strip"): check(net.takes(id, 1.9, "car"), "%s: nobody comes past the cars in lane %d, %.2f m" % [name, id, net.lanes[id].clear])
	var going := []
	for id in beside: going.append(traffic.add(CAR, id, 4.0))
	for i in 60 * 30:
		traffic.step(1.0 / 30.0)
		for v in traffic.vehicles:
			if i % 15 == 0 and not v.away and v.has("lanes") == v.has("lanes"):
				var pose: Transform3D = traffic.pose(v)
				for car in cars._rows.values().reduce(func(a, b): return a + b, []):
					if pose.origin.distance_to(car.flat.origin) < 6.0 and Parked.Contact.overlap(pose, car.flat, Vector2(CAR.width, CAR.length) * 0.5, Vector2(1.9, CAR.length) * 0.5).depth > 0.02: wrong += 1
	check(wrong == 0, "%s: %d times somebody drove through a parked car" % [name, wrong])


func around(town: Town, name: String) -> void:
	var traffic := Traffic.new()
	traffic.setup(town.network(), 3)
	traffic.ground = town.footing
	var eye := {"at": traffic.net.point(0, 5.0)}
	traffic.unseen = func(p): return p.distance_to(eye.at) > 45.0
	var some := Around.new()
	some.count = 14
	some.near = 45.0
	some.far = 90.0
	some.setup(traffic, [CAR, BIKE], 5)
	some.fill(eye.at)
	check(some.mine.size() >= 10, "%s: %d of 14 turned up at once" % [name, some.mine.size()])
	# One that others added is never taken away.
	var other: Dictionary = {}
	for id in traffic.net.lanes.size():
		if not other.is_empty(): break
		if not traffic.net.is_turn(id) and traffic.net.length(id) > 20.0: other = traffic.add(BIKE, id, 10.0)
	var sudden := [0]      # in an array: a lambda gets a copy of a number
	var most := 0
	some.came.connect(func(v): if traffic.pose(v).origin.distance_to(eye.at) < 44.0: sudden[0] += 1)
	for i in 30 * 120:
		if i == 30 * 60: eye.at += Vector3(70, 0, 30)
		some.step(1.0 / 30, eye.at)
		traffic.step(1.0 / 30)
		most = maxi(most, some.mine.size())
	check(sudden[0] == 0, "%s: %d turned up where somebody looked" % [name, sudden[0]])
	check(most <= 14 and some.mine.size() > 5, "%s: %d are there, at most %d" % [name, some.mine.size(), most])
	check(other.is_empty() or traffic.vehicles.any(func(v): return is_same(v, other)), name + ": a stranger was taken away")
	check(some.turned_up > 14, name + ": nobody new came")


func renumbered(folder: String) -> RefCounted:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("network.json")))
	var last: int = data.lanes.size() - 1
	data.lanes.reverse()
	for row in data.lanes:
		for key in ["next", "cross"]: if row.has(key): row[key] = row[key].map(func(id): return last - int(id))
	var net := preload("res://addons/anka_world/streets/network.gd").new()
	net.setup(data)
	return net


func parked(town: Town, name: String) -> void:
	var net = town.network()
	var kinds := {}
	for lane in net.lanes: kinds[lane.get("kind", "")] = 0.7
	var one := Parked.new()
	one.setup(net, town.footing, 4, kinds, [CAR])
	one.follow(net.point(0, 5.0), true)
	var two := Parked.new()
	two.setup(net, town.footing, 4, kinds, [CAR])
	two.follow(net.point(0, 5.0) + Vector3(400, 0, 0), true)
	# Now as in play, a little at a time.
	for i in 400:
		if two.follow(net.point(0, 5.0)): break
	check(one.cars.size() > 4, "%s: %d cars parked" % [name, one.cars.size()])
	var told := one.news()
	check(told.size() >= one.cars.size() and one.news().is_empty() and one.cars.all(func(car): return told.any(func(b): return b.pose == car.at)), name + ": the traffic does not hear of every parked car once")
	# A few places in each frame come to the same cars as all at once.
	var slow := Parked.new()
	slow.setup(town.network(), town.footing, one._seed, one.share, one.kinds)
	var frames := 0
	while not slow.follow(one._at) and frames < 5000: frames += 1
	check(frames > 5 and str(slow.cars) == str(one.cars), "%s: other cars after %d frames than at once" % [name, frames])
	var ids := func(all): 
		var out: Array = all.map(func(c): return [c.id, c.at])
		out.sort_custom(func(a, b): return a[0] < b[0])
		return out
	check(ids.call(one.cars) == ids.call(two.cars), name + ": other cars after a walk round the block")
	# As many cars in shorter rows.
	var runs := func(chance: float) -> Array:
		var all := Parked.new()
		all.mixed = chance
		all.passes = 0.0
		all.setup(net, town.footing, 4, {"a": 0.45}, [CAR])
		all.share = {}
		for lane in net.lanes: all.share[lane.get("kind", "")] = 0.45
		var long := 0
		var many := 0
		for turn in 30:
			all._seed = turn
			all._rows.clear()
			for id in net.lanes.size():
				if net.is_turn(id) or net.length(id) < 40.0: continue
				var row := 1
				var cars: Array = all.row(id)
				many += cars.size()
				for k in range(1, cars.size()):
					row = row + 1 if cars[k].flat.origin.distance_to(cars[k - 1].flat.origin) < 8.0 else 1
					long += int(row == 6)
		return [many, long]
	var few: Array = runs.call(0.7)
	var usual: Array = runs.call(0.22)
	check(few[1] * 2 < usual[1] and absf(few[0] - usual[0]) < 0.2 * usual[0], "%s: %d long rows among %d cars, and %d among %d as it was" % [name, few[1], few[0], usual[1], usual[0]])
	# Whoever stands half on the kerb on two wheels has both of them on the ground, on one side of it.
	var twos := Parked.new()
	twos.passes = 0.0
	twos.setup(net, town.footing, 6, {"a": 0.8}, [BIKE.merged({"two_wheels": true})])
	for lane in net.lanes: twos.share[lane.get("kind", "")] = 0.8
	var hang := 0
	var stood := 0
	for id in net.lanes.size():
		if net.is_turn(id) or net.length(id) < 40.0: continue
		for scooter in twos.row(id):
			stood += 1
			for end in [-0.5, 0.5]:
				var wheel: Vector3 = scooter.at * Vector3(0, 0, BIKE.axles * end)
				hang += int(absf(wheel.y - town.footing.floor_height_at(wheel)) > 0.02)
	# One in a hundred has a wheel right on the edge of a kerb.
	check(stood > 5 and hang * 100 <= stood * 2, "%s: %d wheels of %d scooters hang over the ground or are in it" % [name, hang, stood])
	# On a slope a car leans as the street does, and not by as much again.
	var steep := 0.0
	for id in net.lanes.size():
		if net.is_turn(id) or net.length(id) < 40.0: continue
		for car in one.row(id):
			var tail: Vector3 = car.at * Vector3(0, 0, CAR.axles * 0.5)
			var nose: Vector3 = car.at * Vector3(0, 0, -CAR.axles * 0.5)
			steep = maxf(steep, absf((tail.y - nose.y) - (town.footing.base(tail.x, tail.z) - town.footing.base(nose.x, nose.z))))
	check(steep < 0.09, "%s: a parked car leans %.2f m more from end to end than its street" % [name, steep])
	# The same town with its lanes numbered the other way round has the same cars in the same places.
	var other = renumbered(town.folder)
	var three := Parked.new()
	three.setup(other, town.footing, 4, kinds, [CAR])
	three.follow(net.point(0, 5.0), true)
	check(ids.call(three.cars) == ids.call(one.cars), "%s: %d cars where lanes have other numbers, %d before" % [name, three.cars.size(), one.cars.size()])
	for car in one.cars:
		check(town.footing.body_clear(car.flat, Vector2(0.9, 2.2)), "%s: a car in a wall at %s" % [name, car.at.origin])
		var lane := int(car.lane)
		var off: float = net.project(lane, car.flat.origin).off
		check(net.passing({"pose": car.at, "half": Vector2(0.9, 2.2)}, 0.9).get(lane, 1.0) >= 0.9, "%s: a car reaches over the middle of lane %d at %s" % [name, lane, car.at.origin])
		check(signf(off) == (1.0 if net.side == "right" else -1.0) and absf(off) > 1.8, "%s: %.1f m from the middle of its lane" % [name, off])
	for i in one.cars.size():
		for j in i: check(Contact.overlap(one.cars[i].flat, one.cars[j].flat, Vector2(0.9, 2.2), Vector2(0.9, 2.2)).depth <= 0.0, name + ": two cars in one place")


# A stop at the end of the narrowest lane that a bus can use, and cars along all of it. Whoever sets them down as close as before shuts the lane.
func past_the_parked(town: Town, name: String) -> void:
	var bus := {"length": 7.0, "width": 2.5, "axles": 4.0, "as": "bus"}
	var car := {"length": 4.4, "width": 1.9, "axles": 2.7}
	for passes in [0.0, 2.5]:
		var traffic := Traffic.new()
		traffic.setup(town.network(), 3)
		traffic.ground = town.footing
		var net = traffic.net
		var lanes := range(net.lanes.size()).filter(func(id): return not net.is_turn(id) and net.length(id) > 30.0 and net.takes(id, 2.5, "bus"))
		lanes.sort_custom(func(a, b): return net.lanes[a].width < net.lanes[b].width)
		check(lanes.size() > 1, "%s: a bus finds %d lanes" % [name, lanes.size()])
		if lanes.size() < 2: return
		var kinds := {}
		for lane in net.lanes: kinds[lane.get("kind", "")] = 1.0
		var row := Parked.new()
		row.passes = passes
		row.room = 0.3
		row.setup(net, town.footing, 4, kinds, [car])
		row.follow(net.point(lanes[0], net.length(lanes[0]) * 0.5), true)
		traffic.stand(row.news())
		var shut := lanes.filter(func(id): return not net.takes(id, 2.5, "bus"))
		var along: int = row.cars.filter(func(c): return c.lane == lanes[0]).size()
		if passes == 0.0: check(not shut.is_empty(), name + ": nobody is in the way of a bus, so this shows nothing")
		else:
			check(shut.is_empty() and along > 0 and row.cars.size() > 4, "%s: cars shut lanes %s to a bus, and %d of %d stand along the narrowest" % [name, shut, along, row.cars.size()])
			for one in row.cars: check(town.footing.body_clear(one.flat, Vector2(car.width, car.length) * 0.5), "%s: a car in a wall at %s" % [name, one.at.origin])
			var to: int = lanes[0]
			var into := lanes.filter(func(id): return id != to and not net.route(id, to, 2.5, "bus").is_empty())
			check(not into.is_empty(), name + ": no way leads into the narrow lane")
			# A bus also wants to get back, which not every one of these small towns lets it.
			var round_ := into.filter(func(id): return not net.route(to, id, 2.5, "bus").is_empty())
			check(name != "town_right" or not round_.is_empty(), name + ": no round for a bus")
			if round_:
				var stops := []
				for id in [round_[0], to]:
					var at: Vector3 = net.point(id, net.length(id) * 0.5)
					stops.append({"lane": id, "s": net.length(id) * 0.5, "at": [at.x, at.z]})
				var buses := Buses.new()
				var runs := buses.setup(traffic, bus, stops, 1, 5.0, 4)
				check(runs and buses.out_of_reach(bus).is_empty(), "%s: a bus %s, out of reach are %s of %s" % [name, "runs" if runs else "finds no round", buses.out_of_reach(bus), stops])
		# One that a rule set half in the lane is moved back, and one in the middle of it has no place.
		traffic.stand([])
		var s: float = net.length(lanes[0]) * 0.5
		var way: Vector3 = net.way(lanes[0], s)
		var side: Vector3 = way.cross(Vector3.UP) * (1.0 if net.side == "right" else -1.0)
		var set_ := Transform3D(Basis.looking_at(way), net.point(lanes[0], s) + side * 2.0)
		var half := Vector2(car.width, car.length) * 0.5
		var there := Parked.make_way(net, town.footing, set_, half)
		check(there.origin.is_finite() and there.origin.distance_to(set_.origin) < 0.6 and net.passing({"pose": there, "half": half})[lanes[0]] >= 1.4, "%s: a car set in the lane now stands at %s, before at %s" % [name, there.origin, set_.origin])
		check(Parked.make_way(net, town.footing, there, half) == there, name + ": it moves again though nobody is in the way")
		check(not Parked.make_way(net, town.footing, Transform3D(set_.basis, net.point(lanes[0], s)), half).origin.is_finite(), name + ": a car in the middle of a lane")


# Footways here are the pavements: beside every lane, and across the street where two of them end.
func strollers(town: Town, name: String) -> void:
	var net = town.network()
	var lines := []
	for id in net.lanes.size():
		if net.is_turn(id) or net.length(id) < 12.0: continue
		var side: float = (net.lanes[id].width * 0.5 + 1.2) * (1.0 if net.side == "right" else -1.0)
		var points := []
		for s in [4.0, net.length(id) * 0.5, net.length(id) - 4.0]:
			var p: Vector3 = net.point(id, s) + net.way(id, s).cross(Vector3.UP) * side
			points.append_array([p.x, p.z])
		lines.append({"kind": "sidewalk", "points": points})
		# Over the street from the end of it.
		var from: Vector3 = Vector3(points[4], 0, points[5])
		var to: Vector3 = from - net.way(id, net.length(id) - 4.0).cross(Vector3.UP) * side * 2.0
		lines.append({"kind": "crossing", "points": [from.x, from.z, to.x, to.z]})
	var some := Strollers.new()
	some.count = 16
	some.far = 90.0
	some.near = 0.0
	some.standing = 0.1
	some.setup({"lines": lines}, town.footing, 6)
	var eye: Vector3 = net.point(0, 5.0)
	some.fill(eye)
	check(some.people.size() >= 8, "%s: %d people" % [name, some.people.size()])
	_faces(lines, town, eye, name)
	var metres := 0.0
	var jumps := 0
	var wet := 0
	var slides := 0.0
	var jerk := 0.0
	var was_went := {}
	var worked := some.walked
	for i in 30 * 60:
		var was := {}
		for one in some.people: was[one.id] = [one.at.origin, one.phase, was_went.get(one.id, -1.0)]
		some.step(1.0 / 30, eye, null)
		for one in some.people:
			if not was.has(one.id): continue
			var went: float = was[one.id][0].distance_to(one.at.origin)
			# Between two paces they go on as they went, and nobody sees which frame was which.
			if was[one.id][2] >= 0.0: jerk = maxf(jerk, absf(went - was[one.id][2]))
			was_went[one.id] = went
			metres += went
			if went > 0.12: jumps += 1
			if town.footing.kind(one.body.x, one.body.z) in [0, 3, 4]: wet += 1
			if one.clip == "walk": slides = maxf(slides, absf(fposmod(one.phase - was[one.id][1] + 0.5, 1.0) - 0.5 - Vector2(went, 0).x / 1.3))
	check(metres > 200.0, "%s: %.0f m walked in a minute" % [name, metres])
	check(jerk < 0.045, "%s: a pace of %.3f m more than the one before" % [name, jerk])
	check(some.walked - worked < 30 * 60 * some.people.size() * 0.55, "%s: %d paces worked out for %d people" % [name, some.walked - worked, some.people.size()])
	check(jumps == 0, "%s: %d jumps" % [name, jumps])
	check(wet == 0, "%s: %d times in a wall, in water or off the map" % [name, wet])
	check(slides < 0.03, "%s: feet slide by %.3f of a round" % [name, slides])


# Nobody turns up beside somebody with the same face, whether that one walks or sits, while there are faces enough. With too few they are as far apart as can be.
func _faces(lines: Array, town: Town, eye: Vector3, name: String) -> void:
	for cast in [24, 2]:
		var some := Strollers.new()
		some.count = 40
		some.far = 90.0
		some.cast = cast
		some.pairs = 0.5
		some.apart = 25.0
		var sits := [{"who": 1, "at": Transform3D(Basis(), eye)}]
		some.others = func() -> Array: return sits
		some.setup({"lines": lines}, town.footing, 9)
		var twins := 0
		var faces := {}
		some.fill(eye)
		for i in some.people.size():
			var one := some.people[i]
			faces[one.who] = true
			for other in some.people.slice(0, i):
				if other.who == one.who and other.body.distance_to(one.body) < 22.0: twins += 1
			if one.who == 1 and one.body.distance_to(eye) < 22.0: twins += 1
		if cast > 2: check(twins == 0, "%s: %d doubles beside each other among %d people" % [name, twins, some.people.size()])
		check(faces.size() >= mini(cast, 10), "%s: only %d faces of %d" % [name, faces.size(), cast])


# Two buses from stop to stop, each of which they stand at for a while.
func round_of_stops(town: Town, name: String) -> void:
	var traffic := Traffic.new()
	traffic.setup(town.network(), 3)
	traffic.ground = town.footing
	var kind := {"length": 7.0, "width": 2.2, "axles": 4.0, "as": "bus"}
	var stops := []
	for id in traffic.net.lanes.size():
		if traffic.net.is_turn(id) or traffic.net.length(id) < 30.0 or not traffic.fits(id, Traffic.kind(kind)) or stops.size() == 3: continue
		# Only where one gets to from the last, and back to the first.
		if stops and traffic.net.route(stops[-1].lane, id, 2.2, "bus").is_empty() or not stops.is_empty() and traffic.net.route(id, stops[0].lane, 2.2, "bus").is_empty(): continue
		var s: float = traffic.net.length(id) * 0.5
		var at := traffic.net.point(id, s)
		stops.append({"lane": id, "s": s, "at": [at.x, at.z]})
	check(stops.size() >= 2 or name != "town_right", "%s: %d stops for a bus" % [name, stops.size()])
	if stops.size() < 2: return
	# And one in a lane that is too narrow for them: they leave it out, and nobody looks for a way there twice in a round.
	var narrow := range(traffic.net.lanes.size()).filter(func(id): return not traffic.net.is_turn(id) and stops.all(func(stop): return stop.lane != id and traffic.net.route(stops[-1].lane, stop.lane, 2.2, "bus").find(id) < 0 and traffic.net.route(stops[0].lane, stop.lane, 2.2, "bus").find(id) < 0))
	if narrow:
		traffic.net.lanes[narrow[0]].clear = 1.0
		var at := traffic.net.point(narrow[0], 1.0)
		stops.append({"lane": narrow[0], "s": 1.0, "at": [at.x, at.z]})
	var buses := Buses.new()
	check(buses.setup(traffic, kind, stops, 2, 5.0, 4) and buses.all.size() > 0, name + ": buses")
	check(narrow and buses.out_of_reach(kind).has(stops.size() - 1) and not buses.out_of_reach(kind).has(1), "%s: out of reach are %s of %d" % [name, buses.out_of_reach(kind), stops.size()])
	var served := 0
	var stood := 0.0
	var doors_open := 0.0
	var doors_driving := 0
	for i in 30 * 240:
		var was := buses.all.map(func(b): return b.next)
		buses.step(1.0 / 30)
		for bus in buses.all:
			if bus.v.v > 0.3 and bus.v.get("doors", 0.0) > 0.0: doors_driving += 1
			doors_open = maxf(doors_open, bus.v.get("doors", 0.0))
		traffic.step(1.0 / 30)
		for k in buses.all.size():
			var v: Dictionary = buses.all[k].v
			if buses.all[k].next != was[k]:
				served += 1
				check(buses.all[k].next != stops.size() - 1, name + ": a bus sets off for a stop that it cannot reach")
				check(absf(v.s - stops[was[k]].s) < 4.0 and v.lane == stops[was[k]].lane, "%s: it left from a stop, %.1f m off" % [name, v.s - stops[was[k]].s])
			if v.v < 0.05: stood += 1.0 / 30
	check(doors_open == 1.0 and doors_driving == 0, "%s: its doors open at a stop, and are shut before it drives (%d steps too late)" % [name, doors_driving])
	check(served >= 4 and stood > served * 4.0, "%s: %d stops served, %.0f s stood" % [name, served, stood])


# One car that is sold with a roof of its own colour, with a white one and with a black one, and a seat that goes with one of the paints: near and far.
func two_colours(work: String) -> void:
	var folder := work.path_join("two")
	DirAccess.make_dir_recursive_absolute(folder)
	var scene := Node3D.new()
	var names := ["body_paint", "body_roof", "body_seat", "body_tail", "wheel-fl_rubber"]
	for name in names:
		var part := MeshInstance3D.new()
		part.name = name
		part.mesh = BoxMesh.new()
		scene.add_child(part)
	for file in ["body.glb.bin", "far.glb.bin"]:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_scene(scene, state)
		FileAccess.open(folder.path_join(file), FileAccess.WRITE).store_buffer(doc.generate_buffer(state))
	scene.free()
	var wheel := func(x, z): return {"role": "wheel", "pivot": [x, 0.3, z], "radius": 0.3}
	FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE).store_string(JSON.stringify({"id": "two", "size": [3.2, 1.7, 1.6],
		"parts": {"wheel-fl": wheel.call(-0.7, -1), "wheel-fr": wheel.call(0.7, -1), "wheel-rl": wheel.call(-0.7, 1), "wheel-rr": wheel.call(0.7, 1)},
		"finishes": {"paint": {"kind": "paint", "pigment": "#808080", "metal": 0.0, "flake": 0.1}, "roof": {"kind": "paint", "pigment": "#eeeeee", "metal": 0.0, "flake": 0.1}, "seat": {"kind": "trim", "pigment": "#303030", "metal": 0.0}, "tail": {"kind": "lamp"}, "rubber": {"kind": "trim"}},
		"paints": {"plain": {"pigment": "#c02020"}, "same": {"pigment": "#2040c0", "metal": 0.4, "flake": 0.5, "also": {"roof": "same"}}, "black": {"pigment": "#20a040", "also": {"roof": "#101010", "seat": "#a06030"}}}}))
	var named: Dictionary = Fleet.Car.sheet_of(folder).paints
	var paints := ["plain", "same", "black"].map(func(name): return named[name])
	var want := [["#c02020", "#eeeeee", "#303030"], ["#2040c0", "#2040c0", "#303030"], ["#20a040", "#101010", "#a06030"]]
	var eye := Camera3D.new()
	root.add_child(eye)
	for i in 3:
		var fleet := Fleet.new()
		root.add_child(fleet)
		var row := {"id": 1, "model": 0, "at": Transform3D(Basis(), Vector3(0, 0, -5)), "v": 0.0, "slowing": true}
		fleet.near = 20.0
		fleet.dress([{"folder": folder, "paints": [paints[i]]}], [row])
		fleet.prepare()
		fleet.show_rows([row], 0.0, 0.0, eye)
		var car: Fleet.Car = fleet.cars.get(1)
		check(car != null, "near it is a whole car")
		if car:
			var worn := ["paint", "roof", "seat"].map(func(f): return car.body.finishes[f].get_shader_parameter("pigment"))
			check(worn == want[i].map(func(c): return Color(c)), "whole, %s is %s" % [want[i], worn])
			check(car.body.finishes.roof.get_shader_parameter("metal") == (0.4 if i == 1 else 0.0) and car.body.finishes.seat.get_shader_parameter("metal") == 0.0, "a roof of the same paint shines like it, and a seat does not")
			# Its light copy throws its shadow, in the same place, and a car that must do it alone does so again.
			var throwing := func() -> bool: return car.body.parts.values().any(func(nodes): return nodes.any(func(node): return node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON))
			check(fleet.distant.models[folder].thrown == [car.transform] and not throwing.call(), "a whole car's shadow is thrown twice, or not at all")
			fleet.light_shadows = false
			fleet.show_rows([row], 0.0, 0.0, eye)
			check(fleet.distant.models[folder].thrown.is_empty() and throwing.call(), "nobody throws the car's shadow")
			fleet.light_shadows = true
		fleet.near = 0.1
		fleet.show_rows([row], 0.0, 0.0, eye)
		check(fleet.cars.is_empty() and afar(fleet.distant, folder, 0) == want[i], "far, %s is %s" % [want[i], afar(fleet.distant, folder, 0)])
		check(fleet.distant.models[folder].thrown.size() == 1, "a far car throws one shadow")
		# Between whole and far there may be a richer copy. A folder without one does without.
		check(fleet.distant.models[folder].mid == null and fleet.distant.models[folder].rows.size() == 1, "a middle that nobody made")
		fleet.far_shade = 3.0
		fleet.show_rows([row], 0.0, 0.0, eye)
		check(fleet.distant.models[folder].thrown.is_empty(), "too far off for a shadow")
		fleet.free()
	DirAccess.copy_absolute(folder.path_join("far.glb.bin"), folder.path_join("mid.glb.bin"))
	var three := Fleet.new()
	root.add_child(three)
	three.near = 0.1
	var one := {"id": 1, "model": 0, "at": Transform3D(Basis(), Vector3(0, 0, -5)), "v": 0.0}
	three.dress([{"folder": folder, "paints": [paints[1]]}], [one])
	three.prepare()
	var made: Dictionary = three.distant.models[folder]
	# Out and back again: it changes at 46 m on the way out and at 40 on the way in, is there once, and one light shadow goes with it all the way.
	for step in [[5.0, true], [39.0, true], [44.0, true], [47.0, false], [44.0, false], [39.0, true], [120.0, false]]:
		one.at.origin.z = -step[0]
		three.show_rows([one], 0.0, 0.0, eye)
		check(made.mids.size() == int(step[1]) and made.rows.size() == int(not step[1]), "at %.0f m it is the wrong copy" % step[0])
		check(made.thrown.size() + made.hulls.size() == 1 and made.mid.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "at %.0f m it has %d shadows" % [step[0], made.thrown.size() + made.hulls.size()])
	check(Fleet.Distant.told(made.rows[0]).is_equal_approx(Fleet.Distant.told([one.at, Color("#2040c0"), made.rows[0][2], made.rows[0][3]])) and made.mid.material_override == made.node.material_override, "it changes its colour on the way")
	three.free()
	DirAccess.remove_absolute(folder.path_join("mid.glb.bin"))
	eye.free()
	# All of them side by side are one draw, and a place may name colours that the sheet does not.
	var far := Fleet.Distant.new()
	root.add_child(far)
	far.add(folder)
	for turn in 2:
		far.begin()
		for i in 3: far.put(folder, Transform3D(), Color(want[i][0]), 19, paints[i].get("also", {}))
		far.put(folder, Transform3D(), Color("#ffffff"), 31, {"roof": Color("#123456")})
		far.finish()
	check(far.models.size() == 1 and far.models[folder].sets.size() == 4, "one draw, and each set of colours is told once")
	check(range(3).all(func(i): return afar(far, folder, i) == want[i]) and afar(far, folder, 3) == ["#ffffff", "#123456", "#303030"], "each its own")
	# More sets than there is room for look like the file, and harm nobody.
	far.begin()
	for i in 20: far.put(folder, Transform3D(), Color("#ffffff"), 31, {"roof": Color8(i, 0, 9)})
	far.finish()
	check(afar(far, folder, 0)[1] == "#000009" and afar(far, folder, 19)[1] == "#eeeeee", "the twentieth has the file's roof")
	far.free()


# A taxi that builds on the plain car beside it: a sign more, other covers for the rims, no badge, its own colours, and the base's meshes for the rest.
func built_on_another(work: String) -> void:
	var shelf := work.path_join("shelf")
	var write := func(name: String, sheet: Dictionary, files: Dictionary):
		var folder := shelf.path_join(name)
		DirAccess.make_dir_recursive_absolute(folder)
		for file in files:
			var scene := Node3D.new()
			for key in files[file]:
				var part := MeshInstance3D.new()
				part.name = key
				part.mesh = BoxMesh.new()
				part.mesh.size = Vector3.ONE * files[file][key]
				scene.add_child(part)
			var doc := GLTFDocument.new()
			var state := GLTFState.new()
			doc.append_from_scene(scene, state)
			scene.free()
			FileAccess.open(folder.path_join(file), FileAccess.WRITE).store_buffer(doc.generate_buffer(state))
		FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE).store_string(JSON.stringify(sheet.merged({"id": name})))
		return folder
	var wheel := func(x, z): return {"role": "wheel", "pivot": [x, 0.3, z], "radius": 0.3}
	var body := {"body_paint": 1.0, "body_badge": 0.1, "body_trim": 0.4, "wheel-fl_rim": 0.3, "wheel-rr_rim": 0.3}
	var plain: String = write.call("plain", {"size": [4.0, 1.8, 1.6], "share": 2.0, "credit": "Plain, by somebody", "paints": ["#a01010", "#1010a0"],
		"parts": {"wheel-fl": wheel.call(-0.7, -1), "wheel-fr": wheel.call(0.7, -1), "wheel-rl": wheel.call(-0.7, 1), "wheel-rr": wheel.call(0.7, 1)},
		"finishes": {"paint": {"kind": "paint", "pigment": "#808080"}, "trim": {"kind": "trim", "pigment": "#202020"}, "badge": {"kind": "trim"}, "rim": {"kind": "trim"}}}, {"body.glb.bin": body, "far.glb.bin": body})
	var more := {"body_sign": 0.2, "wheel-fl_cover": 0.31, "body_trim": 0.5}
	var taxi: String = write.call("taxi", {"base": "plain", "without": ["wheel-*_rim", "body_badge"], "share": 0.5, "paints": ["#00b0b0", "#00b0b0"], "plates": [],
		"finishes": {"sign": {"kind": "trim", "pigment": "#f0f0f0"}, "cover": {"kind": "trim"}}}, {"extra.glb.bin": more, "far.glb.bin": {"far_paint": 1.0, "far_sign": 0.2, "far_cover": 0.31, "far_trim": 0.5}, "mid.glb.bin": {"far_paint": 1.0, "far_sign": 0.2}})
	var other: String = write.call("repainted", {"base": "plain", "paints": ["#ffffff", "#eeeeee"]}, {})
	write.call("lost", {"base": "nowhere"}, {})
	write.call("deep", {"base": "taxi"}, {})
	# The sheet: entry by entry where there are entries, and what it does not name is the base's.
	var sheet := Fleet.Car.sheet_of(taxi)
	check(sheet.id == "taxi" and sheet.size == [4.0, 1.8, 1.6] and sheet.credit == "Plain, by somebody" and sheet.share == 0.5 and sheet.parts.size() == 4, "a sheet from two")
	check(sheet.finishes.size() == 6 and sheet.finishes.trim.pigment == "#202020" and Fleet.Car.sheet_of(plain).finishes.size() == 4, "its finishes are added to the base's, not to the base")
	# Whichever is opened first, the same meshes serve both.
	for order in [[plain, taxi], [taxi, plain]]:
		var cars := {}
		for folder in order:
			cars[folder] = Fleet.Car.new()
			root.add_child(cars[folder])
			cars[folder].open(folder, {"throws": false, "probe": false})
		var a: Dictionary = cars[plain].body.parts
		var b: Dictionary = cars[taxi].body.parts
		var names := func(parts): return parts.body.map(func(n): return String(n.name)) + parts["wheel-fl"].map(func(n): return String(n.name))
		var got: Array = names.call(b)
		got.sort()
		check(got == ["body_paint", "body_sign", "body_trim", "wheel-fl_cover"] and not b.has("wheel-rr") and names.call(a).size() == 4, "parts added, replaced and left out: %s" % [got])
		check(cars[plain].body.node("body", "paint").mesh == cars[taxi].body.node("body", "paint").mesh, "one mesh in memory for both")
		check(is_equal_approx(cars[taxi].body.node("body", "trim").mesh.get_aabb().size.x, 0.5) and is_equal_approx(cars[plain].body.node("body", "trim").mesh.get_aabb().size.x, 0.4), "its own trim, and the plain car keeps the old one")
		check(cars[plain].body.finishes.paint != cars[taxi].body.finishes.paint, "but no paint in common")
		for folder in order: cars[folder].free()
	var bare := Fleet.Car.new()
	root.add_child(bare)
	bare.open(other, {"throws": false, "probe": false})
	check(bare.body.parts.body.size() == 3, "one that brings colours alone")
	bare.free()
	# Light copies are its own and whole, or else the base's. Nothing of them is left out by the names of the body's parts.
	var Folder := preload("res://addons/anka_world/vehicles/folder.gd")
	check(Folder.files(taxi, "far.glb.bin") == PackedStringArray([taxi.path_join("far.glb.bin")]) and Folder.files(taxi, "mid.glb.bin") == PackedStringArray([taxi.path_join("mid.glb.bin")]), "a copy of its own stands alone")
	check(Folder.files(other, "far.glb.bin") == PackedStringArray([plain.path_join("far.glb.bin")]) and Folder.files(taxi, "body.glb.bin").size() == 2, "without one it has the base's, and a body from both")
	# In traffic: near, far, and only what is all there.
	var shelf_rows := Fleet.beside(plain)
	check(shelf_rows.map(func(r): return r.folder.get_file()) == ["plain", "repainted", "taxi"] and shelf_rows[2].paints[0] == "#00b0b0" and shelf_rows[2].share == 0.5, "one without its base is not in the traffic, nor one on top of a taxi")
	var fleet := Fleet.new()
	fleet.near = 20.0
	root.add_child(fleet)
	var eye := Camera3D.new()
	root.add_child(eye)
	var rows := range(3).map(func(i): return {"id": i, "model": i, "at": Transform3D(Basis(), Vector3(i * 3, 0, -5)), "v": 0.0})
	fleet.dress(shelf_rows)
	fleet.prepare()
	for i in 20: fleet.show_rows(rows, 0.0, 0.0, eye)
	check(fleet.cars.size() == 3 and fleet.cars[0].body.node("body", "paint").mesh == fleet.cars[2].body.node("body", "paint").mesh, "three whole ones, read on another thread")
	check(fleet.credits() == "Plain, by somebody", "one line for whoever made it")
	fleet.near = 0.1
	fleet.show_rows(rows, 0.0, 0.0, eye)
	var corners := func(folder): return fleet.distant.models[folder].node.multimesh.mesh.surface_get_array_len(0)
	check(fleet.cars.is_empty() and corners.call(plain) == 5 * 24 and corners.call(taxi) == 4 * 24 and corners.call(other) == 5 * 24, "and three far ones")
	check(not fleet.distant.add(shelf.path_join("lost")), "none that lacks its base")
	fleet.free()
	eye.free()


# The colours of paint, roof and seat of a far car, read as distant.gdshader reads them.
func afar(far: Fleet.Distant, folder: String, i: int) -> Array:
	var model: Dictionary = far.models[folder]
	var mesh: ArrayMesh = model.node.multimesh.mesh
	var looks: PackedByteArray = mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
	var baked: PackedColorArray = mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
	var coat := Fleet.Distant.told(model.rows[i])
	var said := roundi(coat.a)
	check(said % 32 & 2, "its brake lamps stay lit")
	var others = model.node.material_override.get_shader_parameter("others")
	var out := []
	# Boxes of 24 corners, in the order of the file.
	for part in 3:
		var slot := looks[part * 24 * 4 + 3]
		var other: Vector4 = others[said / 32 * 4 + slot - 1] if slot and others else Vector4()
		var own := Color(coat, 1.0) if looks[part * 24 * 4 + 2] == 1 or other.w > 1.5 else Color(other.x, other.y, other.z)
		out.append("#" + (own.linear_to_srgb() if other.w > 0.5 or looks[part * 24 * 4 + 2] == 1 else Color(baked[part * 24], 1.0)).to_html(false))
	return out


# What lies on the card, for a renderer without a screen forgets it.
class Card extends "res://addons/anka_world/vehicles/distant.gd":
	var lies := {}
	func _tell(many: MultiMesh, i: int, row, say: Callable) -> void:
		super(many, i, row, say)
		# More room empties it.
		if lies.get(many, [0])[0] != many.instance_count: lies[many] = [many.instance_count, {}]
		lies[many][1][i] = row
	func right(node: MultiMeshInstance3D, wanted: Array) -> bool:
		if node.multimesh.visible_instance_count != wanted.size(): return false
		return range(wanted.size()).all(func(i): return is_same(lies[node.multimesh][1].get(i), wanted[i]))


# Whoever stands is written once, whatever comes and goes round him.
func _card(folder: String) -> void:
	var card := Card.new()
	root.add_child(card)
	card.add(folder)
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var model: Dictionary = card.models[folder]
	# Its shadow has one corner in each place, so that nothing opens when it is drawn a little smaller.
	for f in [folder, "res://assets/cars/volvo_s90", "res://assets/bikes/vinfast_evo200"]:
		var one := card.whole(PackedStringArray([f + "/far.glb.bin"]), Fleet.Car.sheet_of(f))
		var skin := card.sealed(one)
		var corners: PackedVector3Array = skin.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var places := {}
		for p in corners: places[p] = true
		check(places.size() == corners.size() and skin.get_aabb().is_equal_approx(one.get_aabb()) and skin.surface_get_array_index_len(0) == one.surface_get_array_index_len(0), "a shadow with seams, %d corners in %d places" % [corners.size(), places.size()])
		# What fills it sticks out nowhere.
		var full := card.sealed(one, true)
		check(full.get_aabb().is_equal_approx(one.get_aabb()) and full.surface_get_array_index_len(0) - one.surface_get_array_index_len(0) in range(30, 450), "what fills a shadow is larger than the car")
	var wrong := 0
	var written := 0
	for i in 400:
		card.begin()
		for k in dice.randi() % 3:
			var id := dice.randi() % 40
			if dice.randf() < 0.35: card.let(id)
			else:
				card.hold(folder, id)
				card.put(folder, Transform3D(Basis(), Vector3(id, 0, i)), Color.RED, 0, {}, dice.randf() < 0.8, dice.randf() < 0.5)
				card.done()
		for k in dice.randi() % 6: card.put(folder, Transform3D(Basis(), Vector3(-k, 0, i)), Color.BLUE, 1)
		card.finish()
		written += card.written
		for pair in [["node", "rows"], ["shade", "thrown"], ["plain", "hulls"]]:
			if not card.right(model[pair[0]], model.kept[pair[1]] + model[pair[1]]): wrong += 1
	check(wrong == 0, "%d times something else lies on the card than was put" % wrong)
	check(card._held.size() > 10 and written < 400 * 20, "%d written a frame, %d stand" % [written / 400, card._held.size()])
	card.free()


# Most vehicles in a street stand. They are drawn as if each were put again in every frame, but are not.
func standing(work: String) -> void:
	var folder := work.path_join("shelf/plain")
	_card(folder)
	var bike: String = "res://assets/bikes/vinfast_evo200"
	var all := []
	for i in 160: all.append({"id": "stands %d" % i, "model": i % 2, "at": Transform3D(Basis(Vector3.UP, i * 0.7), Vector3(i % 20 * 9.0 - 40.0, 0, i / 20 * 14.0)), "awake": false})
	for row in all: if row.model == 1: row.empty = true
	all[7].paint = "#ff8000"
	var numbers := range(12).map(func(i):
		var one := Image.create(8, 4, false, Image.FORMAT_RGB8)
		one.fill(Color8(i * 6, 0, 0))
		return one)
	var quick := Fleet.new()
	var plain := Fleet.new()
	for one: Fleet in [quick, plain]:
		root.add_child(one)
		one.near = 9.0
		one.far_reach = 130.0
		one.far_shade = 70.0
		one.most = 2
		one.dress([{"folder": folder, "paints": ["#203070", "#c0c0c0"], "plates": numbers, "plate_size": Vector2(0.3, 0.15)}, {"folder": bike, "paints": ["#a02020"]}])
		one.prepare()
	var traffic := Traffic.new()
	quick._traffic = traffic
	quick.standing = all
	var eye := Camera3D.new()
	root.add_child(eye)
	var listed := func(of: Fleet) -> Array:
		var out := []
		for name in of.distant.models:
			var model: Dictionary = of.distant.models[name]
			for list in ["rows", "mids", "thrown", "hulls"]:
				for row in model.kept[list] + model[list]: out.append("%s %s %s" % [name.get_file(), list, row])
		out.append(of.distant._signs_kept.size() + of.distant._signs.size())
		out.sort_custom(func(a, b): return str(a) < str(b))
		return out
	var other := 0
	var written := 0
	var least := INF
	for i in 240:
		eye.position = Vector3(-60.0 + i * 0.5, 1.6, 6.0 + sin(i * 0.05) * 5.0)
		if i == 100:
			# One leaves, one comes, one is moved, and the rest are said anew by whoever parks them.
			all = all.map(func(row): return row.duplicate())
			all.remove_at(40)
			all.append({"id": "new", "model": 0, "at": Transform3D(Basis(), Vector3(0, 0, -9)), "awake": false})
			all[12].at = all[12].at.translated(Vector3(1, 0, 0))
			quick.standing = all
		if i == 150: for one: Fleet in [quick, plain]: one.far_shade = 40.0
		quick.show_at(1 / 30.0, eye)
		plain.show_rows(all, 0.0, 1 / 30.0, eye)
		if listed.call(quick) != listed.call(plain): other += 1
		written += quick.distant.written
		if i % 20 == 19: least = minf(least, quick.distant.written)
	check(other == 0, "in %d of 240 frames those that stand are drawn in another way than if each was put again" % other)
	check(written < 240 * 60, "%d copies written a frame, of %d that stand" % [written / 240, all.size()])
	quick.show_at(1 / 30.0, eye)
	quick.show_at(1 / 30.0, eye)
	check(quick.distant.written < 30, "nothing moves, and %d copies are written" % quick.distant.written)
	quick.show_rows([], 0.0, 0.0, eye)
	check(quick._plate_of.is_empty() and quick._known.is_empty() and quick.distant._held.is_empty(), "somebody stands on after all have gone")
	for node in [quick, plain, eye]: node.free()


# Whole are those that one sees, the largest in the picture first. Whoever turns the head finds them there soon, one after the other, and those behind go only if their places are needed.
func looked_at(work: String) -> void:
	var fleet := Fleet.new()
	root.add_child(fleet)
	fleet.near = 18.0
	fleet.most = 2
	var rows := []
	for spot in [["near", 0.0, -6.0], ["next", 2.5, -9.0], ["third", -3.0, -13.0], ["behind", 0.5, 4.0], ["behind too", -2.5, 7.0], ["far", 0.0, -30.0]]:
		rows.append({"id": spot[0], "model": 0, "at": Transform3D(Basis(), Vector3(spot[1], 0, spot[2])), "v": 0.0})
	fleet.dress([{"folder": work.path_join("shelf/plain"), "paints": ["#203070"]}], rows)
	fleet.prepare()
	var eye := Camera3D.new()
	root.add_child(eye)
	var names := func(): return ",".join(fleet.cars.keys().map(func(id): return str(id)))
	var look := func(angle: float, frames: int) -> int:
		eye.rotation.y = angle
		var swaps := 0
		for i in frames:
			var was: Array = fleet.cars.keys()
			fleet.show_rows(rows, 1.0 / 60, 1.0 / 60, eye)
			for id in fleet.cars: swaps += int(not was.has(id))
			if fleet.cars.size() > was.size() + 1: swaps += 100
		return swaps
	check(look.call(0.0, 1) == 1 and fleet.waits == 1, "one in the first frame, and it says that one is to come: %d" % fleet.waits)
	look.call(0.0, 30)
	check(fleet.cars.has("near") and fleet.cars.has("next") and fleet.cars.size() == 2 and fleet.waits == 0, "the two largest before the eye, and not the nearest, which is behind: " + names.call())
	# A look over the shoulder and back swaps nobody, and neither does an eye that wavers at the edge of a car.
	check(look.call(PI, 45) == 0 and look.call(0.0, 60) == 0, "a glance back changes who is whole: " + names.call())
	check(look.call(PI, 200) == 2 and fleet.cars.has("behind") and fleet.cars.has("behind too"), "who looks back for long finds them whole there: " + names.call())
	look.call(0.0, 200)
	var swaps := 0
	for i in 40: swaps += look.call(0.9 if i % 2 else 1.1, 8)
	check(swaps <= 2, "%d swaps while the eye wavers" % swaps)
	# What a mirror shows counts as seen.
	look.call(0.0, 200)
	fleet.most = 3
	var back := Camera3D.new()
	root.add_child(back)
	back.rotation.y = PI
	back.fov = 30.0
	fleet.eyes = [back]
	look.call(0.0, 60)
	check(fleet.cars.has("behind") and fleet.cars.size() == 3, "who stands in the mirror is whole: " + names.call())
	# For a picture they are there at once. One without traffic has no more to ask.
	fleet.eyes = []
	look.call(0.0, 200)
	eye.rotation.y = PI
	var traffic := Traffic.new()
	fleet._traffic = traffic
	fleet.distant.add_child(Node3D.new())
	fleet.standing = rows
	fleet.complete(eye)
	check(fleet.cars.has("behind") and fleet.cars.has("behind too") and fleet.waits == 0, "all whole for a picture: " + names.call())
	check(is_equal_approx(fleet.distant.models.values()[0].node.material_override.get_shader_parameter("coat_rough"), 0.35), "the coat of copies")
	for node in [fleet, eye, back]: node.free()


# Who has no light copy is not there at all until he is whole, so he does not wait: one a frame, without a pause.
func without_copies() -> void:
	var fleet := Fleet.new()
	root.add_child(fleet)
	var eye := Camera3D.new()
	root.add_child(eye)
	var rows := range(4).map(func(i): return {"id": i, "model": 0, "at": Transform3D(Basis(), Vector3(i * 3, 0, -8)), "v": 0.0})
	fleet.dress([{"folder": OWN, "paints": ["#203070"]}])
	for i in 4:
		fleet.show_rows(rows, 0.0, 0.0, eye)
		check(fleet.cars.size() == i + 1, "%d of %d without copies" % [fleet.cars.size(), i + 1])
	for node in [fleet, eye]: node.free()


# The paint of all vehicles near mirrors one picture of the street: whole ones say where they stand, light copies use it and are in it, and who looks back over his tail sees them.
func mirrored(work: String) -> void:
	var mirror := Fleet.Car.Surroundings.new()
	root.add_child(mirror)
	mirror.share()
	var fleet := Fleet.new()
	root.add_child(fleet)
	fleet.near = 13.0
	fleet.most = 3
	fleet.mirror = mirror
	var rows := range(5).map(func(i): return {"id": i, "model": 0, "at": Transform3D(Basis(), Vector3(i * 6.0 + 3.0, 0, 0)), "v": 0.0})
	fleet.dress([{"folder": work.path_join("shelf/plain"), "paints": ["#203070"]}], rows)
	fleet.prepare()
	var eye := Camera3D.new()
	root.add_child(eye)
	eye.look_at_from_position(Vector3.ZERO, Vector3.RIGHT)
	for i in 20:
		mirror._spots.clear()
		fleet.show_rows(rows, 0.0, 0.0, eye)
	check(fleet.cars.size() == 2 and mirror._spots.size() == 2, "%d whole ones, %d roofs" % [fleet.cars.size(), mirror._spots.size()])
	mirror.about(Vector3(0, 1.6, 0), 1.0)
	check(absf(mirror.global_position.x - 3.0) < 0.5 and mirror.global_position.y > 1.0, "over the first: %s" % mirror.global_position)
	var layers := {}
	for node in fleet.cars[0].find_children("*", "MeshInstance3D", true, false): layers[node.layers] = true
	check(layers.size() == 1 and layers.keys()[0] & mirror.cull_mask == 0 and layers.keys()[0] & Fleet.Car.Surroundings.LAYER and layers.keys()[0] & ~Fleet.Car.Surroundings.LAYER, "layers of a whole one %s" % [layers.keys()])
	var far: MultiMeshInstance3D = fleet.distant.models.values()[0].node
	check(far.layers & mirror.cull_mask and far.layers & Fleet.Car.Surroundings.LAYER, "layers of a light one %d" % far.layers)
	# A richer copy mirrors the street and is not in the picture. The light one stands there for it, and no camera sees that.
	for model in fleet.distant.models.values():
		if model.mid == null: continue
		check(model.mid.layers & mirror.cull_mask == 0 and model.mid.layers & Fleet.Car.Surroundings.LAYER and model.mid.layers & 0xFFFFF, "layers of a richer one %d" % model.mid.layers)
		check(model.low.layers & mirror.cull_mask and model.low.layers & 0xFFFFF == 0, "layers of what stands for it %d" % model.low.layers)
		check(model.low.multimesh.visible_instance_count == model.mid.multimesh.visible_instance_count, "%d richer ones, %d for the paint" % [model.mid.multimesh.visible_instance_count, model.low.multimesh.visible_instance_count])
	for node in [fleet, eye, mirror]: node.free()


# Sixty cars and scooters, and a row at the kerb: the nearest are whole, the rest are one draw for each shape.
func crowded(town: Town, work: String) -> void:
	var moped := work.path_join("moped")
	DirAccess.make_dir_recursive_absolute(moped)
	var scene := Node3D.new()
	for name in ["body_paint", "body_tail", "body_rubber"]:
		var part := MeshInstance3D.new()
		part.name = name
		part.mesh = BoxMesh.new()
		scene.add_child(part)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_scene(scene, state)
	FileAccess.open(moped.path_join("far.glb.bin"), FileAccess.WRITE).store_buffer(doc.generate_buffer(state))
	scene.free()
	FileAccess.open(moped.path_join("sheet.json"), FileAccess.WRITE).store_string(JSON.stringify({"size": [1.9, 0.7, 1.1], "finishes": {"paint": {"kind": "paint"}, "tail": {"kind": "lamp"}, "rubber": {"kind": "trim"}},
		"rider": {"hip": [0, 0.8, 0.2]}, "plates": [{"center": [0, 0.5, 0.9], "size": [0.2, 0.15]}]}))
	var numbers := []
	for i in 40:
		var one := Image.create(8, 4, false, Image.FORMAT_RGB8)
		one.fill(Color8(i * 6, 0, 0))
		numbers.append(one)
	var models := [
		{"folder": OWN, "paints": [{"pigment": "#aa1010", "metal": 0.2, "flake": 0.5}, "#102030"], "plates": numbers.slice(0, 20), "plate_size": Vector2(0.33, 0.165), "fronts": numbers.slice(20), "front_size": Vector2(0.52, 0.11), "share": 1.0},
		{"folder": OWN, "size": [3.2, 1.7, 1.65], "paints": ["#20b0b0"], "share": 1.0},
		{"folder": moped, "axles": 1.3, "share": 2.0, "gap": 0.7, "headway": 1.0, "riders": {"cast": 4, "two": 0.4, "helmet": 1.0, "helmets": ["#ff0000", "#00ff00"]}}]
	var kinds := Fleet.kinds(models)
	check(is_equal_approx(kinds[1].length, 3.2) and absf(kinds[1].axles - 2.9405 * 3.2 / 5.001) < 0.001 and kinds[2].width == 0.7 and not kinds[2].has("riders"), "a borrowed shape is as long as it is said to be, %s" % [kinds[1]])
	var traffic := Traffic.new()
	traffic.setup(town.network(), 5)
	traffic.ground = town.footing
	traffic.fill(60, kinds)
	var fleet := Fleet.new()
	fleet.near = 60.0
	fleet.most = 4
	root.add_child(fleet)
	fleet.setup(traffic, models)
	check(fleet.cars.is_empty(), "none is made at once")
	fleet.prepare()
	var eye := Camera3D.new()
	root.add_child(eye)
	eye.position = traffic.pose(traffic.vehicles[0]).origin + Vector3.UP * 1.6
	var there := Transform3D(Basis(), eye.position + Vector3(4, -1.6, 0))
	fleet.standing = [{"id": "kerb", "model": 0, "at": there, "awake": false}, {"id": "bike", "model": 2, "at": there.translated(Vector3(3, 0, 0)), "awake": false, "empty": true, "lean": 0.14}]
	var most := 0
	var worst := 0
	var floats := 0
	var flips := 0
	var was := {}
	var lean := 0.0
	for i in 60 * 30:
		traffic.step(1.0 / 60)
		fleet.show_at(1.0 / 60, eye, {"daylight": 1.0})
		most = maxi(most, fleet.cars.size())
		var drawn: int = fleet.cars.size()
		for folder in fleet.distant.models: drawn += fleet.distant.models[folder].rows.size() + fleet.distant.models[folder].mids.size()
		worst = maxi(worst, absi(drawn - traffic.vehicles.filter(func(v): return not v.away).size() - 2))
		# Whoever is near enough throws one shadow, and nobody two: the copy that only throws, for whole and light ones alike.
		var own: int = fleet.cars.values().filter(func(car): return car.body.parts.values().any(func(nodes): return nodes.any(func(node): return node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON))).size()
		var throw := own
		for folder in fleet.distant.models: throw += fleet.distant.models[folder].thrown.size() + fleet.distant.models[folder].hulls.size()
		var near: int = 2 + traffic.vehicles.filter(func(v): return not v.away and traffic.pose(v).origin.distance_to(eye.position) < fleet.far_shade).size()
		floats = maxi(floats, absi(throw - near) + own)
		for id in fleet.cars:
			if not was.has(id): flips += 1
		was = fleet.cars.duplicate()
		for id in fleet._lean: lean = maxf(lean, absf(fleet._lean[id]))
	check(most == 4, "%d whole cars at once" % most)
	check(worst == 0, "each is drawn once, whole or far, %d too many or too few" % worst)
	check(floats == 0, "%d vehicles float, or throw two shadows" % floats)
	check(flips < 60, "none flickers between the two, %d changes in half a minute" % flips)
	var draws := fleet.find_children("*", "MultiMeshInstance3D", true, false)
	var thrown := draws.filter(func(node): return node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	var richer: int = fleet.distant.models.values().filter(func(model): return model.mid != null).size()
	check(draws.size() == 8 + richer * 2 and thrown.size() == 4 and draws.filter(func(node): return node.layers & 0xFFFFF).size() == 8 + richer, "one draw for each shape and one for its richer copy, with one more that only paint sees, one for its shadow, one for that of its hull, one for the plates and one for the dark under all of them")
	check(lean > 0.02 and lean < 0.61, "riders lean into bends, %.2f" % lean)
	var riding := traffic.vehicles.filter(func(v): return v.kind.model == 2 and not v.away)
	check(fleet.riders.size() >= riding.size() and fleet.riders.size() < riding.size() * 2, "%d people on %d scooters, and nobody on the one at the kerb" % [fleet.riders.size(), riding.size()])
	var first: Dictionary = fleet.riders[0]
	check(first.clip == "ride" and first.who < 4 and first.helmet and first.at.origin.distance_to(eye.position) < 900.0, "a rider as the crowd wants one")
	# Near and far the same number, and the front shows the one that belongs to it.
	var car: Fleet.Car = fleet.cars.get("kerb")
	check(car != null and car._braking >= 0.0 and car.body.finishes.drl.get_shader_parameter("power") == 0.0, "one at the kerb is whole and dark")
	if car:
		var own = fleet._plate_of.kerb
		var shown := func(front): return car._model.get_children().filter(func(n): return n is MeshInstance3D and n.mesh is BoxMesh and (n.basis.z.z < 0) == front)[0]
		var red := func(node): return roundi(node.get_child(0).material_override.albedo_texture.get_image().get_pixel(2, 2).r * 255.0)
		check(red.call(shown.call(false)) == numbers.find(own) * 6 and red.call(shown.call(true)) == (numbers.find(own) + 20) * 6 and is_equal_approx(shown.call(true).mesh.size.x, 0.52), "both its plates have one number")
		var paint: Dictionary = fleet._paint("kerb", models[0])
		check(car.body.finishes.paint.get_shader_parameter("pigment") == Color(paint.pigment), "its own paint")
		fleet.near = 0.1
		fleet.show_at(1.0 / 60, eye, {})
		check(fleet.cars.is_empty() and fleet._plate_of.kerb == own and fleet._paint("kerb", models[0]) == paint, "the same car from afar")
	# Lamps of far ones.
	var lit := func(row: Dictionary, now: Dictionary) -> int:
		fleet.show_rows([{"id": 1, "model": 0, "at": there, "v": 0.0}.merged(row, true)], 0.0, 0.0, eye, now)
		var seen: Array = fleet.distant.models[OWN].rows + fleet.distant.models[OWN].mids
		check(seen.size() == 1, "one car is %d light copies" % seen.size())
		return seen[0][2]
	check(lit.call({}, {}) == 1 and lit.call({"slowing": true}, {"daylight": 0.0}) == 19 and lit.call({"awake": false}, {"daylight": 0.0}) == 0, "far ones show their lamps too")
	check(fleet.distant._signs.size() == 2, "and their plates")
	# Nothing flies off, whatever comes and goes.
	fleet.show_rows([], 0.0, 0.0, eye)
	check(fleet._known.is_empty() and fleet._plate_of.is_empty() and fleet.riders.is_empty(), "nobody left")
	fleet.free()
	eye.free()
