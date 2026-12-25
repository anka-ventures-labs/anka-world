shader_type spatial;
render_mode world_vertex_coords, diffuse_lambert;
// Ground of one flat town: asphalt, pavers, kerbs, lawn, soil, sand and paint out of packed scans (tools/scan_pack.py),
// in the colours of the real ones, laid by place in the world. paving.gd fills in the numbers.
#include "../vegetation/vegetation.gdshaderinc"
#include "../environment/field.gdshaderinc"
#include "../weather/wet.gdshaderinc"
#include "wear.gdshaderinc"

const int ROWS = 16;
uniform sampler2DArray scans : filter_linear_mipmap_anisotropic, repeat_enable;
// Which row this surface is. Below zero, `land` says so for each spot.
uniform int row = 0;
// Many finishes in one mesh: the row, plus one, and which of `paints` are in CUSTOM0. See paving.gd, together().
uniform bool marked = false;
uniform vec4 paints[8];
varying flat vec2 mark;
// Layer, metres of the scan, how strong its light and dark are, how strong its relief is.
uniform vec4 lay[ROWS];
// Colour of the scan's dark and light spots, linear.
uniform vec3 low_tone[ROWS];
uniform vec3 high_tone[ROWS];
// The tint of its yellowest stretches against its greenest, and how wide they are, metres. See anka_lawn_tint().
uniform vec4 drift[ROWS];
// Roughness of dark and light spots, how much patches of some metres differ, whether it is a street.
uniform vec4 look[ROWS];
// Pavers: length, width, joint in metres, and how far each row is shifted. Zero length for none.
uniform vec4 joint[ROWS];
// Colour of the joint against the stone, and how much one stone differs from the next.
uniform vec4 stone[ROWS];
// Within how many metres of the road's edge stones of another size lie, and that size.
uniform vec4 beside[ROWS];
// Paint on top: its colour, and how much of it is left.
uniform vec4 paint = vec4(0.0);
// The town from above. Red: row of plain ground. Green: bearing of the nearest street, half a turn.
uniform sampler2D land : filter_nearest, repeat_disable;
// Red: metres from the middle of the nearest lane over 2.55. Green: from the edge of the road over 6.4. Blue: from a wall over 8.
uniform sampler2D near_ : filter_linear, repeat_disable;
// Where red says 255, ground within x metres of a kerb or y of a wall is row `split_rows.x`, the rest is y, with an edging of row z between.
uniform vec2 split = vec2(3.0, 3.5);
uniform ivec3 split_rows = ivec3(0);
// How much of its drift a lawn has there, over the same ground as `land`: 0 on small ones. White, and all of it, if nobody says.
uniform sampler2D drifts : hint_default_white, filter_linear, repeat_disable;
// What each of the two covers: corner and size, metres.
uniform vec4 town = vec4(-1.0, -1.0, 2.0, 2.0);
uniform vec4 town_near = vec4(-1.0, -1.0, 2.0, 2.0);
// Age, all zero for ground as good as new. A second scan that trades places with the first, such as cracked asphalt: layer, metres (0 for none),
// share of the ground, how dark its cracks are.
uniform vec4 age[ROWS];
// Grain as it was scanned: the strength (1 for the scan's own, 0 for colours from `low` to `high`), and what keeps the mean of either scan at the mean of
// the two colours. A straight line from low to high in light had left a third of the grain. Last: 1 for paving that covers pavements and paths too, -1 for these.
uniform vec4 grain[ROWS];

// A scan's own light as a share of its mean. The few brightest chips are held back: on a screen they become a sieve of white dots.
float anka_grain(float light, float strong) {
	float l = max(light * 2.0, 0.02);
	return pow(l < 1.3 ? l : 1.3 + 0.55 * (1.0 - exp(-(l - 1.3) / 0.55)), 2.2 * strong);
}
// Grooves pressed into every paver: how many squares across, how wide a groove is in metres, how dark, and the share of pavers that have them.
uniform vec4 pressed[ROWS];
// How strongly the wide scan shows, dirt along the kerb, how dark tyres have made their tracks, share of stones that are broken.
uniform vec4 worn[ROWS];
// A scan of many metres, for what differs from one end of the street to the other: layer and metres.
uniform vec2 broad_scan = vec2(0.0);
// Trenches and patches that somebody has filled. Red: metres into one, 0.5 at its edge, 2.56 m from end to end. Green: a dice for each.
uniform sampler2D mend : filter_linear, repeat_disable, hint_default_black;
uniform vec4 town_mend = vec4(-1.0, -1.0, 0.0, 0.0);
// Rain stands in low places and along the kerb. Without it the ground gets darker and smoother everywhere alike.
uniform bool pools = false;
// For weak hardware: one copy of each scan, no wide scan, no rings.
uniform bool lean = false;
// Rows of pavers in another colour along the road: which row of the table, from and to how many metres from the road's edge, how much of the colour.
uniform vec4 bands[4];
uniform vec3 band_tones[4];
varying vec3 at;
varying vec3 up;

vec2 turned(vec2 p, float a) { return vec2(p.x * cos(a) + p.y * sin(a), -p.x * sin(a) + p.y * cos(a)); }

// Relief and light of a scan. Two copies, turned against each other, trade places over some metres, so that no repeat shows. `swap` below zero
// leaves it to the ground which of them lies where. The answer: light, and how much of it is the second scan.
vec2 read(int r, vec2 p, float swap, out vec2 slope) {
	float m = lay[r].y;
	vec3 a = texture(scans, vec3(p / m, lay[r].x)).rgb;
	slope = vec2(a.r - 0.5, 0.5 - a.g) * 2.0;
	if (lean) return vec2(a.b, 0.0);
	bool other = age[r].y > 0.0;
	vec3 b = other ? texture(scans, vec3(turned(p, 1.13) / age[r].y + 0.37, age[r].x)).rgb : texture(scans, vec3(turned(p, 1.13) / (m * 0.83) + 0.37, lay[r].x)).rgb;
	float w = anka_patch(p, m * 1.7, 11u) + 0.25 * (a.b - b.b) + (other ? age[r].z - 0.5 : 0.0);
	// Half of one scan and half of another is a blur of both. So they change over within a hand's breadth, stone by stone.
	w = swap >= 0.0 ? swap : grain[r].x > 0.0 ? smoothstep(0.485, 0.515, w + 0.35 * (a.b - b.b)) : smoothstep(0.38, 0.62, w);
	slope = mix(slope, turned(vec2(b.r - 0.5, 0.5 - b.g) * 2.0, -1.13), w);
	return vec2(mix(a.b, b.b, w), other ? w : 0.0);
}

void vertex() {
	at = VERTEX;
	up = NORMAL;
	mark = CUSTOM0.xy * 255.0;
}

void fragment() {
	vec2 p = at.xz;
	vec2 where = (p - town.xy) / town.zw;
	vec4 lie = texture(near_, (p - town_near.xy) / town_near.zw);
	bool upright = abs(up.y) < 0.5;
	// The edge between two kinds of plain ground is never a staircase.
	vec2 loose = p + (vec2(anka_patch(p, 1.7, 3u), anka_patch(p, 1.7, 4u)) - 0.5) * 3.4 + (vec2(anka_patch(p, 0.35, 5u), anka_patch(p, 0.35, 6u)) - 0.5) * 0.9;
	vec2 plan = texture(land, (loose - town.xy) / town.zw).rg * 255.0;
	int own = marked ? int(mark.x + 0.5) - 1 : row;
	vec4 coat = marked ? paints[int(mark.y + 0.5)] : paint;
	int said = int(plan.x + 0.5);
	if (own >= 0 && said < ROWS && grain[own].w < -0.5 && grain[said].w > 0.5) own = -1;
	int r = own >= 0 ? own : said;
	if (r > 254) {
		float inner = min(lie.g * 6.4 - split.x, lie.b * 8.0 - split.y);
		r = abs(inner) < 0.07 ? split_rows.z : inner < 0.0 ? split_rows.x : split_rows.y;
	}
	r = clamp(r, 0, ROWS - 1);
	float bearing = texture(land, where).g * PI;
	if (upright) p = UV;
	// How far inside a filled trench this is, metres, and which one.
	vec3 fill = vec3(-1.0, 0.0, 0.0);
	if (town_mend.z > 0.0 && !upright) fill.xy = (texture(mend, (p - town_mend.xy) / town_mend.zw).rg - vec2(0.5, 0.0)) * vec2(2.56, 1.0);
	// A sliver seen edge-on has no size that can be told. Without a bound its sums below have no value, and glow makes a ball of light of that pixel.
	float seen = min(length(fwidth(p)), 100.0);
	if (!(seen >= 0.0)) seen = 100.0;
	bool filled = fill.x > 0.0;
	vec2 cell = vec2(0.0), in_ = vec2(0.0), size = lie.g * 6.4 < beside[r].x ? beside[r].yz : joint[r].xy;
	vec4 dice = vec4(0.5);
	bool stones = size.x > 0.0 && !filled;
	if (stones) {
		vec2 q = upright ? p : turned(p, bearing);
		float course = floor(q.y / size.y);
		q.x += course * joint[r].w * size.x;
		cell = vec2(floor(q.x / size.x), course);
		in_ = vec2(fract(q.x / size.x) * size.x, fract(q.y / size.y) * size.y);
		dice = anka_cell_hash(ivec2(cell), 31u);
	}
	vec2 slope;
	vec2 got = read(r, p, filled ? 0.0 : stones && age[r].y > 0.0 ? step(1.0 - worn[r].w, dice.y) : -1.0, slope);
	float light = got.x;
	// At one's feet a scan of two metres is soft. The same scan smaller gives the chips their edges back.
	float close = worn[r].x > 0.0 && !lean ? smoothstep(0.006, 0.0022, seen) : 0.0;
	if (close > 0.0) light += (texture(scans, vec3(turned(p, 0.6) / (lay[r].y * 0.31), lay[r].x)).b - 0.5) * 0.8 * close;
	float t = clamp(0.5 + (light - 0.5) * lay[r].z, 0.0, 1.0);
	float patch_ = anka_patch(at.xz, 7.0, 21u) * 0.6 + anka_patch(at.xz, 31.0, 22u) * 0.4;
	vec3 colour = mix(low_tone[r], high_tone[r], t);
	if (grain[r].x > 0.0) {
		vec3 mean = (low_tone[r] + high_tone[r]) * 0.5;
		// Light and dark chips keep their own hue. Smaller copies of a scan have lost the bright ones already, and with them the need to make up for these.
		vec3 hue = colour / max(dot(colour, vec3(0.2126, 0.7152, 0.0722)), 1e-3) * dot(mean, vec3(0.2126, 0.7152, 0.0722));
		float even = mix(mix(grain[r].y, grain[r].z, got.y), 1.0, smoothstep(0.004, 0.06, seen));
		colour = mix(mean, hue, 0.6) * even * anka_grain(light, grain[r].x) * mix(0.93, 1.07, anka_patch(at.xz, 1.3, 23u));
	}
	colour *= mix(1.0 - look[r].z, 1.0 + look[r].z, patch_);
	if (!upright && drift[r].w > 0.0) colour *= anka_lawn_tint(at.xz, drift[r], texture(drifts, where).r);
	float rough = mix(look[r].x, look[r].y, t);
	slope *= lay[r].w;
	// Cracks are darker than any stone in the asphalt.
	colour *= 1.0 - age[r].w * got.y * smoothstep(0.36, 0.16, light);
	float broad = 0.5;
	if (worn[r].x > 0.0 && !lean) {
		broad = texture(scans, vec3(turned(at.xz, 0.41) / broad_scan.y, broad_scan.x)).b;
		colour *= max(1.0 + (broad - 0.5) * 2.0 * worn[r].x, 0.2);
	}
	if (filled) {
		// Younger, darker and closer than what lies around it, or older and pale. Its seam was sealed, or not.
		colour *= mix(0.66, 1.16, fill.y);
		slope *= 0.7;
		float seam = smoothstep(0.045, 0.02, fill.x) * step(0.3, fract(fill.y * 7.0)) * min(1.0, 0.03 / max(seen, 1e-4));
		colour *= 1.0 - 0.55 * seam;
		rough = mix(rough, 0.6, seam);
	}
	if (stones) {
		vec2 edge = min(in_, size - in_);
		if (upright) edge.y = 1.0;
		float near_edge = min(edge.x, edge.y);
		float wide = joint[r].z * 0.5;
		// A joint thinner than a pixel is averaged with the stone.
		float gap = smoothstep(wide + seen * 0.7, wide - seen * 0.7, near_edge) * min(1.0, wide * 2.0 / max(seen, 1e-4));
		float far = smoothstep(0.35, 0.05, seen / size.y);
		colour *= mix(1.0, 1.0 + stone[r].w * (dice.x - 0.5) * 2.0, far);
		colour *= mix(vec3(1.0), stone[r].rgb, gap);
		rough = mix(rough + 0.12 * (dice.y - 0.5) * far, 0.95, gap);
		if (pressed[r].x > 0.0 && !upright && dice.z < pressed[r].w) {
			vec2 square = size / pressed[r].x, g = abs(fract(in_ / square + 0.5) - 0.5) * square;
			float half_ = pressed[r].y * 0.5, near_groove = min(g.x, g.y);
			float groove = smoothstep(half_ + seen * 0.6, half_ - seen * 0.6, near_groove) * min(1.0, pressed[r].y / max(seen, 1e-4)) * (1.0 - gap);
			colour *= 1.0 - pressed[r].z * groove;
		}
		float bevel = smoothstep(wide + 0.012, wide, near_edge) * smoothstep(0.02, 0.004, seen);
		vec2 fall = edge.x < edge.y ? vec2(in_.x < size.x * 0.5 ? -1.0 : 1.0, 0.0) : vec2(0.0, in_.y < size.y * 0.5 ? -1.0 : 1.0);
		// Every stone lies a little askew.
		vec2 askew = (dice.zw - 0.5) * 0.02 * far;
		slope += upright ? vec2(0.0) : turned(fall * bevel * 0.5 + askew, -bearing);
	}
	if (!upright) for (int i = 0; i < 4; i++) {
		float off = lie.g * 6.4;
		if (bands[i].w > 0.0 && int(bands[i].x + 0.5) == r && off > bands[i].y && off < bands[i].z) colour = mix(colour, band_tones[i] * colour / max((low_tone[r] + high_tone[r]) * 0.5, vec3(0.02)), bands[i].w);
	}
	if (look[r].w > 0.5 && !upright) {
		// Tyres polish and darken two tracks in each lane, and oil drips between them. Dust gathers along the kerb.
		float off = lie.r * 2.55 + 0.25 * (anka_patch(p, 5.0, 41u) - 0.5);
		float track = exp(-(off - 0.82) * (off - 0.82) / 0.09) * step(off, 2.4);
		float oil = exp(-off * off / 0.1024);
		float kerb = 1.0 - smoothstep(0.1, 1.0, lie.g * 6.4 + 0.5 * (patch_ - 0.5));
		colour *= 1.0 - worn[r].z * track - 0.07 * oil * (0.5 + patch_);
		colour = mix(colour, colour * vec3(1.45, 1.36, 1.2), kerb * 0.55);
		// What the rain washes together lies in the last hand before the stone.
		colour = mix(colour, vec3(0.05, 0.043, 0.033), worn[r].y * smoothstep(0.42, 0.04, lie.g * 6.4 + 0.35 * (anka_patch(p, 0.9, 43u) - 0.5)) * (0.6 + 0.4 * light));
		rough -= 0.10 * track;
	} else if (!upright) {
		// Grime and moss where feet do not go: along walls.
		colour *= mix(vec3(0.72, 0.72, 0.66), vec3(1.0), smoothstep(0.05, 0.9, lie.b * 8.0 + 0.4 * (patch_ - 0.5)));
		if (worn[r].y > 0.0) {
			// Drops of gum and oil, thick where people stand, and what is swept out of doors.
			vec4 spot = anka_cell_hash(ivec2(floor(p / 0.32)), 71u);
			float near_spot = distance(fract(p / 0.32) * 0.32, 0.06 + spot.xy * 0.2);
			float size_ = mix(0.007, 0.032, spot.w * spot.w * spot.w * spot.w);
			colour *= 1.0 - 0.42 * worn[r].y * step(0.6, spot.z) * smoothstep(size_ + max(seen, 0.004), size_ - max(seen, 0.004), near_spot) * min(1.0, size_ / max(seen, 1e-4));
			colour *= 1.0 - 0.45 * worn[r].y * smoothstep(0.55, 0.85, anka_patch(p, 1.1, 72u) * 0.6 + anka_patch(p, 0.23, 73u) * 0.4);
		}
	} else if (worn[r].y > 0.0) {
		// Tyres and splashes on the face of a kerb.
		colour *= 1.0 - 0.6 * worn[r].y * (0.35 + 0.65 * anka_patch(vec2(p.x, p.y * 6.0), 0.7, 75u));
	}
	if (coat.a > 0.0) {
		float left;
		if (worn[r].x > 0.0) {
			// Wheels take paint off first, and what was dug up since has none, or new.
			float track = exp(-(lie.r * 2.55 - 0.82) * (lie.r * 2.55 - 0.82) / 0.12) * step(lie.r, 0.95);
			left = anka_paint_left(p, 1.0 - coat.a + 0.22 * track, light * 2.0) * (filled ? step(0.5, fract(fill.y * 3.0)) : 1.0);
		} else left = smoothstep(0.02, 0.2, coat.a * 1.15 - 0.75 * anka_patch(p, 1.3, 61u) * (1.0 - coat.a) - 0.65 * smoothstep(0.45, 0.8, light) * (1.0 - coat.a));
		colour = mix(colour, coat.rgb * (0.86 + 0.28 * (light - 0.5)) * mix(0.82, 1.0, patch_), left);
		rough = mix(rough, 0.62, left);
		slope *= mix(1.0, 0.6, left);
	}
	colour = mix(vec3(0.2), clamp(colour, 0.0, 1.0), vec3(equal(colour, colour)));
	if (!(rough >= 0.0)) rough = 0.9;
	if (!(dot(slope, slope) < 100.0)) slope = vec2(0.0);
	if (!(dot(NORMAL, NORMAL) > 0.01)) NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float shine = 0.35;
	float show = grain[r].x > 0.0 ? smoothstep(0.07, 0.012, seen) : smoothstep(0.03, 0.006, seen);
	if (pools && wet > 0.0) {
		// Along the kerb the street is lowest.
		float low_ = look[r].w > 0.5 && !upright ? 0.55 * smoothstep(0.9, 0.05, lie.g * 6.4) : 0.0;
		vec2 water = anka_wet_water(at, up, light - low_ * 2.0);
		anka_wet_look(water, colour, rough, shine);
		slope *= 1.0 - water.y;
		if (water.y > 0.3 && seen < 0.02 && !lean) slope += anka_wet_rings(p) * 0.5;
	} else {
		colour *= 1.0 - 0.35 * wet;
		rough = mix(rough, 0.2, wet);
	}
	ALBEDO = colour;
	ROUGHNESS = clamp(rough, 0.03, 1.0);
	SPECULAR = shine;
	if (!upright) {
		// Relief finer than a pixel becomes roughness, not glitter.
		vec3 n = normalize(vec3(slope.x * show, 1.0, slope.y * show));
		NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
		// Under a wall half the sky is missing.
		AO = mix(0.5, 1.0, smoothstep(0.0, 0.7, lie.b));
		if (anka_field_far_frame.z > 0.0 || anka_field_near_frame.z > 0.0) AO = anka_field(at).x;
		AO_LIGHT_AFFECT = 0.0;
	}
}
