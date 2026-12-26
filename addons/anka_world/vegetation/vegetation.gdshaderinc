// Shared by everything that takes part in the near ring of vegetation: the
// kits a stand draws, the cover scattered between them and any far form
// (a card, an impostor) that hands its plant to a kit close to the eye.
// stand.gd and cover.gd keep these in step. Unset, there is no near ring:
// far forms draw everywhere and nothing else draws at all.

// The eye the ring is centred on. Not CAMERA_POSITION_WORLD, which is the
// light's own camera while a shadow map is drawn.
uniform vec3 anka_stand_eye = vec3(0.0);
// Radius inside which a plant is drawn as its kit, and the width of the
// band over which the two forms trade places. A zero radius means no kits.
uniform vec2 anka_stand_ring = vec2(0.0, 1.0);

// Interleaved gradient noise over pixels, 0 to 1. Two forms that test the
// same pixel against the same share never both draw it or both leave it.
float anka_dither(vec2 pixel) {
	return fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));
}

// Share of a plant rooted here that is still its far form: 1 beyond the
// ring, 0 well inside it.
float anka_stand_far(vec3 root) {
	if (anka_stand_ring.x <= 0.0) {
		return 1.0;
	}
	return smoothstep(anka_stand_ring.x - anka_stand_ring.y, anka_stand_ring.x,
			distance(root, anka_stand_eye));
}

// A far form keeps this fragment. Its kit keeps exactly the others.
bool anka_stand_far_keeps(vec3 root, vec2 pixel) {
	return anka_stand_far(root) > anka_dither(pixel);
}

// Whole-number hashes, so a place keeps its plants wherever the eye is.
uint anka_hash(uint x) {
	x ^= x >> 16u;
	x *= 0x7feb352du;
	x ^= x >> 15u;
	x *= 0x846ca68bu;
	x ^= x >> 16u;
	return x;
}

// Four independent values in 0 to 1 for a grid cell and a salt.
vec4 anka_cell_hash(ivec2 cell, uint salt) {
	uint a = anka_hash(uint(cell.x) * 0x9e3779b9u + anka_hash(uint(cell.y) + salt * 0x85ebca6bu));
	uint b = anka_hash(a + 0x68bc21ebu);
	uint c = anka_hash(b + 0x02e5be93u);
	uint d = anka_hash(c + 0x967a889bu);
	return vec4(float(a >> 8u), float(b >> 8u), float(c >> 8u), float(d >> 8u)) / 16777216.0;
}

// Smooth value noise over metres, 0 to 1, for patches that are never one
// density for long.
float anka_patch(vec2 at, float scale, uint salt) {
	vec2 p = at / scale;
	ivec2 i = ivec2(floor(p));
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = anka_cell_hash(i, salt).x;
	float b = anka_cell_hash(i + ivec2(1, 0), salt).x;
	float c = anka_cell_hash(i + ivec2(0, 1), salt).x;
	float d = anka_cell_hash(i + ivec2(1, 1), salt).x;
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// Large lawns are no carpet: some stretches are yellower and lighter, others deep green, and one sees it from afar more than any blade. `stretch` holds the tint that the
// yellowest stretches have against the greenest, and how many metres they are wide, 0 for none. The mean stays.
// `share` of it is let be: on a lawn no wider than a few stretches they read as stains.
vec3 anka_lawn_tint(vec2 at, vec4 stretch, float share) {
	if (stretch.w <= 0.0) return vec3(1.0);
	float n = anka_patch(at, stretch.w, 61u) * 0.62 + anka_patch(at + 17.0, stretch.w * 0.43, 62u) * 0.38;
	return pow(stretch.rgb, vec3((smoothstep(0.18, 0.82, n) - 0.5) * share));
}
vec3 anka_lawn_tint(vec2 at, vec4 stretch) { return anka_lawn_tint(at, stretch, 1.0); }
