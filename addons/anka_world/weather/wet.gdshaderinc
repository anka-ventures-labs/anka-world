// Rain on ground, walls and stone. A wet surface is darker, because light that enters the film comes back less, and it mirrors at a
// low angle. Water first fills the pores, then stands in the low places.
#include "res://addons/anka_world/weather/shelter.gdshaderinc"
#include "res://addons/anka_world/onward/origin.gdshaderinc"
uniform float wet = 0.0;         // how much water lies, 0 to 1
uniform float falling = 0.0;     // how hard it rains now
uniform float seconds = 0.0;
uniform float puddles = 1.0;     // 0 for ground that drains
uniform float porous = 1.0;      // 0 for glass and glaze, which do not darken

float anka_wet_dice(vec2 p) {
	vec3 v = fract(p.xyx * 0.1031);
	v += dot(v, v.yzx + 33.33);
	return fract((v.x + v.y) * v.z);
}

float anka_wet_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(anka_wet_dice(i), anka_wet_dice(i + vec2(1.0, 0.0)), f.x),
		mix(anka_wet_dice(i + vec2(0.0, 1.0)), anka_wet_dice(i + vec2(1.0, 1.0)), f.x), f.y);
}

// How much water stands at a place: x the film over everything, y a puddle that hides the grain. `rough_height` is the surface's own height,
// 0 to 1, so that stones come out of the water before the gaps between them.
vec2 anka_wet_water(vec3 world, vec3 normal, float rough_height) {
	float open = wet * (anka_sheltered(world + vec3(0.0, 0.02, 0.0)) ? 0.0 : 1.0);
	float level = smoothstep(0.55, 0.95, normal.y);
	vec2 anka_at = world.xz + anka_origin;
	float low = mix(anka_wet_noise(anka_at * 0.11), anka_wet_noise(anka_at * 0.37 + 7.3), 0.38);
	float stands = smoothstep(0.52, 0.7, low - 0.1 * (rough_height - 0.5) + 0.06 * (open - 1.0)) * level * puddles * open;
	// Walls get a share of what the ground gets.
	return vec2(open * mix(0.45, mix(0.34, 1.0, stands), level), stands);
}

// Rings where drops fall into a puddle, as a slope of the surface.
vec2 anka_wet_rings(vec2 metres) {
	vec2 slope = vec2(0.0);
	for (int i = 0; i < 2; ++i) {
		vec2 st = metres * (i == 0 ? 4.3 : 5.9) + float(i) * 17.3;
		vec2 cell = floor(st);
		float dice = anka_wet_dice(cell);
		float life = fract(seconds * 1.6 + dice * 9.0);
		vec2 d = fract(st) - 0.5 - 0.3 * (vec2(dice, anka_wet_dice(cell + 41.0)) - 0.5);
		float r = length(d);
		float ring = exp(-pow((r - life * 0.4) * 26.0, 2.0)) * (1.0 - life) * step(dice, falling);
		slope += d / max(r, 0.001) * ring * sign(r - life * 0.4);
	}
	return slope;
}

void anka_wet_look(vec2 water, inout vec3 colour, inout float roughness, inout float specular) {
	colour *= 1.0 - porous * (0.32 * wet * step(0.0001, water.x) + 0.21 * water.x);
	roughness = mix(roughness, mix(0.115, 0.03, water.y), water.x);
	specular = mix(specular, 0.48, water.x);
}
