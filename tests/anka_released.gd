extends SceneTree
## godot --headless --fixed-fps 60 --script tests/anka_released.gd
const Released := preload("res://addons/anka_world/vehicles/released.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Wreck := preload("res://addons/anka_world/vehicles/wreck.gd")
const MODEL := "res://assets/cars/model_y"
var failed := false


func check(ok: bool, message: String) -> void:
	if ok: return
	failed = true
	push_error(message)


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var floor_ := StaticBody3D.new()
	var solid := CollisionShape3D.new()
	solid.shape = WorldBoundaryShape3D.new()
	floor_.add_child(solid)
	root.add_child(floor_)
	var car := Car.new()
	root.add_child(car)
	car.open(MODEL, {"throws": false})
	car.transform = Transform3D(Basis(Vector3.UP, 0.7), Vector3(3, 0, -4))
	car.doors["door-fr"] = 0.25
	var wreck := Wreck.new(MODEL)
	car.wear(wreck)
	wreck.press(Vector3(0.91, 0.75, -0.5), Vector3.LEFT, 30000.0, {"wide": 0.5})
	var paint := car.body.node("door-fr", "paint")
	var before := paint.global_transform
	var material := paint.material_override
	var panel := Released.door(car, "door-fr", Vector3.FORWARD, Vector3(3, 4, 0))
	if not panel:
		push_error("No door")
		quit(1)
		return
	check(paint.global_transform.is_equal_approx(before), "Door jumped at release")
	check(paint.material_override != material, "A later dent would move the detached panel")
	check(panel.linear_velocity.is_equal_approx(Vector3(3, 4, -1)), "Wrong velocity")
	check(not Released.door(car, "door-fr", Vector3.ZERO, Vector3.ZERO), "Same door detached twice")
	var start := panel.global_position
	car.position += Vector3(50, 0, 0)
	car.move(0.016, 5.0, 0.1)
	wreck.heal()
	check(paint.global_transform.is_equal_approx(before), "Door still follows the car")
	car.free()
	for i in 20: await physics_frame
	check(panel.global_position.y > start.y + 0.5 and panel.global_position.x > start.x + 0.5, "Door did not fly free")
	for i in 280: await physics_frame
	check(panel.global_position.y > 0.02 and panel.global_position.y < 0.7 and panel.linear_velocity.length() < 0.1, "Panel did not settle on floor")
	print("Final position ", panel.global_position)
	panel.free()
	floor_.free()
	if not failed: print("ANKA RELEASED OK")
	quit(int(failed))
