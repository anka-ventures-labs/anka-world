shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert, shadows_disabled, depth_draw_never;
#include "../lighting/air.gdshaderinc"
// Water that falls: fall.gd builds the strip. Each spot of it left the edge `t` seconds ago, and what one sees at t now is seen at t + 1 in a second. So a pattern that is drawn over
// the moment at which water left the edge falls as fast as water does, and is drawn out as water is, without a word about speed.

// Fixed, so that a picture can be taken twice: fall.gd counts it.
uniform float clock = 0.0;
// Metres to the side by which the jet wanders while it falls for a second.
uniform float unrest = 0.05;
uniform float salt = 0.0;
varying float left;      // seconds since it left the edge
varying float dense;     // optical depth of its drops
varying float side;      // -1 to 1 from edge to edge
varying float broad;     // metres across, as seen from here
varying float shut;      // 1 where it is whole water, 0 where it is drops
varying vec3 at;
varying vec3 right;

float dice(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p)) + 32768);
	uint h = q.x * 1597334677u ^ q.y * 3812015801u;
	h = (h ^ (h >> 15u)) * 2246822519u;
	return float((h ^ (h >> 13u)) & 65535u) / 65535.0;
}

float cloud(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y);
}

// The same, gone over to its mean where a pixel holds more than one patch of it.
float patch_(vec2 p, vec2 pixel) { return mix(cloud(p), 0.5, smoothstep(0.5, 1.4, max(pixel.x, pixel.y))); }

// CUSTOM0: the way that it falls there, and seconds. CUSTOM1: metres across, metres deep, optical depth, 0. NORMAL: level, from side to side of the fall.
void vertex() {
	vec3 down = normalize(CUSTOM0.xyz);
	left = CUSTOM0.w;
	dense = CUSTOM1.z;
	side = UV.x * 2.0 - 1.0;
	vec3 to = CAMERA_POSITION_WORLD - VERTEX;
	right = cross(down, normalize(to));
	// From straight above there is no side. Any will do.
	right = length(right) > 0.05 ? normalize(right) : NORMAL;
	vec3 out_ = normalize(cross(NORMAL, down) + vec3(1e-5, 0.0, 0.0));
	// As broad as an ellipse is from there.
	broad = length(vec2(dot(right, NORMAL) * CUSTOM1.x, dot(right, out_) * CUSTOM1.y));
	float sway = (cloud(vec2((clock - left) * 1.7, salt)) - 0.5) * 2.0 * unrest * max(left, 0.0) * max(left, 0.0);
	// Beyond its mean breadth fly single drops.
	VERTEX += right * (side * broad * 0.75 + sway) + normalize(to) * CUSTOM1.y * 0.35;
	at = VERTEX;
	shut = 1.0 - smoothstep(0.15, 0.9, left);
}

void fragment() {
	float x = side * broad * 0.75;
	float when = clock - left;
	vec2 across = vec2(x, when);
	// Strands an inch across and a twentieth of a second long, which at the foot of a high fall is a metre, and larger puffs. The eye does not see a drop: in the time that it needs for a picture the drop has gone on by a foot.
	vec2 fine = across * vec2(mix(11.0, 15.0, 1.0 - shut), 30.0);
	vec2 puffs = across * vec2(3.0, 7.0) + vec2(salt * 7.0, 0.0);
	float a = patch_(fine + vec2(salt * 13.0, 0.0), fwidth(fine));
	float b = patch_(puffs, fwidth(puffs));
	float c = patch_(fine * 2.7 + 17.0, fwidth(fine) * 2.7);
	// Drops go in crowds with gaps between them: a little less of either cloud leaves a hole, a little more a white knot. The mean stays what it was.
	float torn = exp(9.0 * (a * 0.42 + b * 0.33 + c * 0.25 - 0.5)) * 0.72;
	// Whole at first and even; later most of it falls in the middle.
	float reach = abs(side + (b - 0.5) * 0.5 * (1.0 - shut)) * 1.5;
	float shape = mix(exp(-reach * reach * 1.3) * (1.0 - smoothstep(0.75, 1.0, abs(side))), 1.0 - smoothstep(0.9, 1.15, reach), shut);
	float deep = dense * shape * mix(torn, 1.0, shut * 0.6);
	float white = 1.0 - exp(-deep);
	// Water that has not broken up is clear, and shows by what it mirrors: folds along the way it falls.
	float folds = patch_(vec2(x * 16.0 + salt, when * 5.0 + left * 3.0), fwidth(vec2(x * 16.0, when * 5.0)));
	float thread = smoothstep(0.55, 0.85, folds + 0.25 * a);
	float clear = shape * (0.28 + 0.5 * thread);
	ALPHA = clamp(mix(white, clear, shut), 0.0, 1.0);
	ALBEDO = mix(vec3(0.82, 0.86, 0.88), vec3(0.34, 0.38, 0.39), shut * (1.0 - thread));
	ROUGHNESS = mix(0.95, 0.12, shut);
	SPECULAR = mix(0.2, 0.5, shut);
	// Drops scatter to all sides, and a crowd of them is lit like a pillar of chalk through which some light comes from behind.
	vec3 eye = normalize(CAMERA_POSITION_WORLD - at);
	vec3 n = normalize(eye * 0.55 + right * side * 0.7 + vec3(0.0, 0.45, 0.0) + right * (folds - 0.5) * shut);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	BACKLIGHT = vec3(0.45) * (1.0 - shut);
	FOG = anka_air(at, CAMERA_POSITION_WORLD);
}
