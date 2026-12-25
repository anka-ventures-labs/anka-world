extends SceneTree
## Cars that are wrecked: the metal against the measurements of crash tests, what breaks and what does not, how it drives, and whole again. With towns of tests/streets.py also a ride into walls and others.
##   godot --headless --fixed-fps 60 --path . --script tests/anka_wrecks.gd -- WORK/town_right WORK/town_left

const Blow := preload("res://addons/anka_world/blow.gd")
const Bumps := preload("res://addons/anka_world/streets/bumps.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Hulls := preload("res://addons/anka_world/streets/hulls.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Wreck := preload("res://addons/anka_world/vehicles/wreck.gd")
const Wrecks := preload("res://addons/anka_world/streets/wrecks.gd")
const CARS := ["model_y", "vw_t1", "wrangler_jk", "defender_110", "porsche_930", "volvo_s90"]
const OWN := "res://assets/cars/model_y"
const WALL := 0.5 * 2163.5 * 15.73 * 15.73 # J: 2163.5 kg at 56.63 km/h, NHTSA test 11288
const HEAD_ON := [Vector3(0, 0.5, -2.4), Vector3.BACK]

var failed := 0


class Hard:
	func struck(_blow: Dictionary) -> Dictionary: return {}


class Heavy:
	func mass() -> float: return 75.0
	func struck(_blow: Dictionary) -> Dictionary: return {"part": "LeftUpperLeg"}


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	push_error(what)


func near(got: float, want: float, off: float, what: String) -> void: check(absf(got - want) <= off, "%s: %.3f and not %.3f" % [what, got, want])


func _initialize() -> void: run.call_deferred()


func run() -> void:
	metal()
	breaks()
	others()
	limits()
	kept()
	await worn()
	await hull()
	for folder in OS.get_cmdline_user_args(): await riding(folder)
	if failed == 0: print("ANKA WRECKS OK")
	quit(mini(failed, 1))


func came() -> Dictionary: return {"broke": [], "flat": []}


# How far the front went at a place across, as such a test measures it: where the surface was and where it is.
func front(w: Wreck, x: float) -> float:
	var i := clampi(roundi((x - w.form.from.x) / w.form.step.x), 0, w.form.many.x - 1)
	var deep := INF
	for j in range(1, 4): deep = minf(deep, w.form.near[0][i + j * w.form.many.x])
	return w.at(Vector3(x, 0.5, w.form.from.z + deep)).z


func metal() -> void:
	var w := Wreck.new(OWN)
	var got := came()
	check(w.whole() and w.at(Vector3(0, 0.5, -2.3)) == Vector3.ZERO, "a new one is bent")
	w.press(HEAD_ON[0], HEAD_ON[1], WALL, {}, got)
	var c := [-0.695, -0.417, -0.139, 0.139, 0.417, 0.695].map(func(x): return front(w, x))
	near((c[0] * 0.5 + c[1] + c[2] + c[3] + c[4] + c[5] * 0.5) / 5.0, 0.409, 0.04, "mean depth at 56.6 km/h")
	for i in 6: near(c[i], [0.345, 0.420, 0.425, 0.415, 0.421, 0.380][i], 0.08, "C%d" % (i + 1))
	near((w.wheel("wheel-fl").z + w.wheel("wheel-fr").z) * 0.5, 0.095, 0.035, "the front wheels go back")
	check(w.wheel("wheel-rl") == Vector3.ZERO and w.at(Vector3(0.7, 1.0, 0.3)).length() < 0.001, "the cabin gave way")
	check(not got.broke.has("tempered") and not got.broke.has("laminated") and got.flat.is_empty(), "glass broke that did not in the test: %s" % [got])
	check(w.at(Vector3(0, 0.95, -1.75)).y > 0.12 and w.at(Vector3(0.9, 0.8, -1.75)).y < w.at(Vector3(0, 0.95, -1.75)).y * 0.4, "the bonnet does not fold up: %.2f" % w.at(Vector3(0, 0.95, -1.75)).y)
	check(w.limits().dead, "it drives on after that")
	# Another car that was 58 cm in, 61 at most, had small cracks from the corners of its bonnet (test 14439).
	got = came()
	w.heal()
	w.press(HEAD_ON[0], HEAD_ON[1], 480e3, {}, got)
	near(w.depth[0], 0.6, 0.03, "the deeper test")
	check(got.broke.has("laminated") and not got.broke.has("tempered") and w.cracks.all(func(c): return c.w < 0.5 and c.y < 1.2 and absf(c.x) > 0.4), "its windscreen: %s" % [w.cracks])
	# As the speed, so the depth. Nothing below 8 km/h, and small blows add up to no more than one that has all their work.
	var last := 0.0
	for kmh in [20.0, 40.0, 60.0, 90.0, 130.0]:
		w.heal()
		w.press(HEAD_ON[0], HEAD_ON[1], 0.5 * 2163.5 * pow(kmh / 3.6, 2))
		check(w.depth[0] > last + 0.08 and w.depth[0] < 1.6, "%d km/h: %.2f after %.2f" % [kmh, w.depth[0], last])
		last = w.depth[0]
	w.heal()
	check(w.press(HEAD_ON[0], HEAD_ON[1], 0.5 * 2163.5 * pow(7.0 / 3.6, 2)) == 0.0 and w.whole(), "a bumper takes no 7 km/h")
	for i in 4: w.press(HEAD_ON[0], HEAD_ON[1], WALL * 0.25)
	near(w.depth[0], 0.45, 0.06, "four times a quarter")
	# A post goes in deeper than a wall, and only where it stands.
	w.heal()
	w.press(Vector3(0.5, 0.5, -2.4), Vector3.BACK, 100e3, {"wide": 0.15})
	var at_post := front(w, 0.5)
	var beside := front(w, -0.6)
	w.heal()
	w.press(HEAD_ON[0], HEAD_ON[1], 100e3)
	check(at_post > front(w, 0.5) * 1.5 and beside < at_post * 0.5, "a post: %.2f, beside it %.2f, a wall %.2f" % [at_post, beside, front(w, 0.5)])
	# A crooked wall takes the corner that it meets.
	w.heal()
	w.press(Vector3(-0.9, 0.5, -2.4), Vector3.BACK, 60e3, {"normal": Vector3(0.5, 0, 0.87)})
	check(front(w, -0.7) > front(w, 0.7) + 0.1, "a crooked wall: %.2f and %.2f" % [front(w, -0.7), front(w, 0.7)])
	# From the side at 62 km/h (test 10083, a Model X), and from behind (test 5088).
	w.heal()
	got = came()
	w.press(Vector3(-1, 0.6, -0.35), Vector3.RIGHT, 27e3, {"wide": 0.84, "low": 0.33, "high": 0.84}, got)
	near(w.at(Vector3(-0.95, 0.71, -0.35)).x, 0.194, 0.04, "a door")
	near(w.at(Vector3(-0.95, 0.993, -0.35)).x, 0.107, 0.05, "its window sill")
	near(w.at(Vector3(-0.6, 1.5, -0.35)).x, 0.01, 0.02, "the roof above")
	check(w.at(Vector3(0.9, 0.7, -0.35)).length() < 0.01 and got.broke.has("tempered") and not got.broke.has("laminated"), "from the side: %s" % [got])
	w.heal()
	w.press(Vector3(0, 0.5, 2.4), Vector3.FORWARD, 83e3)
	near(-w.at(Vector3(0, 0.6, w.form.from.z + w.form.size.z - 0.1)).z, 0.16, 0.025, "the tail")
	# From above, and what makes no sense.
	w.heal()
	check(w.press(Vector3(0, 1.6, 0), Vector3.DOWN, 20e3) > 0.03 and w.at(Vector3(0, 1.5, 0)).y < -0.03, "the roof bears all")
	w.heal()
	check(w.press(HEAD_ON[0], HEAD_ON[1], 0.0) == 0.0 and w.press(Vector3(50, 0, 0), Vector3.BACK, 1e5, {"wide": 0.2}) == 0.0 and w.whole(), "a blow beside it bends it")


func breaks() -> void:
	var w := Wreck.new(OWN)
	var here := Transform3D(Basis(Vector3.UP, 1.1), Vector3(5, 1, -7))
	var shot := func(at: Vector3, way: Vector3, energy := 1800.0, kind := "shot") -> Dictionary: return w.hit(Blow.of(here * at, here.basis * way, energy, 6.0, kind), here)
	var pane: Dictionary = w.form.panes.filter(func(p): return p.finish == "pane-l")[0]
	var told := []
	w.broke.connect(func(what, box): told.append([what, box]))
	var got: Dictionary = shot.call(pane.box.get_center(), Vector3.RIGHT)
	check(got.broke == ["tempered"] and told.size() == 1 and told[0][1] == pane.box, "a side window that was shot: %s" % [got])
	check(shot.call(pane.box.get_center(), Vector3.RIGHT).broke.is_empty() and told.size() == 1, "it breaks twice")
	var screen: Dictionary = w.form.panes.filter(func(p): return p.finish == "windscreen")[0]
	got = shot.call(screen.box.get_center(), Vector3.BACK)
	check(got.broke == ["laminated"] and w.cracks.size() == 1 and w.cracks[0].w < 0.2 and w.gone.size() == 1, "a windscreen that was shot: %s" % [got])
	shot.call(screen.box.get_center() + Vector3(0.4, 0, 0), Vector3.BACK, 150.0, "blunt")
	check(w.cracks.size() == 2 and w.cracks[1].w > w.cracks[0].w, "a club cracks it no wider than a bullet")
	for i in 20: w.crack(Vector3(i * 0.06, 1.2, -0.8), 0.1)
	check(w.cracks.size() == 8, "%d cracks" % w.cracks.size())
	# The hole in a door is impact.gd's. A club dents it.
	check(shot.call(Vector3(-0.95, 0.7, 0), Vector3.RIGHT).crush == 0.0 and w.depth[2] == 0.0, "a bullet dents a door")
	got = shot.call(Vector3(-0.97, 0.7, 0.2), Vector3.RIGHT, 150.0, "blunt")
	near(got.crush, 0.039, 0.01, "a club")
	near(shot.call(Vector3(0.97, 0.7, 0.2), Vector3.LEFT, 600.0, "blunt").crush, 0.079, 0.015, "a sledgehammer")
	# Air out of a tyre, not out of a rim, and not by a fist.
	var wheel: Dictionary = w.form.wheels["wheel-fl"]
	check(shot.call(wheel.at + Vector3(-0.1, 0, 0), Vector3.RIGHT).flat.is_empty() and shot.call(wheel.at + Vector3(-0.1, 0.32, 0), Vector3.RIGHT, 90.0, "blunt").flat.is_empty(), "a rim holds the air")
	check(shot.call(wheel.at + Vector3(-0.1, 0.32, 0), Vector3.RIGHT).flat == ["wheel-fl"] and w.flat.size() == 1, "a tyre that was shot is full")
	# A blast takes the windows that see it.
	w.heal()
	var from := Vector3(-3.0, 0.5, 0)
	got = w.hit(Blow.of(here * Vector3(-0.9, 0.8, 0), here.basis * Vector3.RIGHT, 0.0, 50.0, "blast", {"share": 0.6, "from": here * from}), here)
	var sides := w.gone.keys().map(func(i): return w.form.panes[i]).filter(func(p): return p.what == "tempered").map(func(p): return signf(p.box.get_center().x))
	check(sides.size() >= 2 and not sides.has(1.0), "a blast from the left breaks %s" % [sides])
	var once := told.size()
	w.hit(Blow.of(here * Vector3(-0.9, 0.8, 0), here.basis * Vector3.RIGHT, 0.0, 50.0, "blast", {"share": 0.6, "from": here * from}), here)
	check(told.size() == once, "the next blast breaks them again")
	w.heal()
	w.hit(Blow.of(here * Vector3(-0.9, 0.8, 0), here.basis * Vector3.RIGHT, 0.0, 5.0, "blast", {"share": 0.05}), here)
	check(w.whole(), "and one far away does")


func others() -> void:
	for name in CARS:
		var w := Wreck.new("res://assets/cars/" + name)
		var screens: Array = w.form.panes.filter(func(p): return p.what == "laminated" and p.box.get_center().z < 0.1 and absf(p.normal.z) >= 0.15)
		check(screens.size() == (2 if name == "vw_t1" else 1), "%s has %d windscreens" % [name, screens.size()])
		check(w.form.panes.filter(func(p): return p.what == "tempered").size() >= 4 and w.form.wheels.size() == 4, name + " has no windows or wheels")
		for side in [-1.0, 1.0]: check(w.form.panes.any(func(p): return p.what == "lamp" and p.box.get_center().z < 0.0 and p.box.get_center().x * side > 0.0), name + " lacks a lamp")
		w.press(HEAD_ON[0], HEAD_ON[1], 0.5 * 1500.0 * 15.6 * 15.6)
		check(w.depth[0] > 0.25 and w.depth[0] < 0.6 and w.dark().has("fl") and w.dark().has("fr") and not w.dark().has("rl"), "%s at 56 km/h: %.2f %s" % [name, w.depth[0], w.dark()])
	check(Wreck.new(OWN).form.panes.filter(func(p): return p.finish == "roof")[0].what == "laminated", "a glass roof falls out")
	check(Wreck.shape_of(OWN) == Wreck.shape_of(OWN) and is_same(Wreck.new(OWN).form, Wreck.new(OWN).form), "a car is read twice")


func limits() -> void:
	var w := Wreck.new(OWN)
	var all := w.limits()
	check(all.top == INF and all.drag == 0.0 and all.pull == 0.0 and not all.dead, "a whole one is held back: %s" % [all])
	w.flat["wheel-fl"] = true
	all = w.limits()
	check(all.top < 30.0 and all.drag > 0.0 and all.pull > 0.0 and not all.dead, "without air at the left it does not pull there: %s" % [all])
	check(w.lean().origin.y < 0.0 and (w.lean() * Vector3(-0.8, 0, -1.4)).y < (w.lean() * Vector3(0.8, 0, 1.4)).y - 0.05, "nor lean")
	w.heal()
	w.mortal = false
	w.press(HEAD_ON[0], HEAD_ON[1], WALL * 3.0)
	check(not w.limits().dead and w.limits().top >= 5.0, "one that never dies does: %s" % [w.limits()])


func kept() -> void:
	var w := Wreck.new(OWN)
	check(w.state().is_empty(), "a whole one has much to say")
	w.press(HEAD_ON[0], HEAD_ON[1], WALL)
	w.crack(Vector3(0, 1.2, -0.8), 0.3)
	w._let_out("wheel-rr", came())
	var said := w.state()
	var other := Wreck.new(OWN)
	other.restore(bytes_to_var(var_to_bytes(said)))
	check(other.at(Vector3(0.2, 0.6, -2.2)).is_equal_approx(w.at(Vector3(0.2, 0.6, -2.2))) and other.gone.size() == w.gone.size() and other.flat.has("wheel-rr") and other.cracks == w.cracks and other.limits() == w.limits(), "a saved wreck comes back otherwise")
	# Into another car it does not fit, and nothing falls over.
	var bus := Wreck.new("res://assets/cars/vw_t1")
	bus.restore(said)
	check(bus.depth[0] == 0.0, "a bus gets the dents of another")
	bus.restore({})
	check(bus.whole(), "nothing is something")
	w.heal()
	check(w.whole() and w.limits().top == INF and w.at(Vector3(0, 0.5, -2.3)) == Vector3.ZERO, "healed it is still bent")


# On a car: what its materials and nodes get.
func worn() -> void:
	var car := Car.new()
	root.add_child(car)
	car.open(OWN, {"throws": true, "probe": false})
	var w := Wreck.new(OWN)
	car.wear(w)
	var paint: ShaderMaterial = car.body.finishes.paint
	var wheel: MeshInstance3D = car.body.parts["wheel-fl"][0]
	var stood := wheel.transform.origin
	check(not paint.get_shader_parameter("bends"), "a whole car bends")
	w.press(HEAD_ON[0], HEAD_ON[1], WALL)
	check(paint.get_shader_parameter("bends") and paint.get_shader_parameter("bent_grid") is Texture3D and paint.get_shader_parameter("bent_from") == w.form.from, "the paint does not know of it")
	var page: Image = w._pages()[2]
	var mid := Vector2i(w.form.many.x / 2, 2)
	near(page.get_pixelv(mid).b, w.at(w.form.from + Vector3(mid.x, mid.y, 2) * w.form.step).z, 0.002, "what is drawn and what is asked")
	check(not wheel.material_override in car.body.finishes.values() and not wheel.material_override.get_shader_parameter("bends"), "wheels are bent like sheet metal")
	near(wheel.transform.origin.z - stood.z, w.wheel("wheel-fl").z, 0.002, "a wheel is drawn")
	check(car.body.finishes.beam.get_shader_parameter("gones") > 0 and car.lights.out.has("fl"), "the lamps are whole")
	car.show_at(0.016, eye(), {"daylight": 0.0, "awake": true})
	check(not car.lights.beam.visible, "broken lamps light the road")
	w._let_out("wheel-rl", came())
	w.changed.emit()
	check(car._model.transform.origin.y < -0.01, "it stands level on three")
	# Two of a kind: the other one stays whole.
	var twin := Car.new()
	root.add_child(twin)
	twin.open(OWN, {"throws": false})
	check(not twin.body.finishes.paint.get_shader_parameter("bends"), "its twin is wrecked too")
	car.wear(null)
	check(not paint.get_shader_parameter("bends") and car.body.finishes.beam.get_shader_parameter("gones") == 0 and car.lights.out.is_empty() and wheel.transform.origin.is_equal_approx(stood), "taken off it is still seen")
	check(not w.changed.is_connected(car._bent), "it still listens")
	w.heal()
	twin.wear(w)
	w.press(HEAD_ON[0], HEAD_ON[1], WALL)
	check(not paint.get_shader_parameter("bends"), "whoever took it off still hears of it")
	car.queue_free()
	twin.queue_free()
	await physics_frame


# What stops a bullet is where the metal is now.
func hull() -> void:
	var hulls := Hulls.new()
	root.add_child(hulls)
	var wrecks := Wrecks.new()
	root.add_child(wrecks)
	wrecks.feel(hulls)
	var at := Transform3D(Basis(Vector3.UP, 0.4), Vector3(60, 0, 0))
	hulls.sync([{"id": "a", "folder": OWN, "at": at}, {"id": "b", "folder": OWN, "at": at.translated(Vector3(10, 0, 0))}], at.origin)
	for i in 3: await physics_frame
	var ahead := func(from: Transform3D) -> Dictionary: return root.world_3d.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from * Vector3(0.1, 0.6, -6), from * Vector3(0.1, 0.6, 0)))
	var was: Vector3 = ahead.call(at).position
	wrecks.place("a", at)
	wrecks.press("a", OWN, at * Vector3(0, 0.5, -2.4), at.basis * Vector3.BACK, WALL)
	for i in 300:
		await physics_frame
		OS.delay_msec(2)
		if ahead.call(at).position.distance_to(was) > 0.1: break
	near(ahead.call(at).position.distance_to(was), wrecks.all.a.at(Vector3(0.1, 0.6, -2.35)).z, 0.06, "the hull's nose is back by")
	near(ahead.call(at.translated(Vector3(10, 0, 0))).position.distance_to(was + Vector3(10, 0, 0)), 0.0, 0.01, "that of its twin")
	# Shot, a window falls out in crumbs.
	var blow := Blow.of(at * Vector3(-0.8, 1.25, -0.1), at.basis * Vector3.RIGHT, 1800.0, 6.0, "shot", {"on": hulls.bodies.a, "shape": 0})
	Blow.land(blow)
	check(wrecks.crumbs.get_child_count() == 1 and wrecks.crumbs.get_child(0).multimesh.instance_count > 300, "no crumbs")
	for i in 30: wrecks.crumbs.fall(AABB(Vector3.ZERO, Vector3(0.1, 0.4, 0.8)), at)
	check(wrecks.crumbs._heaps.size() == wrecks.crumbs.most, "crumbs without end")
	wrecks.heal("a")
	near(ahead.call(at).position.distance_to(was), 0.0, 0.001, "healed the nose is back by")
	# It goes while a thread still bends it.
	wrecks.press("a", OWN, at * Vector3(0, 0.5, -2.4), at.basis * Vector3.BACK, WALL)
	hulls.sync([], at.origin)
	for i in 3: await physics_frame
	wrecks.queue_free()
	hulls.queue_free()
	await physics_frame


func riding(folder: String) -> void:
	var name := folder.get_file() + ": "
	var town := Town.new()
	root.add_child(town)
	town.open(folder)
	seed(4)
	var ride := Ride.new()
	root.add_child(ride)
	check(ride.setup(town, {"own": OWN, "cars": 10, "number": 3, "with": {"probe": false}}), name + "nobody drives")
	ride.bumps = Bumps.new()
	ride.bumps.space = root.world_3d.direct_space_state
	var wrecks := Wrecks.new()
	root.add_child(wrecks)
	wrecks.join(ride)
	var driver := ride.driver
	check(ride.park(town.footing.standing(ride.traffic.net.point(0, 10.0))), name + "no place to park")
	ride.enter()
	var stuck := [0]
	ride.stuck.connect(func(): stuck[0] += 1)
	var said := []
	driver.crashed.connect(func(what): said.append(what))
	# A place before a wall with a run-up, straight at it.
	var free := func(at: Transform3D) -> bool: return town.footing.body_clear(at, driver._half)
	var net := ride.traffic.net
	var start := Transform3D()
	var gap := 0.0
	for id in net.lanes.size():
		for turn in [PI * 0.5, -PI * 0.5]:
			var way := net.way(id, net.length(id) * 0.5).rotated(Vector3.UP, turn)
			var at := Ride.Traffic.flat(Transform3D(Basis.looking_at(way), net.point(id, net.length(id) * 0.5)))
			if gap > 0.0 or not free.call(at): continue
			var far := 0.0
			while far < 30.0 and free.call(at.translated(way * (far + 0.25))): far += 0.25
			if far < 2.0 or far > 20.0: continue
			start = at
			gap = far
	check(gap > 0.0, name + "no wall anywhere")
	for v in ride.traffic.vehicles.duplicate(): ride.traffic.remove(v)
	driver.place(start.origin, start.basis.get_euler().y)
	driver.drive.speed = 14.0
	var back := 0.0
	var fast := 0.0
	for i in 420:
		if said.is_empty(): fast = driver.speed()
		ride.step(1.0 / 60.0, Vector2(0, 1))
		wrecks.sync(ride)
		back = minf(back, driver.speed())
		if i % 10 == 0: await physics_frame
	var own: Wreck = wrecks.all.get("own")
	check(said.size() >= 1 and own != null, name + "nothing came of a wall")
	if own == null: return
	near(said[0].closing, fast, 1.0, name + "how fast")
	check(own.depth[0] + maxf(own.depth[2], own.depth[3]) > 0.25 and own.depth[1] == 0.0, name + "%.1f m/s into a wall: %s" % [said[0].closing, own.depth])
	var same := Wreck.new(OWN)
	same.press(ride.car.transform.affine_inverse().basis * (said[0].at - driver.pose.origin) * Vector3(1, 0, 0) + Vector3(0, 0.5, -2.4), Vector3.BACK, said[0].energy, {"wide": said[0].wide})
	near(own.depth[0], same.depth[0], 0.1, name + "as deep as such a wall makes it")
	check(back < -1.0 and back > -6.0, name + "it comes back with %.1f m/s" % back)
	check(ride.car.wreck == own and driver.worn.dead and absf(driver.speed()) < 0.1 and stuck[0] == 1, name + "a dead car: %.1f m/s, stuck %d times" % [driver.speed(), stuck[0]])
	ride.rescue()
	check(own.whole() and driver.worn.is_empty(), name + "rescued it is still a wreck")
	for i in 60: ride.step(1.0 / 60.0, Vector2(0, 1))
	check(driver.speed() > 2.0, name + "and drives no more")
	# Into the back of another, and that one is hurt as well.
	said.clear()
	var lane := 0
	for id in net.lanes.size(): if not net.is_turn(id) and net.length(id) > net.length(lane): lane = id
	var along := net.way(lane, 10.0)
	driver.place(net.point(lane, 6.0), atan2(-along.x, -along.z))
	var models := range(ride.models.size())
	var v: Dictionary = ride.traffic.add(Wrecks.Fleet.kinds(ride.models)[models[0]], lane, 22.0)
	driver.drive.speed = 16.0
	for i in 200:
		ride.step(1.0 / 60.0, Vector2(0, 1 if said.is_empty() else 0))
		ride.show_at(1.0 / 60.0, root.get_camera_3d() if root.get_camera_3d() else eye(), {})
		wrecks.sync(ride)
		if i % 10 == 0: await physics_frame
	check(not said.is_empty() and said[0].get("id") == v.id, name + "it met %s" % [said])
	if said and wrecks.all.has(v.id):
		check(own.depth[0] > 0.03 and wrecks.all[v.id].depth[1] > 0.02 and wrecks.all[v.id].depth[0] == 0.0, name + "into the back at %.1f: %s and %s" % [said[0].closing, own.depth, wrecks.all[v.id].depth])
		check(ride.fleet.cars[v.id].wreck == wrecks.all[v.id], name + "the other looks whole")
		ride.traffic.send_off(v)
		wrecks.sync(ride)
		check(not wrecks.all.has(v.id) and (not ride.fleet.cars.has(v.id) or ride.fleet.cars[v.id].wreck == null), name + "one that left comes back as a wreck")
	else: check(false, name + "the other feels nothing")
	# Along a wall it is the side that is scraped, all along and not deep.
	ride.rescue()
	wrecks._crashed({"at": ride.car.transform * Vector3(-0.97, 0.5, -2.2), "normal": ride.car.transform.basis * Vector3(0.97, 0, 0.24).normalized(), "way": ride.car.transform.basis * Vector3.FORWARD, "closing": 4.0, "energy": 8e3, "wide": INF}, ride)
	check(own.depth[2] > 0.03 and own.depth[2] < 0.25 and own.depth[0] == 0.0, name + "along a wall: %s" % own.depth)
	# Somebody run over cracks the glass, and a car that drives itself stops for good when it is dead.
	ride.rescue()
	wrecks.place("own", Transform3D())
	wrecks.run_into("own", OWN, Blow.of(Vector3(0.2, 0.6, -2.4), Vector3.FORWARD, 0.5 * 72.0 * 14.0 * 14.0, 72.0 * 14.0, "car", {"wide": 0.97, "normal": Vector3.BACK}), {"part": "Hips"})
	check(own.cracks.size() == 1 and own.depth[0] < 0.12 and not own.limits().dead, name + "somebody at 50 km/h: %s %s" % [own.cracks, own.depth])
	ride.rescue()
	check(ride.wander(), name + "no way leads anywhere")
	wrecks.press("own", OWN, Vector3(0, 0.5, -2.4), Vector3.BACK, WALL)
	stuck[0] = 0
	for i in 600:
		wrecks.sync(ride)
		ride.step(1.0 / 60.0)
	check(not driver.driving_itself() and absf(driver.speed()) < 0.1 and stuck[0] == 1, name + "dead and by itself: %.1f m/s, stuck %d times" % [driver.speed(), stuck[0]])
	# Saved and read again.
	var kept_ := wrecks.state()
	wrecks.heal("own")
	wrecks.restore(kept_, OWN)
	check(wrecks.all.own.limits().dead, name + "a saved wreck is whole")
	wrecks.queue_free()
	ride.queue_free()
	town.queue_free()
	for i in 2: await physics_frame


var _eye: Camera3D
func eye() -> Camera3D:
	if _eye == null:
		_eye = Camera3D.new()
		root.add_child(_eye)
	return _eye
