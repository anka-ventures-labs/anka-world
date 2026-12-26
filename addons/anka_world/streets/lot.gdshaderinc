// Ground of a car park: a scan's grain over a finish's own colour, the stains of an aerial photograph in the vertex colour, and paint worn off the stones. lot.gd sets it.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "res://addons/anka_world/weather/wet.gdshaderinc"
#ifdef LOT_WORN
#include "res://addons/anka_world/streets/worn.gdshaderinc"
#endif
uniform vec3 colour : source_color = vec3(0.2);
uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
// The grain's own mean, linear, so that the finish keeps its colour.
uniform vec3 mean = vec3(1.0);
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float metres = 2.0;      // that the scan covers
uniform float depth = 1.0;
uniform float rough = 0.92;
uniform float strength = 1.0;    // of the grain
// Slabs: metres between joints along and across, 0 for none.
uniform vec2 joints = vec2(0.0);
uniform float worn : hint_range(0.0, 1.0) = 0.0;
varying vec3 place;
varying float stain;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	stain = COLOR.r * 2.0;
	TANGENT = vec3(1.0, 0.0, 0.0);
	BINORMAL = vec3(0.0, 0.0, 1.0);
#ifdef LOT_PAINT
	// Nearer to the eye by a share of the way, which a depth buffer can tell apart at any distance.
	vec4 seen = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	seen.xyz *= 1.0 - 0.0015;
	POSITION = PROJECTION_MATRIX * seen;
#endif
}

float joint(float at, float every) {
	if (every <= 0.0) return 0.0;
	float off = abs(fract(at / every + 0.5) - 0.5) * every;
	float wide = max(fwidth(at), 0.004);
	return (1.0 - smoothstep(0.004, 0.004 + wide, off)) * min(1.0, 0.008 / wide);
}

void fragment() {
	// Two layings of the scan, so that it does not repeat across a wide yard.
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	// On an upright face, a kerb or a low wall, it lies in the face: seen from above it would run down in streaks.
	vec2 lie = up.y > 0.5 ? place.xz : UV;
	vec2 a = lie / metres;
	vec2 b = mat2(vec2(0.79, 0.61), vec2(-0.61, 0.79)) * lie / (metres * 1.37) + 0.31;
	float which = smoothstep(0.35, 0.65, anka_wet_noise(lie * 0.45));
	vec3 scan = mix(texture(grain, a).rgb, texture(grain, b).rgb, which) / mean;
	float light = dot(scan, vec3(0.3333));
	vec3 base = colour * mix(vec3(1.0), scan, strength);
	base *= stain * mix(0.93, 1.07, anka_wet_noise(lie * 1.9));
#ifdef LOT_WORN
	base *= anka_worn(UV);
#endif
	float gap = max(joint(UV.x, joints.x), joint(UV.y, joints.y));
	base *= 1.0 - 0.55 * gap;
#ifdef LOT_PAINT
	// It goes first where tyres turn, and from the tops of the stones. Far off only its share is left.
	float patchy = mix(anka_wet_noise(place.xz * 0.9), anka_wet_noise(place.xz * 5.0), 0.45);
	float gone = worn * 1.25 - 0.55 * patchy + 0.22 * (light - 1.0);
	float keep = 1.0 - smoothstep(0.28, 0.62, gone);
	ALPHA = keep * 0.92;
#endif
	float roughness = rough;
	float specular = 0.4;
	vec2 water = anka_wet_water(place, up, clamp(light * 0.5, 0.0, 1.0));
	anka_wet_look(water, base, roughness, specular);
	ALBEDO = base;
	ROUGHNESS = roughness;
	SPECULAR = specular;
	if (up.y > 0.5) {
		NORMAL_MAP = texture(relief, a).rgb;
		NORMAL_MAP_DEPTH = depth * (1.0 - which) * (1.0 - 0.95 * water.y);
		float far = length(VERTEX);
		if (falling > 0.0 && water.y > 0.05 && far < 16.0) {
			vec2 ring = anka_wet_rings(place.xz) * water.y * (1.0 - smoothstep(8.0, 16.0, far)) * 0.35;
			NORMAL_MAP.xy += vec2(ring.x, -ring.y) * 0.5;
			NORMAL_MAP_DEPTH = 1.0;
		}
	}
	vec2 field = anka_field_surface(place, up);
	vec2 cover = anka_field_occlusion(field.x, field.y);
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
}
