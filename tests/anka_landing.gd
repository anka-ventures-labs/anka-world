extends SceneTree
## A vertical drop, followed by a loose object striking the side.
const Body := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const MODEL := "res://assets/cars/model_y"
var failed := 0

func _initialize() -> void: run.call_deferred()

func check(ok: bool, why: String) -> void:
	if not ok:
		failed += 1
		push_error(why)

func run() -> void:
	var road := StaticBody3D.new()
	var ground := CollisionShape3D.new()
	ground.shape = BoxShape3D.new()
	ground.shape.size = Vector3(30,1,30)
	ground.position.y = -.5
	road.add_child(ground)
	root.add_child(road)
	var car := Body.Car.new()
	root.add_child(car)
	car.open(MODEL, {"throws":false})
	car.wear(Body.Car.Wreck.new(MODEL))
	car.position.y = 3.0
	var body := Body.new()
	root.add_child(body)
	body.take(car,Vector3.ZERO,1980.)
	var hits := []
	body.collision.connect(func(_at, _speed, work): hits.append(work))
	for i in 185: await physics_frame
	check(not hits.is_empty(), "No hard landing")
	check(car.wreck.depth[4] == 0., "An upright landing crushed the roof")
	check(absf(body.position.y)<.025 and body.grounded==4, "Suspension failed to recover")
	hits.clear()
	var stone := RigidBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = SphereShape3D.new()
	shape.shape.radius = .12
	stone.mass = 2.
	stone.add_child(shape)
	stone.position = Vector3(-2.,.63,.12)
	stone.linear_velocity = Vector3.RIGHT*15.
	stone.gravity_scale = 0.
	root.add_child(stone)
	for i in 18: await physics_frame
	check(car.wreck.depth[2]<.05, "Loose fragment crushed the car like a wall")
	for work in hits: check(work<=230., "Crush energy exceeds the incoming fragment energy")
	if not failed: print("ANKA LANDING OK")
	quit(mini(failed,1))
