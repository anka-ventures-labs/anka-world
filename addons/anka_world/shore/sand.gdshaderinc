// Loose dry sand for a ground shader: the relief feet and wind leave, and
// the ruts of a vehicle. sand_relief.gd bakes the two squares and binds
// them. Unbound, every lookup is level and open.
//
// Positions are world metres on the ground plane (x, z). Slopes are rise
// per metre along world x and z, so a ground shader subtracts them from its
// normal: n = normalize(vec3(-slope.x, 1.0, -slope.y)).
uniform sampler2D anka_sand_tread : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D anka_sand_ripple : filter_linear_mipmap_anisotropic, repeat_enable;
// One over the tread square and one over the ripple square, per metre.
// Metres the height channel spans. Detail: above zero adds the search
// toward the sun and the shift for depth.
uniform vec4 anka_sand_frame = vec4(0.0);

struct AnkaSand {
	// Rise per metre along world x and z.
	vec2 slope;
	// Metres above the untrodden surface. Negative in a footprint.
	float height;
	// Share of the sky the point sees past its own relief.
	float open;
	// Share of direct sun that reaches it past its own relief.
	float shade;
	// One on a ripple crest, zero in a trough and where there are none.
	float crest;
};

// The second copy of the tread square: turned 125 degrees, drawn 1.137
// times smaller and slid, so no row of prints lines up with the first.
const mat2 ANKA_SAND_TURN = mat2(vec2(-0.6606, 0.9254), vec2(-0.9254, -0.6606));
const vec2 ANKA_SAND_SLIDE = vec2(0.371, 0.613);
// A shore the squares follow, for a square with ruts in it: points of a
// line along the beach (xy) and how far it goes in a step there (zw), at
// even steps along anka_sand_way: unit direction, where the first point
// lies along it and one over the step. No points: the squares lie as they
// were drawn.
const int ANKA_SAND_SHORE = 64;
uniform vec4 anka_sand_shore[ANKA_SAND_SHORE];
uniform int anka_sand_shore_count = 0;
uniform vec4 anka_sand_way = vec4(1.0, 0.0, 0.0, 0.0);
// Metres of beach that show one copy before the other takes over.
uniform float anka_sand_trade = 6.0;

// How the two copies lie here: from the ground to each, and the share of
// the second with the gain that keeps a mixture at full strength.
struct AnkaSandLay {
	mat2 first;
	mat2 second;
	vec2 first_slide;
	vec2 second_slide;
	vec2 blend;
};

// One number from 0 to 1 for a whole-number cell. Floats only: whole
// number hashing costs several times as much on a tiled graphics card, and
// a ground shader asks for this at every pixel of a beach.
float anka_sand_hash(vec2 cell) {
	// Repeats every 4096 cells, which keeps the fractions below exact.
	vec3 p = fract(vec3(mod(cell.xyx, 4096.0)) * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

// Smooth noise over metres, 0 to 1, the same wherever the eye is. Places
// are best kept within a few kilometres of the origin, as a game that
// rebases its world does: beyond that a float no longer resolves a
// decimetre.
float anka_sand_patch(vec2 at, float scale) {
	vec2 p = at / scale;
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(anka_sand_hash(i), anka_sand_hash(i + vec2(1.0, 0.0)), f.x),
			mix(anka_sand_hash(i + vec2(0.0, 1.0)), anka_sand_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// A value from 0 to 1 that wanders over about `scale` metres and never
// quite repeats: three swells crossing at angles that share no period. A
// third of the cost of anka_sand_patch, for the places where only "here
// rather than there" is wanted and not a pattern anyone will look at.
float anka_sand_drift(vec2 at, float scale) {
	vec2 p = at * (6.2832 / scale);
	return 0.5 + (sin(dot(p, vec2(0.31, 0.19))) + sin(dot(p, vec2(-0.17, 0.27)) + 1.7) + sin(dot(p, vec2(0.09, -0.23)) + 4.1)) * 0.1667;
}

// How much of the second copy shows here. The two trade places within a
// metre or so, and where they mix the relief is made up to full strength.
// Most of a beach shows one copy alone, which is one lookup instead of two.
vec2 anka_sand_gain(float w) {
	return vec2(w, inversesqrt(w * w + (1.0 - w) * (1.0 - w)));
}

// Where the line is and which way it goes, at q metres along the straight
// way between its ends. A smooth curve through its points. sand_relief.gd
// has the same as line().
void anka_sand_line(float q, out vec2 at, out vec2 way) {
	float x = clamp((q - anka_sand_way.z) * anka_sand_way.w, 0.0, float(anka_sand_shore_count) - 1.001);
	int i = int(x);
	float f = x - float(i);
	vec2 chord = anka_sand_shore[i + 1].xy - anka_sand_shore[i].xy;
	vec2 a = anka_sand_shore[i].zw - chord;
	vec2 b = anka_sand_shore[i + 1].zw - chord;
	vec2 bow = (1.0 - f) * a - f * b;
	at = anka_sand_shore[i].xy + f * (chord + (1.0 - f) * bow);
	way = normalize(chord + (1.0 - 2.0 * f) * bow - f * (1.0 - f) * (a + b));
}

// One stretch of a shore: its copy keeps its distance from the line, so
// ruts run on from stretch to stretch and round a bend, and starts
// anywhere along it, so no print comes back at even steps.
void anka_sand_stretch(float middle, float own_salt, out mat2 turn, out vec2 slide) {
	vec2 here;
	vec2 t;
	anka_sand_line(middle, here, t);
	turn = mat2(vec2(t.x, -t.y), vec2(t.y, t.x));
	slide = vec2(anka_sand_hash(vec2(floor(middle), own_salt)), -(turn * here).y * anka_sand_frame.x);
}

AnkaSandLay anka_sand_lay(vec2 at) {
	AnkaSandLay lay;
	if (anka_sand_shore_count < 2) {
		lay.first = mat2(1.0);
		lay.second = ANKA_SAND_TURN;
		lay.first_slide = vec2(0.0);
		lay.second_slide = ANKA_SAND_SLIDE;
		lay.blend = anka_sand_gain(smoothstep(0.44, 0.56, anka_sand_drift(at, 2.6)));
		return lay;
	}
	// Straight across to the line: what lies far out beside a bend belongs
	// to the shore it faces. Two steps find it closely enough.
	float last = anka_sand_way.z + (float(anka_sand_shore_count) - 1.0) / anka_sand_way.w;
	float q = dot(at, anka_sand_way.xy);
	for (int i = 0; i < 2; i++) {
		vec2 here;
		vec2 t;
		anka_sand_line(q, here, t);
		q = clamp(q, anka_sand_way.z, last) + dot(at - here, t) * dot(t, anka_sand_way.xy);
	}
	// Stretches of both copies overlap by half. Each starts and ends where
	// the other covers it, and none in a straight line across the beach.
	float span = 2.0 * anka_sand_trade;
	float along = (q + 1.3 * anka_sand_trade * (anka_sand_drift(at, 2.6) - 0.5)) / span;
	anka_sand_stretch((floor(along) + 0.5) * span, 3.0, lay.first, lay.first_slide);
	anka_sand_stretch(floor(along + 0.5) * span, 8.0, lay.second, lay.second_slide);
	lay.blend = anka_sand_gain(smoothstep(0.44, 0.56, 2.0 * abs(fract(along) - 0.5)));
	return lay;
}

// Height of trodden sand in metres at a mip level of the square.
float anka_sand_trodden_height(vec2 at, AnkaSandLay lay, float level) {
	vec2 blend = lay.blend;
	float a = 0.5;
	float b = 0.5;
	if (blend.x < 1.0) {
		a = textureLod(anka_sand_tread, lay.first * at * anka_sand_frame.x + lay.first_slide, level).b;
	}
	if (blend.x > 0.0) {
		b = textureLod(anka_sand_tread, lay.second * at * anka_sand_frame.x + lay.second_slide, level).b;
	}
	return (mix(a, b, blend.x) - 0.5) * blend.y * anka_sand_frame.z;
}

// Slope (x, y), height in metres (z) and openness (w) of trodden sand.
// dx and dy are the screen footprint of `at` in metres.
vec4 anka_sand_trodden(vec2 at, AnkaSandLay lay, vec2 dx, vec2 dy) {
	float f = anka_sand_frame.x;
	vec2 blend = lay.blend;
	vec4 a = vec4(0.5, 0.5, 0.5, 1.0);
	vec4 b = a;
	if (blend.x < 1.0) {
		a = textureGrad(anka_sand_tread, lay.first * at * f + lay.first_slide, lay.first * dx * f, lay.first * dy * f);
	}
	if (blend.x > 0.0) {
		b = textureGrad(anka_sand_tread, lay.second * at * f + lay.second_slide, lay.second * dx * f, lay.second * dy * f);
	}
	// A slope read in a turned copy is turned back to world axes.
	vec2 slope_a = (a.rg * 2.0 - 1.0) * lay.first;
	vec2 slope_b = (b.rg * 2.0 - 1.0) * lay.second;
	return vec4(mix(slope_a, slope_b, blend.x) * blend.y,
			(mix(a.b, b.b, blend.x) - 0.5) * blend.y * anka_sand_frame.z,
			mix(a.a, b.a, blend.x));
}

// Where wind ripples are looked up: across the wind and gently bent, so
// crests wander and the square's repeat is not a grid on the beach.
vec2 anka_sand_ripple_place(vec2 at, vec2 wind, vec2 bend) {
	vec2 p = at + bend * vec2(0.5, 0.9);
	return vec2(dot(p, wind), dot(p, vec2(-wind.y, wind.x))) * anka_sand_frame.y;
}

// The sand at a place.
//   trodden  0 to 1: how churned by feet. Low values are old, soft prints.
//   rippled  0 to 1: how far wind ripples have formed.
//   wind     unit vector the wind blows toward, on the ground plane.
//   sun      unit vector toward the sun. to_eye  unit vector toward the eye.
//   near     1 where the relief is resolved on screen, 0 where it is not.
//            The search toward the sun and the shift for depth stop where
//            it reaches zero, which is most of what they cost.
AnkaSand anka_sand(vec2 at, float trodden, float rippled, vec2 wind, vec3 sun, vec3 to_eye, float near) {
	AnkaSand sand = AnkaSand(vec2(0.0), 0.0, 1.0, 1.0, 0.0);
	// The screen footprint, taken before anything moves the lookup.
	vec2 dx = dFdx(at);
	vec2 dy = dFdy(at);
	if (anka_sand_frame.x <= 0.0) {
		return sand;
	}
	float detail = anka_sand_frame.w * near;
	float pixel = max(length(dx), length(dy));
	float level = log2(max(pixel * anka_sand_frame.x * float(textureSize(anka_sand_tread, 0).x), 1.0));
	AnkaSandLay lay = anka_sand_lay(at);
	float soften = (1.0 - trodden) * 1.6;
	float feet_height = 0.0;
	if (trodden > 0.04) {
		if (detail > 0.0) {
			// A bowl is below the plane the eye's ray was aimed at, so the
			// ray lands further off.
			vec2 lean = to_eye.xz / max(to_eye.y, 0.3) * detail * trodden;
			at += lean * anka_sand_trodden_height(at, lay, level + soften);
		}
		float spread = exp2(soften);
		vec4 feet = anka_sand_trodden(at, lay, dx * spread, dy * spread);
		sand.slope = feet.xy * trodden;
		feet_height = feet.z * trodden;
		sand.height = feet_height;
		sand.open = mix(1.0, feet.w, trodden);
	}
	vec2 across = vec2(-wind.y, wind.x);
	vec2 bend = vec2(0.0);
	if (rippled > 0.01) {
		bend = (anka_sand_drift(at, 1.9) - 0.5) * vec2(1.6, -1.3);
		float g = anka_sand_frame.y;
		vec4 wave = textureGrad(anka_sand_ripple, anka_sand_ripple_place(at, wind, bend),
				vec2(dot(dx, wind), dot(dx, across)) * g, vec2(dot(dy, wind), dot(dy, across)) * g);
		vec2 lie = wave.rg * 2.0 - 1.0;
		sand.slope += (wind * lie.x + across * lie.y) * rippled;
		sand.height += (wave.b - 0.5) * anka_sand_frame.z * rippled;
		sand.crest = wave.a * rippled;
		sand.open *= 1.0 - 0.1 * rippled * (1.0 - wave.a);
	}
	float flat_sun = length(sun.xz);
	if (detail > 0.0 && sun.y > 0.004 && flat_sun > 0.001) {
		float climb = sun.y / flat_sun;
		vec2 toward = sun.xz / flat_sun;
		float over = -1.0;
		if (climb < 1.1 && trodden > 0.04) {
			// Two steps toward the sun: is anything higher than the ray?
			const float reach[2] = float[2](0.05, 0.15);
			for (int i = 0; i < 2; i++) {
				float there = trodden * anka_sand_trodden_height(at + toward * reach[i], lay, level + soften + 0.5 + float(i));
				over = max(over, (there - feet_height) / reach[i] - climb);
			}
		}
		if (climb < 0.45 && rippled > 0.05) {
			float ripple_level = log2(max(pixel * anka_sand_frame.y * float(textureSize(anka_sand_ripple, 0).x), 1.0));
			float there = textureLod(anka_sand_ripple, anka_sand_ripple_place(at + toward * 0.018, wind, bend), ripple_level).b;
			over = max(over, (there - 0.5) * anka_sand_frame.z * rippled / 0.018
					- (sand.height - feet_height) / 0.018 - climb);
		}
		sand.shade = mix(1.0, 1.0 - smoothstep(-0.1, 0.4, over), detail);
	}
	return sand;
}

float anka_sand_rut(float across, float along, float gauge, float fresh) {
	float wheel = abs(abs(across) - 0.5 * gauge);
	float bed = 1.0 - smoothstep(0.08, 0.19, wheel);
	float shoulder = exp(-(wheel - 0.24) * (wheel - 0.24) * 280.0);
	// Tread bars lie as chevrons across a fresh rut. Wind rubs them out.
	float bars = sin(6.2832 * (along / 0.115 + abs(wheel) / 0.09));
	return -0.027 * bed * (1.0 + 0.2 * fresh * bars) + 0.008 * shoulder;
}

// The ruts a vehicle's two wheels leave in loose sand.
//   across  metres from the middle of the track. along  metres along it.
//   gauge   metres between the wheels. fresh  1 new, 0 blown soft.
//   pixel   metres one screen pixel covers here. Detail finer than that
//           is left out, so a distant track does not sparkle.
// x: height in metres. y, z: its slope across and along the track.
vec3 anka_sand_ruts(float across, float along, float gauge, float fresh, float pixel) {
	float seen = 1.0 - smoothstep(0.07, 0.2, pixel);
	if (abs(across) > 0.5 * gauge + 0.4 || seen <= 0.0) {
		return vec3(0.0);
	}
	float bars = fresh * (1.0 - smoothstep(0.015, 0.045, pixel));
	const float e = 0.012;
	float here = anka_sand_rut(across, along, gauge, bars);
	return vec3(here,
			(anka_sand_rut(across + e, along, gauge, bars) - anka_sand_rut(across - e, along, gauge, bars)) / (2.0 * e),
			(anka_sand_rut(across, along + e, gauge, bars) - anka_sand_rut(across, along - e, gauge, bars)) / (2.0 * e)) * seen * mix(0.55, 1.0, fresh);
}
