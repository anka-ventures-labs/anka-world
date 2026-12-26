extends SceneTree
# Leaves that lean to a side of their picture are lit from that side: 30 cases, from before and behind, turned and mirrored. Says ok or BAD.
const Capture := preload("res://addons/anka_world/lab/capture.gd")
func _initialize() -> void: run.call_deferred()
func flat(c: Color) -> ImageTexture:
	var i := Image.create(4, 4, false, Image.FORMAT_RGB8)
	i.fill(c)
	i.generate_mipmaps()
	return ImageTexture.create_from_image(i)
func run() -> void:
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	root.add_child(sun)
	var target := Capture.attach(root)
	target.size = Vector2i(64, 64)
	target.use_hdr_2d = true
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 20
	var node := MeshInstance3D.new()
	node.mesh = QuadMesh.new()
	var look := ShaderMaterial.new()
	look.shader = preload("res://addons/anka_world/planting/leaf.gdshader")
	look.set_shader_parameter("map", flat(Color(0.5, 0.5, 0.5)))
	look.set_shader_parameter("span", Vector2(0, 100))
	look.set_shader_parameter("breeze", 0.0)
	look.set_shader_parameter("shine", 0.0)
	look.set_shader_parameter("through", Vector3.ZERO)
	node.material_override = look
	root.add_child(node)
	var bad := 0
	for behind in [false, true]:
		for turned in [0.0, PI / 2, PI]:
			for lean in [["right", Color(1, 0.5, 1), Vector3.RIGHT], ["left", Color(0, 0.5, 1), Vector3.LEFT], ["up", Color(0.5, 1, 1), Vector3.UP], ["down", Color(0.5, 0, 1), Vector3.DOWN], ["none", Color(0.5, 0.5, 1), Vector3.ZERO]]:
				look.set_shader_parameter("sloped", true)
				look.set_shader_parameter("slopes", flat(lean[1]))
				node.basis = Basis(Vector3.BACK, turned)
				eye.look_at_from_position(Vector3(0, 0, -3 if behind else 3), Vector3.ZERO, Vector3.UP)
				var got := {}
				for side in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN]:
					sun.look_at_from_position(side * 3 + Vector3.BACK * 3, Vector3.ZERO, Vector3.UP if side.y == 0 else Vector3.RIGHT)
					await Capture.draw(self)
					await Capture.draw(self)
					got[side] = target.get_texture().get_image().get_pixel(32, 32).g
				var best = got.keys()[0]
				for k in got: if got[k] > got[best]: best = k
				var want: Vector3 = node.basis * lean[2]
				var ok: bool = best.is_equal_approx(want) if want != Vector3.ZERO else got.values().max() - got.values().min() < 0.02
				bad += int(not ok)
				print("%s behind %s turned %.0f lean %s: %s" % ["ok  " if ok else "BAD ", behind, rad_to_deg(turned), lean[0], got.values().map(func(v): return snappedf(v, 0.001))])
	print("LAB DONE ", bad)
	quit()
