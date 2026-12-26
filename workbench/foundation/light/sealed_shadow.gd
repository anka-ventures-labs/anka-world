extends SceneTree
# The shadow of a light copy with its corners as in the file, and each place one corner. OUT FOLDER.
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
const Shade := preload("res://addons/anka_world/vehicles/distant_shade.gdshader")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var folder: String = OS.get_cmdline_user_args()[1]
	var sun := DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0
	sun.rotation = Vector3(-0.8, 0.7, 0)
	root.add_child(sun)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(60, 60)
	root.add_child(ground)
	var mesh := Distant.whole(PackedStringArray([folder + "/far.glb.bin"]), JSON.parse_string(FileAccess.get_file_as_string(folder + "/sheet.json")))
	for i in 2:
		var node := MeshInstance3D.new()
		node.mesh = mesh if i == 0 else Distant.sealed(mesh, true)
		node.material_override = ShaderMaterial.new()
		node.material_override.shader = Shade
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		node.position.x = i * 7.0 - 3.5
		root.add_child(node)
		print(mesh.surface_get_array_len(0) if i == 0 else node.mesh.surface_get_array_len(0), " corners")
	var target := Capture.attach(root)
	target.size = Vector2i(1000, 500)
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 28
	eye.look_at_from_position(Vector3(-1, 13, 3), Vector3(-1, 0, -1.5))
	for i in 5: await Capture.draw(self)
	target.get_texture().get_image().save_png(out + "/seal.png")
	print("LAB DONE")
	quit()
