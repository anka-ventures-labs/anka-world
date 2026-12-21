shader_type canvas_item;
render_mode unshaded, blend_disabled;
// One-off bake of wind ripples in dry sand: a square that repeats in both
// directions, drawn once by sand_relief.gd.
//
// Ripples are not stripes. Their crests wander, end and fork. Here seven
// wave trains of nearly the same length and heading are added as complex
// numbers. Where they cancel the sum passes through zero, its phase is
// undefined, and a crest ends or splits in two there, as real ripple
// defects do. Every train fits the square a whole number of times, so the
// pattern repeats without a seam.
//
// The wind blows along +x: the long, gentle slope faces -x and the short
// lee slope faces +x. Channels as sand_tread.gdshader, except alpha, which
// is one on a crest and zero in a trough (coarse grains gather on crests).
uniform float tile = 2.4;
uniform int waves = 32;
uniform int seed = 3;
uniform float height = 0.0045;
uniform float height_range = 0.16;
uniform float texel = 0.002;

uint mix_bits(uint x) {
	x ^= x >> 16u;
	x *= 0x7feb352du;
	x ^= x >> 15u;
	x *= 0x846ca68bu;
	x ^= x >> 16u;
	return x;
}

float one(uint n) {
	return float(mix_bits(n * 0x9e3779b9u + uint(seed) * 0x85ebca6bu) >> 8u) / 16777216.0;
}

// Height in metres and the crest share at p.
vec2 surface(vec2 p) {
	// Whole wave counts across the square, along and across the wind.
	const ivec2 offsets[7] = ivec2[7](ivec2(0, 0), ivec2(-1, 3), ivec2(1, -2), ivec2(-2, -4),
			ivec2(2, 2), ivec2(-1, -6), ivec2(1, 5));
	const float weights[7] = float[7](1.0, 0.8, 0.7, 0.6, 0.55, 0.45, 0.4);
	vec2 q = p / tile * TAU;
	vec2 sum = vec2(0.0);
	for (int i = 0; i < 7; i++) {
		float phase = dot(vec2(ivec2(waves, 0) + offsets[i]), q) + TAU * one(uint(i) + 31u);
		sum += weights[i] * vec2(cos(phase), sin(phase));
	}
	float strength = length(sum) / 4.5;
	float phase = atan(sum.y, sum.x);
	// Leaning the wave toward +x makes the lee slope the steep one.
	float profile = sin(phase) + 0.27 * sin(2.0 * phase + 1.5708);
	float grown = smoothstep(0.03, 0.4, strength) * (0.55 + 0.45 * min(strength, 1.0));
	return vec2(height * grown * profile, grown * (0.5 + 0.5 * sin(phase)));
}

void fragment() {
	vec2 p = UV * tile;
	float e = texel * tile * 0.5;
	vec2 here = surface(p);
	float dx = (surface(p + vec2(e, 0.0)).x - here.x) / e;
	float dy = (surface(p + vec2(0.0, e)).x - here.x) / e;
	COLOR = vec4(clamp(0.5 + 0.5 * dx, 0.0, 1.0), clamp(0.5 + 0.5 * dy, 0.0, 1.0),
			clamp(0.5 + here.x / height_range, 0.0, 1.0), here.y);
}
