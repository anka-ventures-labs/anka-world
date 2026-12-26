extends SceneTree
## Magnify the two distance meshes from the same eye. See tools/vehicles/README.md.
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
const LIT := Distant.LIT


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	if DirAccess.make_dir_recursive_absolute(folder) != OK:
		push_error(folder)
		quit(1)
		return
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.fov = 23
	var env := Environment.new()
	camera.environment = env
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = ProceduralSkyMaterial.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("c0cce2")
	var sun := DirectionalLight3D.new()
	root.add_child(sun)
	sun.shadow_enabled = true
	sun.rotation_degrees = Vector3(-39, -31, 0)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(150, 150)
	ground.material_override = StandardMaterial3D.new()
	ground.material_override.albedo_color = Color("696765")
	root.add_child(ground)
	var cars := Distant.new()
	root.add_child(cars)
	var night: int = LIT.on | LIT.beam
	var stop: int = night | LIT.slow
	var views := {"day": 0, "plain": 0, "front": night, "brake": stop, "left": stop | LIT.left, "right": stop | LIT.right}
	for name in DirAccess.get_directories_at("res://assets/cars"):
		var car := "res://assets/cars/" + name
		if not cars.add(car):
			push_error(car)
			quit(1)
			return
		var paint := Color(cars.models[car].sheet.finishes.paint.pigment)
		for view in views:
			var day: bool = views[view] == 0
			var at := Vector3(4.3, 2.65, -7.5) if day else Vector3(1.8, 1.56, -7 if view == "front" else 7)
			camera.look_at_from_position(at, Vector3(0, 0.86, 0))
			sun.light_energy = 1.6 if day else 0.09
			env.ambient_light_energy = 0.72 if day else 0.11
			env.background_energy_multiplier = 1 if day else 0.07
			cars.begin()
			cars.put(car, Transform3D.IDENTITY, paint, views[view], Distant.PLAIN if view == "plain" else Distant.FINE)
			cars.finish()
			for j in 3: await RenderingServer.frame_post_draw
			var path := folder.path_join("%s-%s.png" % [name, view])
			if root.get_texture().get_image().save_png(path) != OK:
				push_error(path)
				quit(1)
				return
	quit()
