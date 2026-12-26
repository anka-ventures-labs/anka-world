extends SceneTree
# Trees and a bush of the tropical pack in the open and beside a wall, by sun, closed sky and night. OUT DEPTH (full, middle, light, none).
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Grove := preload("res://addons/anka_world/planting/grove.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"distance": 1.0, "even_sky": true, "overcast_gain": 2.1, "twilight": 2})
	rig.sun.shadow_enabled = true
	if rig.has_method("depth"): rig.depth(args[1])
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(400, 400)
	ground.material_override = StandardMaterial3D.new()
	ground.material_override.albedo_color = Color(0.3, 0.3, 0.29)
	root.add_child(ground)
	var wall := MeshInstance3D.new()
	wall.mesh = BoxMesh.new()
	wall.mesh.size = Vector3(60, 9, 1)
	wall.position = Vector3(0, 4.5, -9)
	wall.material_override = StandardMaterial3D.new()
	wall.material_override.albedo_color = Color(0.75, 0.73, 0.68)
	root.add_child(wall)
	var grove := Grove.new()
	root.add_child(grove)
	grove.open("res://assets/finish/tropical_city/plants", {"near": 60.0, "mid": 120.0, "shade": 80.0})
	var rows := {"avenue": [[-7, -4]], "street": [[0, -4]], "tiered": [[7, -4]], "shrub": [[-3.4, 0.4], [-2.2, 0.2], [2.4, 0.5], [3.5, 0.2]]}
	for kind in rows:
		var all := PackedFloat32Array()
		for at in rows[kind]: all.append_array(PackedFloat32Array([at[0], 0.0, at[1], at[0], 1.0] + (range(Grove.STRIDE - 5).map(func(_i): return 0.0))))
		grove.plant(kind, all)
	grove.finish()
	var target := Capture.attach(root)
	target.size = Vector2i(960, 540)
	target.msaa_3d = Viewport.MSAA_2X
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 55
	eye.look_at_from_position(Vector3(1, 1.6, 10), Vector3(0, 3.4, -4))
	for case in [["sun", 48.0, 0.0], ["cloud", 48.0, 1.0]]:
		rig.sun_direction = Vector3(cos(deg_to_rad(case[1])) * 0.55, sin(deg_to_rad(case[1])), cos(deg_to_rad(case[1])) * 0.83).normalized()
		rig.cover = case[2]
		for i in 12:
			rig.toward = -eye.global_basis.z
			rig.update_light()
			rig.update_sky()
			grove.light(rig.sky_light() + rig.sun_light() * 0.3)
			grove.update(eye.position)
			await Capture.draw(self)
		var im := target.get_texture().get_image()
		im.convert(Image.FORMAT_RGB8)
		im.save_png("%s/%s.png" % [args[0], case[0]])
		print("DONE ", case[0])
	print("LAB DONE")
	quit()
