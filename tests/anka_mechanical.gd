extends SceneTree
## Two live impacts and an undamaged control on an invented test road.
## Run at 60 Hz with Jolt. All positions in metres and speeds in m/s.
const Body := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const MODEL := "res://assets/cars/model_y"
var failed := false

func _initialize() -> void: run.call_deferred()

func check(ok: bool, message: String) -> void:
	if ok: return
	failed = true
	push_error(message)

func rig(x: float, speed: float, adaptive := true) -> Body:
	var view := Body.Car.new()
	root.add_child(view)
	view.open(MODEL, {"throws":false,"probe":false})
	view.wear(Body.Car.Wreck.new(MODEL))
	view.wreck.mortal = false
	view.position = Vector3(x, 0., 17.)
	var shell := Body.new()
	root.add_child(shell)
	shell.adaptive = adaptive
	shell.collision_layer = 2
	shell.collision_mask = 11
	shell.take(view, Vector3.FORWARD * speed, 1980.)
	return shell

func post(x: float) -> void:
	var body := StaticBody3D.new()
	var solid := CollisionShape3D.new()
	solid.shape = BoxShape3D.new()
	solid.shape.size = Vector3(.86, 4., 1.04)
	solid.position = Vector3(x, 2., 0.)
	body.add_child(solid)
	body.collision_layer = 8
	root.add_child(body)

func run() -> void:
	var road := StaticBody3D.new()
	var floor_ := CollisionShape3D.new()
	floor_.shape = WorldBoundaryShape3D.new()
	road.add_child(floor_)
	root.add_child(road)
	post(.46)
	post(-29.54)
	var severe := rig(0., 100./3.6)
	var mild := rig(-30., 45./3.6)
	var clean := rig(-62., 0.)
	var legacy := rig(-85., 0., false)
	var keys := []
	var offset := Vector3.ZERO
	var spin := 0.
	severe.panel_lost.connect(func(key, _part): keys.append(key))
	for i in 122:
		await physics_frame
		if severe.mechanics.loose.has("wheel-fr"):
			var part: RigidBody3D = severe.mechanics.loose["wheel-fr"]
			if offset == Vector3.ZERO: offset = part.position
			spin = maxf(spin, part.angular_velocity.length())
	var save: Dictionary = bytes_to_var(var_to_bytes(severe.mechanical_state()))
	var wheel: RigidBody3D = severe.mechanics.loose.get("wheel-fr")
	check(keys == ["wheel-fr"] and wheel != null, "One front wheel should separate")
	if wheel:
		check(wheel.get_child(0).shape is CylinderShape3D, "Missing tyre collider")
		check(wheel.get_child_count() > 1 and wheel.get_child(1).mesh != null, "Released wheel has no tyre mesh")
		check(offset.distance_to(wheel.position) > 1. and spin > 8., "Released wheel did not tumble")
		check(wheel.position.y > .07, "Released wheel passed through the road")
	check(not severe.car.body.parts["wheel-fr"][0].visible, "Detached wheel still drawn")
	check(severe.car.body.parts["hub-fr"][0].visible, "Hub disappeared with the wheel")
	check(severe.wheels["wheel-fr"].stop.disabled and severe.grounded <= 3, "Lost corner still bears weight")
	check(severe.mass < 1980. and is_zero_approx(severe.mechanics.power), "Missing mass or severe power loss")
	check(legacy.mechanics == null and legacy.mechanical_state().is_empty(), "Mechanical response activated without opting in")
	check(clean.mechanics.power == 1., "Fresh chassis has a derated motor")
	var first: float = mild.mechanics.damage["wheel-fr"]
	print("Mild impact wear ", mild.mechanics.damage, " drive ", mild.mechanics.power)
	check(first > .03 and first < .7 and mild.mechanics.damage["wheel-fl"] < first, "Moderate hit not local")
	check(mild.mechanics.loose.is_empty() and mild.mechanics.power > .55 and mild.mechanics.power < 1., "Moderate crash should remain driveable")
	# Hold the same reverse input, with no steering. Damage reduces the
	# available torque, and the asymmetric drag steers the car away.
	var start := mild.position
	mild.drive_force = -9000.
	clean.drive_force = mild.drive_force
	for i in 100: await physics_frame
	print("Reverse ", mild.position - start, " speed ", mild.linear_velocity.length(), " control ", clean.linear_velocity.length())
	check(mild.position.z - start.z > 2., "Damaged car could not drive away")
	check(mild.linear_velocity.length() + .2 < clean.linear_velocity.length(), "Drive force unaffected")
	check(absf(mild.wheels["wheel-fr"].deflect) > .01, "Bent steering has no deflection")
	# A repeat load adds work to the same hub and drive instead of
	# overwriting the first hit. Use the same load function as Jolt.
	var before := mild.mechanics.power
	mild.mechanics.impact(mild, Vector3(.46,.5,-2.32), Vector3.BACK, 110000.)
	check(mild.mechanics.damage["wheel-fr"] > first and mild.mechanics.power < before, "Repeated hit ignored")
	severe.car.wreck.heal()
	await physics_frame
	check(severe.mechanics.loose.is_empty() and not is_instance_valid(wheel), "Wheel debris survived repair")
	check(severe.mass == 1980. and severe.mechanics.power == 1., "Repair failed")
	check(severe.car.body.parts["wheel-fr"][0].visible and not severe.wheels["wheel-fr"].stop.disabled, "Wheel still missing after repair")
	var launch := severe.linear_velocity
	severe.restore_mechanical(save)
	check(severe.linear_velocity.is_equal_approx(launch), "Restoring a lost wheel applied an impulse twice")
	if save.loose.has("wheel-fr"):
		check(severe.mechanics.loose["wheel-fr"].global_transform.is_equal_approx(save.loose["wheel-fr"][0]), "Lost wheel position after restoring")
		check(severe.mechanics.loose["wheel-fr"].angular_velocity.is_equal_approx(save.loose["wheel-fr"][2]), "Lost wheel spin after restoring")
	var kept := severe.car
	severe.free()
	check(kept.body.parts["wheel-fr"][0].visible, "Controller left a hidden wheel after retirement")
	# A lateral blow directly to a rear axle should not kill the motor.
	# Saving from a collision handler must still detach on the next step.
	clean.mechanics.impact(clean, clean.wheels["wheel-rl"].at, Vector3.RIGHT, 410000.)
	clean.restore_mechanical(clean.mechanical_state())
	for i in 2: await physics_frame
	check(clean.mechanics.loose.keys() == ["wheel-rl"] and clean.mechanics.power == 1., "Lost a pending rear release or damaged the motor")
	if not failed: print("ANKA MECHANICAL OK")
	quit(int(failed))
