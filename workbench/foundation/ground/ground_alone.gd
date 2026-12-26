extends SceneTree
# The ground of a place alone through its fixed views, quick to draw. In a place. OUT VIEW,... [--move FRAMES METRES] for moved.py.
func _initialize(): run.call_deferred()
func run():
	var a := OS.get_cmdline_user_args()
	var g = load("res://main.tscn").instantiate()
	g.saves = OS.get_cache_dir() + "/none/x"
	OS.set_environment("LAB", "1")
	root.add_child(g)
	g.set_process(false)
	await process_frame
	for n in [g.life, g.ride, g.drops]:
		if n: n.visible = false
	for c in g.finish.get_children():
		if c is Node3D and not a.has("--all"): c.visible = false
	var Capture = load("res://addons/anka_world/lab/capture.gd")
	var target = Capture.attach(root)
	g.camera.get_parent().remove_child(g.camera)
	target.add_child(g.camera)
	g.camera.current = true
	if a.has("--plain"):
		for m in g.finish.paving.materials():
			var none := []
			for i in 16: none.append(Vector4.ZERO)
			m.set_shader_parameter("grain", none)
	if a.has("--big"): target.size = Vector2i(2560, 1440)
	for v in JSON.parse_string(FileAccess.get_file_as_string("res://data/views.json")):
		if not v.id in a[1].split(","): continue
		g.clock.hour = v.hour
		var at = g.vector(v.at); var look = g.vector(v.look)
		g.camera.look_at_from_position(at, look)
		g.town.fill(at); g.finish.fill(at)
		var n := int(a[a.find("--move") + 1]) if a.has("--move") else 1
		var step := float(a[a.find("--move") + 2]) if a.has("--move") else 0.0
		for i in 5:
			g.light(true)
			await Capture.draw(self)
		for i in n:
			g.camera.position = at + (look - at).normalized() * step * i
			await Capture.draw(self)
			var im = target.get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			im.save_png("%s/%s%s.png" % [a[0], v.id, "-%02d" % i if n > 1 else ""])
	print("LAB DONE")
	quit()
