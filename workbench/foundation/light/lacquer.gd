extends SceneTree
# How much of what stands there does paint mirror, by angle, against chrome in its place and against theory. OUT.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Surroundings := preload("res://addons/anka_world/vehicles/surroundings.gd")
const PaintShader := preload("res://addons/anka_world/dressing/paint.gdshader")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({})
	rig.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	rig.environment.glow_enabled = false
	rig.environment.fog_enabled = false
	rig.environment.adjustment_enabled = false
	rig.environment.background_energy_multiplier = rig.environment.background_energy_multiplier
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	rig.sun_direction = Vector3(0.45, 0.62, 0.64).normalized()
	rig.update_light()
	rig.update_sky()
	print("sky light ", rig.sky_light(), " sun light ", rig.sun_light(), " tone ", rig.environment.tonemap_exposure, " ambient ", rig.environment.ambient_light_energy, " ", rig.environment.ambient_light_source, " reflected ", rig.environment.reflected_light_source)
	rig.sun.visible = false
	var target := Capture.attach(root)
	target.size = Vector2i(256, 128)
	target.use_hdr_2d = true
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 20
	eye.position = Vector3(0, 0, 4)
	var looks := {}
	var chrome := StandardMaterial3D.new()
	chrome.metallic = 1.0
	chrome.roughness = 0.0
	chrome.albedo_color = Color.WHITE
	looks.chrome = chrome
	for row in [["black", Color.BLACK, 0.0], ["blue", Color("#1b2b66"), 0.35]]:
		var paint := ShaderMaterial.new()
		paint.shader = PaintShader
		paint.set_shader_parameter("pigment", row[1])
		paint.set_shader_parameter("metal", row[2])
		paint.set_shader_parameter("flake", 0.0)
		paint.set_shader_parameter("rough", 0.42)
		looks[row[0]] = paint
	var patches := {}
	for k in looks:
		var node := MeshInstance3D.new()
		node.mesh = QuadMesh.new()
		node.mesh.size = Vector2(0.4, 0.4)
		node.position.x = [-0.5, 0.0, 0.5][looks.keys().find(k)]
		node.material_override = looks[k]
		node.layers = Surroundings.LAYER
		root.add_child(node)
		patches[k] = node
	# A street: dark ground and a white wall behind the eye, far enough off.
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(300, 300)
	ground.position.y = -1.0
	ground.material_override = StandardMaterial3D.new()
	ground.material_override.albedo_color = Color(0.35, 0.35, 0.35)
	root.add_child(ground)
	var probe: ReflectionProbe
	for how in ["sky", "probe"]:
		if how == "probe":
			probe = Surroundings.new()
			root.add_child(probe)
			probe.share(22.0, 200.0, 1.2)
			probe.about(Vector3(0, 0.3, 0), 1.0, true)
			for i in 30: await Capture.draw(self)
		for tilt in [0, 20, 40, 55, 65, 72, 78, 83]:
			for k in patches: patches[k].rotation.x = -deg_to_rad(tilt)
			for i in 3: await Capture.draw(self)
			var image := target.get_texture().get_image()
			image.convert(Image.FORMAT_RGBAF)
			var read := func(x: float) -> Color:
				var p := eye.unproject_position(Vector3(x, 0, 0))
				return image.get_pixel(int(p.x), int(p.y))
			var c: Color = read.call(-0.5)
			var b: Color = read.call(0.0)
			var u: Color = read.call(0.5)
			var f := 0.04 + 0.96 * pow(1.0 - cos(deg_to_rad(tilt)), 5.0)
			print("%s tilt %2d: chrome %.3f  black %.4f = %.3f of it, a lacquer has %.3f   blue %.4f %.4f %.4f" % [how, tilt, c.g, b.g, b.g / maxf(c.g, 1e-4), f, u.r, u.g, u.b])
	eye.rotation.x = 0.6
	await Capture.draw(self)
	await Capture.draw(self)
	var im := target.get_texture().get_image()
	im.convert(Image.FORMAT_RGBAF)
	print("sky seen straight at 34 degrees up: ", im.get_pixel(128, 20))
	print("LAB DONE")
	quit()
