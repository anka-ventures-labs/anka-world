extends SceneTree
# The sea past the edge of its survey, on a real renderer: godot --path . --audio-driver Dummy --script tests/anka_sea_views.gd [-- SHADER]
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
	var other := OS.get_cmdline_user_args()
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
	print("ANKA SEA VIEWS OK" if bad.is_empty() else "FAIL: " + ", ".join(bad))
	quit(0 if bad.is_empty() else 1)
