extends SceneTree
## Shop regression. Glass debris used to occupy every reported contact
## while Jolt stopped the car against the cold cases. Run at 60 Hz.
const Trial := preload("res://tools/impact/trial.gd")
const Rig := preload("res://tools/impact/trial_camera.gd")
var failed := false


func _initialize() -> void: run.call_deferred()


func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failed = true


func run() -> void:
	var cam := Rig.new()
	root.add_child(cam)
	var trial := Trial.new()
	trial.mode = "shop"
	trial.sounds.enabled = false
	root.add_child(trial)
	cam.compose(trial, false, 0.)
	var player := trial.player
	var hits := []
	player.collision.connect(func(at: Vector3, speed: float, work: float):
		hits.append([at, speed, work]))
	var entered := false
	var contacts := 0
	for i in 432:
		await physics_frame
		trial.step(1. / 60., cam)
		cam.compose(trial, false, 0.)
		var state := PhysicsServer3D.body_get_direct_state(player.get_rid())
		contacts = maxi(contacts, state.get_contact_count())
		if not entered and trial.shop.panes[0].shattered:
			entered = true
			check(player.car.wreck.depth[0] < .01, "Glass impact crushed the body")
	check(entered and player.position.z < -2. and player.linear_velocity.length() < 5., "Car did not enter and stop inside the shop")
	check(hits.any(func(hit): return hit[0].z < -5. and hit[1] > 8. and hit[2] > 35000.), "Flying glass hid the back-of-shop collision")
	check(player.car.wreck.depth[0] > .18, "Hard stop failed to crush the nose")
	print("Reported contacts ", contacts, " nose ", player.car.wreck.depth[0])
	trial.free()
	await process_frame
	if not failed: print("ANKA VEHICLE STORE OK")
	quit(int(failed))
