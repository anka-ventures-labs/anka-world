shader_type spatial;
// Open sea to the horizon, over the seabed that a survey knows. Colour comes from depth, white water from where the bed rises, light from the sky.
render_mode cull_disabled, specular_schlick_ggx;
#include "../lighting/air.gdshaderinc"
#include "surface.gdshaderinc"
#include "../finite.gdshaderinc"
#include "../origin.gdshaderinc"

// Slopes of one square of wind sea in red and green, its height in blue. Made by sea.gd.
uniform sampler2D ripples : filter_linear_mipmap_anisotropic, repeat_enable;
// Metres above the same zero as `level`, and where the picture lies: corner, one over breadth and depth.
uniform sampler2D bed : filter_linear, repeat_disable;
uniform vec4 bed_frame = vec4(0.0, 0.0, 0.001, 0.001);
uniform float level = 0.0;
// Whose sea this is, from x, y to z, w in the world, where several lie side by side over beds of their own.
uniform vec4 part = vec4(-1e9, -1e9, 1e9, 1e9);
uniform float wind = 6.0;
// The way the swell runs, its height from trough to crest and its length, in metres.
uniform vec2 swell_way = vec2(1.0, 0.0);
uniform float swell = 1.2;
uniform float swell_length = 95.0;
uniform float clock = 0.0;
// Seconds by which the swell comes later than over deep water, from tools/landscape/swell.py, and where that picture lies. Without it the waves run straight on.
uniform sampler2D late : filter_nearest, repeat_disable, hint_default_black;
uniform vec4 late_frame = vec4(0.0, 0.0, 0.001, 0.001);
uniform float bends = 0.0;
// Light lost per metre of water, and what deep water sends back.
uniform vec3 fades = vec3(0.42, 0.075, 0.062);
uniform vec3 deep = vec3(0.006, 0.030, 0.042);
uniform vec3 sand = vec3(0.30, 0.27, 0.21);
// An aerial photograph on the frame below: where it is white, the sea breaks there on most days.
uniform sampler2D photo : source_color, filter_linear_mipmap, repeat_disable, hint_default_black;
uniform vec4 photo_frame = vec4(0.0, 0.0, 0.001, 0.001);


varying vec3 at;
varying float depth;
varying vec2 rises;

float bed_at(vec2 p) {
	vec2 uv = (p - bed_frame.xy) * bed_frame.zw;
	// Beyond the survey it is deep before long, whatever stands at the edge. Land that goes on there is drawn by the hills, which hide the water.
	float past = length(max(abs(uv - 0.5) - 0.5, 0.0) / bed_frame.zw);
	float edge = textureLod(bed, uv, 0.0).r;
	return mix(edge, min(edge - 0.02 * past, level - 30.0), smoothstep(0.0, 100.0, past));
}

// Between its four points by hand: numbers this fine are not blended by every graphics chip, and a tenth of a second is seen.
float late_at(vec2 p) {
	if (bends == 0.0) return 0.0;
	ivec2 most = textureSize(late, 0) - 1;
	vec2 q = clamp((p - late_frame.xy) * late_frame.zw * vec2(most + 1) - 0.5, vec2(0.0), vec2(most));
	ivec2 a = ivec2(q);
	ivec2 b = min(a + 1, most);
	vec2 f = q - vec2(a);
	return mix(mix(texelFetch(late, a, 0).r, texelFetch(late, ivec2(b.x, a.y), 0).r, f.x), mix(texelFetch(late, ivec2(a.x, b.y), 0).r, texelFetch(late, b, 0).r, f.x), f.y);
}

// Radians a second of a wave this many radians to the metre over deep water. A wave keeps its beat wherever it goes: only its length and its way change.
float beat_of(float k) { return sqrt(9.81 * k); }

// Three long waves: x, z the slope, y the height. The two smaller ones come as late as the great one. `apart`: metres between two points of the sheet, too far for waves that are shorter.
vec3 long_waves(vec2 p, float d, float apart) {
	vec3 sum = vec3(0.0);
	float when = late_at(p);
	// How that grows to the east and to the south.
	vec2 turns = bends > 0.0 ? vec2(late_at(p + vec2(6.0, 0.0)) - late_at(p - vec2(6.0, 0.0)), late_at(p + vec2(0.0, 6.0)) - late_at(p - vec2(0.0, 6.0))) / 12.0 : vec2(0.0);
	for (int i = 0; i < 3; i++) {
		// The great one runs the way that `late` was reckoned for, the others to its left and right.
		float turn = i == 0 ? 0.0 : (float(i) - 1.5) * 0.76;
		vec2 way = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * swell_way;
		float k = 6.2831853 / (swell_length * (1.0 - 0.27 * float(i)));
		float beat = beat_of(k);
		float high = swell * 0.5 * (i == 0 ? 0.62 : 0.26);
		float phase = k * dot(way, p) + beat * (when - clock) + mod(k * dot(way, anka_origin), 6.2831853) + float(i) * 1.7;
		vec2 rise = k * way + beat * turns;
		// Gone at the beach, and where the sheet has too few points for it.
		high *= smoothstep(0.0, 3.0, d) * (1.0 - smoothstep(0.3, 0.8, length(rise) * apart / 6.2831853));
		sum += vec3(rise.x * high * cos(phase), high * sin(phase), rise.y * high * cos(phase));
	}
	return sum;
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at.y = level;
	// The last ring hangs as high as the eye. From a hill the sheet would end below the horizon, with a dark line between it and the sky.
	if (length(VERTEX.xz) > 250000.0) VERTEX.y += CAMERA_POSITION_WORLD.y - level;
	depth = level - bed_at(at.xz);
	float far = length(at.xz - CAMERA_POSITION_WORLD.xz);
	// A ring of the sheet is 8.5% wider than the one before.
	vec3 w = long_waves(at.xz, max(depth, 0.0), max(far * 0.085, 0.15)) * (1.0 - smoothstep(400.0, 1500.0, far));
	rises = w.xz;
	VERTEX.y += w.y;
	at.y += w.y;
}

void fragment() {
	vec3 here = anka_finite(at);
	vec2 rise = anka_somewhere(at) ? rises : vec2(0.0);
	if (any(lessThan(here.xz, part.xy)) || any(greaterThanEqual(here.xz, part.zw))) discard;
	vec3 eye = normalize(CAMERA_POSITION_WORLD - here);
	float far = length(CAMERA_POSITION_WORLD - here);
	float d = level - bed_at(here.xz);
	// No sea under the hills.
	if (d < -1.5) discard;
	d = max(d, 0.0);
	float span = anka_bounded(max(length(dFdx(here.xz)), length(dFdy(here.xz))));
	// The same square of sea at three sizes and in three directions never repeats before the eye.
	vec2 s = vec2(0.0);
	s += (texture(ripples, anka_tile(here.xz, 11.0) + clock * vec2(0.043, 0.021)).rg - 0.5) * 0.9;
	s += (texture(ripples, anka_tile(here.xz, 37.0).yx + clock * vec2(-0.017, 0.028)).gr - 0.5) * 0.8;
	s += (texture(ripples, (here.xz + here.zx * vec2(-0.4, 0.4)) / 143.0 + fract((anka_origin + anka_origin.yx * vec2(-0.4, 0.4)) / 143.0) + clock * vec2(0.009, -0.006)).rg - 0.5) * 0.6;
	float rough = anka_water_slope(wind);
	s *= rough * 4.0;
	float patchy = texture(ripples, anka_tile(here.xz, 610.0) + clock * 0.0007).b;
	s *= 0.65 + 0.7 * patchy;
	vec3 n = normalize(vec3(-s.x - rise.x, 1.0, -s.y - rise.y));
	float hidden = anka_water_hidden(rough, span);
	n = anka_water_visible(n, eye, hidden);
	// Down through the water, to the bed and up again.
	vec3 through = exp(-fades * d * (1.0 + 1.0 / max(eye.y, 0.35)));
	vec3 body = mix(deep, sand * vec3(0.55, 0.75, 0.7), through);
	// White water: over shoals where the swell breaks, more where the photograph shows it, in torn sheets that drift.
	vec2 torn = anka_tile(here.xz, 19.0) + swell_way * clock * 0.03;
	float lace = texture(ripples, torn).b * 0.55 + texture(ripples, anka_tile(here.xz, 6.3).yx - clock * 0.021).b * 0.45;
	// Each crest breaks where it gets shallow: white all at once, and then its foam thins out until the next one comes. `since` is the share of a beat that has gone by.
	float k = 6.2831853 / swell_length;
	float since = fract(0.25 - (k * dot(swell_way, here.xz) + beat_of(k) * (late_at(here.xz) - clock) + mod(k * dot(swell_way, anka_origin), 6.2831853) + 1.5 * patchy) / 6.2831853);
	float beat = smoothstep(0.0, 0.07, since) * exp(-2.6 * since);
	// No crest breaks along all of its length at once.
	float some = smoothstep(0.25, 0.6, texture(ripples, anka_tile(here.xz, 171.0) + clock * 0.004).b);
	float breaks = (1.0 - smoothstep(0.5, 2.6, d)) * mix(0.15, 1.0, beat * mix(0.35, 1.0, some));
	vec3 real = textureLod(photo, (here.xz - photo_frame.xy) * photo_frame.zw, 2.0).rgb;
	float seen = smoothstep(0.24, 0.42, min(real.r, real.b)) * (1.0 - smoothstep(6.0, 14.0, d));
	float white = max(breaks, seen * mix(0.55, 1.0, beat));
	float foam = smoothstep(1.0 - white, 1.0 - white + 0.35, lace + 0.12 * white) * smoothstep(0.0, 0.05, white);
	// The last hand's breadth of water at the edge is always white somewhere.
	foam = max(foam, (1.0 - smoothstep(0.05, 0.5, d)) * smoothstep(0.35, 0.6, lace + 0.2 * beat));
	// A breeze of more than force four puts crests on the open sea.
	float caps = smoothstep(0.80, 0.86, texture(ripples, anka_tile(here.xz, 53.0) + clock * 0.01).b * 0.6 + lace * 0.5) * smoothstep(5.0, 12.0, wind);
	foam = max(foam, caps * 0.8);
	ALBEDO = mix(body, vec3(0.72, 0.76, 0.77), foam);
	ROUGHNESS = mix(clamp(sqrt(hidden * 1.6), 0.06, 0.5), 0.85, foam);
	SPECULAR = mix(0.26, 0.3, foam);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	FOG = anka_air(here, CAMERA_POSITION_WORLD);
}
