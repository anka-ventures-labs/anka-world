// What every part of a front shares: paint, glass and the rooms behind it. Metres, y up.
// A place sets the tables through fronts.gd. Nothing here knows a place.

uniform sampler2D anka_front_paint : filter_nearest, repeat_disable;      // slots across, palettes down. rgb linear, a the skin
uniform sampler2D anka_front_kinds : filter_nearest, repeat_disable;      // eight numbers rows across, kinds down
uniform sampler2DArray anka_front_skin : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2DArray anka_front_relief : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
// For each skin: metres a repeat, roughness, metal, how much of the scan's own colour shows.
uniform vec4 anka_front_skins[12];
// The scan's mean, so that paint keeps its measured colour, and the layer it lies in, -1 for none.
uniform vec4 anka_front_means[12];
// Beyond this distance, across the ground, a strip is one quad.
uniform float anka_front_near = 110.0;
// Light on a level surface outside, in display units, and what a lamp makes of a white wall inside.
uniform vec3 anka_front_outside = vec3(1.0);
uniform float anka_front_lamp = 0.55;
// Share of rooms with a light on.
uniform float anka_front_lit : hint_range(0.0, 1.0) = 0.0;
// How far the lights on the outside of buildings are up: strips along their edges and points on their glass.
uniform float anka_front_show : hint_range(0.0, 1.0) = 0.0;
// Towards the sun, and how much of the light on a sunlit wall comes from it.
uniform vec3 anka_front_sun = vec3(0.0, 1.0, 0.0);

float anka_dice(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float anka_soft(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(anka_dice(i), anka_dice(i + vec2(1, 0)), f.x), mix(anka_dice(i + vec2(0, 1)), anka_dice(i + vec2(1, 1)), f.x), f.y);
}

// Share of a stripe pattern under a pixel, without crawling: `wide` of every `step`.
float anka_stripe(float x, float step_, float wide, float pixel) {
	float w = max(pixel, 1e-4) / step_, d = wide / step_;
	float a = x / step_ - 0.5 * w, b = a + w;
	float full = (floor(b) - floor(a)) * d + min(fract(b), d) - min(fract(a), d);
	return clamp(full / w, 0.0, 1.0);
}

// Light of a strip `wide` metres across whose edge lies `d` metres away. Seen from afar it is thinner than a pixel and keeps its strength.
vec3 anka_line(float d, float wide, float pixel, int palette) {
	if (wide <= 0.0 || anka_front_show <= 0.0) return vec3(0.0);
	vec4 lamp = texelFetch(anka_front_paint, ivec2(19, palette), 0);
	float w = max(wide, pixel * 1.1);
	return lamp.rgb * lamp.a * anka_front_show * step(d, w) * wide / w;
}

// Points of light on a glass front, every second row half a step aside. `m` metres along the wall and up.
vec3 anka_led(vec2 m, vec2 every, float across, float pixel, int palette) {
	if (every.x <= 0.0 || anka_front_show <= 0.0) return vec3(0.0);
	vec4 one = texelFetch(anka_front_paint, ivec2(20, palette), 0), two = texelFetch(anka_front_paint, ivec2(21, palette), 0);
	vec2 q = m / every;
	vec2 a = (fract(q) - 0.5) * every, b = (fract(q + 0.5) - 0.5) * every;
	vec2 id = dot(a, a) < dot(b, b) ? floor(q) : floor(q + 0.5) + 0.5;
	float d = sqrt(min(dot(a, a), dot(b, b))), r = across * 0.5, big = max(r, pixel * 0.7);
	float mean = 2.0 * PI * r * r / (every.x * every.y);
	float soft = max(pixel * 0.5, 0.004);
	float point = (1.0 - smoothstep(big - soft, big + soft, d)) * r * r / (big * big);
	point = mix(point, mean, smoothstep(0.2, 0.45, big / min(every.x, every.y)));
	// The show: bands of the second colour across the first, a few rows deep, ragged at their edges.
	float t = smoothstep(0.56, 0.7, anka_soft(vec2(id.x * 0.03 + 5.0, id.y * 0.21)) * 0.85 + anka_dice(id) * 0.15);
	vec3 lamp = mix(one.rgb * one.a, two.rgb * two.a, t);
	return lamp * anka_front_show * (point + mean * 0.12);
}

struct AnkaPaint { vec3 color; float rough; float metal; vec2 tilt; };

// Paint of a slot with its scanned skin. `m` is metres along the surface, `pixel` metres a pixel.
AnkaPaint anka_paint(int slot, int palette, vec2 m, float pixel) {
	vec4 row = texelFetch(anka_front_paint, ivec2(slot, palette), 0);
	int skin = int(row.a + 0.5);
	vec4 s = anka_front_skins[skin], mean = anka_front_means[skin];
	AnkaPaint p;
	p.color = row.rgb; p.rough = s.y; p.metal = s.z; p.tilt = vec2(0.0);
	if (mean.a >= 0.0) {
		vec2 uv = m / s.x;
		p.color *= mix(vec3(1.0), texture(anka_front_skin, vec3(uv, mean.a)).rgb / mean.rgb, s.w);
		p.tilt = texture(anka_front_relief, vec3(uv, mean.a)).rg * 2.0 - 1.0;
	}
	return p;
}

// Rain and dust: darker in patches and in runs down the wall. `age` is 0 for fresh paint, 1 for a wall that nobody has washed for ten years.
float anka_grime(vec2 m, float age) {
	float patch_ = anka_soft(m * vec2(0.23, 0.11)) * 0.6 + anka_soft(m * vec2(0.9, 0.5) + 3.0) * 0.4;
	float run = anka_soft(m * vec2(3.1, 0.14)) * anka_soft(m * vec2(0.31, 0.07) + 7.0);
	float old = smoothstep(0.45, 0.85, anka_soft(m * vec2(5.3, 0.22) + 11.0)) * smoothstep(0.35, 0.75, anka_soft(m * vec2(0.5, 0.31) + 5.0));
	return 1.0 - patch_ * mix(0.08, 0.26, age) - run * mix(0.08, 0.3, age) - old * 0.38 * age;
}

// Panes folded into flat pyramids: how far a normal leans along the wall and up. `slope` in radians.
vec2 anka_facet(vec2 m, float slope, vec2 size) {
	vec2 q = m / size;
	q.x += 0.5 * mod(floor(q.y), 2.0);
	vec2 p = fract(q) - 0.5;
	return slope * (abs(p.x) > abs(p.y) ? vec2(sign(p.x), 0.0) : vec2(0.0, sign(p.y)));
}

const vec3 LAMPS[3] = { vec3(1.0, 0.72, 0.42), vec3(1.0, 0.86, 0.68), vec3(0.86, 0.95, 1.0) };

// The room behind the glass at `p`, looking along `d` (z into the wall), in a box `w` by `h` by `deep`.
// `night` returns the light of its lamps through the curtain, so that a window glows by what is in it.
vec3 anka_room(vec2 p, vec3 d, vec3 size, float seed, float share) {
	vec2 id = vec2(seed * 917.0, seed * 331.0 + 3.0);
	float a = anka_dice(id), b = anka_dice(id + 5.1), c = anka_dice(id + 9.7), e = anka_dice(id + 17.3);
	bool on = a < share;
	d.z = max(d.z, 0.02);
	// Curtains hang a hand behind the glass: open, half drawn or shut, white, grey or coloured.
	vec2 q = p + d.xy / d.z * 0.15;
	float open = b < 0.28 ? 0.0 : (b < 0.75 ? mix(0.35, 0.85, c) : 1.0);
	float across = abs(q.x / size.x - 0.5) * 2.0;
	float fold = 0.82 + 0.18 * sin(q.x * 38.0 + 3.0 * sin(q.x * 5.0 + seed * 40.0));
	vec3 cloth = mix(vec3(0.62, 0.59, 0.53), mix(vec3(0.42, 0.40, 0.38), vec3(0.55, 0.45, 0.33), step(0.5, c)), step(0.55, e)) * fold;
	float drawn = step(open, across) * step(q.y, size.y - 0.1);
	// Half the homes burn warm lamps, one in seven cold ones.
	vec3 lamp = LAMPS[e < 0.5 ? 0 : (e < 0.86 ? 1 : 2)] * (anka_front_lamp * (0.45 + 0.9 * c));
	// Walls, floor and ceiling by the first plane that the ray meets.
	float tx = abs(d.x) < 1e-4 ? 1e4 : ((d.x > 0.0 ? size.x : 0.0) - p.x) / d.x;
	float ty = abs(d.y) < 1e-4 ? 1e4 : ((d.y > 0.0 ? size.y : 0.0) - p.y) / d.y, tz = size.z / d.z;
	float t = min(tz, min(tx, ty));
	vec3 at = vec3(p, 0.0) + d * t;
	vec3 color;
	if (t == ty) color = d.y > 0.0 ? vec3(0.74) : mix(vec3(0.30, 0.20, 0.12), vec3(0.46, 0.43, 0.39), step(0.5, c));
	else {
		color = mix(vec3(0.66, 0.63, 0.57), vec3(0.58, 0.55, 0.50), b);
		if (t == tz) {
			// A door, and something hanging on the wall.
			vec2 u = vec2(at.x / size.x, at.y);
			float door = step(abs(u.x - mix(0.2, 0.8, e)), 0.45 / size.x) * step(u.y, 2.1);
			float frame = step(abs(u.x - mix(0.75, 0.3, e)), 0.5 / size.x) * step(abs(u.y - 1.6), 0.35);
			color = mix(color, vec3(0.16, 0.10, 0.06), door);
			color = mix(color, vec3(0.12, 0.16, 0.2) + 0.25 * vec3(a, c, e), frame);
		}
	}
	// Something low stands in the room: a bed, a table, a sofa.
	float tf = size.z * mix(0.35, 0.6, c) / d.z;
	vec3 f = vec3(p, 0.0) + d * tf;
	float bulk = step(abs(f.x / size.x - mix(0.3, 0.7, b)), 0.3) * step(f.y, mix(0.55, 0.95, e)) * step(0.0, f.y) * step(tf, t);
	color = mix(color, vec3(0.20, 0.17, 0.15) + 0.18 * vec3(e, b, a), bulk);
	float into = mix(at.z, f.z, bulk) / size.z;
	// Daylight falls off into the room, lamps shine from the ceiling.
	vec3 day = anka_front_outside * (0.16 * exp(-2.2 * into) + 0.015);
	vec3 night = on ? lamp * (0.65 + 0.35 * at.y / size.y) : vec3(0.0);
	vec3 seen = color * (day + night);
	if (on && t == ty && d.y > 0.0 && length((at.xz - size.xz * 0.5)) < 0.22) seen = lamp * 6.0;
	vec3 hung = cloth * (anka_front_outside * 0.16 + (on ? lamp * 0.42 : vec3(0.0)));
	return mix(seen, hung, drawn);
}

// Shop floors are deep, bright and full of shelves.
vec3 anka_shop(vec2 p, vec3 d, vec3 size, float seed, float share, float shelves) {
	vec2 id = vec2(seed * 613.0, seed * 271.0 + 1.0);
	d.z = max(d.z, 0.02);
	float a = anka_dice(id), b = anka_dice(id + 3.3);
	bool on = a < share;
	float tx = abs(d.x) < 1e-4 ? 1e4 : ((d.x > 0.0 ? size.x : 0.0) - p.x) / d.x;
	float ty = abs(d.y) < 1e-4 ? 1e4 : ((d.y > 0.0 ? size.y : 0.0) - p.y) / d.y, tz = size.z / d.z;
	float t = min(tz, min(tx, ty));
	vec3 at = vec3(p, 0.0) + d * t;
	float c = anka_dice(id + 21.0);
	// Goods on shelves, or a counter and tables in a painted room.
	vec3 tint = mix(vec3(0.62, 0.60, 0.56), vec3(anka_dice(id + 1.0), anka_dice(id + 2.0), anka_dice(id + 4.0)), 0.22);
	vec3 color = tint;
	if (t == ty) color = d.y > 0.0 ? vec3(0.6) : mix(vec3(0.42, 0.40, 0.37), vec3(0.26, 0.17, 0.10), step(0.6, b));
	else if (c < shelves && at.y < 2.1) {
		float x = t == tz ? at.x : at.z;
		vec2 u = vec2(x / 0.16, at.y / 0.38);
		vec2 bay = floor(vec2(x / 1.1, u.y));
		float full = step(anka_dice(floor(u) + id), 0.8);
		vec3 kind = vec3(anka_dice(bay + id), anka_dice(bay + id + 7.0), anka_dice(bay + id + 13.0));
		color = mix(vec3(0.13), mix(vec3(0.34), kind, 0.45) * (0.6 + 0.5 * anka_dice(floor(u) + id + 3.0)), full * step(0.1, fract(u.y)) * step(fract(u.y), 0.8));
	}
	// Two rows of something waist high: tables, racks, people's heads would be higher.
	for (int i = 0; i < 2; i++) {
		float tf = (1.6 + 2.6 * float(i) + c) / d.z;
		vec3 f = vec3(p, 0.0) + d * tf;
		float x = f.x / 1.4 + b * 3.0 + float(i) * 0.5;
		if (tf < t && f.y < mix(0.75, 1.25, step(c, shelves)) && f.y > 0.0 && fract(x) < 0.62) { color = mix(vec3(0.22, 0.16, 0.11), vec3(0.45), anka_dice(vec2(floor(x), id.x))); at = f; t = tf; break; }
	}
	vec3 lamp = LAMPS[1 + int(b * 1.999)] * anka_front_lamp * 1.7;
	vec3 seen = color * (anka_front_outside * (0.14 * exp(-1.6 * at.z / size.z) + 0.02) + (on ? lamp : vec3(0.0)));
	if (on && t == ty && d.y > 0.0) seen += lamp * 4.0 * step(abs(fract(at.x / 1.5) - 0.5), 0.06) * step(0.3, fract(at.z / 1.6));
	return seen;
}
