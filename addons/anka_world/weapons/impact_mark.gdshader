shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, skip_vertex_transform;
// What stays where something landed, drawn on a quad: a crater, a bare ring on metal, a torn hole in wood, a star of cracks,
// a hollow in earth, a slit, and the ring that runs out on water. All shapes are made here. By eye, but for the cone.
// COLOR: of what lies bare, and how much is left. INSTANCE_CUSTOM: its own number, kind, the hole's share of the radius (for a
// ring the share of its time), and whether it lies on something seen through.

uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;

varying flat vec4 own;
varying flat vec3 middle; // of the mark, in view
varying flat vec3 facing;
varying flat float size;

void vertex() {
	own = INSTANCE_CUSTOM;
	mat4 to = VIEW_MATRIX * MODEL_MATRIX;
	middle = to[3].xyz;
	size = length(to[1].xyz);
	facing = normalize(cross(to[0].xyz, to[1].xyz) + vec3(0.0, 0.0, 1e-12));
	TANGENT = normalize(to[0].xyz + vec3(1e-12, 0.0, 0.0));
	BINORMAL = normalize(to[1].xyz + vec3(0.0, 1e-12, 0.0));
	NORMAL = facing;
	VERTEX = (to * vec4(VERTEX.xy, 0.0, 1.0)).xyz;
	// Nearer along the line of sight: it is drawn in the same place and never fights with what it lies on.
	float far = length(VERTEX);
	VERTEX *= 1.0 - min((0.002 + 0.0015 * far) / max(far, 1e-3), 0.5);
}

// For each ray of the star a number of its own.
float lot(float who) {
	return fract(sin(mod(who, 11.0) * 12.9898 + own.x * 78.233) * 43758.5453);
}

float ragged(vec2 at) {
	return texture(noise, at + own.x * vec2(7.31, 3.17)).r - 0.5;
}

// Where the torn edge is in this direction, about 1.
float edge(vec2 p, float how) {
	vec2 way = p / max(length(p), 1e-3);
	return 0.78 + how * (ragged(way * 0.13) * 0.45 + ragged(p * 0.3) * 0.45);
}

// Depth in radii of the mark.
float height(vec2 p, int kind) {
	float r = length(p);
	if (kind == 0) { // a cone with broken faces
		float q = r / edge(p, 1.0);
		return min(q - 1.0, 0.0) * 0.42 * (1.0 + 0.9 * ragged(p * 0.16)) + (q < 1.0 ? 0.14 * ragged(p * 0.45) : 0.0);
	}
	if (kind == 1) return -0.35 * smoothstep(0.62, 0.2, r) + 0.05 * smoothstep(0.12, 0.0, abs(r - 0.62)) + 0.03 * ragged(p * 0.9);
	if (kind == 2) return -0.3 * smoothstep(0.8, 0.2, r) + 0.16 * ragged(vec2(p.x * 1.3, p.y * 0.12)) * smoothstep(1.0, 0.6, r);
	if (kind == 4) return -0.45 * smoothstep(0.55, 0.05, r) + 0.16 * smoothstep(0.35, 0.0, abs(r - 0.62)) + 0.3 * ragged(p * 0.33) * smoothstep(1.0, 0.5, r);
	if (kind == 5) return -0.25 * smoothstep(0.8, 0.0, abs(p.x));
	return 0.0;
}

void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y * 2.0);
	int kind = int(own.y + 0.5);
	float r = length(p);
	float hole = own.z;
	float fine = ragged(p * 0.5);
	float wide = max(length(fwidth(p)), 1e-4); // of a pixel, in radii
	float alpha = 0.0;
	vec3 colour = COLOR.rgb;
	ROUGHNESS = 0.95;
	SPECULAR = 0.3;
	if (kind == 0) {
		float q = r / edge(p, 1.0);
		float in_it = 1.0 - smoothstep(1.0 - wide, 1.0 + wide, q);
		colour *= (0.86 + 0.8 * fine) * mix(0.42, 1.0, smoothstep(0.0, 0.8, q));
		float dark = 1.0 - smoothstep(hole * 0.75, hole * 1.35 + wide, r * (1.0 + fine));
		colour *= mix(1.0, 0.07, dark);
		// A few hair cracks, and dust that settled round it.
		float turn = atan(p.y, p.x) / 6.2832 * 7.0 + own.x * 7.0;
		float ray = abs(fract(turn + ragged(p * 0.3) * 0.5) - 0.5) / 7.0 * 6.2832 * r;
		float reach = 0.7 + 0.3 * fract(floor(turn) * 0.618 + own.x);
		float crack = (1.0 - smoothstep(0.008, 0.012 + wide, ray)) * smoothstep(reach, reach - 0.15, r) * min(0.02 / wide, 1.0);
		float halo = 0.3 * smoothstep(1.0, 0.6, r);
		alpha = max(in_it, max(crack * 0.6, halo));
		colour = mix(colour, vec3(0.05), crack * (1.0 - in_it) * 0.8);
	} else if (kind == 1) {
		float dark = 1.0 - smoothstep(hole - wide, hole + wide, r * (1.0 + 0.3 * fine));
		float bare = 1.0 - smoothstep(0.6 - wide, 0.64 + wide, r * (1.0 + 0.5 * fine));
		// Lead splashed outwards in rays.
		float ray = ragged(normalize(p + 1e-4) * 0.3) + 0.5;
		float smear = 0.65 * smoothstep(1.0, 0.55, r / mix(0.75, 1.05, ray)) * smoothstep(0.3, 0.6, ray);
		alpha = max(max(dark, bare), smear);
		colour = mix(vec3(0.07), colour * (0.9 + 0.5 * fine), bare) * mix(1.0, 0.03, dark);
		METALLIC = bare * (1.0 - dark);
		ROUGHNESS = mix(0.7, 0.33, bare);
		SPECULAR = 0.5;
	} else if (kind == 2) {
		float fibre = ragged(vec2(p.x * 1.6, p.y * 0.1));
		float torn = r + fibre * 0.9;
		float dark = 1.0 - smoothstep(max(hole, 0.27) - wide, max(hole, 0.27) + 0.12 + wide, r + fibre * 0.5);
		alpha = 1.0 - smoothstep(0.68, 0.76 + wide, torn);
		alpha *= smoothstep(1.0, 0.9, r);
		colour *= 0.9 + 0.8 * fibre + 0.5 * fine;
		colour = mix(colour, vec3(0.018, 0.012, 0.008), dark);
	} else if (kind == 3) {
		// Straight cracks of unlike length from a crushed middle, and a few across between them.
		const float RAYS = 11.0;
		float turn = atan(p.y, p.x) / 6.2832 * RAYS + own.x * RAYS;
		float some = lot(floor(turn));
		float off = (fract(turn) - (0.35 + 0.3 * some)) / RAYS * 6.2832;
		float thin = 0.00035 / size; // a third of a millimetre to either side
		float ray = abs(off + ragged(vec2(r * 0.2, some)) * 0.12) * r;
		float line = 1.0 - smoothstep(thin, thin + wide, ray * (0.5 + r));
		float reach = 0.35 + 0.63 * fract(some * 7.13);
		line *= smoothstep(reach, reach * 0.7, r);
		// From the middle of one ray's share to the next one's.
		float between = turn - 0.5;
		float other = lot(floor(between) + 0.31);
		float ring = (0.16 + 0.24 * other) / cos((fract(between) - 0.5) / RAYS * 6.2832);
		float across = (1.0 - smoothstep(thin, thin + wide, abs(r - ring))) * step(0.4, fract(other * 5.3));
		line = max(line, across * 0.8) * min(2.5 * thin / wide + 0.2, 1.0); // thinner than a pixel is fainter
		float crushed = smoothstep(0.17, 0.08, r * (1.0 + 1.4 * fine)) * (0.75 + fine);
		float open = 1.0 - smoothstep(hole, hole * 1.3 + wide, r * (1.0 + fine));
		alpha = max(line * 0.8, crushed * 0.8);
		colour = mix(colour, vec3(0.02), open);
		alpha = max(alpha, open * 0.85);
		ROUGHNESS = 0.25;
		SPECULAR = 0.8;
	} else if (kind == 4) {
		float q = r - 0.9 * ragged(p * 0.18) - 0.35 * fine;
		alpha = smoothstep(0.95, 0.5, q) * smoothstep(1.0, 0.85, r);
		colour *= (1.0 + 1.2 * fine) * mix(0.28, 1.0, smoothstep(hole * 0.7, hole * 0.7 + 0.35, r + 0.3 * fine));
	} else if (kind == 5) {
		float blade = sqrt(max(1.0 - p.y * p.y, 0.0)) * (0.55 + 0.5 * ragged(vec2(0.3, p.y * 0.3)));
		alpha = 1.0 - smoothstep(blade - wide, blade + wide, abs(p.x));
		colour *= mix(0.12, 1.0, smoothstep(0.1, 0.45, abs(p.x) / max(blade, 0.01)));
	} else {
		// Two ripples that run out and flatten.
		float at = sqrt(own.z) * 0.85 + 0.06;
		float thick = 0.022 + 0.035 * own.z;
		float one = (r - at) / thick;
		float two = (r - at * 0.6) / thick;
		float crest = exp(-one * one) + 0.6 * exp(-two * two);
		alpha = crest * (0.13 + 0.5 * smoothstep(0.15, 0.0, own.z)) * smoothstep(1.0, 0.85, r) * (0.8 + 1.2 * fine); // foam at first
		vec2 lean = p / max(r, 1e-3) * (one * exp(-one * one) + 0.6 * two * exp(-two * two)) * 0.8;
		NORMAL = normalize(facing + TANGENT * lean.x + BINORMAL * lean.y);
		ROUGHNESS = 0.15;
		SPECULAR = 0.6;
	}
	if (kind < 6) {
		float step_ = max(0.02, wide);
		float here = height(p, kind);
		vec2 lean = vec2(height(p + vec2(step_, 0.0), kind) - here, height(p + vec2(0.0, step_), kind) - here) / step_;
		NORMAL = normalize(facing - TANGENT * lean.x - BINORMAL * lean.y);
	}
	if (own.w < 0.5) {
		// Nothing behind it: it hangs over an edge.
		float seen = texture(depth, SCREEN_UV).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		vec4 there = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, seen * 2.0 - 1.0, 1.0);
#else
		vec4 there = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, seen, 1.0);
#endif
		float under = dot(middle - there.xyz / there.w, facing);
		float far = length(middle);
		float slack = 0.01 + 0.4 * size + 0.002 * far;
		alpha *= 1.0 - smoothstep(slack, slack * 1.5, under);
	}
	ALBEDO = max(colour, vec3(0.0));
	ALPHA = clamp(alpha, 0.0, 1.0) * COLOR.a;
}
