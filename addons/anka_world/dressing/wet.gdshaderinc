// Rain standing on a car's outside, in the body's own metres so the beads
// ride with it. xy leans the normal, z is how much water covers the point.
float bead_seed(vec2 p) {
	vec3 s = fract(p.xyx * .1031);
	s += dot(s, s.yzx + 33.33);
	return fract((s.x + s.y) * s.z);
}

vec3 beads(vec3 at, float wetness) {
	vec2 st = (at.xz + at.y * vec2(.63, 1.1)) * 78.;
	// Beads a pixel cannot hold only soften the shine.
	float seen = 1. - smoothstep(.26, .82, length(fwidth(st)));
	float n = bead_seed(floor(st));
	vec2 d = fract(st) - .17 - .65 * vec2(n, bead_seed(floor(st) + 35.));
	d.y *= .78;
	float r = length(d);
	return vec3(d, seen * wetness * (1. - smoothstep(.04, .19, r)) * smoothstep(.17, .47, n));
}
