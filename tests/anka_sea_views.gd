extends SceneTree
# The sea past the edge of its survey, on a real renderer: godot --path . --audio-driver Dummy --script tests/anka_sea_views.gd [-- SHADER] [-- --keep]
# A survey that ends in the middle of a rock once left a strip without water, five kilometres long. Seen from above, over an empty world: where nothing is drawn there is no sea.
const Sea := preload("res://addons/anka_world/water/sea.gd")
const SIDE := 512
const WIDE := 4096.0      # metres in the picture
const FRAME := Rect2(-1024, -1024, 2048, 2048)


func _initialize(): run.call_deferred()


func run() -> void:
	var stage := SubViewport.new()
	stage.size = Vector2i(SIDE, SIDE)
	stage.transparent_bg = true
	stage.own_world_3d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = WIDE
	camera.position = Vector3(0, 500, 0)
	camera.rotation.x = -PI / 2
	stage.add_child(camera)
	# A rock 100 m high on the western edge, a low beach along the southern one, a bank 40 m under water in the east.
	var bed := Image.create(129, 129, false, Image.FORMAT_RF)
	for j in 129:
		for i in 129:
			var y := -12.0
			if i < 12 and absi(j - 40) < 10: y = 100.0
			elif j > 120: y = 4.0
			elif i > 110: y = -40.0
			bed.set_pixel(i, j, Color(y, 0, 0))
	var sea := Sea.new()
	stage.add_child(sea)
	sea.setup(0.0, ImageTexture.create_from_image(bed), FRAME)
	sea.blow(6.0, Vector2(1, 0.3))
	sea.show_at(0.1, Vector3.ZERO)
	var other := Array(OS.get_cmdline_user_args()).filter(func(said): return not said.begins_with("--"))
	if other:
		var old := Shader.new()
		old.code = FileAccess.get_file_as_string(other[0]).replace("#include \"", "#include \"res://addons/anka_world/water/")
		sea.water.shader = old
	for i in 3: await RenderingServer.frame_post_draw
	var seen := stage.get_texture().get_image()
	var dry := 0
	for y in SIDE:
		for x in SIDE:
			var at := (Vector2(x, y) + Vector2(0.5, 0.5)) / SIDE * WIDE - Vector2.ONE * WIDE / 2
			if not FRAME.grow(100).has_point(at) and seen.get_pixel(x, y).a < 0.5: dry += 1
	var wet := func(at: Vector2) -> bool: return seen.get_pixelv(Vector2i((at / WIDE + Vector2.ONE / 2) * SIDE)).a > 0.5
	var bad := []
	if dry: bad.append("%.0f hectares without water beyond the survey" % (dry * pow(WIDE / SIDE, 2) / 1e4))
	if wet.call(Vector2(-950, -384)): bad.append("water in the rock")
	if wet.call(Vector2(0, 1000)): bad.append("water on the beach")
	if not (wet.call(Vector2.ZERO) and wet.call(Vector2(900, 0))): bad.append("no water in the sea")
	bad.append_array(await breakers(stage, camera, sea, sea.water.shader))
	print("ANKA SEA VIEWS OK" if bad.is_empty() else "FAIL: " + ", ".join(bad))
	quit(0 if bad.is_empty() else 1)


# Breakers run in along a beach that the swell meets aslant, if it bends, and across it in stripes if it does not.
func breakers(stage: SubViewport, camera: Camera3D, sea: Sea, look: Shader) -> Array:
	sea.visible = false
	var sun := DirectionalLight3D.new()
	sun.rotation.x = -PI / 2
	stage.add_child(sun)
	var turn := deg_to_rad(65.0)
	var way := Vector2(cos(turn - PI / 4), sin(turn - PI / 4))
	# The beach rises to the south, one metre in fifty.
	const N := 257
	const CELL := 4.0
	var bed := Image.create(N, N, false, Image.FORMAT_RF)
	var late := Image.create(N, N, false, Image.FORMAT_RF)
	var beat := sqrt(9.81 * TAU / 95.0)
	var deep := TAU / 95.0 / beat
	var sum := 0.0
	for j in N:
		var depth := maxf((N * 0.7 - j) * CELL / 50.0, 0.6)
		# After Snell, from deep water on: seconds a metre towards the beach.
		var k := TAU / 95.0
		for i in 30: k = lerpf(k, beat * beat / 9.81 / tanh(k * depth), 0.5)
		sum += (sqrt(maxf(pow(k / beat, 2) - pow(way.x * deep, 2), 0)) - way.y * deep) * CELL
		for i in N:
			bed.set_pixel(i, j, Color((j - N * 0.7) * CELL / 50.0, 0, 0))
			late.set_pixel(i, j, Color(sum, 0, 0))
	var frame := Rect2(-N * CELL / 2, -N * CELL / 2, N * CELL, N * CELL)
	camera.size = 360
	camera.position = Vector3(0, 500, 130)
	var bad := []
	var ratio := []
	for bends in [false, true]:
		var one := Sea.new()
		stage.add_child(one)
		one.setup(0.0, ImageTexture.create_from_image(bed), frame)
		one.water.shader = look
		one.blow(3.0, way)
		if bends: one.bend(ImageTexture.create_from_image(late), frame)
		# Hours into the game too.
		one.clock = 7200.0
		one.show_at(0.1, Vector3(0, 0, 130))
		for i in 3: await RenderingServer.frame_post_draw
		var seen := stage.get_texture().get_image()
		seen.resize(SIDE / 4, SIDE / 4, Image.INTERPOLATE_LANCZOS)
		var across := 0.0
		var along := 0.0
		for y in range(1, SIDE / 4 - 1):
			# In the zone where they break, short of the edge of the water.
			var z := 130.0 + ((y + 0.5) / (SIDE / 4) - 0.5) * 360.0
			var depth := (N * 0.2 * CELL - z) / 50.0
			if depth < 0.7 or depth > 2.4: continue
			for x in range(1, SIDE / 4 - 1):
				along += pow(seen.get_pixel(x + 1, y).r - seen.get_pixel(x - 1, y).r, 2)
				across += pow(seen.get_pixel(x, y + 1).r - seen.get_pixel(x, y - 1).r, 2)
		ratio.append(sqrt(across / along))
		print("%s: the foam changes %.2f times as much towards the beach as along it" % ["bent" if bends else "straight", ratio[-1]])
		if OS.get_cmdline_user_args().has("--keep"): stage.get_texture().get_image().save_png("user://sea_%s.png" % bends)
		one.queue_free()
	if not (ratio[1] > 1.4 and ratio[1] > 1.6 * ratio[0]): bad.append("breakers run along the beach")
	return bad
