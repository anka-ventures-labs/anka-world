extends SceneTree
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Released := preload("res://addons/anka_world/vehicles/released.gd")
const MODEL := "res://assets/cars/model_y"
var failed := false


func _initialize() -> void: run.call_deferred()


func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failed = true


func run() -> void:
	var car := Car.new()
	root.add_child(car)
	car.open(MODEL, {"probe":false})
	var w := Car.Wreck.new(MODEL)
	car.wear(w)
	var spot := Vector3(.94,.34,.1)
	for n in 3:
		w.press(Vector3(0.,.46,-2.4), Vector3.BACK, 130000.)
		check(w.depth[0]>.1 and car._crumple==0., "Drive limits must react before the visual dent finishes")
		car.move(.05,0.,0.)
		check(car._crumple>0. and car._crumple<1., "Metal deformed in a single frame")
		car.move(.1,0.,0.)
		check(car._crumple==1., "Dent did not settle")
		check(not Released.shear(car,spot,Vector3(-2,0,0),Vector3.ZERO), "A low-energy tap released the door")
		var p := Released.shear(car,spot,Vector3(-10,0,0),Vector3.ZERO)
		if not p:
			push_error("Failed to detach on cycle %d" % n)
			quit(1)
			return
		check(p.top_level and not car.body.parts.has("door-fr"), "The panel was still attached")
		if n==1: p.queue_free()
		await process_frame
		w.heal()
		await process_frame
		check(car.body.node("door-fr","paint") != null and not is_instance_valid(p), "Door repair left missing paint or a stale panel")
		check(car.body.parts["door-fr"].all(func(mesh): return mesh.visible), "Repaired door is invisible")
	var detached := Released.shear(car,spot,Vector3(-10,0,0),Vector3.ZERO)
	car.queue_free()
	await process_frame
	await process_frame
	check(not is_instance_valid(detached), "Orphaned door after despawn")
	var spring:=Car.Chassis.new()
	spring.shock(Vector3(3.,0.,8.))
	spring.update(1./60.,0.,0.,.55)
	check(spring.body().origin.y<-.002,"A hard knock did not compress the springs")
	for i in 150: spring.update(1./60.,0.,0.,.55)
	check(absf(spring.body().origin.y)<.0001, "Springs failed to settle")
	if not failed: print("ANKA REPAIR OK")
	quit(int(failed))
