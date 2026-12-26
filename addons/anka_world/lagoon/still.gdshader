shader_type spatial;
render_mode world_vertex_coords, diffuse_lambert;
// Still or slow water over a bed that is seen as far as the water is clear: lagoons, lakes, canals, pools.
// Opaque on purpose: it needs no second picture of the scene, sorts with everything, and can carry screen-space reflections.
// UV.x is metres from the shore, UV.y metres to the bed below.
#include "../vegetation/vegetation.gdshaderinc"
#include "../water/surface.gdshaderinc"
#include "../finite.gdshaderinc"

// A packed scan of the bed (tools/scan_pack.py), its size in metres, and the bed's colour, linear.
uniform sampler2D bed : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float bed_metres = 2.0;
uniform vec3 bed_tone = vec3(0.6, 0.56, 0.46);
// Share of light lost in each metre, and the colour that deep water sends back.
uniform vec3 loss = vec3(0.35, 0.06, 0.035);
uniform vec3 body = vec3(0.01, 0.07, 0.08);
// Tiles of a pool, metres. Zero for none.
uniform float tiles = 0.0;
// Metres a second at mast height, where it blows to, and how far the edge laps up and down.
uniform float wind = 1.6;
uniform vec2 blows = vec2(0.8, 0.6);
uniform float lap = 0.008;
global uniform float anka_cloud_clock;
varying vec3 at;

// Slopes of many crossing waves of whole physics: long ones run faster. Each fades where a pixel cannot hold it.
vec3 ripples(vec2 p, float seconds, float span) {
	vec2 slope = vec2(0.0);
	float lost = 0.0;
	float height = anka_water_slope(wind);
	float along = atan(blows.y, blows.x);
	// Gusts leave smooth lanes.
	float gust = mix(0.35, 1.25, anka_patch(p - blows * seconds * 0.6, 23.0, 71u) * 0.6 + anka_patch(p - blows * seconds * 0.9, 7.0, 72u) * 0.4);
	for (int i = 0; i < 13; i++) {
		float f = float(i);
		float wave = 1.9 * pow(0.74, f);
		float k = 6.2832 / wave;
		// Gravity for the long ones, the water's skin for the short.
		float speed = sqrt(9.81 * k + 7.3e-5 * k * k * k);
		float turn = along + sin(f * 2.399 + 0.7) * 1.35;
		vec2 way = vec2(cos(turn), sin(turn));
		float bent = 1.7 * anka_patch(p + f * 13.0, wave * 5.0, uint(80 + i));
		float share = exp2(-pow(span * 2.2 / wave, 2.0));
		float steep = height * gust * 0.40;
		slope += way * cos(dot(p, way) * k - speed * seconds + f * 1.9 + bent * 3.0) * steep * share;
		lost += steep * steep * 0.5 * (1.0 - share * share);
	}
	return vec3(slope, sqrt(lost));
}

void vertex() {
	VERTEX.y += lap * sin(anka_cloud_clock * 0.9 + dot(VERTEX.xz, vec2(0.11, 0.07))) * smoothstep(6.0, 0.0, UV.x);
	at = VERTEX;
}

void fragment() {
	vec3 here = anka_finite(at);
	// Metres from the shore and to the bed, which have no value where the place has none.
	vec2 shore = anka_somewhere(at) ? UV : vec2(10.0, 1.0);
	vec3 eye = normalize(CAMERA_POSITION_WORLD - here);
	float span = anka_bounded(max(length(dFdx(here.xz)), length(dFdy(here.xz))));
	vec3 wave = ripples(here.xz, anka_cloud_clock, span);
	// The shore stills them.
	wave *= smoothstep(-0.2, 1.6, shore.x) * 0.8 + 0.2;
	vec3 n = normalize(vec3(-wave.x, 1.0, -wave.y));
	n = anka_water_visible(n, eye, wave.z);
	float deep = max(shore.y, 0.0);
	// Where the bent ray meets the bed.
	vec3 down = refract(-eye, n, 0.75);
	vec2 spot = here.xz + down.xz / max(-down.y, 0.3) * deep;
	vec3 got = texture(bed, spot / bed_metres).rgb;
	vec3 floor_ = bed_tone * (0.55 + 0.9 * got.b) * mix(0.86, 1.1, anka_patch(spot, 5.0, 90u));
	if (tiles > 0.0) {
		vec2 e = abs(fract(spot / tiles) - 0.5);
		float seen = span / tiles;
		floor_ *= 1.0 - 0.3 * smoothstep(0.46 - seen, 0.5, max(e.x, e.y)) * smoothstep(0.6, 0.15, seen);
	}
	// Light that the ripples gather on the bed.
	float a = anka_patch(spot * 1.0 + anka_cloud_clock * vec2(0.13, 0.07), 0.55, 91u);
	float b = anka_patch(spot * 1.13 - anka_cloud_clock * vec2(0.09, 0.12), 0.47, 92u);
	float net = pow(max(1.0 - abs(a - b) * 1.6, 0.0), 9.0);
	floor_ *= 1.0 + (net - 0.32) * 0.75 * smoothstep(0.05, 0.5, deep) * smoothstep(0.35, 0.06, span) * exp(-deep * loss.g * 4.0);
	float path = deep * (1.0 / max(-down.y, 0.3) + 1.25);
	vec3 through = exp(-loss * path);
	// Sand at the waterline is wet, and so darker.
	floor_ *= mix(0.62, 0.8, smoothstep(0.0, 0.5, deep));
	vec3 colour = floor_ * through + body * (1.0 - through);
	float mirror = anka_water_fresnel(dot(n, eye), wave.z);
	ALBEDO = colour * (1.0 - mirror);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ROUGHNESS = clamp(sqrt(0.0009 + wave.z * wave.z * 1.6), 0.03, 0.4);
	// F0 of water is 0.02.
	SPECULAR = 0.25;
}
