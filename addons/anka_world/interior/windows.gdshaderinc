// Daylight in a small interior that enters only through its glass.
//
// A cabin lit by the open sky looks like moulded plastic: every panel gets
// the same light and even a footwell mirrors the clouds. Here each opening
// is a sheet of sky, and a surface receives what its hemisphere sees of
// them. The answer is exact and smooth, with nothing sampled or baked.
//
// Give up to eight four-cornered openings in the interior's own metres,
// corners in order around the pane, and the share of light the glass passes,
// through windows.gd, which works out the rest.
#ifndef ANKA_WINDOWS
#define ANKA_WINDOWS
const int ANKA_WINDOW_COUNT = 8;
uniform vec3 anka_window_corner[ANKA_WINDOW_COUNT * 4];
uniform vec4 anka_window_plane[ANKA_WINDOW_COUNT];
uniform vec4 anka_window_side[ANKA_WINDOW_COUNT * 4];
uniform float anka_window_pass[ANKA_WINDOW_COUNT];
uniform int anka_windows = 0;

// One edge of Lambert's formula, by the fitted arccosine that stays smooth
// for nearly parallel directions.
vec3 anka_window_edge(vec3 a, vec3 b) {
	float x = dot(a, b);
	float y = abs(x);
	float up = 0.8543985 + (0.4965155 + 0.0145206 * y) * y;
	float down = 3.4175940 + (4.1616724 + y) * y;
	float v = up / down;
	float turn = x > 0.0 ? v : 0.5 * inversesqrt(max(1.0 - x * x, 1e-7)) - v;
	return cross(a, b) * turn;
}

// Light through pane i at p, before any surface turns to it.
vec3 anka_window_pane(int i, vec3 p) {
	vec3 a = normalize(anka_window_corner[i * 4] - p);
	vec3 b = normalize(anka_window_corner[i * 4 + 1] - p);
	vec3 c = normalize(anka_window_corner[i * 4 + 2] - p);
	vec3 d = normalize(anka_window_corner[i * 4 + 3] - p);
	vec3 f = anka_window_edge(a, b) + anka_window_edge(b, c) + anka_window_edge(c, d) + anka_window_edge(d, a);
	// Toward the pane, whichever way round its corners were given.
	return f * sign(dot(f, a + b + c + d));
}

// Share of a white-lit hemisphere reaching p facing n, 0 to 1. `from` is
// where it comes from on average.
float anka_window_light(vec3 p, vec3 n, out vec3 from) {
	float sum = 0.0;
	from = vec3(0.0);
	for (int i = 0; i < anka_windows; i++) {
		vec3 f = anka_window_pane(i, p);
		float size = length(f);
		// Clipping at the horizon, taken from a sphere of the same size.
		float share = max(0.0, (size * size + dot(f, n) / max(size, 1e-5)) / (size + 1.0)) * size;
		share *= anka_window_pass[i];
		sum += share;
		from += f * share;
	}
	from = normalize(from + n * 1e-4);
	return min(sum, 1.0);
}

// The same share for two ways of facing at one spot, such as a surface and
// the scanned relief on it, for the price of one.
vec2 anka_window_pair(vec3 p, vec3 n, vec3 m) {
	vec2 sum = vec2(0.0);
	for (int i = 0; i < anka_windows; i++) {
		vec3 f = anka_window_pane(i, p);
		float size = length(f);
		vec2 share = max(vec2(0.0), (size * size + vec2(dot(f, n), dot(f, m)) / max(size, 1e-5)) / (size + 1.0)) * size;
		sum += share * anka_window_pass[i];
	}
	return min(sum, vec2(1.0));
}

// How far inside pane i the line from p along d crosses its plane, in metres.
// Negative is outside it, and far outside when the pane lies behind.
float anka_window_cross(int i, vec3 p, vec3 d) {
	vec4 plane = anka_window_plane[i];
	float slope = dot(plane.xyz, d);
	float t = (plane.w - dot(p, plane.xyz)) / (abs(slope) < 1e-4 ? 1e-4 : slope);
	if (t <= 0.0) return -1e9;
	vec4 q = vec4(p + d * t, 1.0);
	return min(min(dot(anka_window_side[i * 4], q), dot(anka_window_side[i * 4 + 1], q)),
			min(dot(anka_window_side[i * 4 + 2], q), dot(anka_window_side[i * 4 + 3], q)));
}

// Share of a distant light, such as the sun, that reaches p from direction d
// through the glass. `soft` is the width of the edge in metres.
float anka_window_ray(vec3 p, vec3 d, float soft) {
	float light = 0.0;
	for (int i = 0; i < anka_windows; i++) {
		float edge = anka_window_cross(i, p, d);
		if (edge > -soft) light = max(light, smoothstep(-soft, soft, edge) * anka_window_pass[i]);
	}
	return light;
}

// The share of a distant light passed by the pane it comes through, for a
// room whose walls already cast its shadows. There is no edge to draw: the
// pane nearest to where the ray leaves decides.
float anka_window_exit(vec3 p, vec3 d) {
	float best = 1e9;
	float light = 0.0;
	for (int i = 0; i < anka_windows; i++) {
		float edge = anka_window_cross(i, p, d);
		float off = max(0.0, -edge);
		// Behind is no way out.
		if (off < best) {
			best = off;
			light = anka_window_pass[i];
		}
	}
	return light;
}
#endif
