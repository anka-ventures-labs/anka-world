extends SceneTree
# A whole car from its folder, its glass in the rain, and the weather round it: the shared Model Y, and a made-up van with the wheel on the
# right that the test itself writes to disk.  godot --headless --script tests/anka_car.gd -- WORK

const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Network := preload("res://addons/anka_world/streets/network.gd")
const Wipers := preload("res://addons/anka_world/vehicles/wipers.gd")
const Rain := preload("res://addons/anka_world/weather/rain.gd")
const Wet := preload("res://addons/anka_world/weather/wet.gd")
const Shelter := preload("res://addons/anka_world/weather/shelter.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")

var failed := 0
var eye := Camera3D.new()


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	printerr("FAIL ", what)


func _initialize() -> void: run.call_deferred(OS.get_cmdline_user_args()[0])


func run(work: String) -> void:
	root.add_child(eye)
	eye.current = true
	var folder := work.path_join("van")
	van(folder)
	for row in [["res://assets/cars/model_y", 1], [folder, -1]]:
		var car := Car.new()
		root.add_child(car)
		car.open(row[0], {"inside": true, "pigment": "#7a1f1f", "kerb": row[1], "plate": ImageTexture.create_from_image(Image.create(4, 2, false, Image.FORMAT_RGB8))})
		var name: String = car.sheet.id + ": "
		rolls(car, name)
		stays_down(car, name)
		lamps(car, name)
		seat(car, name)
		glass(car, name)
		mirrors(car, name)
		parts(car, name)
		var other := Car.new()
		root.add_child(other)
		other.open(row[0], {"pigment": "#102030", "throws": false})
		copies(car, other, name)
		car.queue_free()
		other.queue_free()
		await process_frame
	await less(folder)
	await fleet(folder)
	await own_rules(folder)
	thirds(folder)
	people()
	older()
	wipers()
	rain()
	await wet()
	overcast()
	if failed == 0: print("ANKA CAR OK")
	quit(mini(failed, 1))


func van(folder: String) -> void:
	DirAccess.make_dir_recursive_absolute(folder)
	var made := func(file: String, names: Dictionary):
		var top := Node3D.new()
		for name in names:
			var part := MeshInstance3D.new()
			part.name = name
			var box := BoxMesh.new()
			box.size = names[name][1]
			var solid := ArrayMesh.new()
			var arrays := box.get_mesh_arrays()
			for i in arrays[Mesh.ARRAY_VERTEX].size(): arrays[Mesh.ARRAY_VERTEX][i] += names[name][0]
			solid.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			part.mesh = solid
			top.add_child(part)
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_scene(top, state)
		var out := FileAccess.open(folder.path_join(file), FileAccess.WRITE)
		out.store_buffer(doc.generate_buffer(state))
		out.close()
		top.free()
	var wheels := {}
	var sheet := {"id": "van", "size": [5.0, 1.9, 2.0], "parts": {
			"door-fr": {"role": "door", "pivot": [0.9, 0.5, -1.2], "angle": 1.1},
			"steer": {"role": "steering", "pivot": [0.4, 1.3, -0.9], "axis": [0, 0.5, 0.866]}},
		"finishes": {"paint": {"kind": "paint", "pigment": "#204060"}, "rubber": {"kind": "trim"}, "mirror": {"kind": "trim"}, "cloth": {"kind": "inside", "pigment": "#806040", "rough": 0.9},
			"pane-r": {"kind": "glass", "passes": 0.7, "axis": [0.0, 0.2], "travel": 0.4, "belt": [1.1, 0.0]},
			"drl": {"kind": "lamp"}, "beam": {"kind": "lamp"}, "tail": {"kind": "lamp"}, "turn-fl": {"kind": "lamp"}, "turn-fr": {"kind": "lamp"}, "turn-rl": {"kind": "lamp"}, "turn-rr": {"kind": "lamp"}},
		"plates": [{"center": [0, 0.6, -2.5], "size": [0.5, 0.11], "front": true}],
		"lights": {"beam": {"at": [0, 0.8, -2.5], "reach": 20.0, "low": 0.2}, "glow": {"front": [0.8, 0.8, -2.5]}},
		"cabin": {"eye": [0.4, 1.7, 0.0], "seats": [[0.4, 0, 0.1], [-0.4, 0, 0.1]], "openings": [[0.7, [-0.8, 1.2, -1.9], [0.8, 1.2, -1.9], [0.7, 2.0, -1.5], [-0.7, 2.0, -1.5]],
				[0.5, [0.9, 1.2, -1.2], [0.9, 1.2, -0.2], [0.8, 1.9, -0.2], [0.8, 1.9, -1.0]]], "lines": [[[-0.7, 1.1, -1.6], [0.7, 1.1, -1.6]]],
			"mirrors": [{"part": "door-fr", "center": [1.1, 1.3, -1.0], "span": [0.2, 0.3], "yaw": 15, "tilt": -5, "fov": 30, "toe": -0.4}],
			"rain": {"wipers": [[0.6, -0.03, 0.1, 0.7]], "arc": [PI - 0.1, -0.6], "panes": [{"part": "door-fr", "finish": "pane-r", "across": [0, 0, 1], "up": [0, 1, 0], "drift": -0.9, "opens": true}]}}}
	for side in [-1, 1]:
		for z in [-1.6, 1.4]:
			var key := "wheel-%s%s" % ["f" if z < 0 else "r", "l" if side < 0 else "r"]
			sheet.parts[key] = {"role": "wheel", "pivot": [0.8 * side, 0.4, z], "radius": 0.4}
			wheels[key + "_rubber"] = [Vector3(0.8 * side, 0.4, z), Vector3(0.2, 0.8, 0.8)]
	var glass := []
	for j in 5:
		for i in 9: glass.append_array([(i / 4.0 - 1) * lerpf(0.8, 0.6, j / 4.0), 1.2 + 0.15 * j, -1.9 + 0.2 * j])
	sheet.cabin.windscreen = {"across": 9, "up": 5, "points": glass}
	var body := {"body_paint": [Vector3(0, 1.2, 0), Vector3(1.8, 1.6, 5)], "door-fr_paint": [Vector3(0.9, 0.9, -0.7), Vector3(0.05, 0.8, 1)], "door-fr_pane-r": [Vector3(0.9, 1.5, -0.7), Vector3(0.01, 0.6, 1)],
		"door-fr_mirror": [Vector3(1.1, 1.3, -1.0), Vector3(0.2, 0.3, 0.01)]}
	for lamp in ["drl", "beam", "tail", "turn-fl", "turn-fr", "turn-rl", "turn-rr"]: body["body_" + lamp] = [Vector3(0, 0.8, -2.5), Vector3(0.2, 0.1, 0.1)]
	made.call("body.glb.bin", body.merged(wheels))
	made.call("cabin.glb.bin", {"cabin_cloth": [Vector3(0, 0.6, 0), Vector3(1.6, 0.1, 2)], "seat_cloth": [Vector3(0, 0.8, 0), Vector3(0.5, 0.5, 0.5)], "steer_rubber": [Vector3(0.4, 1.3, -0.9), Vector3(0.4, 0.4, 0.05)]})
	var out := FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE)
	out.store_string(JSON.stringify(sheet))
	out.close()


func wheel(car: Car, key: String) -> Transform3D: return car.global_transform.affine_inverse() * (car.body.parts[key][0] as Node3D).global_transform


# A wheel rolls as far as the ground under it goes by, and in a bend all of them turn round one point.
func rolls(car: Car, name: String) -> void:
	var pivot := func(key): var p = car.sheet.parts[key].pivot; return Vector3(p[0], p[1], p[2])
	for i in 60: car.move(1 / 60.0, 1.0, 0.0)
	var part: Dictionary = car.sheet.parts["wheel-fl"]
	var turned := wheel(car, "wheel-fl").basis
	check(turned.is_equal_approx(Basis(Vector3.RIGHT, -1.0 / part.radius)), name + "after a metre the front of the wheel has gone down by a metre of tread")
	var before := car._spin.duplicate()
	var lock := 0.4
	for i in 15: car.move(1 / 60.0, 2.0, lock)
	var went := func(key): return angle_difference(before[key], car._spin[key]) * -car.sheet.parts[key].radius
	# Left lock: the car goes round a point on its left, on the line of the rear axle.
	var rear: Vector3 = pivot.call("wheel-rl")
	var centre := Vector3(-car.axle / tan(lock), 0, rear.z)
	for key in ["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"]:
		var at: Vector3 = pivot.call(key)
		var flat := Vector3(at.x, 0, at.z) - centre
		# Its own axle, as drawn, points at the middle of the bend.
		var points := wheel(car, key).basis.x.normalized().dot(flat.normalized())
		check(points > 0.9995, name + key + " has its axle on the middle of the bend, %.4f" % points)
		check(absf(went.call(key) - flat.length() * 0.5 * tan(lock) / car.axle) < 0.02, name + key + " goes as far as its own circle, %.2f of %.2f" % [went.call(key), flat.length() * 0.5 * tan(lock) / car.axle])
	check(car.body.parts["steer"][0].basis.is_equal_approx(Basis(car.Cabin.vector(car.sheet.parts.steer.axis).normalized(), Car.rim_angle(lock))), name + "the rim follows")


# The body dives and leans. The wheels stay where the road is.
func stays_down(car: Car, name: String) -> void:
	for i in 30: car.move(1 / 60.0, 20.0, 0.0)
	var low := 0.0
	for i in 40:
		car.move(1 / 60.0, 20.0 - i * 0.14, 0.0)
		low = maxf(low, absf(car.springs.pitch))
		for key in ["wheel-fl", "wheel-rr"]:
			var at: Vector3 = car.Cabin.vector(car.sheet.parts[key].pivot)
			if not (wheel(car, key) * at).is_equal_approx(at):
				check(false, name + key + " has left the road")
				return
	check(low > 0.005, name + "it dives when it brakes, %.4f" % low)
	# The dark under it stays on the road, though the body dives, and reaches under every tyre but not far beyond the car.
	var dark := car.under.custom_aabb
	check(car.under.transform.is_equal_approx(Transform3D()) and dark.has_point(Vector3(0, 0.15, 0)) and dark.has_point(Vector3(0, -0.15, 0)), name + "its shade falls on road and kerb")
	for part in car.sheet.parts.values():
		if part.role == "wheel": check(absf(part.pivot[0]) < dark.end.x and part.pivot[2] > dark.position.z and part.pivot[2] < dark.end.z, name + "a tyre stands outside the shade")
	# A bus takes sky from three metres of road beside it.
	check(maxf(dark.size.x - car.sheet.size[1], dark.size.z - car.sheet.size[0]) < minf(car.sheet.size[2] * 2.2, 6.4) + 0.1, name + "its shade reaches further than it should")


func lamps(car: Car, name: String) -> void:
	var power := func(finish): return car.body.finishes[finish].get_shader_parameter("power")
	for i in 40: car.move(1 / 60.0, 15.0, 0.0)
	for i in 60: car.show_at(1 / 60.0, eye, {})
	check(power.call("drl") > 1.0 and power.call("beam") == 0.0 and not car.lights.beam.visible, name + "by day the daytime lamps")
	var tail: float = power.call("tail")
	for i in 20: car.move(1 / 60.0, 15.0 - 0.05 * i, 0.0)
	car.show_at(1 / 60.0, eye, {})
	check(power.call("tail") > tail * 2.0, name + "it brakes, and shows it")
	for i in 40: car.move(1 / 60.0, 14.0, 0.0)
	for i in 60: car.show_at(1 / 60.0, eye, {"daylight": 0.0})
	check(is_equal_approx(power.call("tail"), tail) and car.lights.beam.visible and power.call("beam") > 1.0, name + "at night the headlamps")
	car.show_at(1 / 60.0, eye, {"daylight": 0.0, "lamps": 2})
	check(not car.lights.beam.visible, name + "switched off")
	var on := 0
	for i in 780:
		car.show_at(0.01, eye, {"turn": 1})
		if car.lights.ticking: on += 1
		check(power.call("turn-fl") == power.call("drl"), name + "the other side does not blink")
	check(on > 400 and on < 450, name + "the indicator is lit for part of each beat, %d" % on)
	car.show_at(1 / 60.0, eye, {"awake": false})
	check(power.call("drl") == 0.0 and power.call("tail") == 0.0, name + "parked it is dark")
	# The cut-off rises to the side of the kerb.
	var image: Image = car.lights.beam.light_projector.get_image()
	var kerb := 1 if car.sheet.id == "model_y" else -1
	check((image.get_pixel(128 + 70 * kerb, 122).r - image.get_pixel(128 - 70 * kerb, 122).r) > 0.2, name + "the lamps do not dazzle the oncoming side")


func seat(car: Car, name: String) -> void:
	for i in 300: car.move(1 / 60.0, 0.0, 0.0)
	var from := Car.Cabin.vector(car.sheet.cabin.eye)
	var ahead := car.view()
	check(ahead.origin.distance_to(from) < 0.03 and -ahead.basis.z.z > 0.0 == false and ahead.basis.z.z > 0.9, name + "the eye sits in its seat and looks ahead")
	var side := -signf(from.x)
	var back := car.view(PI * -side)
	check((back.origin.x - from.x) * side > 0.1, name + "looking back it leans to the middle of the car")
	check(car.cabin != null and car.find_children("seat*", "MeshInstance3D", true, false).size() >= 2, name + "seats")


func glass(car: Car, name: String) -> void:
	var angle := car.glass.state.angle
	var least := INF
	var most := -INF
	for i in 300:
		car.move(1 / 60.0, 10.0, 0.0, 0.8)
		car.show_at(1 / 60.0, eye, {"rain": 0.8, "inside": true})
		least = minf(least, car.glass.state.angle)
		most = maxf(most, car.glass.state.angle)
	var rests := least if car.glass.state.throw > 0.0 else most
	check(absf(rests - car.glass.state.park) < 0.05 and most > least + 1.0, name + "the wipers start by themselves")
	var on := 0
	for row in car.sheet.cabin.rain.wipers:
		for i in 400:
			var way: Vector2 = Vector2.from_angle(car.glass.state.park + car.glass.state.throw * 2.0 * (i % 20) / 19.0) * lerpf(row[2], row[3], i / 20 / 19.0)
			var p: Vector2 = Vector2(row[0], row[1]) + way
			var v := p.y / car.glass.glass.size.z
			if v > -0.08 and v < 1.02 and absf(p.x) < lerpf(car.glass.glass.size.x, car.glass.glass.size.y, clampf(v, 0, 1)) * 1.02: on += 1
	check(on > 390 * car.sheet.cabin.rain.wipers.size(), name + "their blades stay on the glass, %d" % on)
	check(car.glass.panes.all(func(p): return p.visible), name + "water on every pane")
	check(is_equal_approx(car.body.finishes.paint.get_shader_parameter("wet"), 0.8), name + "wet paint")
	for i in 600: car.move(1 / 60.0, 10.0, 0.0, 0.0)
	car.show_at(1 / 60.0, eye, {"rain": 0.8, "inside": true})
	car.show_at(1 / 60.0, eye, {"rain": 0.3, "inside": false})
	car.windows["pane-r"] = 0.4
	car.show_at(0.0, eye, {"rain": 0.6, "inside": true})
	check(car.glass.panes.all(func(p): return p.visible and is_equal_approx(p.material_override.get_shader_parameter("rain"), 0.6)), name + "back inside it rains as it does now")
	check(car.glass._side.any(func(r): return is_equal_approx(r.mat.get_shader_parameter("open"), 0.4)), name + "and the water has gone down with the window")
	car.windows.clear()
	car.body.window("pane-r", 0.0)
	car.show_at(1 / 60.0, eye, {"rain": 0.8, "inside": false})
	check(car.glass.panes.all(func(p): return not p.visible), name + "seen from the street at once without it")
	car.show_at(1 / 60.0, eye, {})
	check(is_equal_approx(car.glass.state.angle, angle) and car.glass.panes.all(func(p): return not p.visible), name + "and rest when it is dry")


func mirrors(car: Car, name: String) -> void:
	var view: Dictionary = car.mirrors.views[0]
	car.show_at(0.0, eye, {"inside": true, "cut": true})
	check(view.pane.material_override == view.glass, name + "from the seat a mirror shows what is behind")
	var behind: Vector3 = -view.camera.global_basis.z
	check(behind.dot(car.global_basis.z) > 0.85, name + "it looks back")
	for i in 120: car.show_at(1 / 60.0, eye, {"inside": true, "reversing": true, "cut": i == 119})
	check((-view.camera.global_basis.z).y < behind.y - 0.1, name + "and down to the kerb in reverse")
	car.show_at(0.0, eye, {"inside": false})
	check(view.pane.material_override == view.plain, name + "from the street it is a mirror like others")


func parts(car: Car, name: String) -> void:
	var door: Node3D = car.body.parts["door-fr"][0]
	car.doors["door-fr"] = 1.0
	car.windows["pane-r"] = 0.5
	car.move(1 / 60.0, 0.0, 0.0)
	car.show_at(1 / 60.0, eye, {})
	var row: Dictionary = car.sheet.parts["door-fr"]
	var hinge := Car.Cabin.vector(row.pivot)
	check((door.transform * hinge).is_equal_approx(hinge) and (door.transform * (hinge + Vector3.BACK)).x > hinge.x + 0.5, name + "the door opens outward on its hinge")
	check(is_equal_approx(car.body.finishes["pane-r"].get_shader_parameter("open"), 0.5), name + "half a window")
	var plates := car._model.get_children().filter(func(n): return String(n.name).begins_with("plate"))
	check(plates.size() == car.sheet.plates.size() and (plates[0].basis.z.z < 0) == car.sheet.plates[0].get("front", false), name + "a plate that faces out")


func copies(car: Car, other: Car, name: String) -> void:
	check(car.body.parts.body[0].mesh == other.body.parts.body[0].mesh, name + "the shape is kept once")
	check(car.body.finishes.paint.get_shader_parameter("pigment") != other.body.finishes.paint.get_shader_parameter("pigment"), name + "each has its own paint")
	check(other.cabin == null and other.lights.beam == null and not other.probe, name + "and only the player's has a cabin")
	other.move(1 / 60.0, 5.0, 0.2)
	other.show_at(1 / 60.0, eye, {"daylight": 0.0, "turn": 2, "rain": 0.5})
	check(other.body.finishes.beam.get_shader_parameter("power") > 1.0, name + "its lamps shine")


# A car may lack anything but its wheels, and be opened again as another one.
func less(folder: String) -> void:
	var whole: Dictionary = Car.sheet_of(folder)
	var kept := FileAccess.get_file_as_string(folder.path_join("sheet.json"))
	var cuts := [["lights", "beam"], ["lights"], ["plates"], ["cabin", "seats"], ["cabin", "openings"], ["cabin", "lines"], ["cabin", "mirrors"], ["cabin", "windscreen"], ["cabin", "rain"], ["cabin", "rain", "wipers"],
		["cabin", "rain", "panes"], ["cabin", "rain", "arc"], ["parts", "steer"], ["finishes", "none"]]
	var one := Car.new()
	root.add_child(one)
	for cut in cuts:
		var sheet: Dictionary = whole.duplicate(true)
		var at := sheet
		for key in cut.slice(0, -1): at = at[key]
		at.erase(cut[-1])
		var out := FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE)
		out.store_string(JSON.stringify(sheet))
		out.close()
		for inside in [true, false]:
			one.open(folder, {"inside": inside, "plate": PlaceholderTexture2D.new(), "plates": inside})
			check(one.wiper_mode == 0 and one._braking == 0.0 and one.windows.is_empty(), "as good as new")
			one.windows["pane-r"] = 0.75
			one.wiper_mode = 5
			one.doors["door-fr"] = 0.5
			for i in 3:
				one.move(1 / 60.0, 5.0, 0.1, 0.6)
				one.show_at(1 / 60.0, eye, {"inside": inside, "rain": 0.6, "daylight": 0.2, "turn": 2})
			if inside: one.view(0.4, 0.1)
			check(inside or one.body.finishes["pane-r"].get_shader_parameter("passes") < 0.1, "without %s: nobody looks into an empty car" % ".".join(cut))
			check(inside or one._model.find_children("plate*", "", true, false).is_empty(), "no plates if none are wanted")
			if inside and one.glass and one.glass._side: check(one.glass._side[0].mat.get_shader_parameter("open") == 0.75, "the water sinks with the window")
	await process_frame
	check(one.find_children("body", "", true, false).size() == 1 and one.find_children("cabin", "", true, false).is_empty() and one.get_child_count() == 3 and one.find_children("under", "", true, false).size() == 1, "opened again, nothing of the last one is left, %s" % [one.get_children()])
	one.free()
	var out := FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE)
	out.store_string(kept)
	out.close()
	var orphans := Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)
	for i in 5: Car.new().free()
	check(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT) == orphans, "one that was never opened leaves nothing")


# Two kinds of car and a rider in a ring road.
func fleet(folder: String) -> void:
	var ring := []
	for i in 65: ring.append_array([40 * sin(TAU * i / 64), 0, 40 * cos(TAU * i / 64)])
	var net := Network.new()
	net.setup({"side": "right", "lanes": [
		{"id": 0, "width": 3.2, "speed": 8.0, "road": 0, "name": "Ring", "kind": "residential", "rank": 3, "who": ["car", "motorcycle"], "next": [1], "clear": 9.0, "swept": 9.0, "enter": false, "leave": false, "points": ring.slice(0, 99)},
		{"id": 1, "width": 3.2, "speed": 8.0, "name": "", "kind": "residential", "junction": 0, "turn": "straight", "from": 0, "phase": -1, "cross": [], "rank": 3, "who": ["car", "motorcycle"], "next": [0], "clear": 9.0, "swept": 9.0, "points": ring.slice(96)}]})
	var models := [{"folder": "res://assets/cars/model_y", "paints": ["#202020", "#e0e0e0"], "share": 2.0}, {"folder": folder, "paints": ["#804020"]}]
	var kinds := Fleet.kinds(models)
	check(kinds.size() == 2 and is_equal_approx(kinds[0].axles, 2.89) and kinds[1].length == 5.0 and kinds[0].share == 2.0, "a kind for each model, by its sheet, %s" % [kinds])
	var traffic := Traffic.new()
	traffic.setup(net, 5)
	var first := traffic.add(kinds[0], 0, 5.0)
	var second := traffic.add(kinds[1], 0, 20.0)
	var rider := traffic.add({"length": 1.9, "width": 0.7, "axles": 1.3}, 0, 35.0)
	var drawn := Fleet.new()
	root.add_child(drawn)
	drawn.setup(traffic, models)
	check(drawn.cars.size() == 2 and not drawn.cars.has(rider.id), "two cars, and the rider is somebody else's")
	eye.position = Vector3(0, 2, 0)
	for i in 240:
		traffic.step(1 / 60.0)
		drawn.show_at(1 / 60.0, eye, {})
	var car: Car = drawn.cars[first.id]
	check(car.transform.is_equal_approx(traffic.pose(first)) and absf(car.speed - first.v) < 0.1, "it stands where the traffic has it")
	check(absf(absf(car.wheel_angle) - atan(car.axle / 40.0)) < 0.02 and signf(car.wheel_angle) == signf(traffic.pose(first).basis.x.dot(traffic.pose(first).origin)), "and its wheels follow the bend, %.3f" % car.wheel_angle)
	# Two pictures for each step, and three steps for each picture.
	var lean := 0.0
	for i in 120:
		if i % 2: traffic.step(1 / 60.0)
		drawn.show_at(1 / 120.0, eye, {})
		check(absf(car.speed - first.v) < 0.15, "its wheels roll as fast at any frame rate, %.2f of %.2f" % [car.speed, first.v])
		lean = maxf(lean, absf(car.springs.roll))
	var before := lean
	lean = 0.0
	for i in 60:
		for k in 3: traffic.step(1 / 60.0)
		drawn.show_at(1 / 20.0, eye, {})
		check(absf(car.speed - first.v) < 0.3, "nor slower, %.2f of %.2f" % [car.speed, first.v])
		lean = maxf(lean, absf(car.springs.roll))
	check(lean < before * 1.3 + 0.002 and before < lean * 1.3 + 0.002, "and it leans no more, %.4f and %.4f" % [before, lean])
	check(car.body.finishes.windscreen.get_shader_parameter("passes") < 0.1, "nobody sees that it is empty")
	eye.position = Vector3(1000, 2, 0)
	drawn.show_at(1 / 60.0, eye, {})
	check(not car.visible, "far away nothing is drawn")
	eye.position = Vector3(0, 2, 0)
	drawn.show_at(1 / 60.0, eye, {})
	check(car.visible and car.wheel_angle == 0.0 and wheel(car, "wheel-fl").basis.x.is_equal_approx(Vector3.RIGHT), "back again, its wheels know no old bend")
	eye.position = Vector3(0, 2, 140)
	drawn.show_at(1 / 60.0, eye, {})
	check(car.visible and car.body.parts.body[0].cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "nor its shadow")
	eye.position = Vector3(0, 2, 0)
	drawn.show_at(1 / 60.0, eye, {})
	check(car.body.node("body", "paint").cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON and car.body.node("body", "windscreen").cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "until one is near, and glass never throws one")
	traffic.remove(second)
	traffic.send_off(first)
	var third := traffic.add(kinds[0], 1, 5.0)
	drawn.show_at(1 / 60.0, eye, {})
	check(drawn.cars.has(third.id) and not drawn.cars.has(second.id) and not car.visible, "one that comes is drawn, one that is gone is not")
	await process_frame
	check(drawn.get_child_count() == 2, "and nothing is left of it")
	drawn.free()


# However a car comes to its place, it moves on from there as if it had always driven.
func motion(folder: String) -> void:
	var drawn := Fleet.new()
	root.add_child(drawn)
	drawn.dress([{"folder": folder}])
	eye.position = Vector3(0, 2, 5)
	var show := func(z: float, v: float, step: float): drawn.show_rows([{"id": 7, "model": 0, "at": Transform3D(Basis(), Vector3(0, 0, z)), "v": v}], step, 1 / 60.0, eye)
	var calm := func(v: float) -> bool:
		var car = drawn.cars[7]
		return absf(car.speed - v) < 0.05 and absf(car.springs.pitch) < 0.001 and car.body.finishes.tail.get_shader_parameter("power") < 1.0
	show.call(0.0, 20.0, 1 / 60.0)
	check(calm.call(20.0), "a new car already drives")
	for i in range(1, 30): show.call(-i / 3.0, 20.0, 1 / 60.0)
	check(calm.call(20.0), "and goes on so")
	show.call(-37.0, 20.0, 1 / 60.0)
	check(calm.call(20.0), "a saved game puts it elsewhere, at %.0f m/s" % drawn.cars[7].speed)
	show.call(300.0 - 260.0, 12.0, 0.0)
	check(calm.call(12.0), "and so does a cut")
	# A save from a moment ago is no farther back than a car drives, so the game says it.
	for i in range(1, 30): show.call(40.0 - 0.2 * i, 12.0, 1 / 60.0)
	drawn.settle()
	show.call(34.6, 12.0, 1 / 60.0)
	check(calm.call(12.0), "a short way back, at %.0f m/s" % drawn.cars[7].speed)
	show.call(40.0, 12.0, 0.0)
	# Really braking still shows, and so does a push of 10 m/s.
	for i in range(1, 30): show.call(40.0 - 0.2 * i + 0.0014 * i * i, 12.0, 1 / 60.0)
	check(drawn.cars[7].springs.pitch < -0.004 and drawn.cars[7].body.finishes.tail.get_shader_parameter("power") > 1.0, "it brakes")
	drawn.dress([{"folder": folder}])
	show.call(0.0, 0.0, 1 / 60.0)
	show.call(-10 / 60.0, 0.0, 1 / 60.0)
	check(absf(drawn.cars[7].speed - 10.0) < 0.01, "a push is no jump")
	# A body that reaches farther back than ahead stands with its middle where the traffic keeps room.
	drawn.dress([{"folder": "res://assets/cars/volvo_s90"}])
	show.call(0.0, 0.0, 0.0)
	var least := INF
	var most := -INF
	for part: MeshInstance3D in drawn.cars[7].find_children("*", "MeshInstance3D", true, false):
		if not String(part.name).contains("_"): continue
		var box: AABB = part.global_transform * part.get_aabb()
		least = minf(least, box.position.z)
		most = maxf(most, box.end.z)
	check(absf(least + most) < 0.02 and most - least > 4.9, "from %.3f to %.3f m" % [least, most])
	drawn.free()


# Somebody sits at the wheel, on the side that the country drives from, and looks where the car goes.
func people() -> void:
	var cast := Fleet.people("res://assets/people")
	check(cast.size() > 5 and Fleet.people(cast[0]) == [cast[0]] and Fleet.people("res://nobody").is_empty(), "%d people on the shelf" % cast.size())
	eye.position = Vector3(0, 2, 5)
	for folder in ["res://assets/cars/volvo_s90", "res://assets/cars/model_y"]:
		var sheet: Dictionary = Car.sheet_of(folder)
		var eyes: Array = sheet.driver if sheet.has("driver") else sheet.cabin.eye
		var glass := "tint" if sheet.finishes.has("tint") else "windscreen"
		var empty := Car.new()
		root.add_child(empty)
		empty.open(folder)
		check(not empty.driver and empty.body.finishes[glass].get_shader_parameter("passes") < 0.1, folder + " is dark without a driver")
		check(empty.body.finishes[glass].get_shader_parameter("ahead") == null, folder + " is dark ahead as well")
		empty.free()
		for kerb in [1, -1]:
			var car := Car.new()
			root.add_child(car)
			car.open(folder, {"driver": cast[0], "kerb": kerb})
			var at := car.driver.position
			check(at.is_equal_approx(Vector3(-absf(eyes[0]) * kerb, eyes[1], eyes[2])), folder + " seats them at %s" % at)
			var size := AABB(Vector3(-sheet.size[1] / 2, 0, -10), Vector3(sheet.size[1], sheet.size[2], 20))
			check(size.encloses(car.driver.transform * car.driver.get_aabb()), folder + " has room for them")
			var chairs := car._model.get_children().filter(func(n): return n is MeshInstance3D and n.material_override == car.driver.material_override and n != car.driver)
			check(chairs.size() == 2 and is_equal_approx(chairs[0].position.x, -chairs[1].position.x), folder + " has two seats in front")
			var pass_: Variant = car.body.finishes[glass].get_shader_parameter("ahead")
			check(car.body.finishes[glass].get_shader_parameter("passes") > 0.1 or pass_ is Vector2 and pass_.y > 0.5 and pass_.x > eyes[2], folder + " lets one see them")
			# Straight on they look ahead between two glances, and into a bend.
			var most := 0.0
			var calm := 0
			for i in 200:
				car.show_at(0.05, eye, {})
				most = maxf(most, absf(car.driver._turned))
				calm += int(car.driver._turned == 0.0)
				check(car.driver._turned * at.x <= 0.0, "a glance goes to the mirror on their own door")
			check(most > 0.4 and most < 0.6 and calm > 150, "they glance, %.2f, %d of 200 still" % [most, calm])
			for turn in [0.3, -0.3]:
				car.wheel_angle = turn
				car._time = 3.0
				car.show_at(0.05, eye, {})
				check(signf(car.driver._turned) == signf(turn), "and into the bend")
			# The same car opened again without them is empty.
			car.open(folder)
			check(not car.driver, folder + " lets them out")
			car.free()
	# A sheet from before there were drivers says nothing of eyes. Such a car stays dark and empty.
	var old := "user://old_car"
	DirAccess.make_dir_recursive_absolute(old)
	var bare: Dictionary = Car.sheet_of("res://assets/cars/volvo_s90")
	bare.erase("driver")
	bare.erase("cabin")
	FileAccess.open(old + "/sheet.json", FileAccess.WRITE).store_string(JSON.stringify(bare))
	FileAccess.open(old + "/body.glb.bin", FileAccess.WRITE).store_buffer(FileAccess.get_file_as_bytes("res://assets/cars/volvo_s90/body.glb.bin"))
	var before := Car.new()
	root.add_child(before)
	before.open(old, {"driver": cast[0]})
	check(not before.driver and before.body.finishes.tint.get_shader_parameter("passes") < 0.1 and before.body.finishes.tint.get_shader_parameter("ahead") == null, "an older sheet is dark and empty")
	before.show_at(0.05, eye, {})
	before.free()
	for file in ["sheet.json", "body.glb.bin"]: DirAccess.remove_absolute(old + "/" + file)
	DirAccess.remove_absolute(old)
	# The same car has the same driver every time, and not all have the same.
	var rows := range(12).map(func(i): return {"id": i, "model": 0, "at": Transform3D(Basis(), Vector3(i * 3, 0, 0)), "v": 0.0})
	var seen := []
	for i in 2:
		var drawn := Fleet.new()
		root.add_child(drawn)
		drawn.drivers = cast
		drawn.dress([{"folder": "res://assets/cars/volvo_s90"}], rows)
		seen.append(range(12).map(func(id): return drawn.cars[id].driver.mesh.get_rid()))
		drawn.free()
	check(seen[0] == seen[1], "the same people")
	var different := {}
	for id in seen[0]: different[id] = true
	var chosen := Fleet.new()
	root.add_child(chosen)
	chosen.drivers = cast
	chosen.dress([{"folder": "res://assets/cars/volvo_s90", "driver": cast[1]}, {"folder": "res://assets/cars/volvo_s90", "driver": ""}], [rows[0], {"id": 1, "model": 1}])
	check(chosen.cars[0].driver.mesh == Car.Seated._seen[cast[1]][0] and not chosen.cars[1].driver, "a place chooses who drives which car, or nobody")
	chosen.free()
	check(different.size() > 3, "%d different ones in twelve cars" % different.size())


# A game that moves its cars by rules of its own.
func own_rules(folder: String) -> void:
	var drawn := Fleet.new()
	root.add_child(drawn)
	var row := func(id, x, z): return {"id": id, "model": id % 2, "at": Transform3D(Basis(), Vector3(x, 0, z)), "v": 12.0, "turn": 0}
	var picture := ImageTexture.create_from_image(Image.create(4, 2, false, Image.FORMAT_RGB8))
	drawn.dress([{"folder": folder, "paints": ["#804020"], "plate": picture}, {"folder": folder, "paints": ["#2040c0"]}], [row.call(0, 0, 0), row.call(1, 5, 0)])
	check(drawn.cars.size() == 2, "both are made at once")
	check(drawn.cars[0].body.finishes.paint.get_shader_parameter("pigment") == Color("#804020") and drawn.cars[1].body.finishes.paint.get_shader_parameter("pigment") == Color("#2040c0"), "each in its colour")
	check(drawn.cars[0]._model.find_children("plate*", "", true, false).size() == 1 and drawn.cars[1]._model.find_children("plate*", "", true, false).is_empty(), "with a number where the place gives one")
	eye.position = Vector3(0, 2, 5)
	for i in 60: drawn.show_rows([row.call(0, 0, -0.2 * i), row.call(1, 5, -0.2 * i)], 1 / 60.0, 1 / 60.0, eye)
	check(absf(drawn.cars[0].speed - 12.0) < 0.01, "wheels roll with the ground")
	var stopped: Dictionary = row.call(0, 0, -11.8)
	stopped.merge({"turn": -1, "slowing": true}, true)
	drawn.show_rows([stopped, row.call(1, 5, 900).merged({"away": true}, true)], 0.0, 0.05, eye)
	var power := func(finish): return drawn.cars[0].body.finishes[finish].get_shader_parameter("power")
	check(power.call("tail") > 2.0 and power.call("turn-fl") > power.call("turn-fr"), "lamps as the row says")
	check(not drawn.cars[1].visible, "away")
	# Whatever lies on the shelf is in the traffic.
	var shelf := Fleet.beside(folder)
	check(shelf[0].folder == folder and shelf[0].paints == Fleet.ORDINARY and shelf[0].share == 1.0, "a car alone, in ordinary colours")
	shelf = Fleet.beside("res://assets/cars/model_y")
	drawn.dress(shelf)
	check(drawn.credits().count("\n") == shelf.size() - 2 and drawn.credits().contains("CC BY"), "and says whom to thank")
	check(drawn.credits(false).contains("\"VW Van\" by jesseroberts, CC BY 4.0, changed") and not drawn.credits(false).contains("/"), "briefly as well")
	check(shelf.size() == Array(DirAccess.get_directories_at("res://assets/cars")).filter(func(n): return Fleet.Car.sheet_of("res://assets/cars/" + n).get("share", 1.0) > 0.0).size() and shelf.all(func(r): return r.paints.size() > 1 and r.share > 0.0), "every shared car joins, %d" % shelf.size())
	# Number plates by tools/vehicles/plates.py: as large as that country has them, and another on each car.
	var two := Image.create(20, 20, false, Image.FORMAT_RGB8)
	two.fill_rect(Rect2i(0, 10, 20, 10), Color.WHITE)
	var there := folder.get_base_dir()
	FileAccess.open(there.path_join("plates.png.bin"), FileAccess.WRITE).store_buffer(two.save_png_to_buffer())
	FileAccess.open(there.path_join("plates.json"), FileAccess.WRITE).store_string('{"size": [0.5, 0.25], "count": 2}')
	drawn.dress([{"folder": folder}.merged(Fleet.plates(there))], range(2).map(func(i): return {"id": i, "model": 0}))
	var shown := range(2).map(func(i): return drawn.cars[i]._model.find_child("plate*", true, false))
	check(shown.all(func(p): return is_equal_approx(p.mesh.size.x, 0.5) and is_equal_approx(p.mesh.size.y, 0.25)), "plates of this country's size")
	var lit := shown.map(func(p): return p.get_child(0).material_override.albedo_texture.get_image().get_pixel(5, 5).r)
	check(lit == [0.0, 1.0], "each its own number %s" % [lit])
	# Many cars and as many numbers, whatever a game calls its cars.
	var many := []
	for i in 12: many.append(ImageTexture.create_from_image(two))
	var named := range(12).map(func(i): return {"id": "car %d" % i, "model": 0, "at": Transform3D(Basis(), Vector3(i * 3, 0, 0)), "v": 0.0})
	drawn.dress([{"folder": folder, "plates": many}, {"folder": folder, "paints": ["#112233"]}], named)
	var worn := {}
	for id in drawn.cars: worn[drawn.cars[id]._model.find_child("plate*", true, false).get_child(0).material_override.albedo_texture] = true
	check(worn.size() == 12, "twelve numbers on twelve cars, not %d" % worn.size())
	# The same id as another model is another car, and its old number is free again.
	named[0].model = 1
	drawn.show_rows(named, 0.0, 0.05, eye)
	check(drawn.cars["car 0"].body.finishes.paint.get_shader_parameter("pigment") == Color("#112233") and drawn.cars.size() == 12 and drawn._plate_of.size() == 11, "another model")
	# One leaves and another comes at once, with no number to spare.
	drawn.dress([{"folder": folder, "plates": many.slice(0, 2)}], [named[1], named[2]].map(func(r): return r.merged({"model": 0}, true)))
	var left: Texture2D = drawn._plate_of["car 1"]
	drawn.show_rows([named[2], named[3]], 0.0, 0.05, eye)
	check(drawn._plate_of["car 3"] == left and drawn._plate_of["car 2"] != left, "the number that is free")
	drawn.queue_free()
	await process_frame
	await motion(folder)


# A third brake lamp, lamps for a whole side and for driving back, a paint with metal in it, and a longer plate in front.
func thirds(folder: String) -> void:
	var sheet: Dictionary = Car.sheet_of(folder)
	sheet.finishes.brake = sheet.finishes.tail
	var lights := Car.Lights.new()
	var book := FakeBody.new()
	book.finishes = sheet.finishes
	lights.setup({}, 1, false)
	lights.back = true
	lights.sync(book, 0.1, true, true, -1, 1.0, 0.0)
	check(book.power.brake > 2.0 and book.power.tail < 1.0 and book.power.reverse > 2.0 and book.power["turn-l"] > 2.0 and book.power["turn-r"] == 0.0, "each lamp for itself, %s" % [book.power])
	lights.free()
	var car := Car.new()
	root.add_child(car)
	var one := ImageTexture.create_from_image(Image.create(4, 2, false, Image.FORMAT_RGB8))
	var two := ImageTexture.create_from_image(Image.create(8, 2, false, Image.FORMAT_RGB8))
	car.open(folder, {"plate": one, "plate_size": Vector2(0.33, 0.165), "front": two, "front_size": Vector2(0.52, 0.11), "paint": {"pigment": "#336699", "metal": 0.6, "flake": 0.4}})
	var ahead := car._model.find_child("plate*", true, false)
	check(ahead.get_child(0).material_override.albedo_texture == two and is_equal_approx(ahead.mesh.size.x, 0.52), "the front plate")
	check(Car.takes_front({"size": [0.52, 0.11]}, Vector2(0.52, 0.11)) and not Car.takes_front({"size": [0.33, 0.165]}, Vector2(0.52, 0.11)) and not Car.takes_front({"size": [0.52, 0.11]}, null), "a long holder behind takes the long plate")
	check(is_equal_approx(car.body.finishes.paint.get_shader_parameter("metal"), 0.6) and car.body.finishes.paint.get_shader_parameter("pigment") == Color("#336699"), "paint with metal in it")
	car.free()


class FakeBody:
	var finishes := {}
	var power := {}
	func light(finish: String, much: float, _colour: Color) -> void: power[finish] = much


# Lamps from before daytime lights: indicators of their own, and nothing lit by day.
func older() -> void:
	var car := Car.new()
	root.add_child(car)
	car.open("res://assets/cars/vw_t1", {"throws": false})
	var power := func(finish): return car.body.finishes[finish].get_shader_parameter("power")
	for i in 60: car.move(1 / 60.0, 15.0, 0.0)
	for i in 30: car.show_at(1 / 60.0, eye, {})
	check(power.call("beam") == 0.0 and power.call("turn-fl") == 0.0 and power.call("turn-rl") == 0.0, "an old car by day shows no lamp")
	car.show_at(1 / 60.0, eye, {"turn": -1})
	check(power.call("turn-fl") > 1.0 and power.call("turn-rl") > 1.0 and power.call("turn-fr") == 0.0, "but it signals")
	car.show_at(1 / 60.0, eye, {"daylight": 0.0})
	check(power.call("beam") > 1.0 and power.call("turn-fl") == 0.0 and power.call("turn-rl") > 0.5, "and at night has headlamps and tail lamps")
	check(["paint", "tint", "turn-rl", "beam"].all(func(f): return car.body.finishes[f].get_shader_parameter("lined") == true), "its inside is dark, behind the lamps as well")
	car.queue_free()


func wipers() -> void:
	# The same strokes at any frame rate.
	var ends := []
	for rate in [30.0, 60.0, 120.0, 144.0]:
		var w := Wipers.new()
		var strokes := 0
		var was := 0.0
		for i in int(600 * rate):
			w.advance(1 / rate, 3, 0.0, 0.0)
			if w.phase < was: strokes += 1
			was = w.phase
		ends.append(strokes)
	check(ends.max() == ends.min() and ends[0] == floori(600.0 / (TAU / 4.15 + 1.4) + 1.4 / (TAU / 4.15 + 1.4)), "intermittent wipers wipe as often at any frame rate, %s" % [ends])
	var w := Wipers.new()
	for i in 20: w.advance(1 / 60.0, 5, 1.0, 0.0)
	check(w.phase > 0.0, "fast")
	for i in 120: w.advance(1 / 60.0, Wipers.OFF, 1.0, 0.0)
	check(w.phase == 0.0, "switched off they finish the stroke")


func rain() -> void:
	var falls := []
	for rate in [30, 120]:
		var r := Rain.new()
		root.add_child(r)
		r.setup(null, 50)
		for i in rate * 10: r.sync(1.0 / rate, Vector3(i * 0.1, 1.6, 0), 0.7)
		check(r.visible and r.custom_aabb.has_point(Vector3((rate * 10 - 1) * 0.1, 1.6, 0)), "it rains round the eye")
		falls.append(r.drops.get_shader_parameter("fallen"))
		# Whoever drives at 12 m/s sees drops come towards them, and a cut of the camera is no wind.
		check(absf(r.drops.get_shader_parameter("going").x - rate * 0.1) < 0.1, "drops slant with the drive")
		r.sync(1.0 / rate, Vector3(5000, 1.6, 0), 0.7)
		check(r.drops.get_shader_parameter("going").length() < 13.0, "a jump is no storm")
		r.sync(1.0 / rate, Vector3.ZERO, 0.0)
		check(not r.visible, "dry")
		for i in rate: r.sync(1.0 / rate, Vector3(5000 + i, 1.6, 0), 0.7)
		r.sync(1.0 / rate, Vector3.ZERO, 0.0)
		r.sync(1.0 / rate, Vector3.ZERO, 0.7)
		check(r.drops.get_shader_parameter("going").length() < 0.1, "a new shower knows nothing of an old drive")
		r.free()
	check(absf(falls[0].y - falls[1].y) < 0.01, "rain falls as fast at any frame rate, %s" % [falls])


func wet() -> void:
	var from := StandardMaterial3D.new()
	from.albedo_color = Color(0.4, 0.3, 0.2)
	from.roughness = 0.7
	from.uv1_triplanar = true
	from.uv1_scale = Vector3.ONE * 0.5
	var roofs := Shelter.new()
	roofs.add(Transform3D(), Vector2(4, 4), 3.0, 1.0)
	var town := Wet.new()
	var road := town.over(from, {"level": true})
	town.shelter(roofs)
	var wall := town.over(from, {"puddles": 0.0})
	check(road.get_shader_parameter("albedo") == from.albedo_color and road.get_shader_parameter("roughness") == from.roughness and road.get_shader_parameter("lies") == 2 and wall.get_shader_parameter("lies") == 1, "the look of the material it was")
	check(road.get_shader_parameter("shelter_count") == 1 and wall.get_shader_parameter("shelter_count") == 1, "both know the roof")
	# Every picture where a standard material may have it.
	var dot := func(colour): var i := Image.create(4, 4, false, Image.FORMAT_RGBA8); i.fill(colour); return ImageTexture.create_from_image(i)
	from.metallic = 0.8
	from.roughness_texture = dot.call(Color(0.25, 1, 1))
	from.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	var steel: ShaderMaterial = town.over(from)
	var arm: Color = steel.get_shader_parameter("texture_arm").get_image().get_pixel(1, 1)
	check(is_equal_approx(steel.get_shader_parameter("metallic"), 0.8) and arm.r == 1.0 and absf(arm.g - 0.25) < 0.01 and arm.b == 1.0, "metal stays metal, and roughness comes from its own channel, %s" % arm)
	from.ao_enabled = true
	from.ao_texture = dot.call(Color(0.5, 0.6, 0.7))
	from.roughness_texture = from.ao_texture
	from.metallic_texture = from.ao_texture
	from.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	from.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
	check(town.over(from).get_shader_parameter("texture_arm") == from.ao_texture, "a scan is read as it is")
	# A picture that is still being made.
	var late := StandardMaterial3D.new()
	late.metallic = 0.3
	late.roughness_texture = NoiseTexture2D.new()
	late.roughness_texture.width = 16
	late.roughness_texture.height = 16
	late.roughness_texture.noise = FastNoiseLite.new()
	var soon := town.over(late)
	for i in 200:
		if late.roughness_texture.get_image(): break
		await create_timer(0.01).timeout
	await process_frame
	check(soon.get_shader_parameter("texture_arm") != null and soon.get_shader_parameter("texture_arm").get_image().get_size() == Vector2i(16, 16), "noise is taken up when it is there")
	var many := []
	for rate in [30, 144]:
		town.step(0.0, 0.0, true)
		for i in rate * 12: town.step(1.0 / rate, 1.0)
		many.append(town.amount)
	check(absf(many[0] - many[1]) < 0.01 and many[0] > 0.5 and many[0] < 0.9, "it soaks as fast at any frame rate, %s" % [many])
	check(is_equal_approx(road.get_shader_parameter("wet"), town.amount) and wall.get_shader_parameter("falling") == 1.0, "every surface")
	var peak := town.amount
	for i in 12 * 60: town.step(1 / 60.0, 0.0)
	check(town.amount > peak * 0.7, "and dries slowly")
	for i in 60 * 1200: town.step(1 / 60.0, 0.0)
	check(town.amount == 0.0 and road.get_shader_parameter("wet") == 0.0 and road.get_shader_parameter("falling") == 0.0, "until it is dry")


func overcast() -> void:
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup()
	var shows := func(): return rig.sky_material.get_shader_parameter("anka_overcast_drawn")
	check(shows.call() != true, "without a picture an overcast sky is a plain grey, not black")
	rig.set_overcast(PlaceholderTexture2D.new(), Vector3.ZERO)
	check(shows.call() == true, "with one it is that picture")
	rig.set_overcast(null, Vector3.ZERO)
	check(shows.call() == false, "and grey again")
	rig.free()
