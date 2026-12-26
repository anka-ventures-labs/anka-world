extends SceneTree
# No plant may light up the picture. Thousands of cards smaller than a pixel, most of them seen from the side, as a hill full of bushes is from the road:
# at the edge of such a card the graphics chip carries on what the corners bring, as far as a hundred times beyond them, and the bloom makes a flash of
# one such pixel. Needs a screen:  godot --path . --script tests/anka_slivers_views.gd [-- FOLDER with other shaders of the same names]
const SHADERS := ["addons/anka_world/vegetation/plant.gdshader", "addons/anka_world/planting/leaf.gdshader"]
var wrong := 0


func _initialize():
	run.call_deferred()


func run():
	var folder := OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args() else ""
	var stage := SubViewport.new()
	stage.size = Vector2i(960, 540)
	stage.msaa_3d = Viewport.MSAA_4X
	stage.use_hdr_2d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var camera := Camera3D.new()
	camera.fov = 40
	camera.far = 900
	stage.add_child(camera)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.7, 2.6, 0)
	stage.add_child(sun)
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_COLOR
	air.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.environment.ambient_light_color = Color.WHITE
	stage.add_child(air)
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var cards := MultiMesh.new()
	cards.transform_format = MultiMesh.TRANSFORM_3D
	cards.use_custom_data = true
	cards.mesh = card(1.0, true)
	cards.instance_count = 60000
	for i in cards.instance_count:
		var away := dice.randf_range(120.0, 600.0)
		var at := Vector3(dice.randf_range(-0.6, 0.6) * away, dice.randf_range(-0.34, 0.34) * away, -away)
		var size := dice.randf_range(0.4, 1.6)
		cards.set_instance_transform(i, Transform3D(Basis(Vector3.UP, dice.randf() * TAU).scaled(Vector3.ONE * size), at))
		cards.set_instance_custom_data(i, Color(dice.randf(), dice.randf(), 1, 1))
	var white := Image.create(4, 4, false, Image.FORMAT_RGBA8)
	white.fill(Color(0.5, 0.5, 0.5))
	var plate := ImageTexture.create_from_image(white)
	for path in SHADERS:
		var look := ShaderMaterial.new()
		var shader := Shader.new()
		shader.code = FileAccess.get_file_as_string(folder.path_join(path.get_file()) if folder else "res://" + path).replace("#include \"../", "#include \"res://addons/anka_world/")
		for near in ["sway", "vegetation", "cover"]:
			shader.code = shader.code.replace("#include \"%s.gdshaderinc\"" % near, "#include \"res://%s/%s.gdshaderinc\"" % [path.get_base_dir(), near])
		look.shader = shader
		look.set_shader_parameter("atlas", plate)
		look.set_shader_parameter("map", plate)
		look.set_shader_parameter("span", Vector2(0, 1e7))
		look.set_shader_parameter("anka_stand_ring", Vector2(1e4, 1.0))
		var shown := MultiMeshInstance3D.new()
		shown.multimesh = cards
		shown.material_override = look
		stage.add_child(shown)
		# A kit has one colour for the whole plant. A grown leaf tells by its colour how much sky it sees.
		var told: bool = path.contains("leaf")
		# First all corners in the open: no pixel of a card with only two of them there may be brighter.
		cards.mesh = card(1.0, told)
		var open := await look_at(stage, INF)
		cards.mesh = card(0.0, told)
		var got := await look_at(stage, open.most * 1.1)
		print("%s: %d pixels with leaves, brightest %.2f, %.2f in the open, %d impossible" % [path.get_file(), got.seen, got.most, open.most, got.odd])
		if got.seen < 20000 or got.odd: wrong += 1
		shown.free()
	print("SLIVERS OK" if wrong == 0 else "SLIVERS FAILED")
	quit(1 if wrong else 0)


func look_at(stage: SubViewport, limit: float) -> Dictionary:
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw
	var picture := stage.get_texture().get_image()
	var told := {"seen": 0, "most": 0.0, "odd": 0}
	for y in picture.get_height():
		for x in picture.get_width():
			var c := picture.get_pixel(x, y)
			var light := maxf(c.r, maxf(c.g, c.b))
			if light != 0.0: told.seen += 1
			if is_nan(light) or light > limit or minf(c.r, minf(c.g, c.b)) < -0.001: told.odd += 1
			if not is_nan(light): told.most = maxf(told.most, light)
	return told


# A card whose foot lies deep in the plant and whose tip is in the open, in every place where the shaders look for it.
func card(foot: float, told: bool) -> ArrayMesh:
	var low := Color(0.2, 0.3, 0, 0).lerp(Color(1, 1, 1, 0), foot)
	var made := []
	made.resize(Mesh.ARRAY_MAX)
	made[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-0.5, 0, 0), Vector3(0.5, 0, 0), Vector3(0.5, 1, 0), Vector3(-0.5, 1, 0)])
	made[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3(-1, 0.1, 0).normalized(), Vector3(1, 0.1, 0).normalized(), Vector3(0.6, 0.8, 0), Vector3(-0.6, 0.8, 0)])
	made[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)])
	made[Mesh.ARRAY_TEX_UV2] = PackedVector2Array([Vector2(0.7, 0.7) * foot, Vector2(0.7, 0.7) * foot, Vector2(0.7, 0.7), Vector2(0.7, 0.7)])
	if told: made[Mesh.ARRAY_COLOR] = PackedColorArray([low, low, Color(1, 1, 1, 0), Color(1, 1, 1, 0)])
	made[Mesh.ARRAY_CUSTOM0] = PackedFloat32Array([0, 0, 0, foot, 0, 0, 0, foot, 1, 0, 0, 1, 1, 0, 0, 1])
	made[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, made, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return mesh
