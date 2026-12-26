extends SceneTree
# How much light each spot of tests/yard.json gets of what open ground gets, under a closed sky. SETTINGS.json OUT.json. A row of settings: {"name", "field": 0.17, "foot", "shade": [radius, intensity, detail, power], "thrown": [radius, intensity]}.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Field := preload("res://addons/anka_world/environment/field.gd")
func _initialize() -> void: run.call_deferred()
func vec(v: Array) -> Vector3: return Vector3(v[0], v[1], v[2])
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var yard: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/yard.json"))
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"land": Vector3(0.2, 0.2, 0.2), "even_sky": true})
	rig.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	rig.sun_direction = Vector3(0.5, 0.8, 0.33).normalized()
	rig.cover = 1.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var field := Field.new()
	root.add_child(field)
	field.setup({})
	var shader := Shader.new()
	shader.code = "shader_type spatial;\n#include \"res://addons/anka_world/environment/field.gdshaderinc\"\nuniform bool known = false;\nuniform float bounced = 0.0;\nuniform float foot = 1.0;\nuniform float white = 0.72;\nvarying vec3 at;\nvarying vec3 out_;\nvoid vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; out_ = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }\nvoid fragment() { ALBEDO = vec3(white); SPECULAR = 0.0; ROUGHNESS = 1.0; if (known) { AO = anka_field_surface(at, out_).x; AO += (1.0 - AO) * bounced; if (out_.y < 0.5) AO = min(AO / foot, 1.0); } AO_LIGHT_AFFECT = 0.0; }"
	var mats := []
	for k in yard.boxes.size():
		var b: Dictionary = yard.boxes[k]
		var node := MeshInstance3D.new()
		node.mesh = BoxMesh.new()
		node.mesh.size = vec(b.size)
		node.position = vec(b.at)
		var mat := ShaderMaterial.new()
		mat.shader = shader
		mat.set_shader_parameter("white", b.white)
		node.material_override = mat
		mats.append(mat)
		root.add_child(node)
		# A car moves: no field knows it.
		if k == 0: field.add_ground(node.mesh, node.transform)
		elif k in [1, 2, 9]: field.add_occluder(node.mesh, node.transform, Field.SOLID)
		elif k in [3, 10]: field.add_occluder(node.mesh, node.transform)
		field.bind(mat)
	var target := Capture.attach(root)
	target.size = Vector2i(960, 540)
	target.use_hdr_2d = true
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 60
	for i in 90:
		rig.update_light()
		rig.update_sky()
		field.update(Vector3.ZERO, rig.sun_direction, 0.0)
		if i > 12 and not field.settling(Vector3.ZERO): break
		await Capture.draw(self)
	var out := {}
	for row in JSON.parse_string(FileAccess.get_file_as_string(args[0])):
		for mat in mats:
			mat.set_shader_parameter("known", row.has("field"))
			mat.set_shader_parameter("bounced", row.get("field", 0.0))
			mat.set_shader_parameter("foot", row.get("foot", 1.0))
		var e := rig.environment
		e.ssao_enabled = row.has("shade")
		if row.has("shade"):
			e.ssao_radius = row.shade[0]
			e.ssao_intensity = row.shade[1]
			e.ssao_detail = row.shade[2]
			e.ssao_power = row.shade[3]
		e.ssil_enabled = row.has("thrown")
		if row.has("thrown"):
			e.ssil_radius = row.thrown[0]
			e.ssil_intensity = row.thrown[1]
		var got := {}
		for name in yard.spots:
			var p: Array = [yard.spots[name].at, yard.spots[name].faces, yard.spots[name].eye]
			var at := vec(p[0])
			eye.look_at_from_position(vec(p[2]), at, Vector3.UP)
			for i in 3 if row.has("thrown") else 2: await Capture.draw(self)
			var im := target.get_texture().get_image()
			var white: float = 0.2
			var sum := 0.0
			for x in range(478, 483):
				for y in range(268, 273): sum += im.get_pixel(x, y).get_luminance() / 25.0
			for b in yard.boxes:
				var box := AABB(vec(b.at) - vec(b.size) * 0.5, vec(b.size)).grow(0.002)
				if box.has_point(at): white = b.white
			got[name] = sum / white
		out[row.name] = got
		print("DONE ", row.name)
		FileAccess.open(args[1], FileAccess.WRITE).store_string(JSON.stringify(out))
	print("LAB DONE")
	quit()
