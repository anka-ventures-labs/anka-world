extends SceneTree
# The picture through a scope and the air behind a bullet: what is dialled is hit, for two loads at two distances and in wind,
# the field follows the power, the shadow follows the eye, and trails end. Headless, so not how it looks.
const Aim := preload("res://addons/anka_world/weapons/aim.gd")
const Scope := preload("res://addons/anka_world/weapons/scope.gd")
const Wake := preload("res://addons/anka_world/weapons/wake.gd")
const Flight := preload("res://addons/anka_world/weapons/flight.gd")
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func sheet(name: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/%s.json" % name))


func _initialize() -> void:
	run.call_deferred()


func holder(data: Dictionary) -> RefCounted:
	var gun := Node3D.new()
	for row in [["Eye", Vector3(0, data.body.sight, 0.13)], ["Grip", Vector3(0, -0.08, 0.05)], ["Shoulder", Vector3(0, -0.03, 0.27)]]:
		var node := Node3D.new()
		node.name = row[0]
		node.position = row[1]
		gun.add_child(node)
	var aim := Aim.new(data, gun)
	gun.free()
	aim.stance = Aim.RESTED
	aim.aiming = true
	return aim


func run() -> void:
	await physics_frame
	for case in [["bolt_300wm", 430.0, 0.0, 0.1], ["bolt_300wm", 900.0, 5.0, 0.1], ["carbine", 300.0, -4.0, 0.25]]: dialled(case)
	field()
	shadow()
	await trails()
	if not failed: print("ANKA SCOPE OK")
	quit(int(failed))


# The cross on a target, the clicks for its distance and wind: the bullet comes within half a click and what rounding leaves.
func dialled(case: Array) -> void:
	var data := sheet(case[0])
	var flight := Flight.new()
	var zero: float = flight.zero(data.load, data.body.zero, data.body.sight)
	var scope := Scope.new({"power": [4, 16], "click": case[3]})
	var said := []
	scope.clicked.connect(func(turret, mil): said.append([turret, mil]))
	var clicks: Vector2i = Scope.clicks_for(flight, data, case[1], case[2], case[3])
	scope.dial(clicks.x, clicks.y)
	check(said.size() == (2 if clicks.y else 1), "each turret says it once: %s" % [said])
	var turned := Basis(Vector3.UP, 0.7)
	var way := scope.bore(turned, zero)
	var flat := turned.inverse() * way
	flight.wind = turned * Vector3(case[2], 0, 0)
	# Fly it by the same steps as the game does, in the turned world.
	var at := turned * Vector3(0, -data.body.sight, 0)
	var v: Vector3 = way * data.load.speed
	while (turned.inverse() * at).z > -case[1]:
		var next: Array = Flight.step(data.load, at, v, 0.0005, flight.air, flight.wind, flight.gravity)
		at = next[0]
		v = next[1]
	var off: Vector3 = turned.inverse() * at
	var most: float = case[1] * case[3] * 0.001 * 0.75 + 0.01
	check(absf(off.x) < most and absf(off.y) < most, "%s at %.0f m with wind %.0f: %.3f right, %.3f up, not within %.3f" % [case[0], case[1], case[2], off.x, off.y, most])
	check(flat.y > 0.0, "the barrel looks up")
	check(Scope.clicks_for(flight, data, 90000.0) == Vector2i.ZERO, "none for what it cannot reach")
	scope.free()


func field() -> void:
	var data := sheet("bolt_300wm")
	var aim := holder(data)
	var camera := Camera3D.new()
	var scope := Scope.new({"power": [5, 25]})
	var tangents := []
	for steps in [-20, 20]:
		scope.zoom(steps)
		for i in 240: scope.look(camera, aim, 70.0, 1.0 / 60.0)
		tangents.append(tan(deg_to_rad(scope.field()) / 2.0))
	check(is_equal_approx(scope.power, 25.0) and absf(tangents[0] / tangents[1] - 5.0) < 0.01, "five times the power, a fifth of the picture")
	check(not scope.visible and camera.fov > 60.0, "not seen while the gun is down")
	for i in 90:
		aim.tick(1.0 / 60.0)
		scope.look(camera, aim, 70.0)
	check(scope.shown == 1.0 and scope.visible and absf(camera.fov - scope.field()) < 1e-4, "through it at the eye")
	# The cross is where the tube looks, also in the middle of a kick.
	aim.fire(0.5)
	for i in 5: aim.tick(1.0 / 60.0)
	check(aim.through(1.0).basis.z.angle_to(aim.gun().basis.z) < 1e-5 and aim.through(0.0).basis.z.angle_to(aim.gun().basis.z) > 1e-4, "the camera turns with the tube")
	camera.free()
	scope.free()


func shadow() -> void:
	var data := sheet("bolt_300wm")
	var aim := holder(data)
	for i in 120: aim.tick(1.0 / 60.0)
	check(aim.off_eye().length() < 0.003, "the eye is behind the tube")
	var camera := Camera3D.new()
	var scope := Scope.new({"power": [5, 25]})
	scope.look(camera, aim, 70.0)
	aim.fire()
	var most := Vector3.ZERO
	for i in 30:
		aim.tick(1.0 / 60.0)
		most = most.max(aim.off_eye().abs())
		scope.look(camera, aim, 70.0)
		var off: Vector3 = aim.off_eye()
		var told: Vector2 = scope.material.get_shader_parameter("eye")
		# The picture's own up is down. The light goes away from the eye, both ways.
		check(told.distance_to(Vector2(off.x, -off.y) / (scope.pupil / scope.power)) < 1e-4, "the shadow comes from the right side: %s for %s" % [told, off])
		check(absf(scope.material.get_shader_parameter("tangent") - tan(deg_to_rad(camera.fov) / 2.0)) < 1e-6, "the marks measure true angles")
	check(most.z > 0.004 and most.y > 0.001, "a kick moves the tube against the eye: %s" % most)
	for i in 180: aim.tick(1.0 / 60.0)
	check(aim.off_eye().length() < 0.003, "and it comes back")
	var said := []
	scope.clicked.connect(func(_turret, mil): said.append(mil))
	for i in 100: scope.dial(-1)
	check(is_equal_approx(scope.up, -5.0) and said.size() == 50, "a turret stops, and is silent there: %.1f, %d" % [scope.up, said.size()])
	camera.free()
	scope.free()


func trails() -> void:
	var data := sheet("bolt_300wm")
	var camera := Camera3D.new()
	root.add_child(camera)
	var wake := Wake.new()
	root.add_child(wake)
	var flight := Flight.new()
	flight.life = 0.4
	for i in 9: wake.follow(flight.fire(Vector3(i, 2, 0), Vector3.FORWARD, data.load))
	check(wake.count() == wake.most, "no more than so many")
	var space := root.world_3d.direct_space_state
	for i in 20:
		flight.tick(1.0 / 60.0, space)
		wake.tick(1.0 / 60.0, camera, Vector3(6, 0, 0))
	var longest: Dictionary = wake._trails[0]
	check(longest.points.size() > 20 and longest.points[0].x > longest.points[-1].x + 0.8, "the wind takes the older part further")
	for i in longest.ages.size() - 1: check(longest.ages[i] >= longest.ages[i + 1] - 1e-6, "older at its beginning")
	check(wake.mesh.get_surface_count() == wake.most, "drawn")
	var strongest := 0.0
	for c: Color in wake.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]: strongest = maxf(strongest, c.a)
	check(strongest > 0.2, "strongly enough to be seen: %.2f" % strongest)
	for i in 90:
		flight.tick(1.0 / 60.0, space)
		wake.tick(1.0 / 60.0, camera, Vector3(6, 0, 0)) # the wind goes on when the bullet has stopped
	check(wake.count() == 0 and wake.mesh.get_surface_count() == 0, "and gone")
	wake.queue_free()
	camera.queue_free()
	await process_frame
