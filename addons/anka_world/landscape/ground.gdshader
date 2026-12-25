shader_type spatial;
// Open ground: the colour that an aerial photograph gives it, the grain of scans where the eye is near, rock where it is steep, and soil that shows between
// plants. The photograph alone would be a smear at a walker's feet, a scan alone the same field for kilometres.
render_mode diffuse_burley;
#include "../lighting/air.gdshaderinc"
#include "../onward/origin.gdshaderinc"

// Made by tools/landscape/colour.py. Alpha is how green the ground is.
uniform sampler2D photo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// x and z of its corner, and one over its breadth and depth in metres.
uniform vec4 photo_frame = vec4(0.0, 0.0, 0.001, 0.001);
// Scans at their true sizes, in metres a tile: plants, soil, rock at arm's length, and rock as a whole cliff.
uniform sampler2D plants : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plants_relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cliff : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cliff_relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 sizes = vec4(2.5, 4.0, 2.7, 50.0);
// Mean colours of the four, linear: grain is what differs from them.
uniform vec3 plants_mean = vec3(0.1);
uniform vec3 soil_mean = vec3(0.1);
uniform vec3 rock_mean = vec3(0.1);
uniform vec3 cliff_mean = vec3(0.1);
// The normal's upward part where rock begins to show, and where nothing else is left.
uniform vec2 steep = vec2(0.80, 0.62);
uniform float wet = 0.0;
// Height of still water: what the waves reach is dark.
uniform float water = -1000.0;

// Beyond this many metres nobody draws the scrub, and the ground takes its look: domes as broad as `scrub.y`, dark between them. 0 for bare country.
uniform vec2 scrub = vec2(0.0, 2.4);

// What lies under trees, made by tools/landscape/growth.py: the photograph has their crowns and shadows there. Alpha is how much they hide. It holds as far as the sun's
// shade is drawn, for beyond that the shadows in the photograph are all there are. 0 metres for none. The frame is like the photograph's.
uniform sampler2D below : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 below_frame = vec4(0.0, 0.0, 0.001, 0.001);
uniform float below_to = 0.0;
// Needles and dead leaves that lie there, a scan `litter_size` metres wide, in the colour that `below` has: redwoods drop red ones and alders grey ones. 0 for none.
uniform sampler2D litter : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D litter_relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 litter_mean = vec3(0.1);
uniform float litter_size = 0.0;

// Hills far off give way to finer ground: boxes from x, y to z, w in the world. There they lie lower, and one cell further in nothing is left of them.
uniform vec4 gives_way[4];
uniform int gives = 0;
uniform float gives_cell = 64.0;

// Whether there is finer ground for `beside` metres to all sides, in one box or the next: two that meet have no edge between them.
bool finer(vec2 p, float beside) {
	for (int k = 0; k < 4; k++) {
		vec2 q = p + beside * vec2(k < 2 ? -1.0 : 1.0, k % 2 == 0 ? -1.0 : 1.0);
		bool within = false;
		for (int i = 0; i < gives; i++) within = within || (all(greaterThanEqual(q, gives_way[i].xy)) && all(lessThanEqual(q, gives_way[i].zw)));
		if (!within) return false;
	}
	return true;
}

varying vec3 at;
varying vec3 out_;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	out_ = NORMAL;
	if (gives > 0 && finer(at.xz, 0.5)) {
		VERTEX.y -= 25.0;
		at.y -= 25.0;
	}
}

// Laid on from three sides. Returns the colour, and adds the relief to `lean` as a slope in the world.
vec3 laid(sampler2D colour, sampler2D relief, float size, vec3 share, float strength, inout vec3 lean) {
	vec2 b = anka_tile(at.xz, size);
	vec2 a = vec2(b.y, at.y / size), c = vec2(b.x, at.y / size);
	vec3 sum = vec3(0.0);
	// Along each side the picture's up is the world's up, and its relief leans the same way.
	if (share.x > 0.01) {
		sum += share.x * texture(colour, a * vec2(1.0, -1.0)).rgb;
		vec2 n = texture(relief, a * vec2(1.0, -1.0)).xy * 2.0 - 1.0;
		lean += share.x * strength * vec3(0.0, n.y, n.x);
	}
	if (share.y > 0.01) {
		sum += share.y * texture(colour, b).rgb;
		vec2 n = texture(relief, b).xy * 2.0 - 1.0;
		lean += share.y * strength * vec3(n.x, 0.0, -n.y);
	}
	if (share.z > 0.01) {
		sum += share.z * texture(colour, c * vec2(1.0, -1.0)).rgb;
		vec2 n = texture(relief, c * vec2(1.0, -1.0)).xy * 2.0 - 1.0;
		lean += share.z * strength * vec3(n.x, n.y, 0.0);
	}
	return sum;
}

// How much a scan is brighter or darker than itself on the whole. Its own hue stays out but for a little, since the photograph has the real one.
vec3 grain_of(vec3 colour, vec3 mean) {
	float light = dot(colour, vec3(0.3, 0.59, 0.11)) / dot(mean, vec3(0.3, 0.59, 0.11));
	return mix(vec3(light), colour / mean, 0.2);
}

// Domes that touch, from above: how high the ground of plants stands there, 0 to 1, and which way it leans.
vec3 domes(vec2 p, ivec2 first) {
	ivec2 cell = ivec2(floor(p));
	vec3 best = vec3(0.0);
	for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
		ivec2 c = cell + ivec2(i, j);
		uint h = uint(c.x + first.x) * 1597334677u ^ uint(c.y + first.y) * 3812015801u;
		h = (h ^ (h >> 15u)) * 2246822519u;
		vec3 dice = vec3(uvec3(h & 511u, (h >> 9u) & 511u, (h >> 18u) & 511u)) / 511.0;
		vec2 d = p - vec2(c) - 0.15 - 0.7 * dice.xy;
		float high = (0.6 + 0.4 * dice.z) * (1.0 - dot(d, d) / 0.95);
		if (high > best.x) best = vec3(high, d * 1.5);
	}
	return best;
}

float dice(ivec2 c) {
	uint h = uint(c.x) * 1597334677u ^ uint(c.y) * 3812015801u;
	h = (h ^ (h >> 15u)) * 2246822519u;
	return float((h >> 9u) & 65535u) / 65535.0;
}

// Litter from above. One tile after another would show its darkest spot in rows as far as one sees, so from place to place another part of the scan lies there, and
// two parts melt into each other in between. Colour, and the relief added to `lean`.
vec3 strewn(float strength, inout vec3 lean) {
	const float PLACE = 1.7;
	vec2 p = anka_tile(at.xz, PLACE);
	ivec2 cell = ivec2(floor(p)), first = cell + anka_cells(PLACE);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	float part = 7.0 * mix(mix(dice(first), dice(first + ivec2(1, 0)), f.x), mix(dice(first + ivec2(0, 1)), dice(first + ivec2(1, 1)), f.x), f.y);
	vec2 uv = anka_tile(at.xz, litter_size), dx = dFdx(at.xz) / litter_size, dy = dFdy(at.xz) / litter_size;
	vec2 a = uv + fract(floor(part) * vec2(0.754877, 0.569840)), b = uv + fract((floor(part) + 1.0) * vec2(0.754877, 0.569840));
	vec3 one = textureGrad(litter, a, dx, dy).rgb, two = textureGrad(litter, b, dx, dy).rgb;
	// Whichever is brighter lies on top: leaves melt into nothing.
	float over = smoothstep(0.3, 0.7, fract(part) + 0.6 * dot(two - one, vec3(1.0)));
	vec2 n = mix(textureGrad(litter_relief, a, dx, dy).xy, textureGrad(litter_relief, b, dx, dy).xy, over) * 2.0 - 1.0;
	lean += strength * vec3(n.x, 0.0, -n.y);
	return mix(one, two, over);
}

void fragment() {
	if (gives > 0 && finer(at.xz, gives_cell)) discard;
	vec3 up = normalize(out_);
	float far = length(at - CAMERA_POSITION_WORLD);
	vec4 seen = texture(photo, (at.xz - photo_frame.xy) * photo_frame.zw);
	float hidden = 0.0;
	if (below_to > 0.0 && far < below_to) {
		vec4 under = texture(below, (at.xz - below_frame.xy) * below_frame.zw);
		hidden = under.a * (1.0 - smoothstep(0.8 * below_to, below_to, far));
		seen.rgb = mix(seen.rgb, under.rgb, hidden);
	}
	vec3 share = pow(abs(up), vec3(6.0));
	share /= share.x + share.y + share.z;
	vec3 lean = vec3(0.0);
	float bright = dot(seen.rgb, vec3(0.3, 0.59, 0.11));
	// Rock breaks through where it is steep, bare ground earlier than green.
	float grain = texture(cliff, anka_tile(at.xz, 23.0)).g / cliff_mean.g;
	float bare = smoothstep(steep.x, steep.y, up.y + 0.10 * (seen.a - 0.4) + 0.05 * (grain - 1.0));
	bare = max(bare, (1.0 - smoothstep(0.05, 0.3, seen.a)) * smoothstep(0.93, 0.80, up.y));
	float near = 1.0 - smoothstep(25.0, 90.0, far);
	vec3 detail = vec3(1.0);
	if (bare < 0.99) {
		vec3 flat_ = vec3(0.0, 1.0, 0.0);
		vec3 leaves = vec3(1.0), dust = vec3(1.0);
		vec3 low = vec3(0.0), high = vec3(0.0);
		float green = smoothstep(0.12, 0.5, seen.a);
		// Two sizes of the same scan, so that no tile repeats before the eye.
		float mid = 1.0 - smoothstep(120.0, 400.0, far);
		if (green > 0.01) leaves = grain_of(laid(plants, plants_relief, sizes.x, flat_, 0.9 * near, high), plants_mean);
		if (green < 0.99) dust = grain_of(laid(soil, soil_relief, sizes.y, flat_, 0.8 * near, low), soil_mean);
		vec3 g = mix(dust, leaves, green);
		vec3 wide = grain_of(texture(plants, anka_tile(at.xz, sizes.x * 7.3)).rgb, plants_mean);
		detail = mix(vec3(1.0), g, 0.75 * near) * mix(vec3(1.0), wide, 0.3 * mid);
		lean += (1.0 - bare) * mix(low, high, green);
	}
	vec3 colour = seen.rgb * detail;
	if (scrub.x > 0.0) {
		float cover = smoothstep(0.2, 0.42, seen.a) * (1.0 - bare) * (1.0 - hidden);
		// Where the scrub is drawn, the ground below it lies in its shade.
		colour *= mix(vec3(1.0), vec3(0.56, 0.56, 0.5), cover * (1.0 - smoothstep(scrub.x - 90.0, scrub.x, far)));
		cover *= smoothstep(scrub.x - 90.0, scrub.x, far);
		// Where a dome is smaller than two pixels only its shade is left.
		float seen_ = 1.0 - smoothstep(0.25, 0.8, length(fwidth(at.xz)) / scrub.y);
		if (cover > 0.0) {
			vec3 d = seen_ > 0.0 ? domes(anka_tile(at.xz, scrub.y), anka_cells(scrub.y)) : vec3(0.0);
			colour *= mix(1.0, mix(0.80, mix(0.45, 1.05, smoothstep(0.0, 0.65, d.x)), seen_), cover);
			lean += vec3(d.y, 0.0, d.z) * 0.8 * cover * seen_;
		}
	}
	if (litter_size > 0.0 && hidden > 0.01 && bare < 0.99) {
		// Thick below the crowns and thin at their edge, in patches. No tile repeats before the eye.
		vec3 wide = texture(litter, anka_tile(at.xz, litter_size * 8.7)).rgb / litter_mean;
		float lies = smoothstep(0.45, 0.8, hidden + 0.3 * (wide.g - 1.0)) * (1.0 - bare);
		vec3 fallen = vec3(0.0);
		vec3 leaf = strewn(0.9 * near, fallen);
		colour = mix(colour, seen.rgb * leaf / litter_mean * mix(vec3(1.0), wide, 0.4), lies);
		lean = mix(lean, fallen, lies);
	}
	if (bare > 0.01) {
		vec3 lie = vec3(0.0);
		vec3 whole = grain_of(laid(cliff, cliff_relief, sizes.w, share, 1.1, lie), cliff_mean);
		vec3 close = vec3(1.0);
		if (near > 0.0) close = mix(vec3(1.0), grain_of(laid(rock, rock_relief, sizes.z, share, 0.8 * near, lie), rock_mean), 0.8 * near);
		// A cliff takes up few pixels of a picture from above, and its colour there is that of its edges. Half of it is the stone's own.
		vec3 stone = mix(seen.rgb, vec3(0.17, 0.15, 0.125) * mix(1.0, bright / 0.12, 0.5), 0.55);
		colour = mix(colour, stone * whole * close, bare);
		lean += bare * lie;
	}
	// The sea keeps the foot of a cliff dark.
	float washed = 1.0 - smoothstep(water + 0.8, water + 4.0 + 2.0 * (grain - 1.0), at.y);
	colour *= mix(1.0, 0.45, washed);
	ALBEDO = clamp(colour * mix(1.0, 0.62, wet), vec3(0.0), vec3(0.9));
	vec3 n = normalize(up + lean - up * dot(lean, up));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ROUGHNESS = mix(0.95, 0.5, max(washed, wet * 0.7));
	SPECULAR = 0.35;
	FOG = anka_air(at, CAMERA_POSITION_WORLD);
}
