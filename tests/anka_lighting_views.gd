extends SceneTree
# Renders the shared lighting addon by itself: plain boxes, a chrome ball and
# generated cloud decks under two data-only regions. No Malibu data, scripts
# or saves. Needs a renderer and any project with res://addons/anka_world.
#   godot --path <project> --script anka_lighting_views.gd -- <empty directory>
const DIR := "res://addons/anka_world/lighting/"
const REGIONS := [
	{
		"name": "coast", "latitude": 34.0, "declination": 0.0,
		"profile": {"atmosphere": {"aerosol_depth": 0.085}, "adaptation": 0.5},
		# Hour, cloud cover, haze, camera yaw in degrees.
		"shots": [[7.0, 0.0, 1.0, -90.0], [13.0, 0.0, 0.0, 90.0], [14.0, 1.0, 0.0, 90.0],
			[17.5, 0.0, 0.0, 90.0], [18.2, 0.0, 0.0, 90.0], [21.0, 0.0, 0.0, 90.0]],
	},
	{
		"name": "north", "latitude": 64.0, "declination": -20.0,
		"profile": {
			"atmosphere": {"aerosol_depth": 0.25, "mie_anisotropy": 0.76},
			"adaptation": 0.3, "sun_gain": 2.4, "cloud_amount": 0.6,
			"moon_direction": Vector3(0.3, 0.6, -0.2),
		},
		"shots": [[10.0, 0.0, 0.0, -40.0], [12.0, 0.0, 0.0, 0.0], [12.0, 1.0, 0.0, 0.0],
			[14.2, 0.0, 0.6, 40.0], [15.0, 0.0, 0.0, 50.0], [20.0, 0.0, 0.0, 160.0]],
	},
]


func _initialize():
	run.call_deferred()


# White where the noise is high on blue, or grey all over. The addon reads
# coverage from whiteness, so any such picture works as a deck.
func deck(seed: int, overcast: bool) -> Texture2D:
	var noise := FastNoiseLite.new()
	noise.seed = seed
	noise.frequency = 0.012
	noise.fractal_octaves = 5
	if not overcast:
		# A deck seen from below: cover, shade and core, repeating both ways.
		noise.frequency = 0.02
		var lumps := noise.get_seamless_image(256, 256)
		var plan := Image.create(256, 256, false, Image.FORMAT_RGB8)
		for y in 256:
			for x in 256:
				var cover := smoothstep(0.5, 0.72, lumps.get_pixel(x, y).r)
				plan.set_pixel(x, y, Color(cover, 1.0 - 0.6 * cover, cover * cover))
		plan.generate_mipmaps()
		return ImageTexture.create_from_image(plan)
	var image := Image.create(512, 128, false, Image.FORMAT_RGB8)
	for y in 128:
		for x in 512:
			# Sample a cylinder so the picture wraps in azimuth.
			var turn := TAU * x / 512.0
			var n := 0.5 + 0.5 * noise.get_noise_3d(cos(turn) * 80.0, y * 1.6, sin(turn) * 80.0)
			image.set_pixel(x, y, Color(0.2, 0.22, 0.25).lerp(Color(0.42, 0.44, 0.47), n))
	return ImageTexture.create_from_image(image)


func box(size: Vector3, at: Vector3, colour: Color, metal := 0.0) -> void:
	var node := MeshInstance3D.new()
	if metal > 0.0:
		var ball := SphereMesh.new()
		ball.radius = size.x
		ball.height = size.x * 2.0
		node.mesh = ball
	else:
		var mesh := BoxMesh.new()
		mesh.size = size
		node.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = colour
	material.metallic = metal
	material.roughness = 0.08 if metal > 0.0 else 0.7
	node.material_override = material
	node.position = at
	root.add_child(node)


func run():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not DirAccess.dir_exists_absolute(args[0]):
		push_error("Use -- <existing output directory>")
		quit(1)
		return
	var Rig = load(DIR + "light_rig.gd")
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(6000, 6000)
	ground.mesh = plane
	var soil := StandardMaterial3D.new()
	soil.albedo_color = Color(0.36, 0.33, 0.28)
	ground.material_override = soil
	root.add_child(ground)
	var paints := [Color(0.85, 0.85, 0.85), Color(0.18, 0.18, 0.18), Color(0.6, 0.12, 0.1), Color(0.1, 0.3, 0.12)]
	for i in 4:
		box(Vector3(1.2, 2.4, 1.2), Vector3(-6.0 - (i % 2) * 2.5, 1.2, -3.0 + i * 2.0), paints[i])
	# Distant blocks show the air between here and there.
	for i in range(4, 40):
		var height := 9.0 + (i % 5) * 4.0
		var turn := i * 2.4
		var reach := 60.0 + i * 42.0
		box(Vector3(14, height, 14), Vector3(cos(turn) * reach, height / 2.0, sin(turn) * reach), paints[i % 4])
	box(Vector3(0.8, 0, 0), Vector3(-5, 0.8, -6), Color.WHITE, 1.0)
	var camera := Camera3D.new()
	camera.far = 6000
	camera.fov = 62
	root.add_child(camera)
	camera.position = Vector3(4, 1.7, 2)
	var world := WorldEnvironment.new()
	root.add_child(world)
	var failed := false
	for region in REGIONS:
		var rig = Rig.new()
		root.add_child(rig)
		rig.setup(region.profile)
		rig.set_clouds(deck(7, false), deck(19, false))
		rig.set_overcast(deck(11, true), Vector3(0.0, 0.0, 0.6366), 0.32)
		rig.sun.shadow_enabled = true
		rig.sun.directional_shadow_max_distance = 140.0
		var env: Environment = rig.environment
		env.fog_enabled = true
		env.fog_density = 0.0009
		env.glow_enabled = true
		world.environment = env
		var table_seen := false
		for shot in region.shots:
			rig.cover = shot[1]
			rig.haze = shot[2]
			camera.rotation = Vector3(deg_to_rad(6.0), deg_to_rad(shot[3]), 0)
			rig.sun_direction = Rig.Atmosphere.sun_direction(region.latitude, shot[0], region.declination)
			rig.time = 40.0
			rig.update_light()
			rig.update_sky()
			for i in 6:
				await RenderingServer.frame_post_draw
			var image := root.get_texture().get_image()
			var name := "%s-%05.2f-c%d-h%d.png" % [region.name, shot[0], int(shot[1] * 10), int(shot[2] * 10)]
			image.save_png(args[0].path_join(name))
			# A frame of one flat colour means a shader failed to compile.
			image.resize(32, 18, Image.INTERPOLATE_LANCZOS)
			var low := 1.0
			var high := 0.0
			for y in 18:
				for x in 32:
					var v := image.get_pixel(x, y).get_luminance()
					low = minf(low, v)
					high = maxf(high, v)
			if high - low < 0.04:
				push_error(name + " is blank")
				failed = true
			if rig.sun_direction.y > 0.03:
				var table: Image = rig.lut.get_texture().get_image()
				table_seen = table_seen or (table.get_size() == Vector2i(192, 48)
						and table.get_pixel(10, 40).get_luminance() > 0.0)
			print(name, " elevation ", snappedf(rad_to_deg(asin(rig.sun_direction.y)), 0.1), " gain ", snappedf(rig.gain, 0.01),
					" sun ", snappedf(rig.sun_energy, 0.01), " day ", snappedf(rig.day, 0.01), " table ", rig.lut_updates)
		if not table_seen:
			push_error(region.name + " sky table was not drawn")
			failed = true
		world.environment = null
		rig.queue_free()
		await process_frame
	print("anka lighting views ", "failed" if failed else "ok")
	quit(1 if failed else 0)
