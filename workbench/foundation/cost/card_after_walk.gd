extends SceneTree
# Does the card hold what it should after a walk? The same picture as kept, and with every light copy written anew. In a place with a view drive-day. OUT.
const Capture := preload("res://addons/anka_world/lab/capture.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var g = load("res://main.tscn").instantiate()
	root.add_child(g)
	g.set_process(false)
	for i in 3: await process_frame
	var target := Capture.attach(root)
	target.size = Vector2i(640, 360)
	g.remove_child(g.camera)
	target.add_child(g.camera)
	g.camera.current = true
	var v: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/views.json")).filter(func(one): return one.id == "drive-day")[0]
	g.clock.hour = v.hour
	var at: Vector3 = g.vector(v.at)
	var look: Vector3 = g.vector(v.look)
	var way := (look - at).normalized()
	g.town.fill(at)
	g.finish.fill(at)
	g.life.hour(v.hour)
	g.life.fill(at)
	g.light(true)
	var fleet = g.life.fleet
	print("stand ", fleet.standing.size())
	# A walk of 60 m there and back, without drawing it, so that many change their form.
	for i in 120:
		g.camera.look_at_from_position(at + way * (60.0 - absf(60.0 - i)), look + way * 200.0)
		fleet.show_at(1 / 30.0, g.camera, {"daylight": 1.0})
	for how in ["kept", "anew"]:
		if how == "anew":
			fleet.distant._card.clear()
			for folder in fleet.distant.models: fleet.distant._touched[folder] = true
		for i in 4:
			g.light(true)
			fleet.show_at(0.0, g.camera, {"daylight": 1.0})
			await Capture.draw(self)
		target.get_texture().get_image().save_png("%s/%s.png" % [out, how])
	print("LAB DONE")
	quit()
