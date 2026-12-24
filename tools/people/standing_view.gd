extends SceneTree
# Every motion of somebody who stands about, a row each and six moments across:
#   godot --path . --script tools/people/standing_view.gd -- FOLDER OUT.png [degrees round, 25] [metres away, 3.4] [height looked at, 0.95]
const Standing := preload("res://addons/anka_world/people/standing.gd")
const WIDE := 300
const HIGH := 460


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var ask := func(i: int, usual: float) -> float: return float(args[i]) if args.size() > i else usual
	var view := SubViewport.new()
	view.size = Vector2i(WIDE, HIGH)
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.msaa_3d = Viewport.MSAA_4X
	root.add_child(view)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.45, 0.5, 0.55)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color.WHITE
	world.environment.ambient_light_energy = 0.6
	view.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, 150, 0)
	sun.shadow_enabled = true
	view.add_child(sun)
	var floor_ := MeshInstance3D.new()
	floor_.mesh = PlaneMesh.new()
	floor_.mesh.size = Vector2(6, 6)
	view.add_child(floor_)
	var person := Standing.new()
	view.add_child(person)
	person.open(args[0])
	var eye := Camera3D.new()
	eye.fov = 34
	view.add_child(eye)
	var angle := deg_to_rad(ask.call(2, 25.0))
	var at := Vector3(0, ask.call(4, 0.95), 0)
	eye.look_at_from_position(at + Vector3(-sin(angle), 0.12, -cos(angle)) * ask.call(3, 3.4), at)
	var names: Array = person.sheet.motions.keys()
	var sheet := Image.create(WIDE * 6, HIGH * names.size(), false, Image.FORMAT_RGB8)
	for r in names.size():
		for c in 6:
			person.habits = {names[r]: 1}
			person.doing = names[r]
			person.since = person.seconds(names[r]) * c / 6.0
			person.step(0.0)
			for k in 3: await RenderingServer.frame_post_draw
			var one := view.get_texture().get_image()
			one.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(one, Rect2i(0, 0, WIDE, HIGH), Vector2i(WIDE * c, HIGH * r))
	sheet.save_png(args[1])
	quit()
