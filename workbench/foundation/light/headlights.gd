extends SceneTree
# A car with its lamps on before a wall by night, with and without light from the screen, and with the eye turned a little. OUT.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"distance": 1.0, "even_sky": true, "twilight": 2})
	rig.environment.glow_enabled = true
	rig.sun_direction = Vector3(0.3, -0.5, 0.2).normalized()
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	for b in [[Vector3(0, -0.5, 0), Vector3(200, 1, 200), Color(0.35, 0.35, 0.35)], [Vector3(0, 3, -9), Vector3(30, 6, 1), Color(0.8, 0.78, 0.72)], [Vector3(-6, 3, -3), Vector3(1, 6, 12), Color(0.75, 0.4, 0.3)], [Vector3(3.2, 0.5, -6), Vector3(1, 1, 1), Color(0.5, 0.5, 0.5)]]:
		var node := MeshInstance3D.new()
		node.mesh = BoxMesh.new()
		node.mesh.size = b[1]
		node.position = b[0]
		node.material_override = StandardMaterial3D.new()
		node.material_override.albedo_color = b[2]
		root.add_child(node)
	var car := Car.new()
	root.add_child(car)
	car.open("res://assets/cars/vinfast_vf9", {"probe": false})
	var target := Capture.attach(root)
	target.size = Vector2i(960, 540)
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 62
	for k in 12:
		rig.update_light()
		rig.update_sky()
		car.show_at(1 / 60.0, eye, {"daylight": 0.0, "lamps": 1}) if car.has_method("show_at") else car.sync(1 / 60.0, eye, {"daylight": 0.0, "lamps": 1})
		await Capture.draw(self)
	for depth in ["none", "full"]:
		rig.depth(depth)
		for spot in [["behind", Vector3(3, 2.2, 7), Vector3(0, 0.8, -5)], ["before", Vector3(4.5, 1.6, -7.5), Vector3(0, 0.8, -1)]]:
			for turn in [0, 2, 4]:
				eye.look_at_from_position(spot[1], spot[2])
				eye.rotate_y(deg_to_rad(-turn))
				for k in 4: await Capture.draw(self)
				var im := target.get_texture().get_image()
				im.convert(Image.FORMAT_RGB8)
				im.save_png("%s/%s_%s_%d.png" % [out, spot[0], depth, turn])
	print("LAB DONE")
	quit()
