// An opaque standard surface that stands in the environment field: the
// part of BaseMaterial3D a baked place uses, with sky share and canopy
// shade added. grounding.gd picks the variant and copies the parameters.
// Variants: ANKA_SCISSOR, ANKA_TRIPLANAR (world space), ANKA_NORMAL,
// ANKA_SHARP (anisotropic filtering). Parameter names follow the engine's
// generated standard shader.
#include "res://addons/anka_world/environment/field.gdshaderinc"

uniform vec4 albedo : source_color = vec4(1.0);
#ifdef ANKA_SHARP
uniform sampler2D texture_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
#else
uniform sampler2D texture_albedo : source_color, filter_linear_mipmap, repeat_enable, hint_default_white;
#endif
// Multiply albedo by the vertex colour, taken as linear.
uniform bool vertex_tint = false;
uniform float roughness : hint_range(0.0, 1.0) = 1.0;
uniform float metallic : hint_range(0.0, 1.0) = 0.0;
uniform float specular : hint_range(0.0, 1.0) = 0.5;
uniform vec4 emission : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_energy = 0.0;
uniform vec3 uv1_scale = vec3(1.0);
uniform vec3 uv1_offset = vec3(0.0);
#ifdef ANKA_NORMAL
#ifdef ANKA_SHARP
uniform sampler2D texture_normal : hint_roughness_normal, filter_linear_mipmap_anisotropic, repeat_enable;
#else
uniform sampler2D texture_normal : hint_roughness_normal, filter_linear_mipmap, repeat_enable;
#endif
uniform float normal_scale = 1.0;
#endif
#ifdef ANKA_SCISSOR
uniform float alpha_scissor_threshold : hint_range(0.0, 1.0) = 0.5;
#endif

varying vec3 anka_place;
#ifdef ANKA_TRIPLANAR
varying vec3 anka_tri_at;
varying vec3 anka_tri_weight;

vec4 anka_triplanar(sampler2D map, vec3 weight, vec3 at) {
	vec4 c = texture(map, at.xy) * weight.z;
	c += texture(map, at.xz) * weight.y;
	c += texture(map, at.zy * vec2(-1.0, 1.0)) * weight.x;
	return c;
}
#endif

void vertex() {
	anka_place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
#ifdef ANKA_TRIPLANAR
	// The engine's world triplanar frame, so a converted wall keeps its
	// texture where the standard material put it.
	vec3 normal = MODEL_NORMAL_MATRIX * NORMAL;
	TANGENT = vec3(0.0, 0.0, -1.0) * abs(normal.x);
	TANGENT += vec3(1.0, 0.0, 0.0) * abs(normal.y);
	TANGENT += vec3(1.0, 0.0, 0.0) * abs(normal.z);
	TANGENT = inverse(MODEL_NORMAL_MATRIX) * normalize(TANGENT);
	BINORMAL = vec3(0.0, 1.0, 0.0) * abs(normal.x);
	BINORMAL += vec3(0.0, 0.0, -1.0) * abs(normal.y);
	BINORMAL += vec3(0.0, 1.0, 0.0) * abs(normal.z);
	BINORMAL = inverse(MODEL_NORMAL_MATRIX) * normalize(BINORMAL);
	anka_tri_weight = abs(normal);
	anka_tri_weight /= dot(anka_tri_weight, vec3(1.0));
	anka_tri_at = anka_place * uv1_scale + uv1_offset;
	anka_tri_at *= vec3(1.0, -1.0, 1.0);
#else
	UV = UV * uv1_scale.xy + uv1_offset.xy;
#endif
}

void fragment() {
#ifdef ANKA_TRIPLANAR
	vec4 base = anka_triplanar(texture_albedo, anka_tri_weight, anka_tri_at);
#else
	vec4 base = texture(texture_albedo, UV);
#endif
	if (vertex_tint) {
		base *= COLOR;
	}
	ALBEDO = albedo.rgb * base.rgb;
	METALLIC = metallic;
	SPECULAR = specular;
	ROUGHNESS = roughness;
#ifdef ANKA_NORMAL
#ifdef ANKA_TRIPLANAR
	NORMAL_MAP = anka_triplanar(texture_normal, anka_tri_weight, anka_tri_at).rgb;
#else
	NORMAL_MAP = texture(texture_normal, UV).rgb;
#endif
	NORMAL_MAP_DEPTH = normal_scale;
#endif
	EMISSION = emission.rgb * emission_energy;
#ifdef ANKA_SCISSOR
	ALPHA *= albedo.a * base.a;
	ALPHA_SCISSOR_THRESHOLD = alpha_scissor_threshold;
#endif
	vec2 anka_light = anka_field_surface(anka_place, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 anka_cover = anka_field_occlusion(anka_light.x, anka_light.y);
	AO = anka_cover.x;
	AO_LIGHT_AFFECT = anka_cover.y;
}
