shader_type spatial;
render_mode cull_back;
// A scanned or plain surface that gets wet. Made from a standard material by wet.gd.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "res://addons/anka_world/weather/wet.gdshaderinc"
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D texture_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D texture_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D texture_arm : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform float roughness = 1.0;
uniform float metallic = 0.0;
uniform float specular = 0.5;
uniform vec3 repeats = vec3(1.0);
// How the picture lies: 0 by the mesh's own layout, 1 by place in the world from three sides, 2 by place from above.
uniform int lies = 1;
varying vec3 place;
varying vec3 facing;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	facing = n;
	if (lies > 0) {
		// The frame of the engine's own world triplanar mapping.
		vec3 a = abs(n);
		TANGENT = inverse(MODEL_NORMAL_MATRIX) * normalize(vec3(a.y + a.z, 0.0, -a.x));
		BINORMAL = inverse(MODEL_NORMAL_MATRIX) * normalize(vec3(0.0, a.x + a.z, -a.y));
	} else UV *= repeats.xy;
}

vec4 lay(sampler2D map, vec3 at, vec3 share, vec2 uv) {
	if (lies == 0) return texture(map, uv);
	vec4 top = texture(map, at.xz);
	if (lies == 2) return top;
	return texture(map, at.xy) * share.z + top * share.y + texture(map, at.zy * vec2(-1.0, 1.0)) * share.x;
}

void fragment() {
	vec3 at = place * repeats * vec3(1.0, -1.0, 1.0);
	at.xz += fract(anka_origin * repeats.xz);
	vec3 share = pow(abs(facing), vec3(8.0));
	share /= dot(share, vec3(1.0));
	vec4 base = lay(texture_albedo, at, share, UV);
	vec3 arm = lay(texture_arm, at, share, UV).rgb;
	vec3 colour = base.rgb * albedo.rgb;
	float rough = arm.g * roughness;
	float shine = specular;
	vec3 up = normalize(facing);
	// Light stones stand out of the water before dark gaps.
	vec2 water = anka_wet_water(place, up, clamp(dot(base.rgb, vec3(0.35)) * 2.0, 0.0, 1.0));
	anka_wet_look(water, colour, rough, shine);
	ALBEDO = colour;
	ROUGHNESS = rough;
	SPECULAR = shine;
	METALLIC = arm.b * metallic;
	NORMAL_MAP = lay(texture_normal, at, share, UV).rgb;
	NORMAL_MAP_DEPTH = 1.0 - 0.95 * water.y - 0.25 * water.x * (1.0 - water.y);
	float far = length(VERTEX);
	if (falling > 0.0 && water.y > 0.05 && far < 16.0) {
		vec2 ring = anka_wet_rings(place.xz) * water.y * (1.0 - smoothstep(8.0, 16.0, far)) * 0.35;
		NORMAL_MAP.xy += vec2(ring.x, -ring.y) * 0.5;
		NORMAL_MAP_DEPTH = 1.0;
	}
	vec2 light = anka_field_surface(place, up);
	vec2 cover = anka_field_occlusion(light.x, light.y);
	AO = min(arm.r, cover.x);
	AO_LIGHT_AFFECT = cover.y;
}
