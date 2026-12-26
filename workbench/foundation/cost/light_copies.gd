extends SceneTree
# 300 light copies in view, and what a picture of them costs all threads, with and without the dark under them. OUT. Linux.
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
func _initialize() -> void: run.call_deferred()
func ticks() -> int:
	var row := FileAccess.open("/proc/self/stat", FileAccess.READ).get_line().get_slice(") ", 1).split(" ")
	return row[11].to_int() + row[12].to_int()
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.7, 0.72, 0.75)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color.WHITE
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.6, 0)
	root.add_child(sun)
	var road := MeshInstance3D.new()
	road.mesh = PlaneMesh.new()
	road.mesh.size = Vector2(400, 400)
	road.material_override = StandardMaterial3D.new()
	road.material_override.albedo_color = Color(0.45, 0.45, 0.45)
	root.add_child(road)
	var target := Capture.attach(root)
	target.size = Vector2i(1280, 720)
	target.msaa_3d = Viewport.MSAA_4X
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 65
	var far := Distant.new()
	root.add_child(far)
	var folders := ["vinfast_vf3", "vinfast_vf5", "vinfast_vf7", "vinfast_vf8", "toyota_vios"].map(func(n): return "res://assets/cars/" + n)
	for f in folders: far.add(f)
	far.begin()
	var n := 0
	for i in 25:
		for k in 12:
			var x := (k - 5.5) * 3.0 * (1.0 if i > 4 else 1.0)
			far.put(folders[(i * 7 + k * 3) % 5], Transform3D(Basis(Vector3.UP, 0.0), Vector3(x, 0, -4.0 - i * 2.9 * 1.9)), Color.from_hsv(k / 12.0, 0.4, 0.6), 0, {}, false)
			n += 1
	far.finish()
	var foot = far.get("_foot")
	print("vehicles ", n)
	for spot in [["walker", Vector3(1.5, 1.65, 3.0), Vector3(0, 0.6, -20)], ["over", Vector3(0, 12, 12), Vector3(0, 0, -30)], ["sky", Vector3(0, 2, 12), Vector3(0, 60, 40)]]:
		eye.look_at_from_position(spot[1], spot[2])
		for pass_ in ["on", "off"]:
			if foot: foot.visible = pass_ == "on"
			elif pass_ == "off": continue
			for i in 4: await Capture.draw(self)
			var a := ticks()
			for i in 16: await Capture.draw(self)
			print("COST %s %s %.0f ms, %d draws" % [spot[0], pass_, (ticks() - a) * 10.0 / 16.0, RenderingServer.viewport_get_render_info(target.get_viewport_rid(), RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)])
			target.get_texture().get_image().save_png("%s/%s_%s.png" % [args[0], spot[0], pass_])
	quit()
