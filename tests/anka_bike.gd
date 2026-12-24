extends SceneTree
# Two wheels: a bar that turns about a slanting axis, a wheel that rolls in it, a stand that reaches the ground, and riders who sit where the
# sheet says. On a made-up scooter that the test itself writes to disk, and on every one in assets/bikes.
#   godot --headless --script tests/anka_bike.gd -- WORK

const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")

var failed := 0
var eye := Camera3D.new()


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	printerr("FAIL ", what)


func _initialize() -> void: run.call_deferred(OS.get_cmdline_user_args()[0])


func run(work: String) -> void:
	root.add_child(eye)
	var folder := work.path_join("hopper")
	hopper(folder)
	var all := [folder]
	if DirAccess.dir_exists_absolute("res://assets/bikes"):
		for name in DirAccess.get_directories_at("res://assets/bikes"): all.append("res://assets/bikes/" + name)
	for at in all:
		var bike := Car.new()
		root.add_child(bike)
		bike.open(at)
		steers(bike)
		rolls(bike)
		stands(bike)
		bike.queue_free()
		street(at)
	await process_frame
	if failed == 0: print("ANKA BIKE OK ", all.size())
	quit(mini(failed, 1))


# Boxes with their ends where they matter: a small wheel in front, a large one behind.
func hopper(folder: String) -> void:
	DirAccess.make_dir_recursive_absolute(folder)
	var up := Vector3(0, cos(0.5), sin(0.5))
	# On its stand it leans by 0.2 to the left, and the foot is where the ground then is.
	var foot := Vector3(-0.3, 0.3 * tan(0.2), 0.0)
	var pivot := Vector3(-0.1, 0.25, 0.1)
	var folded := Vector3(0, 0, 1)
	var free := (foot - pivot).normalized()
	var axis := folded.cross(free).normalized()
	var sheet := {"id": "hopper", "size": [1.7, 0.7, 1.1], "ends": [0.8, 0.9], "parts": {
			"bar": {"role": "fork", "pivot": [0, 0.9, -0.3], "axis": [up.x, up.y, up.z], "lock": 0.8}, "fork": {"role": "fork", "pivot": [0, 0.9, -0.3], "axis": [up.x, up.y, up.z], "planted": true},
			"wheel-f": {"role": "wheel", "pivot": [0, 0.2, -0.6], "radius": 0.2, "on": "fork"}, "wheel-r": {"role": "wheel", "pivot": [0, 0.25, 0.65], "radius": 0.25},
			"arm": {"role": "arm"}, "stand": {"role": "stand", "pivot": [pivot.x, pivot.y, pivot.z], "axis": [axis.x, axis.y, axis.z], "angle": folded.angle_to(free), "lean": 0.2, "foot": [foot.x, foot.y, foot.z]}},
		"finishes": {"paint": {"kind": "paint", "pigment": "#204060"}, "rubber": {"kind": "trim"}, "beam": {"kind": "lamp"}},
		"rider": {"hip": [0, 0.7, 0.1]}, "pillion": {"hip": [0, 0.8, 0.45]}, "plates": [{"center": [0, 0.5, 0.9], "size": [0.2, 0.15]}]}
	var top := Node3D.new()
	var tip := pivot + folded * pivot.distance_to(foot)
	for row in [["body_paint", Vector3(0, 0.6, 0.2), Vector3(0.3, 0.4, 1.0)], ["bar_rubber", Vector3(0, 1.0, -0.25), Vector3(0.7, 0.03, 0.03)], ["fork_paint", Vector3(0, 0.45, -0.55), Vector3(0.1, 0.1, 0.4)], ["bar_beam", Vector3(0, 0.95, -0.4), Vector3(0.1, 0.1, 0.05)],
			["wheel-f_rubber", Vector3(0, 0.2, -0.6), Vector3(0.1, 0.4, 0.4)], ["wheel-r_rubber", Vector3(0, 0.25, 0.65), Vector3(0.1, 0.5, 0.5)], ["arm_rubber", Vector3(0.1, 0.25, 0.5), Vector3(0.03, 0.05, 0.4)],
			["stand_rubber", (pivot + tip) * 0.5, Vector3(0.001, 0.001, pivot.distance_to(foot))]]:
		var part := MeshInstance3D.new()
		part.name = row[0]
		var box := BoxMesh.new()
		box.size = row[2]
		var arrays := box.get_mesh_arrays()
		for i in arrays[Mesh.ARRAY_VERTEX].size(): arrays[Mesh.ARRAY_VERTEX][i] += row[1]
		part.mesh = ArrayMesh.new()
		part.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		top.add_child(part)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_scene(top, state)
	FileAccess.open(folder.path_join("body.glb.bin"), FileAccess.WRITE).store_buffer(doc.generate_buffer(state))
	top.free()
	FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE).store_string(JSON.stringify(sheet))


func of(bike: Car, key: String) -> Transform3D: return bike.global_transform.affine_inverse() * (bike.body.parts[key][0] as Node3D).global_transform


func three(p: Array) -> Vector3: return Vector3(p[0], p[1], p[2])


func steers(bike: Car) -> void:
	var name: String = bike.sheet.id + ": "
	var bar: Dictionary = bike.sheet.parts.bar
	var pivot := three(bar.pivot)
	var axis := three(bar.axis).normalized()
	check(axis.y > 0.8 and axis.z > 0.3 and axis.z < 0.6, name + "the fork slants by 17 to 37 degrees and points up and back, %s" % axis)
	bike.move(1 / 60.0, 0.0, 0.0)
	check(of(bike, "bar").is_equal_approx(Transform3D()), name + "the bar is straight for straight on")
	for turn in [0.3, -0.3]:
		bike.move(1 / 60.0, 0.0, turn)
		for key in ["bar", "fork"]:
			var there := of(bike, key)
			for t in [-0.5, 0.0, 0.4]: check((there * (pivot + axis * t)).distance_to(pivot + axis * t) < 0.0005, name + key + " leaves the axis it turns about")
		# The hand on the left comes back for a bend to the left.
		var hand := of(bike, "bar") * (pivot + Vector3(-0.3, 0, 0))
		check((hand.z - pivot.z) * turn > 0.015, name + "the bar turns the wrong way for %.1f, %s" % [turn, hand])
		# The wheel's way over the ground, read from its axle as drawn, is the bend that was asked for.
		var axle: Vector3 = of(bike, "wheel-f").basis * Vector3.RIGHT
		check(absf(atan2(-axle.z, axle.x) - turn) < 0.02, name + "its front wheel stands at %.3f on the road, not at %.3f" % [atan2(-axle.z, axle.x), turn])
		var hub := three(bike.sheet.parts["wheel-f"].pivot)
		check((of(bike, "wheel-f") * hub).distance_to(of(bike, "fork") * hub) < 0.001, name + "the wheel comes out of its fork")
		check(of(bike, "wheel-r").basis * Vector3.RIGHT == Vector3.RIGHT, name + "only the front wheel steers")
	bike.move(1 / 60.0, 0.0, 1.4)
	check(absf(of(bike, "bar").basis.get_rotation_quaternion().get_angle() - bar.get("lock", 0.7)) < 0.001, name + "the bar stops at its lock")
	bike.move(1 / 60.0, 0.0, 0.0)


func rolls(bike: Car) -> void:
	var name: String = bike.sheet.id + ": "
	bike.put(1.0)
	var before := bike._spin.duplicate()
	for i in 60: bike.move(1 / 60.0, 1.0, 0.0)
	for key in ["wheel-f", "wheel-r"]:
		check(absf(angle_difference(bike._spin[key] - before.get(key, 0.0), -1.0 / bike.sheet.parts[key].radius)) < 0.001, name + key + " rolls a metre in a metre")
	var top: Vector3 = of(bike, "wheel-r").basis * Vector3.UP
	check(top.z < 0.0 or bike.sheet.parts["wheel-r"].radius < 0.3, name + "wheels roll ahead")
	# Turned hard at speed a car leans outwards on its springs. Two wheels do not.
	for i in 40:
		bike.rotate_y(0.02)
		bike.move(1 / 60.0, 9.0, 0.2)
	check(bike.springs.body().basis.x.is_equal_approx(Vector3.RIGHT), name + "two wheels roll outwards on their springs")
	bike.rotation = Vector3.ZERO


func stands(bike: Car) -> void:
	var name: String = bike.sheet.id + ": "
	var part: Dictionary = bike.sheet.parts.stand
	bike.put(0.0)
	bike.move(1 / 60.0, 0.0, 0.0)
	check(of(bike, "stand").is_equal_approx(Transform3D()), name + "its stand is folded while it drives")
	bike.stand = 1.0
	bike.transform = Transform3D(Basis(Vector3.BACK, bike.stand_lean()), Vector3.ZERO)
	bike.move(1 / 60.0, 0.0, 0.5)
	var low := INF
	var left := 0.0
	for node: MeshInstance3D in bike.body.parts.stand:
		for p in node.mesh.get_faces():
			var at := node.global_transform * p
			if at.y < low:
				low = at.y
				left = at.x
	check(bike.stand_lean() > 0.08 and bike.stand_lean() < 0.3, name + "it leans on its stand by %.2f" % bike.stand_lean())
	check(absf(low) < 0.012 and left < -0.12, name + "the foot of its stand is %.0f mm over the ground, %.0f mm to the left" % [low * 1000, -left * 1000])
	check(part.pivot[0] < 0.0, name + "the stand is on the left")
	check(bike.under.global_basis.y.normalized().is_equal_approx(Vector3.UP), name + "it leans over its shade, which stays flat on the road")
	bike.transform = Transform3D()
	bike.stand = 0.0


func street(folder: String) -> void:
	var sheet: Dictionary = Car.sheet_of(folder)
	var name: String = sheet.id + ": "
	var rider := three(sheet.rider.hip)
	var behind := three(sheet.pillion.hip)
	check(rider.y > 0.6 and rider.y < 1.0 and behind.z > rider.z + 0.2 and behind.y >= rider.y, name + "two sit behind each other, %s %s" % [rider, behind])
	for clips in [[], ["ride-" + sheet.id]]:
		var fleet := Fleet.new()
		root.add_child(fleet)
		var models := [{"folder": folder, "riders": {"cast": 3, "two": 1.0, "helmet": 1.0, "clips": clips}}]
		fleet.dress(models)
		eye.position = Vector3(0, 2, 8)
		var way := 0.0
		var at := Vector3.ZERO
		for i in 90:
			# A bend to the left at 6 m/s with a radius of 12 m.
			way += 6.0 / 60 / 12
			at += Basis(Vector3.UP, way) * Vector3(0, 0, -6.0 / 60)
			fleet.show_rows([{"id": "a", "model": 0, "at": Transform3D(Basis(Vector3.UP, way), at), "v": 6.0}, {"id": "kerb", "model": 0, "at": Transform3D(Basis(), Vector3(3, 0, 0)), "v": 0.0, "empty": true, "lean": 0.05}], 1 / 60.0, 1 / 60.0, eye)
		var moving: Car = fleet.cars.a
		var parked: Car = fleet.cars.kerb
		var tilt := asin((moving.global_basis.x.normalized()).y)
		check(tilt > 0.2 and tilt < 0.4, name + "it leans into a bend to the left, by %.2f" % tilt)
		check(moving.wheel_angle > 0.05 and moving.wheel_angle < 0.2 and moving.stand == 0.0, name + "and steers into it, %.2f" % moving.wheel_angle)
		check(parked.stand == 1.0 and parked.wheel_angle > 0.2 and absf(asin(parked.global_basis.x.normalized().y) - parked.stand_lean()) < 0.001, name + "one at the kerb stands on its own stand")
		check(fleet.riders.size() == 2, name + "two on the one that drives and nobody on the other, %d" % fleet.riders.size())
		var a: Dictionary = fleet.riders[0]
		var b: Dictionary = fleet.riders[1]
		if clips.is_empty():
			check((a.at * Fleet.HIP).distance_to(moving.global_transform * rider) < 0.02 and a.clip == "ride", name + "the rider's hips are over the seat")
		else: check(a.clip == clips[0] and a.at.is_equal_approx(moving.global_transform), name + "a pose made for this scooter is used as it is, %s" % a.clip)
		check((b.at * Fleet.HIP_BEHIND).distance_to(moving.global_transform * behind) < 0.02 and b.clip == "pillion", name + "whoever sits behind has a place of their own")
		fleet.free()
