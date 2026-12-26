extends SceneTree
## Probe actual Jolt surfaces in each car's local coordinates. One side
## impact is dynamic. The other presses isolate local changes to geometry.
const Body := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const MODEL := "res://assets/cars/model_y"
var failed := false


func _initialize() -> void: run.call_deferred()


func check(ok: bool, reason: String) -> void:
	if ok: return
	failed = true
	push_error(reason)


func rig(x: float, yaw: float, adaptive := true, speed := 0., saved := {}) -> Body:
	var view := Body.Car.new()
	root.add_child(view)
	view.open(MODEL, {"throws":false, "probe":false})
	view.wear(Body.Car.Wreck.new(MODEL))
	if saved: view.wreck.restore(saved)
	view.position.x = x
	view.rotation.y = yaw
	var car := Body.new()
	car.freeze = speed == 0.
	car.gravity_scale = 0.
	car.collision_layer = 2
	car.collision_mask = 8
	car.adaptive = adaptive
	# A chassis scene can already have children before take().
	car.add_child(Marker3D.new())
	root.add_child(car)
	car.take(view, view.global_basis.x * speed, 1980.)
	return car


func probe(car: Body, along: Vector3, at := Vector3(0., .5, 0.)) -> float:
	var ray := PhysicsRayQueryParameters3D.create(car.to_global(at + 4. * along), car.to_global(at), 2)
	var hit := car.get_world_3d().direct_space_state.intersect_ray(ray)
	if hit.get("collider") != car:
		check(false, "No car collision along " + str(along))
		return NAN
	return car.to_local(hit.position).dot(along)


func run() -> void:
	var car := rig(-9., .71)
	var old := rig(-18., -1.24, false)
	var ram := rig(0., .96, true, 12.)
	var wall := StaticBody3D.new()
	var post := CollisionShape3D.new()
	post.shape = BoxShape3D.new()
	post.shape.size = Vector3(.8, 2., 1.12)
	wall.add_child(post)
	wall.collision_layer = 8
	wall.transform = ram.transform.translated_local(Vector3(7., .95, 0.))
	root.add_child(wall)
	for i in 3: await physics_frame
	var skin := car.skin
	check(not skin.active and skin.cells.is_empty() and skin.revisions == 0, "Clean hull allocated replacement shapes")
	var right := Vector3(.43, .5, 0.)
	var left := Vector3(-.65, .5, 0.)
	var original := probe(car, Vector3.FORWARD, right)
	var side := probe(ram, Vector3.RIGHT)
	var wreck := car.car.wreck
	var face := right + Vector3.FORWARD * original
	for item in [wreck, old.car.wreck]:
		item.press(face, Vector3.BACK, 68000., {"wide":.23})
	check(skin.dirty and not skin.active, "Shape changes should wait until the physics tick")
	for i in 3: await physics_frame
	var first := probe(car, Vector3.FORWARD, right)
	print("Front displacement ", original - first, " m, grid ", wreck.at(face).z)
	check(skin.active and skin.revisions == 1 and not skin.dirty, "First update missing or repeated")
	check(original - first > .15 and absf(original - first - wreck.at(face).z) < .08, "Local contact disagrees with the front grid")
	check(not skin.includes(face, .02) and skin.includes(face + Vector3.BACK * (original - first + .1), .02), "Stale bumper overlap")
	check(absf(original - probe(car, Vector3.FORWARD, left)) < .025, "Local crush shortened the opposite corner")
	check(old.skin == null and old.car.wreck.depth[0] > .15 and absf(original - probe(old, Vector3.FORWARD, right)) < .005, "Legacy chassis changed shape")
	var first_cell := skin.cells[0]
	wreck.press(face, Vector3.BACK, 64000., {"wide":.23})
	wreck.press(face, Vector3.BACK, 20000., {"wide":.23})
	for i in 3: await physics_frame
	var second := probe(car, Vector3.FORWARD, right)
	check(first - second > .06 and skin.revisions == 2 and skin.cells[0] == first_cell, "Repeated damage did not update the existing hull once")
	var saved := wreck.state()
	var loaded := rig(10., -2.35, true, 0., saved)
	wreck.press(Vector3(side,.5,0.), Vector3.LEFT, 90000., {"wide":.65})
	for i in 3: await physics_frame
	check(absf(probe(loaded, Vector3.FORWARD, right) - second) < .01, "Previously damaged car started with a stock hull")
	check(side - probe(car, Vector3.RIGHT) > .1 and original - probe(car, Vector3.FORWARD, right) > .15, "Combined side and end damage missing")
	wreck.heal()
	for i in 3: await physics_frame
	check(not skin.active and skin.cells.all(func(c): return c.disabled), "Old convex strips survived repair")
	check(absf(probe(car, Vector3.FORWARD, right) - original) < .005 and absf(probe(car, Vector3.RIGHT) - side) < .005, "Repair failed to restore the two faces")
	wreck.restore(saved)
	for i in 3: await physics_frame
	check(absf(probe(car, Vector3.FORWARD, right) - second) < .01, "Restore did not reinstate the dent")
	var idle := skin.revisions
	for i in 38: await physics_frame
	check(skin.revisions == idle, "Idle tick rebuilt the hull")
	print("Side impact grid ", ram.car.wreck.depth, ", loss ", side - probe(ram, Vector3.RIGHT))
	check(ram.skin.active and ram.car.wreck.depth[3] > .10 and ram.car.wreck.depth[2] < .01, "Rotated impact pressed the wrong side")
	check(side - probe(ram, Vector3.RIGHT) > .08 and absf(probe(ram, Vector3.LEFT) - side) < .02, "Rotated car has wrong-side hull damage")
	wreck.heal()
	for i in 2: await physics_frame
	var roof := probe(car, Vector3.UP)
	var center := Vector3.UP * roof
	wreck.press(center, Vector3.DOWN, 22000., {"wide":.28})
	for i in 3: await physics_frame
	var drop := roof - probe(car, Vector3.UP)
	print("Roof grid ", wreck.at(center).y, " m, loss ", drop)
	check(drop > .1 and absf(drop + wreck.at(center).y) < .07, "Central roof indentation did not lower the cab collider")
	wreck.heal()
	var door := Vector3(side,.5,0.)
	wreck.press(door, Vector3.LEFT, 30000., {"wide":.12})
	for i in 3: await physics_frame
	var loss := side - probe(car, Vector3.RIGHT)
	print("Door grid ", wreck.at(door).x, " m, loss ", loss)
	check(loss > .1 and absf(loss + wreck.at(door).x) < .08, "Side collider bridged a narrow door dent")
	check(absf(probe(car, Vector3.UP) - roof) < .01, "Prior roof dent survived the repair")
	if not failed: print("ANKA SKIN OK")
	quit(int(failed))
