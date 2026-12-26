extends SceneTree
# 341 cars along a wide road, with and without the coarse copy past 90 m: draws, triangles, time. OUT.
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Parked := preload("res://addons/anka_world/streets/lot_cars.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var sun := DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 400.0
	sun.rotation = Vector3(-0.7, 0.8, 0)
	root.add_child(sun)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(3000, 200)
	root.add_child(ground)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.55, 0.7, 0.9)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color(0.6, 0.7, 0.8)
	root.add_child(world)
	var names := Array(DirAccess.get_directories_at("res://assets/cars")).filter(func(n): return FileAccess.file_exists("res://assets/cars/%s/far.glb.bin" % n)).slice(0, 9)
	var paints := ["#dfe1e2", "#1b1c1e", "#6d7174", "#20304a", "#7a1418"]
	var kinds := []
	for name in names: for p in paints: kinds.append({"folder": "res://assets/cars/" + name, "paint": p})
	var rows := []
	for i in 341: rows.append({"at": Transform3D(Basis(Vector3.UP, PI / 2 if i % 2 else -PI / 2), Vector3(-1100.0 + (i / 2) * 7.0, 0, -11.0 if i % 2 else 11.0)), "model": i * 7 % kinds.size(), "stall": i})
	var target := Capture.attach(root)
	target.size = Vector2i(1280, 720)
	target.msaa_3d = Viewport.MSAA_4X
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 60
	eye.look_at_from_position(Vector3(-400, 1.6, 3), Vector3(-300, 1.0, 1))
	var info := func(type, what): return RenderingServer.viewport_get_render_info(target.get_viewport_rid(), type, what)
	print(names.size(), " models")
	for plain in [INF, 90.0]:
		var cars := Parked.new()
		root.add_child(cars)
		cars.near = 14.0
		cars.reach = 450.0
		cars.plain = plain
		cars.setup(rows, kinds)
		for i in 6: cars.sync(eye.position)
		for i in 3: await Capture.draw(self)
		var a := Time.get_ticks_usec()
		for i in 6: await Capture.draw(self)
		print("plain past %s: seen %d draws %d triangles, shadows %d draws %d triangles, %.1f ms a picture on the processor" % [plain, info.call(0, 2), info.call(0, 1), info.call(1, 2), info.call(1, 1), (Time.get_ticks_usec() - a) / 6000.0])
		target.get_texture().get_image().save_png("%s/%s.png" % [out, "all-far" if plain == INF else "plain"])
		cars.free()
	print("LAB DONE")
	quit()
