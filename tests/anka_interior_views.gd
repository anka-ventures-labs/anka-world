extends SceneTree
# Pictures of a place that tools/interior made, to look at. Needs a renderer, so it is not part of run.sh.
#   godot --path . --script tests/anka_interior_views.gd -- PLACE.json PICTURE.png "eyeX,eyeY,eyeZ,atX,atY,atZ" ... [drawn] [night]
const Furnished := preload("res://addons/anka_world/interior/furnished.gd")
const Handling := preload("res://addons/anka_world/handling/handling.gd")

func _initialize() -> void: run.call_deferred()

func run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var night := args.has("night")
	var drawn := args.has("drawn")
	var size := Vector2i(960, 640)
	var view := SubViewport.new()
	view.size = size
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.03, 0.04, 0.08) if night else Color(0.72, 0.84, 0.95)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color(1, 0.9, 0.78) if night else Color(1, 1, 1)
	world.environment.ambient_light_energy = 0.4 if night else 0.7
	world.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world.environment.tonemap_white = 3.0
	view.add_child(world)
	var place := Furnished.new()
	view.add_child(place)
	if not place.open(args[0]):
		quit(1)
		return
	place.light(Color(0.02, 0.02, 0.05) if night else Color(4.5, 4.7, 5.0), Color(3.0, 2.6, 2.1) if night else Color(1.0, 0.9, 0.75))
	var eye := Camera3D.new()
	eye.near = 0.03
	eye.fov = 68.0
	place.add_child(eye)
	eye.make_current()
	var hands := Handling.new()
	place.add_child(hands)
	hands.setup(place.model, place.data, place.blocks, eye)
	hands.closed = drawn
	var spots := args.slice(2).filter(func(a): return a.contains(","))
	var sheet := Image.create(size.x * spots.size(), size.y, false, Image.FORMAT_RGB8)
	for i in spots.size():
		var n: PackedFloat64Array = spots[i].split_floats(",")
		eye.transform = Transform3D.IDENTITY.translated(Vector3(n[0], n[1], n[2])).looking_at(Vector3(n[3], n[4], n[5]))
		for k in 120 if i == 0 else 4: hands.tick(0.033, true)
		for k in 6: await RenderingServer.frame_post_draw
		var one := view.get_texture().get_image()
		one.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(one, Rect2i(Vector2i.ZERO, size), Vector2i(size.x * i, 0))
	sheet.save_png(args[1])
	quit()
