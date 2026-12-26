extends SceneTree
# How much light matt patches get in the open, and how much should reach them from what can be seen from there. OUT [even].
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const WAYS := {"up": Vector3.UP, "north": Vector3.FORWARD, "east": Vector3.RIGHT, "south": Vector3.BACK, "west": Vector3.LEFT, "down": Vector3.DOWN}
func _initialize() -> void: run.call_deferred()
func raw(target: SubViewport, path: String) -> void:
	var i := target.get_texture().get_image()
	i.convert(Image.FORMAT_RGBAF)
	FileAccess.open(path, FileAccess.WRITE).store_buffer(i.get_data())
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var rig := Rig.new()
	root.add_child(rig)
	var mode := OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else "fast"
	rig.setup({"land": Vector3(0.2, 0.2, 0.2), "even_sky": mode == "even"})
	rig.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	rig.environment.glow_enabled = false
	rig.environment.fog_enabled = false
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	# The ground is there to be seen, of the same colour as `land` says.
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(4000, 4000)
	ground.material_override = StandardMaterial3D.new()
	ground.material_override.albedo_color = Color(0.2, 0.2, 0.2).linear_to_srgb()
	ground.material_override.metallic_specular = 0.0
	root.add_child(ground)
	var target := Capture.attach(root)
	target.size = Vector2i(64, 64)
	target.use_hdr_2d = true
	target.msaa_3d = Viewport.MSAA_DISABLED
	target.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.near = 0.01
	eye.far = 9000.0
	var patch := MeshInstance3D.new()
	patch.mesh = QuadMesh.new()
	patch.mesh.size = Vector2(1, 1)
	patch.material_override = StandardMaterial3D.new()
	patch.material_override.albedo_color = Color(0.5, 0.5, 0.5).linear_to_srgb()
	patch.material_override.metallic_specular = 0.0
	patch.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
	patch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(patch)
	rig.sun.shadow_enabled = false
	var spot := Vector3(0, 3, 0)
	for case in [["cloud", 55.0, 1.0], ["sun", 55.0, 0.0], ["evening", 6.0, 0.0], ["dusk", -3.0, 0.0], ["half", 55.0, 0.5]]:
		var high := deg_to_rad(case[1])
		rig.cover = case[2]
		rig.sun_direction = Vector3(cos(high), sin(high), 0.0)
		rig.update_light()
		rig.update_sky()
		patch.visible = false
		eye.fov = 90
		for i in 14:
			rig.update_light()
			await Capture.draw(self)
		for k in WAYS:
			var way: Vector3 = WAYS[k]
			eye.look_at_from_position(spot, spot + way, Vector3.BACK if absf(way.y) > 0.5 else Vector3.UP)
			for i in 2: await Capture.draw(self)
			raw(target, "%s/%s-see-%s.raw" % [out, case[0], k])
		patch.visible = true
		eye.fov = 20
		for k in WAYS:
			var way: Vector3 = WAYS[k]
			patch.look_at_from_position(spot, spot - way, Vector3.BACK if absf(way.y) > 0.5 else Vector3.UP)
			eye.look_at_from_position(spot + way * 2.0, spot, Vector3.BACK if absf(way.y) > 0.5 else Vector3.UP)
			for i in 2: await Capture.draw(self)
			raw(target, "%s/%s-gets-%s.raw" % [out, case[0], k])
		var sun: Vector3 = rig.sun_light()
		var e: Environment = rig.environment
		print("CASE %s sun %.4f %.4f %.4f sky_light %s contribution %.3f energy %.3f colour %s overcast %s ground %s" % [case[0], sun.x, sun.y, sun.z, rig.sky_light(), e.ambient_light_sky_contribution, e.ambient_light_energy, e.ambient_light_color.srgb_to_linear(), rig.overcast_light, rig.sky_material.get_shader_parameter("anka_ground_radiance")])
	# From one light to quite another: how many pictures until a patch has it.
	eye.fov = 20
	patch.look_at_from_position(spot, spot - Vector3.UP, Vector3.BACK)
	eye.look_at_from_position(spot + Vector3.UP * 2.0, spot, Vector3.BACK)
	for case in [["to cloud", 55.0, 1.0], ["to evening", 6.0, 0.0], ["to noon", 80.0, 0.0]]:
		rig.sun_direction = Vector3(cos(deg_to_rad(case[1])), sin(deg_to_rad(case[1])), 0.0)
		rig.cover = case[2]
		var row := []
		for i in 24:
			rig.update_light()
			rig.update_sky()
			await Capture.draw(self)
			var im := target.get_texture().get_image()
			row.append("%.3f" % (im.get_pixel(32, 32).g * 2.0))
		print("JUMP ", case[0], " ", " ".join(row))
	var took := []
	for i in 60:
		rig.time += 0.03
		rig.update_light()
		rig.update_sky()
		var a := Time.get_ticks_usec()
		await Capture.draw(self)
		target.get_texture().get_image()
		took.append(Time.get_ticks_usec() - a)
	took.sort()
	print("FRAME median %.1f ms, most %.1f" % [took[30] / 1000.0, took[-1] / 1000.0])
	print("LAB DONE")
	quit()
