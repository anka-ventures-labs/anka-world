extends SceneTree
# A kerb 0.12 m high with cars on it, beside it and along it, whole ones and light copies, a leg, a wall. OUT [taa,small,fsr,none,wet,hill]: with a second word closed sky alone, with `hill` a slope, a deck and a mirror too.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
func _initialize() -> void: run.call_deferred()
func block(size: Vector3, at: Vector3, tone: float, turn := Vector3.ZERO) -> MeshInstance3D:
	var out := MeshInstance3D.new()
	out.mesh = BoxMesh.new()
	out.mesh.size = size
	out.position = at
	out.rotation = turn
	out.material_override = StandardMaterial3D.new()
	out.material_override.albedo_color = Color(tone, tone, tone).linear_to_srgb()
	out.material_override.roughness = 1.0
	out.material_override.metallic_specular = 0.0
	root.add_child(out)
	return out
# Four wheels on what lies there, by the plane of the kerb: x > 2 is pavement.
func level(x: float) -> float: return 0.12 if x > 2.0 else 0.0
func stand(x: float, z: float, yaw: float) -> Transform3D:
	var flat := Transform3D(Basis(Vector3.UP, yaw), Vector3(x, 0, z))
	var y := []
	for c in [Vector3(-0.8, 0, -1.42), Vector3(0.8, 0, -1.42), Vector3(-0.8, 0, 1.42), Vector3(0.8, 0, 1.42)]: y.append(level((flat * c).x))
	var ahead: Vector3 = -flat.basis.z * 2.84 + Vector3.UP * (y[0] + y[1] - y[2] - y[3]) * 0.5
	var right: Vector3 = flat.basis.x * 1.6 + Vector3.UP * (y[1] + y[3] - y[0] - y[2]) * 0.5
	return Transform3D(Basis.looking_at(ahead, right.cross(ahead)), Vector3(x, (y[0] + y[1] + y[2] + y[3]) * 0.25, z))
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"even_sky": true, "land": Vector3(0.12, 0.12, 0.12), "twilight": 2, "bounce_energy": Vector2(0.14, 0.2)})
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 60.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	block(Vector3(202, 1, 200), Vector3(-99, -0.5, 0), 0.10)
	block(Vector3(60, 1, 200), Vector3(32, -0.38, 0), 0.24)
	block(Vector3(0.3, 3, 14), Vector3(7.6, 1.5, 6), 0.5)
	# A leg, of cloth, and a post.
	for i in 2:
		block(Vector3(0.13, 0.9, 0.16), Vector3(-0.32, 0.5, 4.0 + i * 0.3), 0.3)
		block(Vector3(0.28, 0.08, 0.10), Vector3(-0.36, 0.04, 4.0 + i * 0.3), 0.05)
	var lamps := []
	for z in [-9.0, 9.0]:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(2.5, 7.0, z)
		lamp.omni_range = 22.0
		lamp.light_energy = 1.6
		lamp.light_color = Color(1.0, 0.8, 0.55)
		root.add_child(lamp)
		lamps.append(lamp)
	var target := Capture.attach(root)
	target.size = Vector2i(960, 540)
	target.msaa_3d = Viewport.MSAA_4X
	if args.size() > 1:
		if "taa" in args[1]: target.use_taa = true
		if "small" in args[1]: target.scaling_3d_scale = 0.66
		if "fsr" in args[1]: target.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
		if "none" in args[1]: target.msaa_3d = Viewport.MSAA_DISABLED
		if "wet" in args[1]:
			world.environment.ssr_enabled = true
			for node in root.find_children("*", "MeshInstance3D", true, false): if node.material_override is StandardMaterial3D and node.mesh.size.y == 1:
				node.material_override.roughness = 0.08
				node.material_override.metallic_specular = 0.5
			var glass := block(Vector3(2.0, 1.0, 0.02), Vector3(3.2, 1.0, 5.5), 0.5)
			glass.material_override.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			glass.material_override.albedo_color.a = 0.25
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 60
	var far := Distant.new()
	root.add_child(far)
	var cars := []
	# half on the pavement, along the kerb on the road, bumper to bumper with it, across the kerb, against the wall
	for row in [["vinfast_vf9", stand(2.1, 0.0, 0.0), false], ["vinfast_vf7", stand(2.1, -5.0, 0.0), true], ["vinfast_vf7", stand(0.9, 5.4, 0.0), true], ["model_y", stand(3.2, 11.0, PI / 2), true], ["vinfast_vf9", Transform3D(Basis(Vector3.UP, PI / 2 + 0.25), Vector3(0.05, 0, -12.5)), true], ["vinfast_vf9", Transform3D(Basis(Vector3.UP, PI / 2 + 0.3), Vector3(0.75, 0, -19.0)), true], ["vinfast_vf3", stand(6.4, 4.0, 0.0), true]]:
		var folder: String = "res://assets/cars/" + row[0]
		if row[2]:
			far.add(folder)
			far.begin()
			cars.append([folder, row[1]])
			continue
		var car := Car.new()
		root.add_child(car)
		car.open(folder, {"probe": false})
		car.put(0.0)
		car.transform = row[1]
	for bike in ["honda_vision"]:
		far.add("res://assets/bikes/" + bike)
		cars.append(["res://assets/bikes/" + bike, stand(4.6, 1.5, 0.4)])
	far.begin()
	for one in cars: far.put(one[0], one[1], Color("#b02020"))
	far.finish()
	for case in (["cloud"] if args.size() > 1 else ["cloud", "sun", "night"]):
		for lamp in lamps: lamp.visible = case == "night"
		rig.cover = 1.0 if case == "cloud" else 0.0
		var high := deg_to_rad(-20.0 if case == "night" else 48.0)
		rig.sun_direction = Vector3(-cos(high) * 0.9, sin(high), cos(high) * 0.436).normalized()
		rig.depth("full" if case != "night" else "light")
		var spots := [["behind", Vector3(3.8, 1.7, 9.0), Vector3(2.4, 0.3, 1.0)], ["street", Vector3(-4.5, 1.6, 4.5), Vector3(2.0, 0.3, 0.0)]]
		if case == "cloud": spots += [["low", Vector3(2.9, 0.18, 3.6), Vector3(2.0, 0.25, 0.0)], ["under", Vector3(2.4, 0.2, 0.3), Vector3(1.6, 0.05, -3.0)], ["foot", Vector3(-0.9, 1.0, 4.6), Vector3(0.5, 0.1, 3.0)], ["wall", Vector3(5.0, 1.6, 7.4), Vector3(7.0, 0.2, 4.0)], ["tail", Vector3(5.2, 1.5, -9.2), Vector3(1.6, 0.4, -12.4)], ["bumper", Vector3(-1.4, 1.5, -1.2), Vector3(1.6, 0.15, -2.6)], ["leg", Vector3(-1.1, 0.9, 5.1), Vector3(0.2, 0.15, 4.0)]]
		for spot in spots:
			eye.look_at_from_position(spot[1], spot[2])
			for i in 12 if spot == spots[0] else 4:
				rig.update_light()
				rig.update_sky()
				await Capture.draw(self)
			target.get_texture().get_image().save_png("%s/%s_%s.png" % [args[0], case, spot[0]])
	if args.size() > 1 and "hill" in args[1]:
		var tilt := Basis(Vector3.RIGHT, 0.17)
		block(Vector3(8, 1, 30), Vector3(-24, 0, 0) - tilt.y * 0.5, 0.2, Vector3(0.17, 0, 0))
		block(Vector3(12, 0.4, 40), Vector3(-40, 5.0, 0), 0.2)
		var up := Car.new()
		root.add_child(up)
		up.open("res://assets/cars/vinfast_vf7", {"probe": false, "mirrors": true})
		up.put(0.0)
		up.transform = Transform3D(tilt, Vector3(-24, 0, 0))
		for one in ["vf5", "vf3"]: far.add("res://assets/cars/vinfast_" + one)
		far.put("res://assets/cars/vinfast_vf5", Transform3D(tilt.rotated(tilt.y, 0.5), Vector3(-24, 0, 0) + tilt.z * 8.0), Color.WHITE)
		far.put("res://assets/cars/vinfast_vf3", Transform3D(Basis(), Vector3(-39, 5.2, 0)), Color.WHITE)
		far.put("res://assets/cars/vinfast_vf3", Transform3D(Basis(), Vector3(-37, 0.0, 5)), Color.YELLOW)
		far.finish()
		var glass := SubViewport.new()
		glass.size = Vector2i(320, 180)
		glass.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(glass)
		var back := Camera3D.new()
		glass.add_child(back)
		back.keep_aspect = Camera3D.KEEP_WIDTH
		back.set_frustum(0.06, Vector2(0.01, -0.012), 0.05, 200.0)
		back.look_at_from_position(Vector3(3.4, 1.2, -9.5), Vector3(3.0, 0.4, 3.0))
		for spot in [["hill", Vector3(-19.5, 2.6, 6), Vector3(-24, 0.5, 1)], ["bridge", Vector3(-33, 7.5, 9), Vector3(-39, 4.0, 1)]]:
			eye.look_at_from_position(spot[1], spot[2])
			for light in ["cloud", "sun"]:
				rig.cover = 1.0 if light == "cloud" else 0.0
				rig.sun_direction = Vector3(-0.6, 0.74, 0.29).normalized()
				rig.depth("full")
				for i in 10:
					rig.update_light()
					rig.update_sky()
					await Capture.draw(self)
				target.get_texture().get_image().save_png("%s/%s_%s.png" % [args[0], light, spot[0]])
		glass.get_texture().get_image().save_png("%s/mirror.png" % args[0])
	print("LAB DONE")
	quit()
