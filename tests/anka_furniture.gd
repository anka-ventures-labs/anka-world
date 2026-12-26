extends SceneTree
## Run with Godot 4.7 and Jolt at 60 Hz.
const Furniture := preload("res://addons/anka_world/roadside/furniture.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Chassis := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const MODEL := "res://assets/cars/model_y"
var failed := false

func check(ok: bool, issue: String) -> void:
	if not ok:
		failed = true
		push_error(issue)

func _initialize() -> void: run.call_deferred()

func run() -> void:
	var road := StaticBody3D.new()
	var floor_ := CollisionShape3D.new()
	floor_.shape = WorldBoundaryShape3D.new()
	road.add_child(floor_)
	root.add_child(road)
	await ram("lamp", .55, 0.)
	await ram("lamp", 20., .53)
	await ram("sign", 14., -.7)
	await ram("bin", 13., .0)
	await ram("fence", 12., .24)
	var lamp := Furniture.new("lamp")
	lamp.position=Vector3(84,0,-62)
	root.add_child(lamp)
	lamp.blast(lamp.position+Vector3(20,1,0), 4., 250000.)
	await physics_frame
	check(not lamp.broken, "Out-of-radius blast hit lamp")
	lamp.blast(lamp.position+Vector3(1,1,.4), 5., 250000.)
	for i in 15: await physics_frame
	check(lamp.broken, "Close blast missed lamp")
	lamp.free()
	var fence := Furniture.new("fence")
	fence.position=Vector3(-62,0,121)
	root.add_child(fence)
	fence.blast(fence.position+Vector3(0,.7,1),5.,250000.)
	for i in 5: await physics_frame
	check(fence.broken and fence.pieces.size()==13, "Fence failed to separate")
	for plank in fence.pieces:
		check(plank.linear_velocity.z < -5., "Blast lost plank motion")
	if not failed: print("ANKA FURNITURE OK")
	quit(int(failed))

func ram(kind: String, speed: float, yaw: float) -> void:
	var start := Time.get_ticks_usec()
	var item := Furniture.new(kind)
	var pose := Transform3D(Basis(Vector3.UP, yaw), Vector3(2,0,-5))
	item.transform = pose
	var events := []
	item.fracture.connect(func(at, mat, energy, pieces): events.append([at,mat,energy,pieces]))
	var touched := []
	item.body.contact_monitor = true
	item.body.body_entered.connect(func(other):
		if other is Chassis: touched.append(other))
	root.add_child(item)
	var elapsed := Time.get_ticks_usec()-start
	var view := Car.new()
	root.add_child(view)
	view.open(MODEL,{"throws":false})
	view.wear(Car.Wreck.new(MODEL))
	view.transform = pose.translated_local(Vector3(.08,0,3.))
	var car := Chassis.new()
	car.collision_layer = 2
	car.collision_mask = 31
	root.add_child(car)
	car.take(view,-pose.basis.z*speed,1980.)
	var tilted := false
	for i in 140:
		await physics_frame
		if absf(item.body.global_basis.y.y)<.65: tilted = true
	var p := pose.affine_inverse()*car.global_position
	print(kind, " ", speed, " m/s, build us ",elapsed, " events ", events, " z ",p.z)
	if speed < 1.:
		check(not touched.is_empty(), "Tap never reached anchor")
		check(not item.broken and events.is_empty(), "Tap dislodged anchor")
		check(item.body.position.length()<.01,"Pole slipped under tap")
	else:
		check(item.broken and events.size()==1, "Expected one fracture in "+kind)
		check(p.z < -1., "Obstacle arrested car "+kind)
		check(item.body.global_position.is_finite(), "Invalid body pose")
		if kind in ["lamp","sign","bin"]: check(tilted, "Prop stayed upright "+kind)
		var mass := item.body.mass
		for piece in item.pieces:
			mass += piece.mass
			check(piece.linear_velocity.is_finite(), "Invalid fragment velocity")
		check(is_equal_approx(mass,Furniture.SPEC[kind][0]), "Mass changed after release")
		if kind in ["bin","fence"]: check(item.pieces.size()>=3, "Nothing separated in "+kind)
	var snapshot: Dictionary = bytes_to_var(var_to_bytes(item.state()))
	item.free()
	car.free()
	view.free()
	var restored := Furniture.new(kind)
	restored.transform = pose
	root.add_child(restored)
	restored.fracture.connect(func(_at,_mat,_energy,_pieces): check(false,"Fracture replayed on load"))
	restored.restore(snapshot)
	check(restored.broken == (speed>1.), "Bad restore flag")
	if speed>1.:
		check(restored.state().poses.size()==snapshot.poses.size(),"Restore omitted pieces")
		check(restored.body.transform.is_equal_approx(snapshot.poses[0]),"Body changed on load")
	restored.free()
	await physics_frame
