extends SceneTree
# A white wall in a street of 14 m under cloud: shade from the ground field as before #54 and since, light of the sky quick and even: quick|even
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Field := preload("res://addons/anka_world/environment/field.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var even := OS.get_cmdline_user_args()[0] == "even"
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"land": Vector3(0.1, 0.1, 0.1), "even_sky": even})
	rig.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	rig.environment.glow_enabled = false
	rig.sun_direction = Vector3(0.5, 0.8, 0.33).normalized()
	rig.sun.shadow_enabled = true
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var field := Field.new()
	root.add_child(field)
	field.setup({})
	var look := ShaderMaterial.new()
	look.shader = Shader.new()
	look.shader.code = "shader_type spatial;\n#include \"res://addons/anka_world/environment/field.gdshaderinc\"\nuniform int how = 0;\nuniform float white = 0.72;\nvarying vec3 at;\nvarying vec3 out_;\nvoid vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; out_ = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }\nvoid fragment() { ALBEDO = vec3(white); SPECULAR = 0.0; ROUGHNESS = 1.0; if (how == 1) AO = anka_field_surface(at, out_).x; if (how == 2) AO = anka_field_wall(at, out_).x; AO_LIGHT_AFFECT = 0.0; }"
	var road: ShaderMaterial = look.duplicate()
	road.set_shader_parameter("white", 0.1)
	var box := func(at: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
		var node := MeshInstance3D.new()
		node.mesh = BoxMesh.new()
		node.mesh.size = size
		node.material_override = mat
		node.position = at
		root.add_child(node)
		return node
	var ground: MeshInstance3D = box.call(Vector3(0, -0.5, 0), Vector3(400, 1, 400), road)
	field.add_ground(ground.mesh, ground.transform)
	for z in [-5.0, 19.0]:
		var house: MeshInstance3D = box.call(Vector3(0, 4.5, z), Vector3(60, 9, 10), look)
		field.add_occluder(house.mesh, house.transform, Field.SOLID)
	field.bind(look)
	field.bind(road)
	var target := Capture.attach(root)
	target.size = Vector2i(640, 360)
	target.use_hdr_2d = true
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 60
	eye.look_at_from_position(Vector3(0, 4, 13), Vector3(0, 4, 0))
	for cover in [1.0, 0.0]:
		rig.cover = cover
		for i in 90:
			rig.update_light()
			rig.update_sky()
			field.update(Vector3.ZERO, rig.sun_direction, 1.0 - cover)
			if i > 12 and not field.settling(Vector3.ZERO): break
			await Capture.draw(self)
		for how in 3:
			look.set_shader_parameter("how", how)
			road.set_shader_parameter("how", mini(how, 1))
			eye.look_at_from_position(Vector3(0, 4, 13), Vector3(0, 4, 0))
			for i in 2: await Capture.draw(self)
			var im := target.get_texture().get_image()
			var said := ""
			for high in [0.5, 2.0, 4.0, 7.0]:
				var y := roundi(180 - (high - 4.0) / (13.0 * tan(deg_to_rad(30))) * 180.0)
				var row := range(40, 600).map(func(x): return im.get_pixel(x, y).get_luminance())
				var mean: float = row.reduce(func(a, b): return a + b, 0.0) / row.size()
				var off: float = sqrt(row.reduce(func(a, b): return a + (b - mean) * (b - mean), 0.0) / row.size()) / mean
				said += "  %.1f m %.4f (streaks %.1f%%)" % [high, mean, off * 100]
			eye.look_at_from_position(Vector3(0, 6, 7), Vector3(0, 0, 7), Vector3.FORWARD)
			for i in 2: await Capture.draw(self)
			print("WALL %s cover %.0f %s:%s  road %.4f" % ["even " if even else "quick", cover, ["no field", "surface (before)", "wall (now)"][how], said, target.get_texture().get_image().get_pixel(320, 180).get_luminance()])
	print("LAB DONE")
	quit()
