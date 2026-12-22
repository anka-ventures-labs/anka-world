extends SceneTree
# The Atum World environment addon without a GPU: the field's bookkeeping,
# the standard-material conversion and that every shader parses. Needs any
# project with res://addons/anka_world. No Malibu data or scripts.
#   godot --headless --path <project> --script anka_environment.gd
const DIR := "res://addons/anka_world/environment/"
const Field := preload("res://addons/anka_world/environment/field.gd")
const Grounding := preload("res://addons/anka_world/environment/grounding.gd")
var failed := false


func check(condition: bool, message: String) -> void:
	if not condition:
		failed = true
		push_error(message)


func parses(code: String, uniform: String, label: String) -> void:
	var shader := Shader.new()
	shader.code = code
	var names := shader.get_shader_uniform_list().map(func(u): return u.name)
	check(names.has(uniform), "%s does not parse or lost %s" % [label, uniform])


func _initialize():
	# Nothing in the addon may reach outside it.
	for file in DirAccess.get_files_at(DIR):
		if file.ends_with(".uid") or file.ends_with(".import") or file.ends_with(".md"):
			continue
		var text := FileAccess.get_file_as_string(DIR + file)
		var at := text.find("res://")
		while at >= 0:
			check(text.substr(at).begins_with("res://addons/anka_world/"), file + " reaches outside the addon")
			at = text.find("res://", at + 6)
	for file in ["field_height", "field_canopy", "field_merge", "field_resolve"]:
		var shader: Shader = load(DIR + file + ".gdshader")
		check(shader != null and not shader.get_shader_uniform_list().is_empty(), file + " does not parse")
	parses("shader_type spatial;\n#include \"%sfoliage.gdshaderinc\"\nvoid fragment(){ vec2 l = anka_foliage_light(vec3(0.0), 1.0, 0.5); vec2 s = anka_field_surface(vec3(0.0), vec3(0.0, 1.0, 0.0)); AO = anka_field_occlusion(l.x * s.x, l.y).x; }" % DIR,
			"anka_field_near", "foliage include")

	# Two profiles: the defaults, and a small moved one.
	for overrides in [{}, {"levels": [{"extent": 128.0, "size": 512, "snap": 16.0}], "resolve_budget": 90000, "floor": 100.0, "contact": 0.3}]:
		var field := Field.new()
		root.add_child(field)
		field.setup(overrides)
		check(field.levels.size() == (1 if overrides.has("levels") else 2), "level count")
		check(field.levels[0].strips == (3 if overrides.has("levels") else 6), "resolve strips %d" % field.levels[0].strips)
		var origin := Vector3(5000.0, 137.0, -2000.0) if overrides.has("floor") else Vector3.ZERO
		var plane := PlaneMesh.new()
		var ground: int = field.add_ground(plane, Transform3D(Basis.IDENTITY, origin))
		var box: int = field.add_occluder(BoxMesh.new(), Transform3D(Basis.IDENTITY, origin), Field.SOLID)
		var wire: int = field.add_occluder(BoxMesh.new(), Transform3D(Basis.IDENTITY, origin + Vector3.UP * 5.0))
		var crowns: int = field.add_canopy(PackedFloat32Array([origin.x, origin.y, origin.z, origin.y + 2.0, 1.0]))
		check(field.add_canopy(PackedFloat32Array()) == 0, "empty canopy")
		check(ground > 0 and box > ground and wire > box and crowns > wire and field.count() == 4, "handles")
		check(field.settling(origin), "a new field has work")
		var material := ShaderMaterial.new()
		field.bind(material)
		check(is_equal_approx(material.get_shader_parameter("anka_field_contact"), field.profile.contact), "contact share")
		for i in 40:
			field.update(origin, Vector3(0.5, 0.7, 0.5), 0.5 if i > 20 else 1.0)
		check(not field.settling(origin) and field.captures == field.levels.size(), "settles in %d captures" % field.captures)
		check(is_equal_approx(material.get_shader_parameter("anka_field_sun"), 0.5), "weather weight reaches bound materials")
		var frame: Vector4 = material.get_shader_parameter("anka_field_near_frame")
		check(is_equal_approx(frame.x, snappedf(origin.x, field.levels[0].snap)) and is_equal_approx(frame.z, 1.0 / field.levels[0].extent), "published frame %s" % frame)
		field.remove(crowns)
		check(field.count() == 3 and field.settling(origin), "removal makes work")
		field.remove(crowns)
		check(field.count() == 3, "removing twice")
		field.queue_free()

	# Standard materials: what converts, what does not, and what is copied.
	var shaders := {}
	var plain := StandardMaterial3D.new()
	plain.albedo_color = Color(0.2, 0.4, 0.6)
	plain.roughness = 0.37
	plain.metallic = 0.25
	plain.vertex_color_use_as_albedo = true
	plain.resource_name = "plain"
	check(Grounding.obstacle(plain).is_empty(), "plain material: " + Grounding.obstacle(plain))
	var out := Grounding.convert(plain, shaders)
	check(out != null and out.resource_name == "plain", "plain converts")
	check(out.get_shader_parameter("albedo") == plain.albedo_color and is_equal_approx(out.get_shader_parameter("roughness"), 0.37)
			and is_equal_approx(out.get_shader_parameter("metallic"), 0.25) and out.get_shader_parameter("vertex_tint") == true
			and is_equal_approx(out.get_shader_parameter("emission_energy"), 0.0), "plain parameters")
	var twin := StandardMaterial3D.new()
	twin.albedo_color = Color.RED
	check(Grounding.convert(twin, shaders).shader == out.shader and shaders.size() == 1, "same features share a shader")
	plain.roughness = 0.8
	Grounding.refresh(out, plain)
	check(is_equal_approx(out.get_shader_parameter("roughness"), 0.8), "refresh")
	var wall := StandardMaterial3D.new()
	wall.cull_mode = BaseMaterial3D.CULL_DISABLED
	wall.uv1_triplanar = true
	wall.uv1_world_triplanar = true
	wall.uv1_scale = Vector3.ONE * 0.28
	wall.normal_enabled = true
	wall.normal_texture = ImageTexture.create_from_image(Image.create(2, 2, false, Image.FORMAT_RGB8))
	wall.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	wall.alpha_scissor_threshold = 0.42
	wall.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	wall.emission_enabled = true
	wall.emission = Color(1.0, 0.5, 0.25)
	wall.emission_energy_multiplier = 2.0
	var code := Grounding.variant(wall)
	for token in ["cull_disabled", "ANKA_SCISSOR", "ANKA_TRIPLANAR", "ANKA_NORMAL", "ANKA_SHARP"]:
		check(code.contains(token), "wall variant lacks " + token)
	var dressed := Grounding.convert(wall, shaders)
	check(dressed != null and shaders.size() == 2 and dressed.get_shader_parameter("uv1_scale") == wall.uv1_scale
			and is_equal_approx(dressed.get_shader_parameter("alpha_scissor_threshold"), 0.42)
			and dressed.get_shader_parameter("texture_normal") == wall.normal_texture
			and is_equal_approx(dressed.get_shader_parameter("emission_energy"), 2.0), "wall parameters")
	# Glass, and cloth with a second layer over a mask.
	var glass := StandardMaterial3D.new()
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.albedo_color = Color(0.5, 0.8, 0.8, 0.14)
	var pane := Grounding.convert(glass, shaders)
	check(pane != null and pane.shader.code.contains("ANKA_ALPHA") and is_equal_approx((pane.get_shader_parameter("albedo") as Color).a, 0.14), "glass parameters")
	var apron := StandardMaterial3D.new()
	apron.detail_enabled = true
	apron.detail_mask = wall.normal_texture
	apron.detail_albedo = wall.normal_texture
	var worn := Grounding.convert(apron, shaders)
	check(worn != null and worn.shader.code.contains("ANKA_DETAIL") and worn.get_shader_parameter("detail_mask") == apron.detail_mask, "detail parameters")
	for variant_code in shaders:
		parses(variant_code, "anka_field_near", "surface variant")
	# Anything the surface shader has no code for is refused, not guessed.
	var refused := {
		"shading_mode": func(m): m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED,
		"transparency": func(m): m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS,
		"detail": func(m): m.detail_enabled = true; m.detail_blend_mode = BaseMaterial3D.BLEND_MODE_ADD,
		"ao_enabled": func(m): m.ao_enabled = true,
		"diffuse_mode": func(m): m.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT,
		"texture maps": func(m): m.roughness_texture = wall.normal_texture,
		"uv1_triplanar": func(m): m.uv1_triplanar = true,
		"texture_repeat": func(m): m.texture_repeat = false,
		"backlight_enabled": func(m): m.backlight_enabled = true,
	}
	for reason in refused:
		var odd := StandardMaterial3D.new()
		refused[reason].call(odd)
		check(Grounding.obstacle(odd) == reason and Grounding.convert(odd, shaders) == null, "%s gave %s" % [reason, Grounding.obstacle(odd)])
	check(shaders.size() == 4, "a refused material made a shader")
	print("anka environment ", "FAILED" if failed else "passed")
	quit(1 if failed else 0)
