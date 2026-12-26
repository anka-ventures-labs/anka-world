extends SceneTree
const Car = preload("res://addons/anka_world/vehicles/car.gd")


# Project the calibration origin independently of Godot. Check the off-centre
# frustum in viewport pixels before measuring or saving a view.
func alignment(camera: Camera3D, c: Array, w: float, h: float) -> float:
	var v := Vector3(c[0], c[1], c[2])
	var q := Basis(v.normalized(), v.length()) * -Vector3(c[3], c[4], c[5])
	var point := Vector2(q.x, q.y) * exp(float(c[6])) / q.z + Vector2(c[7], c[8])
	point = (point - Vector2(w, h) * 0.5) * (root.size.x / w) + Vector2(root.size) / 2.0
	return camera.unproject_position(Vector3.ZERO).distance_to(point)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or not args[0].is_absolute_path() or DirAccess.make_dir_recursive_absolute(args[0]) != OK:
		push_error("Supply an absolute output directory after --")
		quit(1)
		return
	var destination := args[0]
	var frames := int(args[1]) if args.size() > 1 else 0
	var report := {"frames_per_view": frames, "renderer": RenderingServer.get_current_rendering_method(),
		"gpu": RenderingServer.get_video_adapter_name(), "os": OS.get_name(), "cpu": OS.get_processor_name(),
		"godot": Engine.get_version_info().string, "size": [root.size.x, root.size.y], "views": {}}
	var measured: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recipes/cars/model_y/measured/joint.json"))
	var sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("aeb4bd")
	sky_material.sky_horizon_color = Color("d9e4e8")
	sky_material.ground_horizon_color = Color("bab9b8")
	sky_material.ground_bottom_color = Color("888686")
	sky.sky_material = sky_material
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.92
	env.ambient_light_energy = 1.25
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-57, -65, 0)
	sun.light_energy = 0.38
	sun.shadow_enabled = true
	root.add_child(sun)
	root.msaa_3d = Viewport.MSAA_2X
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(180, 180)
	ground.material_override = StandardMaterial3D.new()
	ground.material_override.albedo_color = Color("716f6d")
	root.add_child(ground)
	var cam := Camera3D.new()
	cam.environment = env
	root.add_child(cam)
	var car := Car.new()
	root.add_child(car)
	car.open("res://assets/cars/model_y", {"inside": true, "pigment": "#8e9096", "probe": false})
	car.put(0.0)
	# Silver overcast front and rear, then red with the running lights on.
	for id in ["103", "104", "101"]:
		if id == "101":
			car.body.finishes.paint.set_shader_parameter("pigment", Color("a62130"))
			car.lights.sync(car.body, 0.0, true, false, 0, 1.0, 0.0)
		var c: Array = measured.cams[id]
		var w: float = measured.size[id][0]
		var h: float = measured.size[id][1]
		var f := exp(float(c[6]))
		var v := Vector3(c[0], c[1], c[2])
		var basis := Basis(v.normalized(), v.length()).transposed() * Basis(Vector3.RIGHT, PI)
		cam.transform = Transform3D(basis, Vector3(c[3], c[4], c[5]))
		var ratio := float(root.size.y) / root.size.x
		# Cameras in joint.json are undistorted pinholes, Y down and Z forward.
		var crop := roundi(root.size.x * h / w)
		if crop > root.size.y or absf(c[9]) > 1e-8:
			push_error("A taller viewport or a lens correction is needed for " + id)
			quit(1)
			return
		cam.set_frustum(w * ratio * 0.1 / f, Vector2(0.5 * w - c[7], c[8] - 0.5 * h) * 0.1 / f, 0.1, 200.0)
		var error := alignment(cam, c, w, h)
		if error > 0.05:
			push_error("Projection differs by %f px" % error)
			quit(1)
			return
		for i in clampi(frames, 4, 12): await RenderingServer.frame_post_draw
		var frame := root.get_texture().get_image()
		var view := {"offset_px": error}
		if frames > 0:
			# Drain queued GPU work at both ends, no file writes during timing.
			var start := Time.get_ticks_usec()
			for i in frames: await RenderingServer.frame_post_draw
			frame = root.get_texture().get_image()
			view.ms_per_frame = (Time.get_ticks_usec() - start) * 0.001 / frames
			view.calls = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
			view.primitives = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		report.views[id] = view
		frame = frame.get_region(Rect2i(0, (root.size.y - crop) >> 1, root.size.x, crop))
		if frame.save_png(destination.path_join(id + ".png")) != OK:
			quit(1)
			return
	var file := FileAccess.open(destination.path_join("results.json"), FileAccess.WRITE)
	if not file:
		quit(1)
		return
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	print(JSON.stringify(report))
	quit()
