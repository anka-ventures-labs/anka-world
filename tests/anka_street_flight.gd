extends SceneTree
## Two live Ride vehicles and a static Jolt street. No route files required.
## Optionally pass a generated town after -- to test streets/solid.gd.
const Town := preload("res://addons/anka_world/streets/town.gd")
const Solid := preload("res://addons/anka_world/streets/solid.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Wrecks := preload("res://addons/anka_world/streets/wrecks.gd")
const Hulls := preload("res://addons/anka_world/streets/hulls.gd")
const Blow := preload("res://addons/anka_world/blow.gd")
const MODEL := "res://assets/cars/model_y"
const DT := 1.0 / 60

class Flat extends "res://addons/anka_world/streets/footing.gd":
	func kind(_x: float, _z: float) -> int: return FLUSH

class Street extends "res://addons/anka_world/streets/town.gd":
	func network() -> Network:
		var n := Network.new()
		n.setup({"side": "right", "lanes": [{"points": [0,0,100,0,0,-100], "speed": 20.0, "width": 4.0, "clear": 4.0, "leave": true, "next": []}]})
		return n

var failed := 0
var ride := Ride.new()
var wrecks := Wrecks.new()
var hulls := Hulls.new()

func _initialize() -> void: run.call_deferred()

func check(ok: bool, why: String) -> void:
	if ok: return
	failed += 1
	push_error(why)

func tick() -> void:
	await physics_frame
	ride.step(DT)
	wrecks.sync(ride)
	hulls.sync([{"id":"own", "at": ride.car.transform, "folder": MODEL}] + Hulls.driving(ride.traffic, ride.models), ride.car.position)

func wave(strength: float, at: Vector3, way: Vector3) -> void:
	var t := ride.car.transform
	wrecks.place("own", t)
	wrecks.hit("own", MODEL, Blow.of(t * at, t.basis * way, 2000., 120., "blast", {"vehicle_push": strength}))

func on_map(folder: String) -> void:
	var town := Town.new()
	root.add_child(town)
	if not town.open(folder):
		check(false, "Could not read town")
		quit(1)
		return
	var solid := Solid.new()
	root.add_child(solid)
	if folder.get_file()=="town_left": solid.layer=16
	solid.take(town)
	setup(town)
	check(ride.park(town.footing.standing(ride.traffic.net.point(0, 10.))), "No parking place on map")
	town.fill(ride.car.position)
	await tick()
	check(wrecks.flight_mask == solid.layer, "Street physics did not find the town surface")
	wave(450., Vector3.ZERO, Vector3.RIGHT)
	await tick()
	var start := ride.car.position
	var us := Time.get_ticks_usec()
	wave(13000., Vector3(0,.5,0), Vector3.UP)
	print("Handoff with warm wreck took ", Time.get_ticks_usec()-us, " us")
	var peak := 0.
	for i in 240:
		await tick()
		peak = maxf(peak, ride.car.position.y - start.y)
		if i == 4: check(ride.in_flight() and not hulls.bodies.has("own"), "No launch on the street")
	print("Rise on ", folder.get_file(), " ", peak)
	check(peak > 1. and not ride.in_flight() and hulls.bodies.has("own"), "Failed to return to the street")
	wrecks.flight_mask = 0
	check(wrecks.flight_mask == 0, "Explicit disabling had no effect")
	wrecks.flight_mask = -1
	solid.let_go()
	check(wrecks.flight_mask == 0, "A removed street still enables handoff")
	if not failed: print("ANKA STREET FLIGHT OK")
	quit(mini(failed, 1))


func setup(town: Town) -> void:
	root.add_child(ride)
	root.add_child(wrecks)
	root.add_child(hulls)
	check(ride.setup(town, {"own": MODEL, "with": {"probe": false}, "models": [{"folder": MODEL}], "drivers": []}), "No street")
	wrecks.join(ride)
	wrecks.feel(hulls)


func run() -> void:
	if OS.get_cmdline_user_args():
		await on_map(OS.get_cmdline_user_args()[0])
		return
	var road := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(300,1,300)
	shape.position.y = -.5
	road.add_child(shape)
	root.add_child(road)
	var town := Street.new()
	town.footing = Flat.new()
	root.add_child(town)
	setup(town)
	ride.set_down(Transform3D())
	await tick()
	wrecks.flight_mask = 32 # No road on this layer.
	wave(14500., Vector3.ZERO, Vector3.RIGHT)
	await tick()
	check(not ride.in_flight() and ride.driver.speed() != 0., "Launched without a floor")
	ride.set_down(Transform3D())
	wrecks.flight_mask = 1
	wave(450., Vector3.ZERO, Vector3.RIGHT)
	await tick()
	check(wrecks.flying.is_empty() and ride.driver.speed() != 0., "A fender tap launched the car or made no push")
	ride.set_down(Transform3D())
	wave(13000., Vector3(0,.5,0), Vector3.UP)
	var peak := 0.0
	for i in 220:
		await tick()
		peak = maxf(peak, ride.car.position.y)
		if i == 4:
			check(wrecks.flying.has("own") and not hulls.bodies.has("own"), "Hull still present during a vertical launch")
	check(peak > 1.0 and wrecks.flying.is_empty() and hulls.bodies.has("own") and absf(ride.car.position.y) < .04, "Upright landing did not hand back to Ride")
	ride.enter()
	wave(15500.,Vector3(.94,.34,.1), Vector3(-.68,.73,0))
	var low := 1.
	for i in 95:
		await tick()
		low = minf(low, ride.car.basis.y.y)
	check(low < -.4, "Off-centre explosion did not roll the body")
	check(ride.leave() == Vector3.INF, "Walked out during a roll")
	ride.rescue()
	await tick()
	check(wrecks.flying.is_empty() and hulls.bodies.has("own") and ride.car.basis.y.y > .99 and wrecks.all.own.whole() and ride.car.body.parts.has("door-fr"), "Rescue left an active wreck")
	ride.set_down(Transform3D())
	var v := ride.traffic.add_loose(ride.driver.kind.merged({"model":0}), Transform3D(Basis(), Vector3(.4,0,-4.92)))
	v.loose.wait = 60.
	ride.fleet.setup(ride.traffic, ride.models)
	ride.driver.drive.speed = 25.
	await tick()
	check(wrecks.flying.has(v.id) and wrecks.flying.has("own"), "Severe collision did not transfer both cars")
	for i in 20: await tick()
	check(ride.fleet.cars[v.id].position.z < -6., "Traffic did not move after a crash")
	ride.traffic.send_off(v)
	await tick()
	check(not wrecks.flying.has(v.id), "Dismissed car still has a rigid body")
	ride.rescue()
	await tick()
	print("Blast peak ", peak, ", minimum up ", low)
	if not failed: print("ANKA STREET FLIGHT OK")
	quit(mini(failed, 1))
