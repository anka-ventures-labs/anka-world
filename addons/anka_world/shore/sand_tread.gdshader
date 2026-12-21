shader_type canvas_item;
render_mode unshaded, blend_disabled;
// One-off bake of trampled loose sand: a square that repeats in both
// directions, drawn once by sand_relief.gd and never again.
//
// Loose dry sand keeps no sole print. A foot leaves a soft bowl a little
// longer than itself with the sand it pushed out heaped round the edge, and
// the next foot to land there flattens what was under it. So the field is
// built the way a beach is: short runs of alternating steps, each run with
// its own heading, stride, size and weight, laid down one after another.
// A later step presses out whatever an earlier one left where they overlap.
// The earlier runs are old: wind and passing feet have widened and filled
// them, so the newest prints sit crisp on a ground of soft hollows.
//
// Red and green: slope of the surface along x and y, half at level, one at
// a rise of one in one, and past one where the sand is steeper than that. Blue: height, half at the untrodden surface, over
// `height_range` metres. Alpha: how open a point is to the sky, lower in a
// bowl.
uniform float tile = 9.6;
uniform int trails = 340;
// Share of runs, laid first, that are old and soft.
uniform float old_share = 0.8;
uniform int seed = 7;
uniform float height_range = 0.16;
// Share of runs that follow the square's x axis, the way people walk a
// shore, and how far in radians they stray from it.
uniform float along_share = 0.55;
uniform float along_spread = 0.5;
uniform float texel = 0.001;

uint mix_bits(uint x) {
	x ^= x >> 16u;
	x *= 0x7feb352du;
	x ^= x >> 15u;
	x *= 0x846ca68bu;
	x ^= x >> 16u;
	return x;
}

vec4 four(uint n) {
	uint a = mix_bits(n * 0x9e3779b9u + uint(seed) * 0x85ebca6bu);
	uint b = mix_bits(a + 0x68bc21ebu);
	uint c = mix_bits(b + 0x02e5be93u);
	uint d = mix_bits(c + 0x967a889bu);
	return vec4(float(a >> 8u), float(b >> 8u), float(c >> 8u), float(d >> 8u)) / 16777216.0;
}

// Smooth lumps that repeat across the square. cells is how many fit.
float lumps(vec2 p, int cells, uint salt) {
	vec2 q = p / tile * float(cells);
	ivec2 i = ivec2(floor(q));
	vec2 f = fract(q);
	f = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	float v[4];
	for (int n = 0; n < 4; n++) {
		ivec2 c = (i + ivec2(n & 1, n >> 1)) % cells;
		c += cells * ivec2(lessThan(c, ivec2(0)));
		v[n] = four(uint(c.x) + uint(c.y) * 4099u + salt * 65537u).x;
	}
	return mix(mix(v[0], v[1], f.x), mix(v[2], v[3], f.x), f.y) - 0.5;
}

// Height in metres at p, and how hard the sand here was last pressed.
vec2 surface(vec2 p) {
	// Untrodden sand is never flat: swells a stride or two across, and the
	// smaller lumps a foot leaves when it only glances.
	float h = 0.030 * lumps(p, 7, 11u) + 0.022 * lumps(p, 19, 12u) + 0.007 * lumps(p, 47, 13u);
	float pressed = 0.0;
	// No two bowls are one shape: the sand gives way unevenly.
	float uneven = 1.0 + 0.5 * lumps(p, 37, 14u) + 0.3 * lumps(p, 89, 15u);
	for (int i = 0; i < trails; i++) {
		vec4 a = four(uint(i) * 3u + 101u);
		vec2 d = p - a.xy * tile;
		d -= tile * round(d / tile);
		// The longest run reaches 2.5 metres from its middle.
		if (dot(d, d) > 8.4) {
			continue;
		}
		float age = float(i) < old_share * float(trails) ? 1.0 - float(i) / (old_share * float(trails)) : 0.0;
		vec4 b = four(uint(i) * 3u + 102u);
		vec4 c = four(uint(i) * 3u + 103u);
		float heading = c.x < along_share
				? (c.y - 0.5) * 2.0 * along_spread + (c.z < 0.5 ? 0.0 : PI)
				: a.z * TAU;
		vec2 dir = vec2(cos(heading), sin(heading));
		float stride = mix(0.58, 0.8, a.w);
		// Three to six steps: half a run stays under half the square, so
		// the nearest copy of a run is the only one that reaches a point.
		float count = 3.0 + floor(b.x * 3.999);
		float size = mix(0.82, 1.14, b.y) * (1.0 + 0.9 * age);
		float depth = mix(0.018, 0.045, b.z * b.z) * (1.0 - 0.5 * age);
		float drift = (b.w - 0.5) * 0.22;
		float u = dot(d, dir);
		float v = dot(d, vec2(-dir.y, dir.x));
		float mid = 0.5 * (count - 1.0);
		float nearest = clamp(round(u / stride + mid), 0.0, count - 1.0);
		for (int j = -1; j <= 1; j++) {
			float k = nearest + float(j);
			if (k < 0.0 || k > count - 1.0) {
				continue;
			}
			vec4 s = four(uint(i) * 131u + uint(k) + 7001u);
			float side = mod(k, 2.0) < 0.5 ? -1.0 : 1.0;
			vec2 at = vec2((k - mid) * stride + (s.x - 0.5) * 0.06, side * (0.085 * size + 0.03 * (s.y - 0.5)));
			float turn = side * 0.14 + drift * (k - mid) + (s.z - 0.5) * 0.3;
			vec2 q = vec2(u, v) - at;
			q = vec2(q.x * cos(turn) + q.y * sin(turn), -q.x * sin(turn) + q.y * cos(turn));
			// A foot is wider at the ball than at the heel.
			float along = q.x / (0.15 * size);
			// Dry sand runs back in from the sides, so the bowl is wider than the foot.
			float across = q.y / (0.082 * size * (1.0 + 0.2 * clamp(along, -1.0, 1.0)));
			float r = sqrt(along * along + across * across) * mix(uneven, 1.0, 0.3 * age);
			if (r > 2.4) {
				continue;
			}
			float bowl = 1.0 - smoothstep(0.1 - 0.1 * age, 1.35 + 0.3 * age, r);
			float cover = 1.0 - smoothstep(0.85, 1.5 + 0.3 * age, r);
			// Sand thrown back by the push-off lies thickest behind the toe.
			float heap = exp(-(r - 1.45) * (r - 1.45) * mix(5.0, 3.0, age)) * (0.55 + 0.45 * s.w) * (1.0 - 0.35 * clamp(along, -1.0, 1.0));
			// The heel and the ball sink further than the arch between them.
			float tread = 0.78 + 0.22 * cos(along * 2.3 + 0.5);
			// Sand thrown onto a heap that is already there runs off it.
			float room = 1.0 - smoothstep(0.0, 0.018, h);
			h = h * (1.0 - 0.7 * cover) + depth * (0.32 * heap * room - bowl * mix(tread, 1.0, age));
			pressed = max(pressed * (1.0 - cover), bowl * depth / 0.045);
		}
	}
	return vec2(h, pressed);
}

void fragment() {
	vec2 p = UV * tile;
	float e = texel * tile * 0.5;
	vec2 here = surface(p);
	float dx = (surface(p + vec2(e, 0.0)).x - here.x) / e;
	float dy = (surface(p + vec2(0.0, e)).x - here.x) / e;
	float open = 1.0 - 0.45 * smoothstep(0.004, 0.05, -here.x) - 0.1 * here.y;
	// The target is half float, so a slope past one in one is kept.
	COLOR = vec4(clamp(0.5 + 0.5 * dx, -0.25, 1.25), clamp(0.5 + 0.5 * dy, -0.25, 1.25),
			clamp(0.5 + here.x / height_range, 0.0, 1.0), clamp(open, 0.0, 1.0));
}
