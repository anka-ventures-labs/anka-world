shader_type spatial;
render_mode cull_back;
// The finish of cast and painted members from shapes.gd: a tint, the relief
// of a photographed surface, and paint worn through to what is under it.
// COLOR.a says how much people touch a part, from 0 to 1.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "res://addons/anka_world/environment/bounce.gdshaderinc"
// Grain seen through the finish, as tone around its own average.
uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform vec3 grain_mean : source_color = vec3(1.0);
uniform float grain_share = 0.5;
uniform vec2 grain_scale = vec2(1.0);
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float relief_depth = 0.0;
// Bare material where the finish is gone, and how far wear has got.
uniform vec3 bare : source_color = vec3(0.36, 0.31, 0.26);
uniform float wear = 0.0;
uniform float rough = 0.7;
uniform float gloss = 0.5;
uniform float rain = 0.0;
varying vec3 place;
varying float member;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Each instance takes its own stretch of the photograph.
	vec3 o = MODEL_MATRIX[3].xyz;
	member = fract(sin(dot(o.xz, vec2(12.9898, 78.233))) * 43758.5453);
	TANGENT = normalize(cross(NORMAL, abs(NORMAL.y) > 0.7 ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0)));
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	vec2 at = UV * grain_scale + vec2(member * 7.0, member * 3.0);
	vec3 photo = texture(grain, at).rgb;
	vec3 tone = photo / max(grain_mean, vec3(0.01));
	float patchy = dot(texture(grain, at * 0.23 + 0.31).rgb / max(grain_mean, vec3(0.01)), vec3(0.333));
	// Colour casts in the photograph belong to its own material.
	ALBEDO = COLOR.rgb * mix(vec3(1.0), mix(vec3(dot(tone, vec3(0.333))), tone, 0.3), grain_share);
	// Paint goes first where hands and clothes rub, along the raised grain.
	float high = dot(tone, vec3(0.333)) * 0.6 + patchy * 0.4;
	float worn = smoothstep(1.12, 0.92, high + (1.0 - wear * COLOR.a) * 0.9);
	ALBEDO = mix(ALBEDO, bare * mix(vec3(dot(tone, vec3(0.333))), tone, 0.15), worn);
	vec3 up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	float wet = rain * smoothstep(-0.2, 0.8, up.y);
	ALBEDO *= 1.0 - 0.32 * wet;
	ROUGHNESS = mix(mix(rough, 0.86, worn), 0.16, wet * 0.8);
	SPECULAR = gloss;
	NORMAL_MAP = texture(relief, at).rgb;
	NORMAL_MAP_DEPTH = relief_depth;
	vec4 env = anka_field(place);
	vec2 cover = anka_field_occlusion(env.x, env.y);
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
	AnkaBounce near = anka_bounce_at(place, up);
	IRRADIANCE = vec4(anka_bounce_light(near, up), near.weight);
	RADIANCE = vec4(anka_bounce_light(near, reflect(-(INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, up)), near.weight);
	AO = mix(AO, 1.0, near.weight);
}
