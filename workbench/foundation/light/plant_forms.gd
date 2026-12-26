extends SceneTree
# How bright shrubs and crowns are as shares of a level sheet of their own tone, near, middle and far form, by sun and cloud. OUT.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Grove := preload("res://addons/anka_world/planting/grove.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"even_sky": true, "land": Vector3(0.2, 0.2, 0.2), "tonemap_mode": Environment.TONE_MAPPER_LINEAR})
	rig.sun_direction = Vector3(0.4, 0.75, 0.5).normalized()
	rig.cover = 1.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(600, 600)
	ground.material_override = StandardMaterial3D.new()
	ground.material_override.albedo_color = Color(0.2, 0.2, 0.2).linear_to_srgb()
	ground.material_override.metallic_specular = 0.0
	root.add_child(ground)
	var target := Capture.attach(root)
	target.size = Vector2i(640, 360)
	target.use_hdr_2d = true
	target.msaa_3d = Viewport.MSAA_DISABLED
	target.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	for form in [["near", 200.0, 300.0], ["street", 1.0, 200.0], ["far", 0.5, 1.0]]:
		var kind := "street"
		var grove := Grove.new()
		root.add_child(grove)
		grove.open("res://assets/finish/tropical_city/plants", {"near": form[1], "mid": form[2], "band": 0.1, "step": 0.1, "shade": 200.0})
		var rows := PackedFloat32Array()
		var step := 5.0 if kind == "shrub" else 14.0
		for i in 5: rows.append_array(PackedFloat32Array([(i - 2) * step, 0, 0, i * 1.3, 1.0]))
		grove.plant(kind, rows)
		grove.finish()
		# The mean of the leaves in their picture, linear.
		var page: Image = Grove.picture("res://assets/finish/tropical_city/plants/" + String(grove.book.plants[kind].leaf)).get_image()
		if page.is_compressed(): page.decompress()
		var sum := 0.0
		var many := 0.0
		for x in range(0, page.get_width(), 7):
			for y in range(0, page.get_height(), 7):
				var c := page.get_pixel(x, y)
				if c.a < 0.5: continue
				sum += c.srgb_to_linear().get_luminance()
				many += 1.0
		var tone := sum / many
		for case in ["sun", "cloud"]:
			rig.cover = 1.0 if case == "cloud" else 0.0
			rig.sun.shadow_enabled = true
			rig.depth("full")
			var up := 0.0
			var low := 0.0
			var level := 0.0
			for i in 5:
				var at := Vector3((i - 2) * step, 0.5 if kind == "shrub" else 5.0, 0)
				eye.fov = 14 if kind == "shrub" else 22
				eye.look_at_from_position(Vector3(at.x, 1.6, 5 if kind == "shrub" else 12), at)
				var images := []
				for shown in [true, false]:
					grove.visible = shown
					for k in 8 if i == 0 and shown else 3:
						rig.update_light()
						rig.update_sky()
						grove.light(rig.sky_light() + rig.sun_light() * 0.3)
						grove.update(eye.position)
						await Capture.draw(self)
					images.append(target.get_texture().get_image())
				grove.visible = true
				var s := [0.0, 0.0]
				var n := [0, 0]
				for x in range(160, 480, 3):
					for y in range(20, 340, 3):
						var a: Color = images[0].get_pixel(x, y)
						var b: Color = images[1].get_pixel(x, y)
						# Leaves are greener than anything else there.
						if a.g < a.b * 1.25 or absf(a.g - b.g) < 0.002: continue
						s[int(y > 180)] += a.get_luminance()
						n[int(y > 180)] += 1
				up += s[0] / maxi(n[0], 1) / 5.0
				low += s[1] / maxi(n[1], 1) / 5.0
				if i == 0: images[0].save_exr("%s/%s_%s.exr" % [out, form[0], case])
			eye.look_at_from_position(Vector3(100, 5, 100), Vector3(100, 0, 98))
			for k in 3: await Capture.draw(self)
			level = target.get_texture().get_image().get_pixel(320, 180).get_luminance() / 0.2
			print("FORM %s %s: tone %.4f, upper half %.2f, lower half %.2f of a level sheet" % [form[0], case, tone, up / tone / level, low / tone / level])
		grove.free()
	print("LAB DONE")
	quit()
