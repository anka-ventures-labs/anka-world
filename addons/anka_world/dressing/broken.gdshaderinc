// Panes and lamps that broke, by the box each lies in, and cracks in glass that holds together. From vehicles/wreck.gd.
const int MOST_GONE = 16;
const int MOST_CRACKS = 8;
uniform int gones = 0;
uniform vec3 gone_at[MOST_GONE];
uniform vec3 gone_half[MOST_GONE];
uniform int cracks = 0;
// Where, and how far they run.
uniform vec4 crack[MOST_CRACKS];

bool is_gone(vec3 p) {
	for (int i = 0; i < gones; i++) if (all(lessThan(abs(p - gone_at[i]), gone_half[i]))) return true;
	return false;
}

float crack_seed(float n) { return fract(sin(n * 91.3458) * 47453.5453); }

// How much of the light a crack takes away here, 0 to 1. Rays from the place that was struck, straight from ring to ring, and pieces of rings between them.
float cracked(vec3 p, vec3 n) {
	float out_ = 0.;
	float pixel = max(length(fwidth(p)), .0002);
	for (int i = 0; i < cracks; i++) {
		vec3 d = p - crack[i].xyz;
		float r = length(d), far = crack[i].w;
		if (r > far) continue;
		vec3 a = normalize(cross(n, abs(n.x) < .9 ? vec3(1., 0., 0.) : vec3(0., 0., 1.))), b = cross(n, a);
		float seed = float(i) * 17. + floor(crack[i].x * 31.);
		float many = 13. + floor(crack_seed(seed) * 7.);
		float turn = atan(dot(d, b), dot(d, a)) / TAU * many;
		// Each ray leaves at its own angle and bends a little on its way.
		float sector = floor(turn);
		float line = 0.;
		for (float k = -1.; k < 2.; k += 1.) {
			float id = mod(sector + k, many) + seed;
			float aim = sector + k + .5 + .7 * (crack_seed(id) - .5) + .35 * (crack_seed(id + 5.) - .5) * r / max(far, .1);
			float reach = far * (.22 + .78 * crack_seed(id + 9.) * crack_seed(id + 3.));
			float off = abs(turn - aim) / many * TAU * r;
			line = max(line, (1. - smoothstep(0., max(.0011, pixel), off)) * step(r, reach));
		}
		// Rings lie close together where it was struck, and no two pieces at the same distance.
		float grow = log(1. + r * 60.) * 3.4;
		float piece = floor(turn + .5) + floor(grow) * 31.;
		float place = floor(grow) + .2 + .6 * crack_seed(piece + seed);
		float gap = abs(grow - place) * (1. + r * 60.) / 204.;
		float ring = (1. - smoothstep(0., max(.0009, pixel), gap)) * step(r, min(far * .45, .2)) * step(.6, crack_seed(piece * 1.7 + seed));
		float crushed = (1. - smoothstep(.004, clamp(far * .09, .008, .03), r)) * .9;
		// Thinner than a pixel it only dims it.
		out_ = max(out_, max(max(line, ring) * clamp(.0013 / pixel, .12, .75), crushed));
	}
	return out_;
}
