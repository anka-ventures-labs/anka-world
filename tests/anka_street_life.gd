extends SceneTree
# Traffic around an eye, cars at the kerb, people on footways, plates and whole cars, in the invented towns of tests/streets.py:
# godot --script tests/anka_street_life.gd -- WORK

const Town := preload("res://addons/anka_world/streets/town.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Around := preload("res://addons/anka_world/streets/around.gd")
const Parked := preload("res://addons/anka_world/streets/parked.gd")
const Strollers := preload("res://addons/anka_world/streets/strollers.gd")
const Contact := preload("res://addons/anka_world/vehicles/contact.gd")
const Plates := preload("res://addons/anka_world/vehicles/plates.gd")
const Motorcar := preload("res://addons/anka_world/vehicles/motorcar.gd")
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
	plates()
	motorcar()
	for name in ["town_right", "town_left"]:
		var town := Town.new()
		root.add_child(town)
		town.open(args[0].path_join(name))
		around(town, name)
		parked(town, name)
		strollers(town, name)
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


func plates() -> void:
	var random := RandomNumberGenerator.new()
	random.seed = 2
	var says := Plates.invent({"places": ["29"], "series": "K", "digits": 5}, random)
	check(says.length() == 8 and says.begins_with("29K") and says.right(5).is_valid_int(), "a car's number: " + says)
	check(Plates.invent({"places": ["29"], "series": "K", "second": true, "digits": 5}, random).length() == 9, "a motorbike's has a digit more")
	check(Plates.encode("0AZ") == [1, 11, 36, 0, 0, 0, 0, 0, 0], "signs and what is left over")
	# Two signs share a number that a half float holds exactly.
	check(36 * 40 + 36 < 2048, "too many signs for one number")
	var page := Plates.alphabet(ThemeDB.fallback_font)
	var full := 0
	for i in 36:
		var dark := 0
		for y in range(0, 128, 4):
			for x in range(0, 80, 4): dark += int(page.get_pixel(i % 8 * 80 + x, i / 8 * 128 + y).r > 0.5)
		if dark > 25: full += 1
	check(full == 36, "%d signs of 36 are drawn" % full)


# A made-up van in a folder of its own, steered from the right.
func motorcar() -> void:
	var folder := OS.get_user_data_dir().path_join("anka_van")
	DirAccess.make_dir_recursive_absolute(folder)
	var scene := Node3D.new()
	for name in ["body_paint", "body_tail", "wheel-fl_rubber", "wheel-rl_rubber", "wheel-fr_rubber", "door-fr_paint"]:
		var part := MeshInstance3D.new()
		part.name = name
		part.mesh = BoxMesh.new()
		scene.add_child(part)
		part.owner = scene
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_scene(scene, state)
	doc.write_to_filesystem(state, folder.path_join("van.glb"))
	DirAccess.rename_absolute(folder.path_join("van.glb"), folder.path_join("body.glb.bin"))
	scene.free()
	var sheet := {"parts": {"wheel-fl": {"role": "wheel", "pivot": [-0.8, 0.35, -1.5], "radius": 0.35}, "wheel-fr": {"role": "wheel", "pivot": [0.8, 0.35, -1.5], "radius": 0.35}, "wheel-rl": {"role": "wheel", "pivot": [-0.8, 0.35, 1.5], "radius": 0.35},
			"door-fr": {"role": "door", "pivot": [0.9, 0.5, -1.2], "angle": 1.1}},
		"finishes": {"paint": {"kind": "paint", "pigment": "#204060"}, "rubber": {"kind": "trim"}, "tail": {"kind": "lamp"}}, "paints": {"red": {"pigment": "#aa1010"}}}
	FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE).store_string(JSON.stringify(sheet))
	var car := Motorcar.new()
	root.add_child(car)
	check(not car.open(folder.path_join("nobody")), "a folder without a car")
	check(car.open(folder), "a folder with one")
	check(absf(car.axle - 3.0) < 0.001 and absf(car.track - 1.6) < 0.001, "axles and track come from the wheels")
	car.paint("red")
	check(car.body.finishes.paint.get_shader_parameter("pigment").is_equal_approx(Color("#aa1010")), "another colour by name")
	for i in 60: car.roll(1.0 / 60, 3.0, 0.3, 0.0)
	var left: Node3D = car.body.parts["wheel-fl"][0]
	var right: Node3D = car.body.parts["wheel-fr"][0]
	var rear: Node3D = car.body.parts["wheel-rl"][0]
	check(absf(car.spin["wheel-rl"]) > 6.0 or car.spin["wheel-rl"] != 0.0, "wheels turn")
	# Turning left, the left wheel is the inner one and stands sharper.
	var angle := func(node: Node3D) -> float: return absf(asin(clampf(node.basis.x.z, -1.0, 1.0)))
	check(angle.call(left) > angle.call(right) and angle.call(right) > 0.1 and angle.call(rear) < 0.05, "inner %.2f, outer %.2f, rear %.2f" % [angle.call(left), angle.call(right), angle.call(rear)])
	car.doors["door-fr"] = 1.0
	car.roll(0.01, 0.0, 0.0, 0.0)
	check(absf(car.body.parts["door-fr"][0].basis.get_euler().y - 1.1) < 0.01, "the door is open")
	car.lamps({"on": true, "slow": true, "night": 1.0, "throw": false})
	check(car.beam == null and car.body.finishes.tail.get_shader_parameter("power") > 2.0, "it brakes, and its lamps throw no light")
	car.lamps({"on": true, "night": 1.0})
	check(car.beam != null and car.beam.visible, "now they do")
	car.free()
	Motorcar.forget()
