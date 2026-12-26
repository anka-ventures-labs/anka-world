extends SceneTree
# The surface of a road as tools/streets/worn.py writes it: two layers and a bit of a third, read by the metre. With a screen the shader is held to the same numbers:
#   godot --path . --script tests/anka_worn.gd -- screen
const Worn := preload("res://addons/anka_world/streets/worn.gd")
const PAD := 4
const WIDE := 64
const HIGH := 16
const STEP := 0.5
const LONG := 70.0
var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	push_error(what)
	failed = true


# Lighter up the road, darker on the right, with one black trench.
func tone(along: float, left: float) -> float:
	if absf(along - 40.0) < 1.0: return 0.3
	return 0.7 + 0.6 * along / LONG + 0.02 * left


func _initialize():
	run.call_deferred()


func run():
	var folder := OS.get_temp_dir().path_join("anka_worn_%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(folder)
	var own := WIDE - 2 * PAD
	var layers := ceili(LONG / STEP / own)
	var sheet := Image.create(WIDE, HIGH * layers, false, Image.FORMAT_RGB8)
	for layer in layers:
		for y in HIGH:
			for x in WIDE:
				var along := clampf((layer * own + x - PAD + 0.5) * STEP, 0.0, 2.0 * LONG)
				var light := tone(minf(along, 2.0 * LONG - along), 4.0 - (y + 0.5) * STEP) * 128.0 / 255.0
				sheet.set_pixel(x, layer * HIGH + y, Color(light, light, light))
	sheet.save_webp(folder + "/worn.webp")
	var facts := {"from": 100.0, "long": LONG, "wide": 4.0, "step": STEP, "layers": layers, "pad": PAD}
	var write := func(what: Dictionary) -> void:
		var file := FileAccess.open(folder + "/worn.json", FileAccess.WRITE)
		file.store_string(JSON.stringify(what))
		file.close()
	write.call(facts)
	var worn := Worn.new()
	check(worn.open(folder + "/worn.json") and worn.sheet.get_layers() == layers, "the sheet is not read")
	for i in 69:
		for left in [-3.0, 0.0, 3.0]:
			if absf(i + 0.75 - 40.0) > 1.6: check(absf(worn.light(100.75 + i, left) - tone(i + 0.75, left)) < 0.03, "%d m along, %.0f left: %.2f" % [i, left, worn.light(100.75 + i, left)])
	check(worn.light(140.0, 0.0) < 0.4 and worn.light(140.0 + 60.0, 0.0) < 0.4 and worn.light(60.0, 0.0) < 0.4, "the road does not go on as its mirror image")
	check(worn.light(120.0, 90.0) > 0.0, "beside the road")
	if OS.get_cmdline_user_args().has("screen"): await screen(worn)
	# What is not there or broken says so, and a road without a sheet is even.
	check(not Worn.new().open(folder + "/none.json") and Worn.new().light(3, 3) == 1.0, "no file")
	write.call(facts.merged({"layers": 5}, true))
	check(not Worn.new().open(folder + "/worn.json"), "a sheet of another size is taken")
	facts.erase("wide")
	write.call(facts)
	check(not Worn.new().open(folder + "/worn.json"), "half a description is taken")
	for name in ["worn.json", "worn.webp"]: DirAccess.remove_absolute(folder.path_join(name))
	DirAccess.remove_absolute(folder)
	print("ANKA WORN OK" if not failed else "ANKA WORN FAILED")
	quit(1 if failed else 0)


# Seen from above without shading but one even light: its brightness against that of one place is what `light` says.
func screen(worn) -> void:
	var stage := SubViewport.new()
	stage.size = Vector2i(1200, 80)
	stage.use_hdr_2d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 8.0
	camera.position = Vector3(60, 20, 0)
	camera.rotation.x = -PI / 2
	stage.add_child(camera)
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_COLOR
	air.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.environment.ambient_light_color = Color.WHITE
	stage.add_child(air)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p in [Vector2(0, -4), Vector2(120, -4), Vector2(120, 4), Vector2(0, -4), Vector2(120, 4), Vector2(0, 4)]:
		tool.set_normal(Vector3.UP)
		tool.set_color(Color(0.5, 0.5, 0.5))
		tool.set_uv(Vector2(90.0 + p.x, -p.y))
		tool.add_vertex(Vector3(p.x, 0, p.y))
	var road := MeshInstance3D.new()
	road.mesh = tool.commit()
	var look := ShaderMaterial.new()
	look.shader = load("res://addons/anka_world/streets/worn_road.gdshader")
	look.set_shader_parameter("strength", 0.0)
	look.set_shader_parameter("rough", 1.0)
	worn.bind(look)
	road.material_override = look
	stage.add_child(road)
	for i in 6: await process_frame
	var seen := stage.get_texture().get_image()
	seen.convert(Image.FORMAT_RGBAF)
	var at := func(along: float, left: float) -> float:
		var sum := 0.0
		for k in 9: sum += seen.get_pixel(int((along - 90.0) * 10.0) + k % 3 - 1, int((4.0 - left) * 10.0) + k / 3 - 1).g
		return sum / 9.0
	var one: float = at.call(110.0, 0.0) / worn.light(110.0, 0.0)
	check(one > 0.01, "nothing is seen")
	for along in [94.0, 103.0, 124.0, 127.5, 128.0, 128.5, 140.0, 155.5, 156.0, 156.5, 168.0, 178.0, 200.0]:
		for left in [-2.6, 2.6]:
			var share: float = at.call(along, left) / one
			check(absf(share - worn.light(along, left)) < 0.09, "at %.1f m and %.1f the screen shows %.2f and light says %.2f" % [along, left, share, worn.light(along, left)])
	print("The shader agrees with light()")
