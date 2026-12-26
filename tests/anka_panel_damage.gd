extends SceneTree
## Contact, panel loss and steering after 90 km/h impacts. 60 Hz, Jolt.
const Body := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const MODEL := "res://assets/cars/model_y"
var failed := false


func _initialize() -> void: run.call_deferred()


func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failed = true


func vehicle(at: Vector3, velocity: Vector3) -> Body:
	var car := Body.Car.new()
	root.add_child(car)
	car.open(MODEL, {"throws":false, "probe":false})
	car.wear(Body.Car.Wreck.new(MODEL))
	car.position = at
	var chassis := Body.new()
	root.add_child(chassis)
	chassis.collision_layer = 2
	chassis.collision_mask = 31
	chassis.breakable_mask = 4
	chassis.latch_failure = true
	chassis.take(car, velocity, 1980.)
	return chassis


func run() -> void:
	var road := StaticBody3D.new()
	var floor_ := CollisionShape3D.new()
	floor_.shape = WorldBoundaryShape3D.new()
	road.add_child(floor_)
	root.add_child(road)
	var post := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(.065, 2.5, .065)
	post.add_child(shape)
	post.position = Vector3(1.04, 1.25, -3.)
	root.add_child(post)
	var car := vehicle(Vector3.ZERO, Vector3.FORWARD * 25.)
	var reference := vehicle(Vector3(-8., 0., 0.), Vector3.ZERO)
	var events := {}
	car.panel_lost.connect(func(key, panel): events[key] = panel)
	var paint := car.car.body.node("door-fr","paint")
	var original := paint.mesh
	var first := Body.Pane.new(Vector2(1.8, 2.), 342)
	var second := Body.Pane.new(Vector2(1.8, 2.), 343)
	first.position.z = -6.
	second.position.z = -6.64
	for pane in [first, second]:
		pane.threaded = false
		pane.layer = 4
		pane.mask = 31
		pane.most = 12
		root.add_child(pane)
	for i in 30: await physics_frame
	check(first.shattered and second.shattered, "The second window did not shatter in the same rebound interval")
	check(car.linear_velocity.z < -20. and car.car.wreck.depth[0] < .02, "Glass stopped or crushed the car")
	check(events.has("mirror-fr") and events.size() == 1, "A skim must remove only the near mirror")
	check(paint.mesh.surface_get_array_index_len(0) < original.surface_get_array_index_len(0), "Mirror cap is still attached")
	check(reference.car.body.node("door-fr","paint").mesh == original, "Mirror split changed another car")
	var wreck := car.car.wreck
	var door := Body.Released.shear(car.car, Vector3(.94,.34,.1),Vector3(-10,0,0),Vector3.ZERO)
	check(door != null, "Lost mirror prevented door failure")
	var saved := car.panels()
	check(saved.has("door-fr") and saved.has("mirror-fr"), "Incomplete panel state")
	wreck.heal()
	car.restore_panels(saved)
	check(car.panels() == saved and not car.car.body.parts.has("door-fr"), "Detached panels were not restored")
	wreck.heal()
	await process_frame
	check(car.car.body.node("door-fr","paint").mesh == original and car.car.body.node("door-fr","mirror").visible, "Repair left a missing mirror")
	check(not is_instance_valid(events.get("mirror-fr")), "Orphaned mirror after repair")
	wreck.press(Vector3(.8, .48, -2.2), Vector3.BACK, 150000., {"wide":.48})
	var shift := wreck.wheel("wheel-fr")
	check(shift.z > .10 and wreck.wheel("wheel-fl").length() < .01, "Local intrusion displaced both wheels")
	check(wreck.at(Vector3(.55,.28,-2.3)).y < -.05, "Lower bumper clips held during a severe impact")
	check(wreck.at(Vector3(.35,.9,-1.68)).y > .10, "Bonnet did not buckle")
	for i in 15: await physics_frame
	check(absf(car.angular_velocity.y) > .025, "Damaged steering applied no yaw")
	wreck.heal()
	check(wreck.wheel("wheel-fr") == Vector3.ZERO, "Repair left the wheel set back")
	var passing := vehicle(Vector3(-18., 0., 0.), Vector3.FORWARD * 25.)
	var neighbour := vehicle(Vector3(-20., 0., -5.), Vector3.ZERO)
	var ram := vehicle(Vector3(13., 0., 0.), Vector3.FORWARD * 25.)
	var parked := vehicle(Vector3(13.52, 0., -7.), Vector3.ZERO)
	for i in 30: await physics_frame
	check(passing.panels() == ["mirror-fl"] and neighbour.panels() == ["mirror-fr"], "Two passing wing mirrors did not clip")
	check(neighbour.car.wreck.whole() and passing.car.wreck.whole(), "A mirror strike crushed a chassis")
	check(parked.linear_velocity.length() > 1., "Offset hit failed to dislodge parked car")
	check(ram.car.wreck.depth[0] > .06 and parked.car.wreck.depth[1] > .06, "Offset hit did not damage both cars")
	if not failed: print("ANKA PANEL DAMAGE OK")
	quit(int(failed))
