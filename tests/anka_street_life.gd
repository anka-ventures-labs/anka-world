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
		round_of_stops(town, name)
		if name == "town_right": crowded(town, args[0])
		town.free()
	if failed == 0: print("ANKA STREET LIFE OK")
	quit(mini(failed, 1))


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
	var sudden := 0
	var most := 0
	some.came.connect(func(v): if traffic.pose(v).origin.distance_to(eye.at) < 44.0: sudden += 1)
	for i in 30 * 120:
		if i == 30 * 60: eye.at += Vector3(70, 0, 30)
		some.step(1.0 / 30, eye.at)
		traffic.step(1.0 / 30)
		most = maxi(most, some.mine.size())
	check(sudden == 0, "%s: %d turned up where somebody looked" % [name, sudden])
	check(most <= 14 and some.mine.size() > 5, "%s: %d are there, at most %d" % [name, some.mine.size(), most])
	check(other.is_empty() or traffic.vehicles.any(func(v): return is_same(v, other)), name + ": a stranger was taken away")
	check(some.turned_up > 14, name + ": nobody new came")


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
	var ids := func(all): 
		var out: Array = all.map(func(c): return [c.id, c.at])
		out.sort_custom(func(a, b): return a[0] < b[0])
		return out
	check(ids.call(one.cars) == ids.call(two.cars), name + ": other cars after a walk round the block")
	for car in one.cars:
		check(town.footing.body_clear(car.flat, Vector2(0.9, 2.2)), "%s: a car in a wall at %s" % [name, car.at.origin])
		var lane := int(String(car.id).get_slice("/", 0))
		var off: float = net.project(lane, car.flat.origin).off
		check(signf(off) == (1.0 if net.side == "right" else -1.0) and absf(off) > 1.8, "%s: %.1f m from the middle of its lane" % [name, off])
	for i in one.cars.size():
		for j in i: check(Contact.overlap(one.cars[i].flat, one.cars[j].flat, Vector2(0.9, 2.2), Vector2(0.9, 2.2)).depth <= 0.0, name + ": two cars in one place")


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
	var metres := 0.0
	var jumps := 0
	var wet := 0
	var slides := 0.0
	for i in 30 * 60:
		var was := {}
		for one in some.people: was[one.id] = [one.body, one.phase]
		some.step(1.0 / 30, eye, null)
		for one in some.people:
			if not was.has(one.id): continue
			var went: float = was[one.id][0].distance_to(one.body)
			metres += went
			if went > 0.12: jumps += 1
			if town.footing.kind(one.body.x, one.body.z) in [0, 3, 4]: wet += 1
			if one.clip == "walk": slides = maxf(slides, absf(fposmod(one.phase - was[one.id][1] + 0.5, 1.0) - 0.5 - Vector2(went, 0).x / 1.3))
	check(metres > 200.0, "%s: %.0f m walked in a minute" % [name, metres])
	check(jumps == 0, "%s: %d jumps" % [name, jumps])
	check(wet == 0, "%s: %d times in a wall, in water or off the map" % [name, wet])
	check(slides < 0.03, "%s: feet slide by %.3f of a round" % [name, slides])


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
	var buses := Buses.new()
	check(buses.setup(traffic, kind, stops, 2, 5.0, 4) and buses.all.size() > 0, name + ": buses")
	var served := 0
	var stood := 0.0
	for i in 30 * 240:
		var was := buses.all.map(func(b): return b.next)
		buses.step(1.0 / 30)
		traffic.step(1.0 / 30)
		for k in buses.all.size():
			var v: Dictionary = buses.all[k].v
			if buses.all[k].next != was[k]:
				served += 1
				check(absf(v.s - stops[was[k]].s) < 4.0 and v.lane == stops[was[k]].lane, "%s: it left from a stop, %.1f m off" % [name, v.s - stops[was[k]].s])
			if v.v < 0.05: stood += 1.0 / 30
	check(served >= 4 and stood > served * 4.0, "%s: %d stops served, %.0f s stood" % [name, served, stood])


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
	var flips := 0
	var was := {}
	var lean := 0.0
	for i in 60 * 30:
		traffic.step(1.0 / 60)
		fleet.show_at(1.0 / 60, eye, {"daylight": 1.0})
		most = maxi(most, fleet.cars.size())
		var drawn: int = fleet.cars.size()
		for folder in fleet.distant.models: drawn += fleet.distant.models[folder].rows.size()
		worst = maxi(worst, absi(drawn - traffic.vehicles.filter(func(v): return not v.away).size() - 2))
		for id in fleet.cars:
			if not was.has(id): flips += 1
		was = fleet.cars.duplicate()
		for id in fleet._lean: lean = maxf(lean, absf(fleet._lean[id]))
	check(most == 4, "%d whole cars at once" % most)
	check(worst == 0, "each is drawn once, whole or far, %d too many or too few" % worst)
	check(flips < 60, "none flickers between the two, %d changes in half a minute" % flips)
	check(fleet.find_children("*", "MultiMeshInstance3D", true, false).size() == 3, "one draw for each shape, and one for the plates")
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
		return fleet.distant.models[OWN].rows[0][2]
	check(lit.call({}, {}) == 1 and lit.call({"slowing": true}, {"daylight": 0.0}) == 19 and lit.call({"awake": false}, {"daylight": 0.0}) == 0, "far ones show their lamps too")
	check(fleet.distant._signs.size() == 2, "and their plates")
	# Nothing flies off, whatever comes and goes.
	fleet.show_rows([], 0.0, 0.0, eye)
	check(fleet._known.is_empty() and fleet._plate_of.is_empty() and fleet.riders.is_empty(), "nobody left")
	fleet.free()
	eye.free()
