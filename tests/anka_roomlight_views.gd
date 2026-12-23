extends SceneTree
# Draws every face of the room that tests/roomlight.py lit, and compares the pixel with the baked number.
#   godot --path . --script tests/anka_roomlight_views.gd -- WORK [PICTURE]
#   the same with --rendering-method gl_compatibility: both must show the same light
var failed := false

func _initialize() -> void: run.call_deferred()

func numbers(a: Array) -> PackedVector3Array:
	var out := PackedVector3Array()
	for i in range(0, a.size(), 3): out.append(Vector3(a[i], a[i + 1], a[i + 2]))
	return out

func page(path: String) -> ImageTexture: return ImageTexture.create_from_image(Image.load_from_file(path))

func run() -> void:
	var args := OS.get_cmdline_user_args()
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0] + "/roomlight.json"))
	var light := page(args[0] + "/roomlight/light0.png")
	var tint := page(args[0] + "/roomlight/tint0.png")
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color.BLACK
	root.add_child(world)
	var nodes := []
	for face in data.faces:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = numbers(face.p)
		arrays[Mesh.ARRAY_NORMAL] = numbers(face.n)
		var uv := PackedVector2Array()
		for i in range(0, face.uv2.size(), 2): uv.append(Vector2(face.uv2[i], face.uv2[i + 1]))
		arrays[Mesh.ARRAY_TEX_UV2] = uv
		# The baker counts corners against the clock, Godot with it.
		var index := PackedInt32Array(face.i)
		index.reverse()
		arrays[Mesh.ARRAY_INDEX] = index
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var m := ShaderMaterial.new()
		m.shader = load("res://addons/anka_world/roomlight/lit.gdshader")
		var c: Array = data.colours[face.finish]
		m.set_shader_parameter("tint", Color(c[0], c[1], c[2]).linear_to_srgb())
		m.set_shader_parameter("light_page", light)
		m.set_shader_parameter("tint_page", tint)
		var s: Array = data.tiers.web.scales[0]
		m.set_shader_parameter("light_scale", Vector3(s[0], s[1], s[2]))
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.material_override = m
		root.add_child(node)
		nodes.append(node)
	var eye := Camera3D.new()
	eye.near = 0.01
	eye.fov = 20.0
	root.add_child(eye)
	eye.make_current()
	var worst := 0.0
	for lamps in [0.0, 1.5]:
		for n in nodes: n.material_override.set_shader_parameter("lamp_light", Vector3.ONE * lamps)
		for k in nodes.size():
			var face: Dictionary = data.faces[k]
			var p := numbers(face.p)
			var middle := Vector3.ZERO
			for q in p: middle += q / p.size()
			var n := numbers(face.n)[0]
			for i in nodes.size(): nodes[i].visible = i == k
			eye.position = middle + n * 0.3
			eye.basis = Basis.looking_at(-n, Vector3.RIGHT if absf(n.y) > 0.9 else Vector3.UP)
			var got := await shot()
			var a: Array = face.middle
			for c in 3:
				var arriving: float = a[c] * (a[3] + a[4] * lamps) + a[5] * lamps
				var want := clampf(data.colours[face.finish][c] * arriving, 0.0, 1.0)
				var code: float = (Color(want, want, want).linear_to_srgb().r - got[c]) * 255.0
				worst = maxf(worst, absf(code))
	if worst > 2.0: failed = true
	print("%s: worst difference %.2f of 255" % [RenderingServer.get_current_rendering_method(), worst])
	if args.size() > 1:
		for n in nodes: n.visible = true
		for n in nodes: n.material_override.set_shader_parameter("lamp_light", Vector3.ONE * 0.6)
		eye.fov = 70.0
		eye.position = Vector3(2.7, 1.5, 4.6)
		eye.look_at(Vector3(1.4, 1.0, 0.8))
		await shot()
		root.get_texture().get_image().save_png(args[1])
	if not failed: print("ANKA ROOM LIGHT VIEWS OK")
	quit(int(failed))

func shot() -> Color:
	for i in 3:
		await process_frame
		RenderingServer.force_draw(false)
	var image := root.get_texture().get_image()
	return image.get_pixelv(image.get_size() / 2)
