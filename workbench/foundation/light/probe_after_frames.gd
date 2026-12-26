extends SceneTree
# Three balls (chrome, a coat over dull paint, a sharp dielectric) in a red and white room: from which picture on a ReflectionProbe shows it, left alone, asked every nine frames, and always. OUT.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({})
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	for i in 8:
		var n := MeshInstance3D.new()
		n.mesh = BoxMesh.new()
		n.mesh.size = Vector3(3, 5, 0.2) if i % 2 == 0 else Vector3(3, 2, 0.2)
		n.position = Vector3(sin(i * TAU / 8), 0, cos(i * TAU / 8)) * 7 + Vector3.UP
		n.rotation.y = i * TAU / 8
		n.material_override = StandardMaterial3D.new()
		n.material_override.albedo_color = [Color.RED, Color.WHITE, Color.GREEN, Color.BLACK][i % 4]
		n.material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		root.add_child(n)
	for i in 3:
		var ball := MeshInstance3D.new()
		ball.mesh = SphereMesh.new()
		ball.position = Vector3(i * 1.2 - 1.2, 1, 0)
		ball.layers = 1 << 9
		var mat := ShaderMaterial.new()
		mat.shader = Shader.new()
		mat.shader.code = "shader_type spatial;\nvoid fragment() { ALBEDO = vec3(%s); METALLIC = %s; ROUGHNESS = %s; SPECULAR = 0.5; %s }" % [["0.9", "1.0", "0.04", ""], ["0.02", "0.0", "0.45", "CLEARCOAT = 1.0; CLEARCOAT_ROUGHNESS = 0.03;"], ["0.02", "0.0", "0.04", ""]][i]
		ball.material_override = mat
		root.add_child(ball)
	var target := Capture.attach(root)
	target.size = Vector2i(480, 240)
	var camera := Camera3D.new()
	target.add_child(camera)
	camera.fov = 45
	camera.current = true
	camera.look_at_from_position(Vector3(0, 1.6, 4), Vector3(0, 1, 0))
	rig.sun_direction = Vector3(0.45, 0.62, 0.64).normalized()
	rig.update_light()
	rig.update_sky()
	for i in 4: await Capture.draw(self)
	target.get_texture().get_image().save_png(out + "/none.png")
	# A new probe each, after the old one has gone and its place in the atlas has been taken by nobody. once: left alone. again9: asked for a new picture every nine frames, as a car that drives does.
	for how in ["once", "again9", "always"]:
		var probe := ReflectionProbe.new()
		probe.size = Vector3(5, 4, 4)
		probe.max_distance = 60.0
		probe.position = Vector3(0, 1, 0)
		probe.cull_mask = 0xFFFFF & ~(1 << 9)
		probe.reflection_mask = 1 << 9
		probe.update_mode = ReflectionProbe.UPDATE_ALWAYS if how == "always" else ReflectionProbe.UPDATE_ONCE
		root.add_child(probe)
		# So that nobody sees the last one's picture: every other wall moves.
		for n in root.get_children():
			if n is MeshInstance3D and n.mesh is BoxMesh: n.position.y += 0.4
		for i in range(1, 91):
			if how == "again9" and i % 9 == 0: probe.max_distance = 61.0 if probe.max_distance == 60.0 else 60.0
			await Capture.draw(self)
			if i in [1, 3, 6, 7, 8, 14, 24, 40, 60, 90]: target.get_texture().get_image().save_png("%s/%s-%02d.png" % [out, how, i])
		probe.free()
		for i in 3: await Capture.draw(self)
	print("LAB DONE")
	quit()
