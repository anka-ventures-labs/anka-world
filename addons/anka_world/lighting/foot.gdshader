shader_type spatial;
// The dark at the foot of whatever stands on the ground: how much sky the ground loses to a car over it and to its tyres, or to a post or a trunk. A shadow map gives this only in the sun, and a car that
// stands in the shade of a house, or anywhere by night, would float. It is right by itself: what else finds shade on the screen comes on top, is not always there and does not know an underside that the
// eye does not see. Do not share the work out between the two. tests/ground_shade.gd holds `open_sky` against light traced under real cars.
//
// Each has a low box, and what was drawn there is read back from the depth on the screen, so it falls on road, kerb and slabs alike, on a slope and on a bridge, and nobody has to say how high the ground is.
// A little over the level that the thing stands on it ends, and what goes up from the ground past that, a wall, a leg, a wheel, has none.
//
// It is lit, to leave the sun alone: where that shines beside a car, the road loses only its share of the sky. The far sides of the box are drawn, or an eye inside it would see through a hole.
// Each spot says itself how deep it lies, so that at the rim of a wheel, where one pixel has both, only the samples on the ground get darker.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
// The browser's renderer bends every colour to the screen before it blends, and a white that takes nothing would be grey there. Black that covers is not bent, but knows nothing of the sun.
render_mode unshaded, skip_vertex_transform, cull_front, depth_draw_never, fog_disabled;
#else
render_mode blend_mul, skip_vertex_transform, cull_front, depth_draw_never, ambient_light_disabled, specular_disabled, fog_disabled, diffuse_lambert;
#endif
uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
// One row for each kind, three texels: see foot.gd, rows().
uniform sampler2D kinds : filter_nearest, repeat_disable;
// Light of the open sky on level ground, in display units: what the rig gives between morning and evening. The sun comes to eight times that at noon.
uniform float sky = .25;
// Metres from the eye, from where on it fades and where it is gone.
uniform vec2 far = vec2(55., 80.);
// Half the body's width and length at the sill, metres, and the middle of its length from the origin. Something round has its radius twice.
varying flat vec2 half_size;
varying flat float middle;
// How far beyond the body it reaches, metres: gone there.
varying flat float rim;
// How high the underside lies, and how high the sides stand as far as the road is concerned, less than the roof, since they lean in.
varying flat vec2 heights;
// How much of the body is there at all. One sees through a scooter. Less than nothing: it is round.
varying flat float solid;
// Half the track and both axles, for a car of four wheels. Two wheels stand on the middle line.
varying flat float track;
varying flat vec2 axles;
// Radius and half the width of a wheel, which keeps its own light.
varying flat vec2 wheel;
// Where it stands, and its own three ways divided by their lengths' squares, as the eye sees them.
varying flat vec3 origin;
varying flat vec3 across;
varying flat vec3 up;
varying flat vec3 along;
varying flat float near;
varying float lost;
// It takes all it can from this far under the level of its feet to this far over it, and nothing beyond. A kerb is 0.10 to 0.15 high.
const vec4 LEVELS = vec4(-.50, -.32, .15, .23);

// The share of the sky between two opposite edges, `p` from their middle, `far` off the other two: from the far one's lower edge to the near one's upper edge, or lower if one is below it.
float between(float p, float half_, float off) {
	float a = half_ + abs(p), b = half_ - abs(p), high = b > 0. ? heights.x : heights.y;
	return .5 * (a / sqrt(a * a + heights.x * heights.x + off * off) + b / sqrt(b * b + high * high + off * off));
}

float takes(vec2 p) {
	vec2 off = max(abs(p) - half_size, 0.);
	float body = solid * between(p.x, half_size.x, off.y) * between(p.y, half_size.y, off.x);
	return body * (1. - smoothstep(rim * .6, rim, length(off)));
}

// Something round and upright: as wide as it looks from there, and as high.
float round_takes(vec2 p) {
	float away = max(length(p), half_size.x * 1.001);
	float off = away - half_size.x, high = heights.y * heights.y;
	return asin(half_size.x / away) / PI * high / (high + off * off) * (1. - smoothstep(rim * .5, rim, off));
}

float open_sky(vec2 p) {
	if (solid < 0.) return 1. - round_takes(p);
	float open = 1. - takes(p - vec2(0., middle));
	for (int i = 0; i < 2; i++) {
		vec2 tyre = max(abs(vec2(abs(p.x) - track, p.y - axles[i])) - vec2(.08, .05), 0.);
		open *= 1. - .62 * exp(-dot(tyre, tyre) / .011);
	}
	return open;
}

// How much of it counts at this height over the level where it stands.
float counts(vec3 p) { return smoothstep(LEVELS.x, LEVELS.y, p.y) * (1. - smoothstep(LEVELS.z, LEVELS.w, p.y)); }

bool own_wheel(vec3 p) {
	for (int i = 0; i < 2; i++) {
		vec2 to = vec2(p.z - axles[i], p.y - wheel.x);
		if (p.y > .02 && abs(abs(p.x) - track) < wheel.y && dot(to, to) < wheel.x * wheel.x * 1.06) return true;
	}
	return false;
}

void vertex() {
	int row = int(INSTANCE_CUSTOM.x + .5);
	vec4 a = texelFetch(kinds, ivec2(0, row), 0), b = texelFetch(kinds, ivec2(1, row), 0), c = texelFetch(kinds, ivec2(2, row), 0);
	half_size = a.xy;
	middle = a.z;
	rim = a.w;
	heights = b.xy;
	solid = b.z;
	track = b.w;
	axles = c.xy;
	wheel = c.zw;
	mat3 turn = mat3(MODEL_MATRIX);
	// What leans on two wheels leans over its shade, which stays flat on the road.
	if (track <= 0. && solid >= 0.) {
		turn[0] = normalize(cross(vec3(0., 1., 0.), turn[2])) * length(turn[0]);
		turn[1] = normalize(cross(turn[2], turn[0])) * length(turn[1]);
	}
	turn = mat3(VIEW_MATRIX) * turn;
	origin = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.)).xyz;
	across = turn[0] / dot(turn[0], turn[0]);
	up = turn[1] / dot(turn[1], turn[1]);
	along = turn[2] / dot(turn[2], turn[2]);
	near = 1. - smoothstep(far.x, far.y, length(origin));
	vec3 at = VERTEX * vec3(half_size.x + rim, .5 * (LEVELS.w - LEVELS.x), half_size.y + rim) + vec3(0., .5 * (LEVELS.w + LEVELS.x), middle);
	VERTEX = turn * at * step(.004, near) + origin;
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.);
}

vec3 drawn(vec2 uv, mat4 back) {
	float seen = textureLod(depth, uv, 0.).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	seen = seen * 2. - 1.;
#endif
	vec4 there = back * vec4(uv * 2. - 1., seen, 1.);
	return there.xyz / there.w;
}

vec3 own(vec3 there) {
	there -= origin;
	return vec3(dot(there, across), dot(there, up), dot(there, along));
}

void fragment() {
	vec3 there = drawn(SCREEN_UV, INV_PROJECTION_MATRIX), level = normalize(up);
	vec3 slope = cross(dFdx(there), dFdy(there));
	// Metres that a pixel is wide there.
	float pixel = 2. * length(there) / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float much = counts(own(there));
	slope *= sign(dot(slope, there)) * -1.;
	bool steep = dot(slope, level) < .6 * length(slope);
	// The underside of a deck is no ground.
	if (dot(slope, level) < -.6 * length(slope) || (dot(slope, level) < .95 * length(slope) && own_wheel(own(there)))) much = 0.;
	// Level ground is as high in the next pixel, however flat one looks along it.
	bool uneven = steep || abs(dot(dFdx(there), level)) + abs(dot(dFdy(there), level)) > .01;
	if (much > 0. && steep) {
		// The face of a kerb has air over it. Anything that goes on upwards is no ground.
		vec4 over = PROJECTION_MATRIX * vec4(there + level * .27, 1.);
		vec3 behind = drawn(over.xy / over.w * .5 + .5, INV_PROJECTION_MATRIX) - there;
		behind -= level * dot(behind, level);
		if (length(behind) < .09) much = 0.;
	}
	// Where several samples make a pixel, their depth is the mean of a wheel and the road far behind it, or of a kerb and the road, which is neither: at such a rim the pixels next to it say more.
	float ahead = there.z;
	if (uneven || much <= 0.) {
		vec3 way = normalize(VERTEX), found = vec3(-1e6);
		float best = 0.;
		vec2 texel = 1. / vec2(textureSize(depth, 0));
		for (int k = 0; k < 8; k++) {
			if (k == 4 && (much > .99 || found.z > -1e5)) break;
			int i = k & 3;
			vec2 aside = vec2(float(i & 1) * float(i - 2), float(1 - (i & 1)) * float(i - 1)), uv = SCREEN_UV + texel * aside * (k < 4 ? 1. : 2.);
			vec3 next = drawn(uv, INV_PROJECTION_MATRIX);
			float here = counts(own(next));
			if (here <= 0.) continue;
			// What rises from one pixel to the next is no ground, and by the car's own wheel only what is level is none of it.
			vec3 on = drawn(uv + texel * vec2(0., aside.y == 0. ? 1. : aside.y), INV_PROJECTION_MATRIX) - next;
			float rises = abs(dot(on, level)) / max(length(on), 1e-6);
			if (rises > .3 && own_wheel(own(next))) continue;
			if (much > .99) {
				// Ground itself, and of two grounds the one in front has to pass.
				ahead = max(ahead, next.z);
				continue;
			}
			// The road under a sill, not the sill, and of two grounds the one in front.
			if (here < best - .01 || (here < best + .01 && next.z < found.z)) continue;
			if (rises < .5) {
				found = next;
				best = here;
			}
		}
		float down = dot(way, level);
		if (best > much && down < -.004) {
			there = way * dot(found, level) / down;
			ahead = max(there.z, found.z);
			much = counts(own(there));
			steep = true;
		}
		if (much <= 0.) discard;
	}
	lost = (1. - open_sky(own(there).xz)) * much * near;
	// As much nearer as the ground rises towards the eye within a pixel, and a finger.
	float slack = .015 + pixel / max(-dot(normalize(there), level), .02);
	vec4 lies = PROJECTION_MATRIX * vec4(there * (ahead / there.z) * max(1. - slack / length(there), .5), 1.);
	DEPTH = lies.z / lies.w;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	DEPTH = DEPTH * .5 + .5;
#endif
	// The sun and its shadow are those of the ground, not of the box, and of its slope, but for the rim of something, where two depths next to each other say nothing.
	LIGHT_VERTEX = there;
	NORMAL = steep ? level : normalize(slope);
	ALBEDO = vec3(1.);
	ROUGHNESS = 1.;
	EMISSION = vec3(1. - lost);
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALBEDO = vec3(0.);
	EMISSION = vec3(0.);
	ALPHA = 1. - pow(1. - lost, 1. / 2.2);
#endif
}

#if CURRENT_RENDERER != RENDERER_COMPATIBILITY
void light() {
	// Lamps give nothing back: whichever stands over a car, its body is between.
	if (LIGHT_IS_DIRECTIONAL) {
		float sun = dot(LIGHT_COLOR, vec3(.2126, .7152, .0722)) * max(dot(NORMAL, LIGHT), 0.) * ATTENUATION / PI;
		DIFFUSE_LIGHT = min(DIFFUSE_LIGHT + vec3(lost * sun / (sky + sun)), vec3(lost));
	}
}
#endif
