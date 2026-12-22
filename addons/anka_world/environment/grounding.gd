extends RefCounted
## Gives a standard material the environment field's occlusion.
##
## A BaseMaterial3D cannot include field.gdshaderinc, and the engine does
## not let a script read the shader it generates for one. convert() reads
## the material's public properties instead and returns a ShaderMaterial
## on surface.gdshaderinc that draws the same, or null when the material
## uses anything that shader does not cover. Nothing is approximated
## silently: an unsupported material keeps drawing as it did.

const BODY := "res://addons/anka_world/environment/surface.gdshaderinc"

# Feature switches that must be off, since surface.gdshaderinc has no code
# for them.
const UNSUPPORTED := [
	"ao_enabled", "rim_enabled", "clearcoat_enabled", "anisotropy_enabled",
	"heightmap_enabled", "subsurf_scatter_enabled", "backlight_enabled",
	"refraction_enabled", "no_depth_test", "use_point_size",
	"fixed_size", "grow", "proximity_fade_enabled", "vertex_color_is_srgb",
	"albedo_texture_force_srgb", "albedo_texture_msdf", "uv2_triplanar",
	"disable_receive_shadows", "shadow_to_opacity", "disable_ambient_light",
	"disable_fog", "use_particle_trails", "billboard_keep_scale",
]


## Why a material cannot be converted, or "" when it can.
static func obstacle(m: BaseMaterial3D) -> String:
	for feature in UNSUPPORTED:
		if m.get(feature):
			return feature
	if m.shading_mode != BaseMaterial3D.SHADING_MODE_PER_PIXEL: return "shading_mode"
	if m.blend_mode != BaseMaterial3D.BLEND_MODE_MIX: return "blend_mode"
	if m.diffuse_mode != BaseMaterial3D.DIFFUSE_BURLEY: return "diffuse_mode"
	if m.specular_mode != BaseMaterial3D.SPECULAR_SCHLICK_GGX: return "specular_mode"
	if m.depth_draw_mode != BaseMaterial3D.DEPTH_DRAW_OPAQUE_ONLY: return "depth_draw_mode"
	if m.billboard_mode != BaseMaterial3D.BILLBOARD_DISABLED: return "billboard_mode"
	if m.distance_fade_mode != BaseMaterial3D.DISTANCE_FADE_DISABLED: return "distance_fade_mode"
	if not m.transparency in [BaseMaterial3D.TRANSPARENCY_DISABLED, BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR, BaseMaterial3D.TRANSPARENCY_ALPHA]: return "transparency"
	if not m.cull_mode in [BaseMaterial3D.CULL_BACK, BaseMaterial3D.CULL_DISABLED]: return "cull_mode"
	if not m.texture_filter in [BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS, BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC]: return "texture_filter"
	if not m.texture_repeat: return "texture_repeat"
	if m.metallic_texture or m.roughness_texture or m.emission_texture: return "texture maps"
	if m.emission_enabled and m.emission_operator != BaseMaterial3D.EMISSION_OP_ADD: return "emission_operator"
	if m.normal_enabled and m.normal_texture == null: return "normal_texture"
	if m.uv1_triplanar and (not m.uv1_world_triplanar or m.uv1_triplanar_sharpness != 1.0): return "uv1_triplanar"
	if m is ORMMaterial3D: return "ORMMaterial3D"
	if m.detail_enabled and (m.detail_blend_mode != BaseMaterial3D.BLEND_MODE_MIX or m.detail_uv_layer != BaseMaterial3D.DETAIL_UV_1 or m.detail_normal or m.uv1_triplanar): return "detail"
	return ""


## The variant of surface.gdshaderinc a material needs, as shader text.
static func variant(m: BaseMaterial3D) -> String:
	var code := "shader_type spatial;\nrender_mode %s;\n" % ("cull_disabled" if m.cull_mode == BaseMaterial3D.CULL_DISABLED else "cull_back")
	if m.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
		code += "#define ANKA_SCISSOR\n"
	if m.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA:
		code += "#define ANKA_ALPHA\n"
	if m.uv1_triplanar:
		code += "#define ANKA_TRIPLANAR\n"
	if m.normal_enabled:
		code += "#define ANKA_NORMAL\n"
	if m.detail_enabled:
		code += "#define ANKA_DETAIL\n"
	if m.texture_filter == BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC:
		code += "#define ANKA_SHARP\n"
	return code + "#include \"%s\"\n" % BODY


## A ShaderMaterial that draws as source does and reads the field, or null.
## shaders is the caller's cache, keyed by variant, so materials with the
## same features share one shader.
static func convert(source: BaseMaterial3D, shaders: Dictionary) -> ShaderMaterial:
	if not obstacle(source).is_empty():
		return null
	var code := variant(source)
	if not shaders.has(code):
		var shader := Shader.new()
		shader.code = code
		shaders[code] = shader
	var out := ShaderMaterial.new()
	out.shader = shaders[code]
	out.resource_name = source.resource_name
	out.render_priority = source.render_priority
	refresh(out, source)
	return out


## Copy the parameters again after the source material has changed.
static func refresh(target: ShaderMaterial, m: BaseMaterial3D) -> void:
	target.set_shader_parameter("albedo", m.albedo_color)
	target.set_shader_parameter("texture_albedo", m.albedo_texture)
	target.set_shader_parameter("vertex_tint", m.vertex_color_use_as_albedo)
	target.set_shader_parameter("roughness", m.roughness)
	target.set_shader_parameter("metallic", m.metallic)
	target.set_shader_parameter("specular", m.metallic_specular)
	target.set_shader_parameter("emission", m.emission if m.emission_enabled else Color.BLACK)
	target.set_shader_parameter("emission_energy", m.emission_energy_multiplier if m.emission_enabled else 0.0)
	target.set_shader_parameter("uv1_scale", m.uv1_scale)
	target.set_shader_parameter("uv1_offset", m.uv1_offset)
	if m.normal_enabled:
		target.set_shader_parameter("texture_normal", m.normal_texture)
		target.set_shader_parameter("normal_scale", m.normal_scale)
	if m.detail_enabled:
		target.set_shader_parameter("detail_albedo", m.detail_albedo)
		target.set_shader_parameter("detail_mask", m.detail_mask)
	if m.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
		target.set_shader_parameter("alpha_scissor_threshold", m.alpha_scissor_threshold)
