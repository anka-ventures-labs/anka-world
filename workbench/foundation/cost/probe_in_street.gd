extends SceneTree
# What one new picture for paint costs in a street: six cameras for the six faces. In a place. OUT VIEW,....
const Capture := preload("res://addons/anka_world/lab/capture.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var g = load("res://main.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	for i in 3: await process_frame
	var target := Capture.attach(root)
	target.size = Vector2i(256, 256)
	target.mesh_lod_threshold = 6.0
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 90
	var info := func(what): return RenderingServer.viewport_get_render_info(target.get_viewport_rid(), RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, what)
	for v in JSON.parse_string(FileAccess.get_file_as_string("res://data/views.json")):
		if v.id not in args[1].split(","): continue
		g.clock.hour = v.hour
		eye.position = g.vector(v.at)
		g.town.fill(eye.position)
		g.finish.fill(eye.position)
		if g.life:
			g.life.hour(v.hour)
			g.life.fill(eye.position)
		g.light(true)
		if g.life: g.life.show_at(1 / 60.0, eye, {"daylight": g.rig.day, "rain": 0.0})
		if g.ride: g.ride.car.visible = false
		var mirror = g.finish.mirror
		eye.cull_mask = mirror.cull_mask
		eye.position.y = 2.0
		for far in [200.0]:
			eye.far = far
			var draws := 0
			var tris := 0
			var most := 0
			for face in 6:
				eye.basis = [Basis(), Basis(Vector3.UP, PI / 2), Basis(Vector3.UP, PI), Basis(Vector3.UP, -PI / 2), Basis(Vector3.RIGHT, PI / 2), Basis(Vector3.RIGHT, -PI / 2)][face]
				await Capture.draw(self)
				var n: int = info.call(RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
				draws += info.call(RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
				tris += n
				most = maxi(most, n)
				if far == 200.0: target.get_texture().get_image().save_png("%s/%s-%d.png" % [args[0], v.id, face])
			print("%s to %d m: six faces %d draws, %d triangles, the heaviest %d" % [v.id, far, draws, tris, most])
	print("LAB DONE")
	quit()
