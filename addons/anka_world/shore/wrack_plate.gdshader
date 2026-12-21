shader_type canvas_item;
render_mode unshaded, blend_disabled;
// One-off bake of the picture a heap of wrack is cut from: what a tide
// leaves along its line, seen from above. strand.gd draws it once and
// lays it on flat sheets, cut out by its alpha.
//
// A wrack line on this kind of coast is mostly a tangle of thin grass
// (surfgrass and eelgrass torn from the reef), dark and wiry, bleaching to
// straw. Through it lie the blades of kelp, each with the float it grew
// from, and round it the broken bits of both. Every piece here is an arc
// of a circle with a width that changes along it, so a pixel's distance
// to a piece is exact and the picture is sharp at any size.
//
// Colour: display values. Alpha: one on a piece, zero on bare sand. The
// colour under bare sand is the mean of the pieces, so no dark edge shows
// where a smaller copy of the picture blurs the two together.
uniform int seed = 1;
// Thin grass, kelp blades and broken bits: how many of each.
uniform int strands = 220;
uniform int blades = 30;
uniform int bits = 40;
// How far from the middle pieces lie, as a share of the square: grass and
// blades gather within `core`, bits scatter out to `scatter`.
uniform float core = 0.17;
uniform float scatter = 0.42;
// How strongly the heap is drawn out along x, the way water leaves a
// windrow along its line: 0 round and tangled, 1 a streak of combed grass.
uniform float lay = 0.55;
// Lengths as shares of the square, least and greatest.
uniform vec2 strand_length = vec2(0.14, 0.5);
uniform vec2 blade_length = vec2(0.1, 0.26);
uniform vec2 bit_length = vec2(0.012, 0.05);
// Half widths as shares of the square.
uniform float strand_width = 0.0028;
uniform float blade_width = 0.02;
uniform float bit_width = 0.007;
// Display colours: fresh and bleached grass, kelp, the palest chips.
uniform vec3 grass_dark : source_color = vec3(0.29, 0.23, 0.17);
uniform vec3 grass_pale : source_color = vec3(0.66, 0.58, 0.42);
uniform vec3 kelp : source_color = vec3(0.36, 0.26, 0.12);
uniform vec3 chip : source_color = vec3(0.82, 0.78, 0.69);
// Share of bits that are chips of shell.
uniform float chips = 0.0;
// One texel as a share of the square.
uniform float texel = 0.002;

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

// Distance from p to an arc through `mid` heading `heading`, bending with
// `bend` (one over its radius, signed) and `reach` long. x: distance.
// y: how far along, 0 to 1.
vec2 arc(vec2 p, vec2 mid, float heading, float bend, float reach) {
	vec2 dir = vec2(cos(heading), sin(heading));
	vec2 side = vec2(-dir.y, dir.x);
	if (abs(bend * reach) < 0.02) {
		// As good as straight.
		vec2 v = p - mid;
		float along = clamp(dot(v, dir), -0.5 * reach, 0.5 * reach);
		return vec2(length(v - dir * along), along / reach + 0.5);
	}
	float radius = 1.0 / bend;
	vec2 centre = mid + side * radius;
	vec2 v = p - centre;
	// Angle from the middle of the arc, positive along the heading.
	vec2 from = -side * sign(radius);
	float angle = atan(dot(v, dir) * sign(radius), dot(v, from));
	float half_sweep = 0.5 * reach / abs(radius);
	float held = clamp(angle, -half_sweep, half_sweep);
	vec2 nearest = centre + abs(radius) * (from * cos(held) + dir * sign(radius) * sin(held));
	return vec2(length(p - nearest), held / half_sweep * 0.5 + 0.5);
}

// The point a share t of the way along the same arc.
vec2 arc_point(vec2 mid, float heading, float bend, float reach, float t) {
	vec2 dir = vec2(cos(heading), sin(heading));
	if (abs(bend * reach) < 0.02) {
		return mid + dir * (t - 0.5) * reach;
	}
	vec2 side = vec2(-dir.y, dir.x);
	float radius = 1.0 / bend;
	vec2 from = -side * sign(radius);
	float held = (t - 0.5) * reach / abs(radius);
	return mid + side * radius + abs(radius) * (from * cos(held) + dir * sign(radius) * sin(held));
}

void fragment() {
	vec2 p = UV;
	vec3 mean = mix(grass_dark, kelp, 0.4);
	vec3 col = mean;
	float alpha = 0.0;
	// How much light the piece on top here still gets past later ones.
	float shade = 1.0;
	float soft = texel * 0.75;
	int count = bits + strands + blades;
	for (int i = 0; i < count; i++) {
		vec4 a = four(uint(i) * 4u + 11u);
		vec4 b = four(uint(i) * 4u + 12u);
		vec4 c = four(uint(i) * 4u + 13u);
		// Bits lie underneath. Grass and blades are laid in one shuffled
		// order, so neither is always on top.
		int kind = 0;
		if (i >= bits) {
			kind = b.w * float(strands + blades) < float(blades) ? 2 : 1;
		}
		float spread = kind == 0 ? scatter : core * (kind == 2 ? 0.85 : 1.0);
		// Thick in the middle, thinning outward, with a ragged edge.
		float out_by = spread * (kind == 0 ? sqrt(a.x) : 0.5 * (a.x + a.y) * 1.6);
		float around = 6.2832 * a.z;
		vec2 mid = vec2(0.5) + out_by * vec2(cos(around), sin(around) * (1.0 - 0.5 * lay));
		float reach = kind == 0 ? mix(bit_length.x, bit_length.y, b.x * b.x)
				: kind == 1 ? mix(strand_length.x, strand_length.y, b.x) : mix(blade_length.x, blade_length.y, b.x);
		float width = kind == 0 ? bit_width * mix(0.5, 1.4, b.y) : kind == 1 ? strand_width * mix(0.7, 1.5, b.y) : blade_width * mix(0.6, 1.3, b.y);
		// Nothing may leave the square.
		if (distance(p, mid) > 0.5 * reach + 2.0 * width + 0.02) {
			continue;
		}
		// Combed pieces lie within a spread of the x axis, either way round.
		float heading = mix(6.2832 * a.w, (a.w < 0.5 ? 0.0 : 3.1416) + (fract(a.w * 2.0) - 0.5) * 1.5, kind == 0 ? 0.0 : step(c.y, lay));
		float bend = (c.x - 0.5) * (kind == 1 ? 9.0 : 5.0) / max(reach, 0.05);
		vec2 d = arc(p, mid, heading, bend, reach);
		float t = d.y;
		float half_width = width;
		if (kind == 1) {
			half_width *= smoothstep(0.0, 0.06, t) * smoothstep(1.0, 0.9, t);
		} else {
			// Narrow where it joined the stem, widest a third along, and a
			// frilled edge, as a kelp blade has.
			half_width *= pow(max(sin(3.1416 * pow(t, 0.75)), 0.0), 0.6) * (1.0 + 0.16 * sin(t * (kind == 2 ? 46.0 : 17.0) + 6.2832 * c.y));
		}
		float cover = clamp((half_width - d.x) / soft + 0.5, 0.0, 1.0);
		// A piece shades what lies just under its edge, and is itself in
		// full light until something crosses it.
		float under = clamp(1.0 - (d.x - half_width) / (2.5 * width + soft), 0.0, 1.0);
		shade = mix(max(shade - 0.16 * under, 0.5), 1.0, cover);
		vec3 tone;
		if (kind == 1) {
			tone = mix(grass_dark, grass_pale, smoothstep(0.4, 1.0, c.z) * (0.6 + 0.4 * c.w)) * mix(0.75, 1.1, c.w);
		} else if (kind == 2) {
			tone = kelp * mix(0.7, 1.25, c.z);
			// A paler midrib and darker edge.
			tone *= 0.8 + 0.35 * (1.0 - d.x / max(half_width, 1.0e-5));
		} else {
			tone = c.z < chips ? chip * mix(0.8, 1.05, c.w) : mix(kelp, grass_dark, c.w) * mix(0.6, 1.2, c.z);
		}
		tone *= 0.85 + 0.3 * t;
		col = mix(col, tone, cover);
		alpha = max(alpha, cover);
		if (kind == 2 && c.w < 0.45) {
			// The float a blade grew from, at its narrow end.
			vec2 root = arc_point(mid, heading, bend, reach, 0.0);
			float bulb = clamp((width * 0.62 - distance(p, root)) / soft + 0.5, 0.0, 1.0);
			col = mix(col, kelp * 1.5, bulb);
			shade = mix(shade, 1.0, bulb);
			alpha = max(alpha, bulb);
		}
	}
	// Whatever reached the rim is cut there, so no sheet shows its edge.
	vec2 rim = abs(p - 0.5);
	alpha *= 1.0 - smoothstep(0.46, 0.495, max(rim.x, rim.y));
	COLOR = vec4(mix(mean, col * shade, alpha), alpha);
}
