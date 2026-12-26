extends SceneTree
## Drive the exported reference car through both steering stops in the real rig.
const Car := preload("res://addons/anka_world/vehicles/car.gd")


func _initialize() -> void:
	check.call_deferred()


func check() -> void:
	var car := Car.new()
	root.add_child(car)
	var args := OS.get_cmdline_user_args()
	var folder := args[0] if not args.is_empty() else "res://assets/cars/vinfast_vf7"
	car.open(folder, {"inside": true, "probe": false})
	var liner := car.body.node("body", "liner")
	if not liner or not car.body.node("body", "roof"):
		return fail("Missing wheel liner or roof")
	for key in ["paint", "lens", "roof"]:
		var uniform_name := "coat_roughness" if key == "paint" else "outside_specular"
		var actual = car.body.finishes[key].get_shader_parameter(uniform_name)
		if actual == null or not is_equal_approx(actual, car.sheet.finishes[key][uniform_name]):
			return fail("Finish missing on " + key)
	var walls := Vector2.ZERO
	for point in liner.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if Vector2(point.y - .358, point.z + 1.42).length() < .387:
			walls = walls.max(Vector2(-point.x, point.x))
	if walls.x <= 0 or walls.y <= 0:
		return fail("Neither wall can be omitted")
	var least := INF
	var peak := Vector2.ZERO
	for i in range(-6, 7):
		car.move(0., 0., float(i) * .09)
		for j in 2:
			var key := "wheel-fl" if j == 0 else "wheel-fr"
			var wheel := car.body.node(key, "rubber")
			var pivot: Array = car.sheet.parts[key].pivot
			var at := Vector3(pivot[0], pivot[1], pivot[2])
			if (wheel.transform * at).distance_to(at) > .0001:
				return fail("Steering moved a hub")
			peak[j] = maxf(peak[j], absf(wheel.rotation.y))
			var local := liner.global_transform.affine_inverse() * wheel.global_transform
			var side := -1. if j == 0 else 1.
			var vertices: PackedVector3Array = wheel.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			for v in vertices:
				least = minf(least, (local * v).x * side - walls[j])
	if peak.x < .62 or peak.y < .62 or least < .010:
		return fail("Check steering sweep %s and clearance %f" % [peak, least])
	print("VF 7 RIG OK  peak ", peak, " rad, closest tyre to inner wall ", snappedf(least * 1000., .1), " mm")
	quit()


func fail(message: String) -> void:
	printerr(message)
	quit(1)
