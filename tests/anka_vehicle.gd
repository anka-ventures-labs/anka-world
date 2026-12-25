extends SceneTree
## A made-up right-hand-drive van: the vehicle modules know no other car.

const Bodywork := preload("res://addons/anka_world/dressing/bodywork.gd")
const Before := preload("res://addons/anka_world/vehicles/bodywork.gd")
const Cabin := preload("res://addons/anka_world/vehicles/cabin.gd")
const Windscreen := preload("res://addons/anka_world/vehicles/windscreen.gd")
const Surroundings := preload("res://addons/anka_world/surroundings.gd")
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func model(names: Array) -> Node3D:
	var top := Node3D.new()
	for name in names:
		var part := MeshInstance3D.new()
		part.name = name
		part.mesh = BoxMesh.new()
		top.add_child(part)
	root.add_child(top)
	return top


func _initialize() -> void:
	# Places load it from where it lay before.
	check(Before.new() is Bodywork and Before.Paint == Bodywork.Paint and Before.read == Bodywork.read, "The old path of bodywork.gd leads elsewhere")
	var sheet := {
		"parts": {"door-fr": {"role": "door", "pivot": [0.9, 0.5, -1.2], "angle": 1.1},
			"steer": {"role": "steering", "pivot": [0.4, 1.3, -0.9], "axis": [0, 0.5, 0.866]}},
		"finishes": {"paint": {"kind": "paint", "pigment": "#204060"}, "rubber": {"kind": "trim"},
			"pane-r": {"kind": "glass", "passes": 0.7, "axis": [0.0, 0.2], "travel": 0.4},
			"stop": {"kind": "lamp"}, "cloth": {"kind": "inside", "pigment": "#806040", "rough": 0.9}},
		"cabin": {"openings": [[0.7, [-0.8, 1.2, -1.9], [0.8, 1.2, -1.9], [0.7, 2.0, -1.5], [-0.7, 2.0, -1.5]],
				[0.5, [0.9, 1.2, -1.2], [0.9, 1.2, -0.2], [0.8, 1.9, -0.2], [0.8, 1.9, -1.0]]],
			"lines": [[[-0.7, 1.1, -1.6], [0.7, 1.1, -1.6]]],
			"display": {"center": [0, 1.2, -1.4], "right": [1, 0, 0], "up": [0, 1, 0], "size": [0.3, 0.2]}}}
	var body := Bodywork.new()
	body.setup(model(["body_paint", "wheel-fl_rubber", "door-fr_paint", "door-fr_pane-r", "body_stop"]), sheet)
	var inside := model(["cabin_cloth", "seat_cloth", "steer_rubber"])
	body.setup(inside, sheet)
	check(body.parts["door-fr"].size() == 2 and body.parts.has("seat"), "Two models, one car")
	check(body.node("door-fr", "pane-r") and not body.node("body", "cloth"), "Parts by name")
	check(body.node("body", "paint").material_override == body.node("door-fr", "paint").material_override, "One finish")
	body.weather(0.6)
	check(is_equal_approx(body.finishes.paint.get_shader_parameter("wet"), 0.6), "Rain")
	body.window("pane-r", 0.5)
	check(is_equal_approx(body.finishes["pane-r"].get_shader_parameter("open"), 0.5), "Window")
	body.light("stop", 2.0, Color.RED)
	body.light("missing", 2.0)
	check(is_equal_approx(body.finishes.stop.get_shader_parameter("power"), 2.0), "Lamp")

	var cabin := Cabin.new()
	cabin.setup(body, sheet.cabin)
	check(cabin.materials.size() == 1 and cabin.corners.size() == 8 and is_equal_approx(cabin.passing[1], 0.5), "Panes")
	Cabin.seat(body, [[0.4, 0, 0], [-0.4, 0, 0], [0, 0, 1.2]])
	var seats := inside.get_children().filter(func(n): return n.mesh and n.position != Vector3.ZERO)
	check(seats.size() == 3, "Three seats from one")
	cabin.daylight(Vector3.ONE, Vector3.ONE * 3.0, Vector3(0, 0.5, 0.866), true, Vector3.ONE * 0.2)
	var road: Vector3 = cabin.materials[0].get_shader_parameter("groundlight")
	check(is_equal_approx(road.x, 0.5), "Light off the road")
	var turned := Cabin.turned(sheet.parts.steer, 1.0)
	check((turned * Vector3(0.4, 1.3, -0.9)).is_equal_approx(Vector3(0.4, 1.3, -0.9)), "The wheel turns about its hub")
	var picture := Cabin.screen_mesh(sheet.cabin.display).surface_get_arrays(0)
	check(picture[Mesh.ARRAY_NORMAL][0].dot(Vector3.BACK) > 0.999, "The screen faces the seats")

	# A plane leaning back, wider below.
	var points := []
	for j in 5:
		for i in 9:
			var v := j / 4.0
			points.append_array([(i / 4.0 - 1) * lerpf(0.8, 0.6, v), 1.2 + 0.6 * v, -1.9 + 0.8 * v])
	var glass := Windscreen.new()
	glass.setup({"across": 9, "up": 5, "points": points})
	check(glass.size.is_equal_approx(Vector3(0.8, 0.6, 1.0)), "Glass in metres")
	check(glass.point(0.35, 0.5).is_equal_approx(Vector3(0.35, 1.5, -1.5)), "Chart to car")
	var sheet_mesh := glass.sheet_mesh().surface_get_arrays(0)
	check(sheet_mesh[Mesh.ARRAY_NORMAL][20].dot(Vector3(0, 0.8, -0.6)) > 0.999, "Out of the glass is out")
	var blade := glass.wiper(Vector4(0.5, -0.03, 0.1, 0.7))
	glass.sweep(1.2)
	check(is_equal_approx(blade.material_override.get_shader_parameter("angle"), 1.2), "Sweep")
	check(blade.custom_aabb.encloses(AABB(Vector3(-0.8, 1.2, -1.9), Vector3(1.6, 0.6, 0.8))), "Never culled mid-sweep")
	for normal: Vector3 in blade.mesh.surface_get_arrays(0)[Mesh.ARRAY_NORMAL]:
		check(absf(normal.length() - 1.0) < 0.01, "Every face of the wiper has a direction")
	blade.free()

	var probe := Surroundings.new()
	root.add_child(probe)
	probe.setup(Vector3(2, 2, 5), Vector3(0, 1, 0))
	Surroundings.adopt(inside, Surroundings.INSIDE)
	check(probe.cull_mask & (Surroundings.LAYER | Surroundings.INSIDE) == 0, "A car does not mirror itself")
	check(body.node("cabin", "cloth").layers == Surroundings.INSIDE, "Cabin layer")
	# Until its picture is whole nobody mirrors it, but the sky, and after a leap nobody mirrors the old one.
	check(probe.reflection_mask == 0 and not probe.whole(), "Paint mirrors a picture that is not there")
	probe._renew(Vector3.ZERO, Basis(), 1.0, false)
	for i in Surroundings.WHOLE:
		check(probe.reflection_mask == 0, "Paint mirrors a picture that is not whole: %d drawn" % i)
		probe._went_on()
	check(probe.reflection_mask == Surroundings.LAYER and probe.whole(), "Paint never mirrors the street")
	for i in 12: probe._renew(Vector3.ZERO, Basis(), 2.0, false)
	check(probe.reflection_mask == Surroundings.LAYER and not probe.whole(), "The next picture hides the last")
	probe._renew(Vector3.ZERO, Basis(), 0.1, true)
	for i in Surroundings.WHOLE * 2 - 1: probe._went_on()
	check(probe.reflection_mask == 0, "After a leap the street is mirrored as it was")
	probe._went_on()
	check(probe.reflection_mask == Surroundings.LAYER, "After a leap nothing is mirrored any more")
	# One for a whole street stands over whoever is nearest to the eye, stays there while two are about as near, and asks for a new picture only when it has to.
	var wide := Surroundings.new()
	root.add_child(wide)
	wide.share(22.0, 200.0, 1.2)
	check(wide.cull_mask & (Surroundings.LAYER | Surroundings.OTHERS) == 0, "A whole car is in no picture for paint")
	var here := func(eye: Vector3, spots: Array) -> Vector3:
		for spot: Vector3 in spots: wide.offer(spot)
		wide.about(eye, 1.0)
		return wide.position
	var two := [Vector3(4, 1.9, 0), Vector3(-5, 1.9, 0)]
	check(here.call(Vector3(0, 1.6, 0), two).is_equal_approx(two[0]), "Over the nearest roof")
	var asked: float = wide.max_distance
	for i in 20: here.call(Vector3(-1, 1.6, 0), two)
	check(wide.position.is_equal_approx(two[0]) and wide.max_distance == asked, "Two about as near: it stays, and nothing is drawn again")
	for i in 20: here.call(Vector3(-4, 1.6, 0), two)
	check(wide.position.is_equal_approx(two[1]) and wide.max_distance != asked, "Now the other one is nearer")
	for i in 20: here.call(Vector3(9, 1.6, 9), [])
	check(wide.position.is_equal_approx(Vector3(9, 1.6, 9)), "Nobody near: over the eye itself")
	wide.free()
	if not failed: print("anka vehicle passed")
	quit(1 if failed else 0)
