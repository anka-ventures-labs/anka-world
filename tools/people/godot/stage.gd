extends SceneTree
## Photographs people from the library, one contact sheet per entry:
## godot --path STAGE --script stage.gd -- LIBRARY VERSION SHOTS.json OUT_DIR
## A sheet: {who: look, does: action, times: [..], from: [..], at: [..], fov,
## size: [w, h], cols, prop: "cup"}. `turns` instead of `times` walks round.

const People := preload("res://addons/anka_world/people/people.gd")
const Props := preload("res://addons/anka_world/people/props.gd")
var stage: SubViewport
var camera: Camera3D
var people: RefCounted


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	people = People.new(args[0], args[1])
	light()
	var sheets: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[2]))
	for name in sheets:
		await sheet(sheets[name], args[3].path_join(name + ".png"))
		print(name)
	quit()


func light() -> void:
	stage = SubViewport.new()
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var air := ProceduralSkyMaterial.new()
	air.sky_top_color = Color(0.30, 0.47, 0.74)
	air.sky_horizon_color = Color(0.72, 0.79, 0.86)
	air.ground_horizon_color = Color(0.62, 0.60, 0.57)
	air.ground_bottom_color = Color(0.36, 0.33, 0.30)
	sky.sky_material = air
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = 0.12
	env.ssao_intensity = 1.2
	env.ambient_light_energy = 0.9
	world.environment = env
	stage.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1, 0.95, 0.88)
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 8
	sun.shadow_bias = 0.02
	sun.shadow_normal_bias = 0.6
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(0.6, 0.8, 0.9), Vector3.ZERO)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30, 30)
	ground.mesh = plane
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.42, 0.39, 0.35)
	paint.roughness = 0.9
	ground.material_override = paint
	stage.add_child(ground)
	camera = Camera3D.new()
	camera.near = 0.02
	stage.add_child(camera)


func sheet(s: Dictionary, path: String) -> void:
	var size := Vector2i(s.get("size", [480, 800])[0], s.get("size", [480, 800])[1])
	stage.size = size
	camera.fov = s.get("fov", 30.0)
	var at := vector(s.get("at", [0, 0.88, 0]))
	var from := vector(s.get("from", [0, 1.1, 3.9]))
	var look: Dictionary = s.who.duplicate(true)
	for key in ["hair_color"]:
		if look.has(key): look[key] = Color(look[key])
	for key in look.get("dye", {}): look.dye[key] = Color(look.dye[key])
	var who: Node3D = people.person(look)
	stage.add_child(who)
	who.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var set_up := Node3D.new()
	stage.add_child(set_up)
	Props.scene(s.get("prop", ""), set_up, who)
	for id in s.get("play", []): who.express(id, 1.0)
	if s.has("does"): who.play(s.does, 0.0)
	if s.has("gaze"): who.look(vector(s.gaze))
	who.player.advance(0.0)
	for part in s.get("hide", []): who.find_child(part, true, false).hide()
	var frames: Array[Image] = []
	var steps: Array = s.get("times", s.get("turns", [0]))
	for step in steps:
		var turn: float = deg_to_rad(step) if s.has("turns") else 0.0
		camera.look_at_from_position(at + (from - at).rotated(Vector3.UP, turn), at)
		if s.has("times"):
			if s.has("act"): Props.act(s.act, set_up, who, step)
			elif s.has("sip"): who.sip_at(step)
			elif s.get("prop", "") == "car": Props.steer(set_up, step)
			elif s.has("leap"): who.leap(s.leap[steps.find(step)], step)
			else: who.player.seek(step, true)
		for i in int(s.get("wait", 8)):
			await process_frame
			RenderingServer.force_draw(false)
		frames.append(stage.get_texture().get_image())
	var cols: int = s.get("cols", frames.size())
	var rows := ceili(frames.size() / float(cols))
	var out := Image.create(size.x * cols, size.y * rows, false, frames[0].get_format())
	for i in frames.size(): out.blit_rect(frames[i], Rect2i(Vector2i.ZERO, size), Vector2i((i % cols) * size.x, (i / cols) * size.y))
	out.save_png(path)
	set_up.free()
	who.free()


static func vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
