extends SceneTree
## Run with --resolution 960x600 --script tests/anka_fleet_views.gd -- /absolute/folder.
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
	var views := {"day": 0, "far": 0, "front": night, "brake": stop, "left": stop | LIT.left, "right": stop | LIT.right, "far-left": stop | LIT.left, "far-right": stop | LIT.right, "far-front": night | LIT.left}
	for name in ["toyota_vios", "wrangler_jk", "vinfast_vf7", "vinfast_vfe34_taxi", "model_y", "vinfast_vinbus", "vinfast_evo200"]:
		var car: String = ("res://assets/bikes/" if name == "vinfast_evo200" else "res://assets/cars/") + name
		if not cars.add(car):
			push_error(car)
			quit(1)
			return
		var paint := Color(Distant.Folder.sheet(car).finishes.paint.pigment)
		for view in views:
			var day: bool = views[view] == 0
			var at := Vector3(4.3, 2.65, -7.5) if day else Vector3(1.8, 1.56, -7 if view.ends_with("front") else 7)
			var scale := 2.3 if name == "vinfast_vinbus" else (0.62 if name == "vinfast_evo200" else 1.0)
			camera.look_at_from_position(at * scale, Vector3(0, 0.86 * scale, 0))
			sun.light_energy = 1.6 if day else 0.09
			env.ambient_light_energy = 0.72 if day else 0.11
			env.background_energy_multiplier = 1 if day else 0.07
			cars.begin()
			cars.put(car, Transform3D.IDENTITY, paint, views[view], {}, true, false, not view.begins_with("far"))
			cars.finish()
			for j in 3: await RenderingServer.frame_post_draw
			var path := folder.path_join("%s-%s.png" % [name, view])
			if root.get_texture().get_image().save_png(path) != OK:
				push_error(path)
				quit(1)
				return
	var full := preload("res://addons/anka_world/vehicles/car.gd").new()
	root.add_child(full)
	cars.begin()
	cars.finish()
	full.open("res://assets/cars/vinfast_vf7", {"inside": true, "probe": false})
	full.put(0.)
	camera.look_at_from_position(Vector3(4.3, 2.65, -7.5), Vector3(0, 0.86, 0))
	sun.light_energy = 1.6
	env.ambient_light_energy = 0.75
	env.background_energy_multiplier = 1.0
	for j in 4: await RenderingServer.frame_post_draw
	quit(0 if root.get_texture().get_image().save_png(folder.path_join("vinfast_vf7-close.png")) == OK else 1)
