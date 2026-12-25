extends SceneTree
# Curtains at a window: gathered, tied back, half drawn and drawn, from the room and from outside, for looking at.
#   godot --path . --script tests/anka_curtains_views.gd --fixed-fps 60 -- FOLDER [plain]
#   the same with --rendering-method gl_compatibility
# `plain` hangs only what every curtain has had from the start. Its pictures must not change from one version to the next.
# Four curtains in two rooms: plain, tied, drapes that stay with parted sheers on a rail longer than the window, and one
# that draws from a single side along Z, in a cabin that stands turned and raised.
const Handling := preload("res://addons/anka_world/handling/handling.gd")
var eye := Camera3D.new()
var folder := ""
var failed := false


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	folder = args[0]
	var plain := args.size() > 1
	root.size = Vector2i(960, 640)
	root.msaa_3d = Viewport.MSAA_4X
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(.55, .68, .85)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color(.75, .8, .9)
	world.environment.ambient_light_energy = .55
	root.add_child(world)
	root.add_child(eye)
	eye.fov = 62
	eye.make_current()
	var rooms := {"plain": [Transform3D.IDENTITY, "x", 0., {}]}
	if not plain:
		rooms.tied = [Transform3D.IDENTITY, "x", .3, {"tied": true, "daylight": true}]
		rooms.beside = [Transform3D.IDENTITY, "x", .5, {"drapes": false, "parted": .3, "daylight": true}]
		rooms.cabin = [Transform3D(Basis(Vector3.UP, .8), Vector3(30, 5, -12)), "z", .2, {"tied": true}]
	for title in rooms:
		var r: Array = rooms[title]
		var h := furnish(r[0], r[1], r[2], r[3])
		for state in [["open", 0.], ["half", .5], ["drawn", 1.]]:
			h.travel = state[1]
			h.closed = state[1] == 1.
			h.hem = smoothstep(0., 1., state[1])
			h.speed = 0.
			h.tick(0., true)
			for from in [["in", 1.], ["out", -1.]]:
				# The wall runs along X at z = 0 with the room toward +Z, or along Z at x = 0 with the room toward +X.
				var spot := Vector3(.5, 1.5, 3.1 * from[1])
				var look := Vector3(0, 1.25, 0)
				if r[1] == "z":
					spot = Vector3(spot.z, spot.y, spot.x)
				eye.transform = r[0] * Transform3D(Basis.looking_at(look - spot), spot)
				for i in 3:
					await process_frame
					RenderingServer.force_draw(false)
				root.get_texture().get_image().save_png("%s/%s_%s_%s.png" % [folder, title, state[0], from[0]])
			if state[0] != "half" and not plain: await edge(title, r[0], r[1], h, state[0] == "drawn")
		h.get_parent().free()
	if not failed: print("ANKA CURTAINS VIEWS OK, %s" % RenderingServer.get_current_rendering_method())
	quit(int(failed))


# The free edge of a drape as it is drawn: by `outline()` while it is gathered, and at the end of its way once it is closed. Seen straight on, level with the place that is looked at.
func edge(title: String, place: Transform3D, axis: String, h: Node3D, drawn: bool) -> void:
	var tied := title in ["tied", "cabin"]
	var node: Node3D = h.get_parent().find_child("cloth1", true, false)
	# The other half of a pair would hide this one's edge where they meet.
	var other: Node3D = h.get_parent().find_child("cloth-1", true, false)
	if other: other.hide()
	# Nothing else is green.
	var drape: ShaderMaterial = h.panels[-2]
	var colour: Color = drape.get_shader_parameter("tint")
	drape.set_shader_parameter("tint", Color.GREEN)
	drape.set_shader_parameter("around", Vector3.ONE)
	var full := root.size
	root.size = Vector2i(96, 64)
	for up in [.1, .25, .42, .6, .8, .95]:
		var reach: float = drape.get_shader_parameter("extent") + .018 if drawn and title != "beside" else Handling.outline(up, tied)
		var found := []
		for aside in [-.02, .02]:
			var there := Vector3(-(reach + aside), 2.5 * up, .235) if axis == "x" else Vector3(.235, 2.5 * up, -(reach + aside))
			there += node.position
			var back := Vector3(0, 0, 1.2) if axis == "x" else Vector3(1.2, 0, 0)
			eye.transform = place * Transform3D(Basis.looking_at(-back), there + back)
			for i in 2:
				await process_frame
				RenderingServer.force_draw(false)
			var image := root.get_texture().get_image()
			var c := image.get_pixelv(image.get_size() / 2)
			found.append(c.g > 1.5 * maxf(c.r, c.b))
		if found != [true, false]:
			failed = true
			push_error("%s: the edge at %.2f of the height is not %.3f m from the end of the rail: %s" % [title, up, reach, found])
	# What stands behind the drape stays hidden: its own sheer, painted in a colour nothing else has. Compatibility on a phone or a Mac once drew it in front.
	if not drawn and title != "beside":
		var sheer: ShaderMaterial = h.panels[-1]
		var white: Color = sheer.get_shader_parameter("tint")
		sheer.set_shader_parameter("tint", Color.RED)
		sheer.set_shader_parameter("around", Vector3.ONE)
		for up in [.2, .42, .7]:
			var there := Vector3(-Handling.outline(up, tied) * .5, 2.5 * up, .235)
			var back := Vector3(0, 0, 1.2)
			if axis != "x":
				there = Vector3(there.z, there.y, there.x)
				back = Vector3(1.2, 0, 0)
			there += node.position
			eye.transform = place * Transform3D(Basis.looking_at(-back), there + back)
			for i in 2:
				await process_frame
				RenderingServer.force_draw(false)
			var image := root.get_texture().get_image()
			var c := image.get_pixelv(image.get_size() / 2)
			if c.r > .5 * c.g:
				failed = true
				push_error("%s: the sheer shows through its drape at %.2f of the height: %s" % [title, up, c])
		sheer.set_shader_parameter("tint", white)
		sheer.set_shader_parameter("around", Vector3.ZERO)
	if other: other.show()
	root.size = full
	drape.set_shader_parameter("tint", colour)
	drape.set_shader_parameter("around", Vector3.ZERO)


func slab(base: Node3D, axis: String, size: Vector3, at: Vector3, colour: Color) -> void:
	var n := MeshInstance3D.new()
	var box := BoxMesh.new()
	var m := StandardMaterial3D.new()
	m.albedo_color = colour
	box.material = m
	box.size = size if axis == "x" else Vector3(size.z, size.y, size.x)
	n.mesh = box
	n.position = at if axis == "x" else Vector3(at.z, at.y, at.x)
	base.add_child(n)


func furnish(place: Transform3D, axis: String, beyond: float, extra: Dictionary) -> Node3D:
	const HEIGHT := 2.5
	const WIDE := 1.9
	var base := Node3D.new()
	base.transform = place
	root.add_child(base)
	var paint := Color(.86, .84, .8)
	# A window from 0.5 to 2.2 m in a wall 4 m long, the floor, the ceiling and a red post outside to see through the sheers.
	for part in [[Vector3(1.05, 2.6, .1), Vector3(-1.475, 1.3, 0)], [Vector3(1.05, 2.6, .1), Vector3(1.475, 1.3, 0)],
			[Vector3(WIDE, .5, .1), Vector3(0, .25, 0)], [Vector3(WIDE, .4, .1), Vector3(0, 2.4, 0)]]:
		slab(base, axis, part[0], part[1], paint)
	slab(base, axis, Vector3(4, .02, 6), Vector3(0, -.01, 0), Color(.45, .33, .22))
	slab(base, axis, Vector3(.12, 3, .12), Vector3(-.35, 1.5, -1.6), Color(.7, .1, .08))
	for lamp in [[Vector3(-.6, 2.2, 2.4), .8], [Vector3(.8, 2.4, -2.2), 1.6]]:
		var light := OmniLight3D.new()
		light.position = lamp[0] if axis == "x" else Vector3(lamp[0].z, lamp[0].y, lamp[0].x)
		light.light_energy = lamp[1]
		light.omni_range = 7
		base.add_child(light)
	var model := Node3D.new()
	base.add_child(model)
	var drape := StandardMaterial3D.new()
	drape.albedo_color = Color(.62, .5, .4)
	drape.albedo_texture = weave()
	var veil := StandardMaterial3D.new()
	veil.resource_name = "sheer"
	veil.albedo_color = Color(.95, .95, .93)
	veil.albedo_texture = drape.albedo_texture
	# The room goes on for 2 m to each side of the window's middle.
	var ends := Handling.rail(WIDE, beyond, 2., 2.)
	var entries := []
	for side in ([-1, 1] if axis == "x" else [1]):
		var node := MeshInstance3D.new()
		node.name = "cloth%d" % side
		node.mesh = Handling.curtain_mesh(axis, side, HEIGHT, drape, extra.get("tied", false))
		node.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, Handling.curtain_mesh(axis, side, HEIGHT).surface_get_arrays(0))
		node.mesh.surface_set_material(1, veil)
		var end: float = -ends.x if side < 0 else ends.y
		node.position = Vector3(end, 0, 0) if axis == "x" else Vector3(0, 0, end)
		model.add_child(node)
		entries.append({"name": node.name, "axis": axis, "front": 1, "side": side, "height": HEIGHT,
			"span": ends.x + ends.y if axis == "z" else ends.y}.merged(extra))
	var h := Handling.new()
	base.add_child(h)
	h.setup(model, {"curtains": entries}, {}, eye)
	return h


func weave() -> ImageTexture:
	var image := Image.create(64, 64, false, Image.FORMAT_RGB8)
	for y in 64:
		for x in 64: image.set_pixel(x, y, Color.WHITE * (.82 + .18 * float((x / 2 + y / 2) % 2)))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
