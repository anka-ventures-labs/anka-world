shader_type spatial;
render_mode world_vertex_coords, diffuse_lambert;
// Ground of one flat town: asphalt, pavers, kerbs, lawn, soil, sand and paint out of packed scans (tools/scan_pack.py),
// in the colours of the real ones, laid by place in the world. paving.gd fills in the numbers.
#include "../vegetation/vegetation.gdshaderinc"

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
uniform vec3 low[ROWS];
uniform vec3 high[ROWS];
// Roughness of dark and light spots, how much patches of some metres differ, whether it is a street.
uniform vec4 look[ROWS];
// Pavers: length, width, joint in metres, and how far each row is shifted. Zero length for none.
uniform vec4 joint[ROWS];
// Colour of the joint against the stone, and how much one stone differs from the next.
uniform vec4 stone[ROWS];
// Paint on top: its colour, and how much of it is left.
uniform vec4 paint = vec4(0.0);
// The town from above. Red: row of plain ground. Green: bearing of the nearest street, half a turn.
uniform sampler2D land : filter_nearest, repeat_disable;
// Red: metres from the middle of the nearest lane over 2.55. Green: from the edge of the road over 6.4. Blue: from a wall over 8.
uniform sampler2D near_ : filter_linear, repeat_disable;
// Where red says 255, ground within x metres of a kerb or y of a wall is row `split_rows.x`, the rest is y, with an edging of row z between.
uniform vec2 split = vec2(3.0, 3.5);
uniform ivec3 split_rows = ivec3(0);
// What each of the two covers: corner and size, metres.
uniform vec4 town = vec4(-1.0, -1.0, 2.0, 2.0);
uniform vec4 town_near = vec4(-1.0, -1.0, 2.0, 2.0);
uniform float wet = 0.0;
// Rows of pavers in another colour along the road: which row of the table, from and to how many metres from the road's edge, how much of the colour.
uniform vec4 bands[4];
uniform vec3 band_tones[4];
varying vec3 at;
varying vec3 up;

vec2 turned(vec2 p, float a) { return vec2(p.x * cos(a) + p.y * sin(a), -p.x * sin(a) + p.y * cos(a)); }

// Relief and light of a scan. Two copies, turned against each other, trade places over some metres, so that no repeat shows.
vec3 read(int r, vec2 p, out vec2 slope) {
	float m = lay[r].y;
	vec3 a = texture(scans, vec3(p / m, lay[r].x)).rgb;
	vec3 b = texture(scans, vec3(turned(p, 1.13) / (m * 0.83) + 0.37, lay[r].x)).rgb;
	float w = smoothstep(0.38, 0.62, anka_patch(p, m * 1.7, 11u) + 0.25 * (a.b - b.b));
	vec2 sa = vec2(a.r - 0.5, 0.5 - a.g) * 2.0;
	vec2 sb = turned(vec2(b.r - 0.5, 0.5 - b.g) * 2.0, -1.13);
	slope = mix(sa, sb, w);
	return vec3(mix(a.b, b.b, w));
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
	int r = own >= 0 ? own : int(plan.x + 0.5);
	if (r > 254) {
		float inner = min(lie.g * 6.4 - split.x, lie.b * 8.0 - split.y);
		r = abs(inner) < 0.07 ? split_rows.z : inner < 0.0 ? split_rows.x : split_rows.y;
	}
	r = clamp(r, 0, ROWS - 1);
	float bearing = texture(land, where).g * PI;
	if (upright) p = UV;
	vec2 slope;
	float light = read(r, p, slope).x;
	// A sliver seen edge-on has no size that can be told. Without a bound its sums below have no value, and glow makes a ball of light of that pixel.
	float seen = min(length(fwidth(p)), 100.0);
	if (!(seen >= 0.0)) seen = 100.0;
	float t = clamp(0.5 + (light - 0.5) * lay[r].z, 0.0, 1.0);
	float patch_ = anka_patch(at.xz, 7.0, 21u) * 0.6 + anka_patch(at.xz, 31.0, 22u) * 0.4;
	vec3 colour = mix(low[r], high[r], t) * mix(1.0 - look[r].z, 1.0 + look[r].z, patch_);
	float rough = mix(look[r].x, look[r].y, t);
	slope *= lay[r].w;
	if (joint[r].x > 0.0) {
		vec2 q = upright ? p : turned(p, bearing);
		vec2 size = joint[r].xy;
		float course = floor(q.y / size.y);
		q.x += course * joint[r].w * size.x;
		vec2 cell = vec2(floor(q.x / size.x), course);
		vec2 in_ = vec2(fract(q.x / size.x) * size.x, fract(q.y / size.y) * size.y);
		vec2 edge = min(in_, size - in_);
		if (upright) edge.y = 1.0;
		float near_edge = min(edge.x, edge.y);
		float wide = joint[r].z * 0.5;
		// A joint thinner than a pixel is averaged with the stone.
		float gap = smoothstep(wide + seen * 0.7, wide - seen * 0.7, near_edge) * min(1.0, wide * 2.0 / max(seen, 1e-4));
		vec4 dice = anka_cell_hash(ivec2(cell), 31u);
		float far = smoothstep(0.35, 0.05, seen / size.y);
		colour *= mix(1.0, 1.0 + stone[r].w * (dice.x - 0.5) * 2.0, far);
		colour *= mix(vec3(1.0), stone[r].rgb, gap);
		rough = mix(rough + 0.12 * (dice.y - 0.5) * far, 0.95, gap);
		float bevel = smoothstep(wide + 0.012, wide, near_edge) * smoothstep(0.02, 0.004, seen);
		vec2 fall = edge.x < edge.y ? vec2(in_.x < size.x * 0.5 ? -1.0 : 1.0, 0.0) : vec2(0.0, in_.y < size.y * 0.5 ? -1.0 : 1.0);
		// Every stone lies a little askew.
		vec2 askew = (dice.zw - 0.5) * 0.02 * far;
		slope += upright ? vec2(0.0) : turned(fall * bevel * 0.5 + askew, -bearing);
	}
	if (!upright) for (int i = 0; i < 4; i++) {
		float off = lie.g * 6.4;
		if (bands[i].w > 0.0 && int(bands[i].x + 0.5) == r && off > bands[i].y && off < bands[i].z) colour = mix(colour, band_tones[i] * colour / max((low[r] + high[r]) * 0.5, vec3(0.02)), bands[i].w);
	}
	if (look[r].w > 0.5 && !upright) {
		// Tyres polish and darken two tracks in each lane, and oil drips between them. Dust gathers along the kerb.
		float off = lie.r * 2.55 + 0.25 * (anka_patch(p, 5.0, 41u) - 0.5);
		float track = exp(-(off - 0.82) * (off - 0.82) / 0.09) * step(off, 2.4);
		float oil = exp(-off * off / 0.1024);
		float kerb = 1.0 - smoothstep(0.1, 1.0, lie.g * 6.4 + 0.5 * (patch_ - 0.5));
		colour *= 1.0 - 0.12 * track - 0.07 * oil * (0.5 + patch_);
		colour = mix(colour, colour * vec3(1.45, 1.36, 1.2), kerb * 0.55);
		rough -= 0.10 * track;
	} else if (!upright) {
		// Grime and moss where feet do not go: along walls.
		colour *= mix(vec3(0.72, 0.72, 0.66), vec3(1.0), smoothstep(0.05, 0.9, lie.b * 8.0 + 0.4 * (patch_ - 0.5)));
	}
	if (coat.a > 0.0) {
		float left = smoothstep(0.02, 0.2, coat.a * 1.15 - 0.75 * anka_patch(p, 1.3, 61u) * (1.0 - coat.a) - 0.65 * smoothstep(0.45, 0.8, light) * (1.0 - coat.a));
		colour = mix(colour, coat.rgb * (0.86 + 0.28 * (light - 0.5)) * mix(0.82, 1.0, patch_), left);
		rough = mix(rough, 0.62, left);
		slope *= mix(1.0, 0.6, left);
	}
	colour = mix(vec3(0.2), clamp(colour, 0.0, 1.0), vec3(equal(colour, colour)));
	if (!(rough >= 0.0)) rough = 0.9;
	if (!(dot(slope, slope) < 100.0)) slope = vec2(0.0);
	if (!(dot(NORMAL, NORMAL) > 0.01)) NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = colour * (1.0 - 0.35 * wet);
	ROUGHNESS = clamp(mix(rough, 0.2, wet), 0.05, 1.0);
	SPECULAR = 0.35;
	if (!upright) {
		// Relief finer than a pixel becomes roughness, not glitter.
		float show = smoothstep(0.03, 0.006, seen);
		vec3 n = normalize(vec3(slope.x * show, 1.0, slope.y * show));
		NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
		// Under a wall half the sky is missing.
		AO = mix(0.5, 1.0, smoothstep(0.0, 0.7, lie.b));
		AO_LIGHT_AFFECT = 0.0;
	}
}
