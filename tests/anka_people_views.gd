extends SceneTree
# The people shading on a real renderer, on balls and a flat card:
#   godot --path PROJECT --audio-driver Dummy --script anka_people_views.gd [-- OUT]
# Skin must return as much light as plain paint of the same colour, with a
# redder edge to the light. Hair must shine across its strands, and a card
# must look the same from the back as from the front.
const Person := preload("res://addons/anka_world/people/person.gd")
var failed := false
var out := ""
var stage: SubViewport
var camera: Camera3D
var sun: DirectionalLight3D


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


func _initialize(): run.call_deferred()


func flat(c: Color) -> ImageTexture:
	var image := Image.create(4, 4, false, Image.FORMAT_RGBA8)
	image.fill(c)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


# The module's shading on a mesh whose every vertex carries one bake.
func show(mesh: Mesh, bake: Color, maps: Dictionary, card := false) -> MeshInstance3D:
	var arrays := mesh.surface_get_arrays(0)
	var colors := PackedColorArray()
	colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
	colors.fill(bake)
	arrays[Mesh.ARRAY_COLOR] = colors
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var node := MeshInstance3D.new()
	node.mesh = made
	node.material_override = Person.material(card, maps)
	stage.add_child(node)
	return node


func shoot(name: String) -> Image:
	for i in 6:
		await process_frame
		RenderingServer.force_draw(false)
	var image := stage.get_texture().get_image()
	if out: image.save_png(out.path_join(name + ".png"))
	return image


func mean(image: Image, region: Rect2i) -> Color:
	var sum := Color(0, 0, 0)
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x): sum += image.get_pixel(x, y).srgb_to_linear()
	return sum / region.get_area()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() and DirAccess.dir_exists_absolute(args[0]): out = args[0]
	stage = SubViewport.new()
	stage.size = Vector2i(256, 256)
	stage.own_world_3d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color.BLACK
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_energy = 0.0
	stage.add_child(world)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 0.05
	camera.near = 0.01
	camera.position = Vector3(0, 0, 1)
	stage.add_child(camera)
	sun = DirectionalLight3D.new()
	sun.light_energy = 0.8
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(1, 0, 0), Vector3.ZERO)

	# A ball of 10 mm, about the tip of a nose, lit from the side.
	var ball := SphereMesh.new()
	ball.radius = 0.01
	ball.height = 0.02
	ball.radial_segments = 96
	ball.rings = 48
	var grey := flat(Color(0.7, 0.7, 0.7))
	var bend := 100.0 / 200.0
	var skin := show(ball, Color(1, bend, 0, 0), {"albedo": grey, "surface": flat(Color(0, 1, 0))})
	var lit := await shoot("skin")
	skin.queue_free()
	var paint := show(ball, Color(1, bend, 0, 0), {"albedo": grey, "surface": flat(Color(0, 0, 0))})
	var plain := await shoot("paint")
	paint.queue_free()
	# Seen from the side a ball shows half of what it returns.
	var all := Rect2i(64, 64, 128, 128)
	var got := mean(lit, all)
	var want := mean(plain, all)
	check(want.g > 0.02, "The fixture is dark")
	check(absf(got.g / want.g - 1.0) < 0.12, "Skin returns %.2f of plain paint" % (got.g / want.g))
	var edge := Rect2i(116, 120, 9, 16)
	var warm := mean(lit, edge)
	var cold := mean(plain, edge)
	check(warm.r > warm.b * 1.3 and warm.r > cold.r * 1.5, "The edge of the light is not red: %s, paint %s" % [warm, cold])
	var facing := mean(lit, Rect2i(168, 120, 10, 16))
	check(facing.r < facing.b * 1.08, "Skin facing the light has changed colour: %s" % facing)

	# Strands running up a sheet facing the camera, light and eye in the
	# plane across them, then along them.
	var sheet := QuadMesh.new()
	sheet.size = Vector2(0.04, 0.04)
	var shine := {}
	for way in ["up", "across"]:
		var turn := Color(0, 0.5, 1) if way == "up" else Color(1, 0.5, 1)
		var card := show(sheet, Color(1, 0, 0, 0), {"albedo": flat(Color(0.05, 0.04, 0.03)), "flow": flat(turn)}, true)
		sun.look_at_from_position(Vector3(0.9, 0, 1), Vector3.ZERO)
		shine[way] = mean(await shoot("hair-" + way), Rect2i(110, 110, 36, 36)).g
		if way == "up":
			card.rotation.y = PI
			# The back of the card with the normal the bake would give it.
			var arrays: Array = card.mesh.surface_get_arrays(0)
			var normals := PackedVector3Array()
			normals.resize(4)
			normals.fill(Vector3(0, 0, -1))
			arrays[Mesh.ARRAY_NORMAL] = normals
			var back := ArrayMesh.new()
			back.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			card.mesh = back
			shine.back = mean(await shoot("hair-back"), Rect2i(110, 110, 36, 36)).g
		card.queue_free()
	check(shine.up > shine.across * 1.3, "Hair does not shine across its strands: %s" % shine)
	check(absf(shine.back / shine.up - 1.0) < 0.05, "The back of a card is lit differently: %s" % shine)
	if failed:
		quit(1)
		return
	print("ANKA PEOPLE VIEWS OK: skin returns %.2f of paint, edge of the light red %.3f and blue %.3f, hair %.3f across and %.3f along" % [got.g / want.g, warm.r, warm.b, shine.up, shine.across])
	quit()
