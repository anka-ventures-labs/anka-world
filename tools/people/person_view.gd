extends SceneTree
# Pictures of a seated person from four sides:
#   godot --path . --script tools/people/person_view.gd -- FOLDER OUT.png
const Seated := preload("res://addons/anka_world/people/seated.gd")


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var view := SubViewport.new()
	view.size = Vector2i(720, 720)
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
	view.add_child(sun)
	var person := Seated.new()
	view.add_child(person)
	person.open(args[0])
	var chair := Seated.chair(args[0])
	if chair: view.add_child(chair)
	var eye := Camera3D.new()
	eye.fov = 32
	view.add_child(eye)
	var sheet := Image.create(2880, 720, false, Image.FORMAT_RGB8)
	var from := [Vector3(-1.1, 0.15, -1.9), Vector3(-2.2, 0.0, 0.0), Vector3(0.3, 0.5, 2.0), Vector3(0.9, 0.7, -1.7)]
	for i in from.size():
		eye.look_at_from_position(from[i] + Vector3(0, -0.2, -0.2), Vector3(0, -0.2, -0.2))
		person.look(0.6 if i == 3 else 0.0)
		for k in 4: await RenderingServer.frame_post_draw
		var one := view.get_texture().get_image()
		one.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(one, Rect2i(0, 0, 720, 720), Vector2i(720 * i, 0))
	sheet.save_png(args[1])
	quit()
