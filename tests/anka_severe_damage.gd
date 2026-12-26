extends SceneTree
## Narrow post, painted fascia and suspended doors at 90 km/h. 60 Hz, Jolt.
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
	shape.shape = CylinderShape3D.new()
	shape.shape.radius = .126
	shape.shape.height = 3.
	post.add_child(shape)
	post.position = Vector3(.48, 1.5, -6.)
	root.add_child(post)
	var ram := vehicle(Vector3.ZERO, Vector3.FORWARD * 25.)
	var skim := vehicle(Vector3(16., 0., 0.), Vector3.FORWARD * 25.)
	var cross := vehicle(Vector3(16., 0., -7.), Vector3.ZERO)
	cross.rotation.y = PI * .5
	var paint := ram.car.body.node("body", "paint")
	var original := paint.mesh
	var cover := false
	var ground := false
	var swings := {}
	var burst := []
	ram.car.wreck.broke.connect(func(what, _where):
		if what == "tyre": burst.append(what))
	for i in 85:
		await physics_frame
		if ram.dragging and absf(ram.scrape_at.y) < .01: ground = true
		if paint.mesh != original and paint.get_node_or_null("Fascia_paint"):
			var panel: MeshInstance3D = paint.get_node("Fascia_paint")
			cover = cover or (panel.rotation.length() > .12 and
					panel.mesh.surface_get_array_index_len(0) + paint.mesh.surface_get_array_index_len(0) == original.surface_get_array_index_len(0))
		for shell in [ram, cross]:
			if shell.dangling:
				var angle: float = shell.dangling.values()[0].angle
				swings[shell] = maxf(swings.get(shell, 0.), angle)
	var wreck := ram.car.wreck
	check(wreck.depth[0] > .75 and wreck.wheel("wheel-fl").length() < .10, "Post did not localize damage")
	check(wreck.at(Vector3(.48,.95,-1.75)).y > .31, "Bonnet failed to buckle near post")
	check(cover and ground, "Painted fascia did not swing and reach road")
	check(cross.car.body.node("body","paint").mesh == original, "Shared mesh damaged on another car")
	check(burst.size() == 1 and ram.wheels["wheel-fr"].failed and not ram.wheels["wheel-fl"].failed, "Wrong suspension or tyre failed")
	var rim := ram.car.body.node("wheel-fr", "rim")
	var rubber := ram.car.body.node("wheel-fr", "rubber")
	check(absf(rim.basis.determinant() - 1.) < .001, "Flat tyre distorted the rim")
	check(rubber.material_override.get_shader_parameter("tyre_plane") != Vector4.ZERO, "Burst tyre did not flatten")
	check(swings.get(ram,0.) > .4 and swings.get(cross,0.) > .4, "Door did not swing")
	check(maxf(cross.car.wreck.depth[2], cross.car.wreck.depth[3]) > .25 and skim.car.wreck.depth[0] > .18, "T-bone damage was not shared")
	var snapshot := ram.panels()
	check("hinge-fr" in snapshot and "bumper-fr" in snapshot, "Missing hinge or bumper state")
	ram.restore_panels(snapshot)
	await process_frame
	check(ram.panels() == snapshot and paint.mesh != original, "Repairable torn panels lost on save/load")
	wreck.heal()
	await process_frame
	check(rubber.material_override.get_shader_parameter("tyre_plane") == Vector4.ZERO, "Repair retained the flat tyre")
	check(not ram.dragging and ram.dangling.is_empty() and ram.panels().is_empty(), "Repaired car still dragging")
	check(not ram.wheels["wheel-fr"].failed and paint.mesh == original and not paint.get_node_or_null("Fascia_paint"), "Repair leaked geometry or held a failed suspension")
	# Street handoff destroys only the Jolt body. A repair performed after
	# that point still needs the original mesh under the surviving car.
	var kept := ram.car
	wreck.press(Vector3(.48,.48,-2.4), Vector3.BACK, 510000., {"wide":.30})
	ram.restore_panels(["hinge-fr","bumper-fr"])
	await physics_frame
	await physics_frame
	check(paint.mesh != original and kept.doors.has("door-fr"), "Handoff did not start with hanging parts")
	ram.queue_free()
	await process_frame
	check(not is_instance_valid(ram), "Jolt handoff retained old body")
	wreck.heal()
	await process_frame
	check(paint.mesh == original and not paint.get_node_or_null("Fascia_paint"), "Handoff stranded a torn bumper on the car")
	check(not kept.doors.has("door-fr") and kept.body.node("door-fr","paint").transform.is_equal_approx(Transform3D.IDENTITY), "Handoff stranded an open door on the car")
	if not failed: print("ANKA SEVERE DAMAGE OK")
	quit(int(failed))
