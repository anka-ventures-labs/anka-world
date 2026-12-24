// Shared sky lookups for sky and spatial shaders. light_rig.gd sets every
// anka_ uniform on the sky material and on materials passed to bind().
// World space, Y up, metres. Radiance is display referred: a white surface
// facing the sun has the radiance of the DirectionalLight3D energy.

uniform sampler2D anka_sky_lut : filter_linear, repeat_disable;
uniform vec2 anka_lut_size = vec2(96.0, 48.0);
uniform vec3 anka_sun_dir = vec3(0.0, 0.8, 0.6);
uniform vec3 anka_moon_dir = vec3(-0.85, 0.37, 0.38);
uniform float anka_sky_energy = 3.0;
// Tinted display energy of the moonlit sky.
uniform vec3 anka_moon_light = vec3(0.0);
// Airglow and unresolved starlight at the zenith.
uniform vec3 anka_night = vec3(0.0);
uniform vec3 anka_sun_radiance = vec3(0.0);
uniform vec3 anka_moon_radiance = vec3(0.0);
uniform float anka_sun_size = 0.00465;
uniform float anka_star_energy = 0.0;
// Extinction per metre at the ground and the layer scale heights.
uniform vec3 anka_rayleigh = vec3(5.8e-6, 13.6e-6, 33.1e-6);
uniform vec3 anka_mie = vec3(8.3e-5);
uniform vec2 anka_scale_height = vec2(8000.0, 1200.0);

// Cloud decks made by tools/cloud_deck.py from photographs of the sky: red
// cover, green shade, blue core. Two decks at their own heights drift on
// their own winds, so near cloud passes under far cloud.
uniform sampler2D anka_cloud_map : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform sampler2D anka_high_map : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform float anka_cloud_yaw = 0.0;
uniform float anka_high_yaw = 0.0;
uniform float anka_cloud_amount = 0.0;
uniform float anka_high_amount = 0.0;
uniform float anka_cloud_height = 1800.0;
uniform float anka_high_height = 9000.0;
// Drift over the ground in deck heights per second, xz, and how many
// seconds a cloud lasts from forming to dissolving.
uniform vec3 anka_cloud_wind = vec3(0.007, 0.002, 110.0);
uniform vec3 anka_high_wind = vec3(0.004, 0.0015, 210.0);
// Seconds. Global, so that clouds move every frame while the light probe,
// which is redrawn whenever a sky uniform changes, does not have to.
#ifndef ANKA_CLOUD_CLOCK
#define ANKA_CLOUD_CLOCK
global uniform float anka_cloud_clock;
#endif
uniform sampler2D anka_overcast_map : source_color, filter_linear, repeat_enable, hint_default_black;
uniform vec3 anka_overcast_frame = vec3(0.0, 0.0, 0.6366);
uniform float anka_overcast_yaw = 0.0;
uniform float anka_overcast_mean = 0.3;
// Without a picture the deck is the CIE standard overcast sky: three times as bright overhead as at the horizon.
uniform bool anka_overcast_drawn = false;
uniform float anka_overcast = 0.0;
// Sunlight at each deck, where the sun stands 0.02 radians lower than here,
// as here and 0.02 higher. Cloud far to the west keeps the sun for longer.
uniform vec3 anka_cloud_sun[3];
uniform vec3 anka_high_sun[3];
uniform vec3 anka_cloud_ambient = vec3(0.2);
uniform vec3 anka_overcast_light = vec3(0.4);

const float ANKA_PI = 3.14159265;

vec3 anka_panel(vec3 dir, vec3 light, float panel) {
	float elevation = asin(clamp(dir.y, 0.0, 1.0));
	vec2 a = dir.xz, b = light.xz;
	float lengths = length(a) * length(b);
	float azimuth = lengths > 1.0e-6 ? acos(clamp(dot(a, b) / lengths, -1.0, 1.0)) : 0.0;
	vec2 uv = vec2(azimuth / ANKA_PI, sqrt(elevation / (0.5 * ANKA_PI)));
	uv = (uv * (anka_lut_size - 1.0) + 0.5) / anka_lut_size;
	return textureLod(anka_sky_lut, vec2((uv.x + panel) * 0.5, uv.y), 0.0).rgb;
}

// Cloudless sky by day and night. Below the horizon it returns the horizon.
vec3 anka_atmosphere(vec3 dir) {
	vec3 c = anka_panel(dir, anka_sun_dir, 0.0) * anka_sky_energy;
	c += anka_panel(dir, anka_moon_dir, 1.0) * anka_moon_light;
	return c + anka_night * (1.0 + 1.6 * exp(-9.0 * max(dir.y, 0.0)));
}

// Fade radiance seen over a level path of the given length in metres.
// Local names avoid words a host shader is likely to use for uniforms.
vec3 anka_aerial(vec3 radiance, vec3 dir, float path) {
	vec3 kept = exp(-(anka_rayleigh + anka_mie) * path);
	vec3 horizontal = normalize(vec3(dir.x, max(dir.y, 0.012), dir.z));
	return radiance * kept + anka_atmosphere(horizontal) * (1.0 - kept);
}

// The colour that everything takes on in the end, far away in that direction: the sky just over the horizon, or the light under a closed cover.
vec3 anka_haze(vec3 view) {
	vec3 flat_view = normalize(vec3(view.x, max(view.y, 0.012), view.z));
	return mix(anka_atmosphere(flat_view), anka_overcast_light * 0.43, 1.0 - (1.0 - anka_overcast) * (1.0 - anka_overcast));
}

// For FOG in a spatial shader: the air along a level path of so many metres. `view` points away from the eye, in the world. The fog that light_rig.gd sets for
// all other materials has one colour for the whole picture. For country that a rig is bound to, air.gdshaderinc has a switch over the same.
vec4 anka_distance(vec3 view, float path) {
	// The engine mixes with one share for all three bands. Blue goes first, which the colour makes up for: five kilometres off, one share for all
	// was 20 of 255 short of blue in clear air, and this is within 4.
	vec3 gone = 1.0 - exp(-(anka_rayleigh + anka_mie) * path);
	float share = dot(gone, vec3(0.3333));
	return vec4(anka_haze(view) * mix(vec3(1.0), gone / max(share, 1e-5), smoothstep(0.0005, 0.005, share)), share);
}

// The same for something at a height above the observer, such as cloud.
// air is anka_atmosphere(dir), which the caller usually has already.
vec3 anka_aerial_height(vec3 radiance, vec3 air, vec3 dir, float height) {
	vec2 column = anka_scale_height * (1.0 - exp(-height / anka_scale_height));
	vec3 depth = (anka_rayleigh * column.x + anka_mie * column.y) / max(dir.y, 0.02);
	vec3 kept = exp(-depth);
	return radiance * kept + air * (1.0 - kept);
}

float anka_hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

vec3 anka_stars(vec3 dir) {
	vec3 p = dir * 190.0;
	vec3 cell = floor(p);
	float seed = anka_hash(cell);
	if (seed < 0.988) {
		return vec3(0.0);
	}
	vec3 centre = cell + 0.25 + 0.5 * vec3(anka_hash(cell + 7.0), anka_hash(cell + 13.0), anka_hash(cell + 29.0));
	float point = 1.0 - smoothstep(0.0, 0.2, length(p - centre));
	float magnitude = pow((seed - 0.988) / 0.012, 3.0);
	vec3 tint = mix(vec3(1.0, 0.84, 0.66), vec3(0.72, 0.84, 1.0), anka_hash(cell + 3.0));
	// Extinction takes the stars near the horizon first.
	return tint * point * (0.15 + magnitude) * anka_star_energy * (1.0 - exp(-7.0 * max(dir.y, 0.0)));
}

vec3 anka_deck_texel(sampler2D map, vec3 frame, float yaw, vec3 dir) {
	float elevation = asin(clamp(dir.y, 0.0, 1.0));
	vec2 uv = vec2(frame.x - (atan(dir.x, dir.z) - yaw) / (2.0 * ANKA_PI), frame.y + frame.z * elevation);
	return textureLod(map, uv, 0.0).rgb;
}

// x coverage, y shade. Both zero to one.
vec2 anka_deck(vec3 texel, vec4 key) {
	float high = max(texel.r, max(texel.g, texel.b));
	float low = min(texel.r, min(texel.g, texel.b));
	float luminance = dot(texel, vec3(0.2126, 0.7152, 0.0722));
	float covered = smoothstep(key.x, key.y, low / max(high, 1.0e-4)) * smoothstep(0.0, 0.08, high);
	return vec2(covered, smoothstep(key.z, key.w, luminance));
}

vec3 anka_cloud_texel(sampler2D map, vec2 ground, float yaw, float lod) {
	float rise = atan(1.0, length(ground)) / (0.5 * ANKA_PI);
	return textureLod(map, vec2(0.5 - (atan(ground.x, ground.y) - yaw) / (2.0 * ANKA_PI), clamp(1.0 - rise, 0.002, 0.998)), lod).rgb;
}

// x cover, y shade, z core. A flat deck is carried by the wind in two
// overlapping lives. Each forms from its cores outward, drifts and
// dissolves the same way, then returns as another part of the sky.
vec3 anka_drift(sampler2D map, float base, vec3 drift_by, vec3 dir, float lod) {
	vec2 ground = dir.xz / max(dir.y, 0.015);
	// Toward the sun by about a cloud's depth, for the side it lights.
	vec2 ahead = anka_sun_dir.xz * 0.11 * (1.0 + 0.5 * length(ground));
	vec3 both = vec3(0.0);
	float share = 1.0e-4;
	for (int i = 0; i < 2; i++) {
		float life = anka_cloud_clock / drift_by.z + 0.5 * float(i) + 0.5;
		float turn = floor(life);
		float age = life - turn;
		float grown = smoothstep(0.0, 0.7, 1.0 - abs(2.0 * age - 1.0));
		if (grown <= 0.0) {
			continue;
		}
		vec2 at = ground - drift_by.xy * drift_by.z * (age - 0.5);
		float yaw = base + 2.39996 * turn + 1.3 * float(i);
		vec3 texel = anka_cloud_texel(map, at, yaw, lod);
		float edge = (1.0 - grown) * 0.95;
		float hidden = texel.r * mix(smoothstep(edge, edge + 0.22, texel.b), 1.0, smoothstep(0.85, 1.0, grown));
		float tone = texel.g;
		if (lod < 1.0) {
			tone += 0.45 * (texel.b - anka_cloud_texel(map, at + ahead, yaw, 2.0).b);
		}
		both.x = 1.0 - (1.0 - both.x) * (1.0 - hidden);
		both.yz += vec2(tone, texel.b) * hidden;
		share += hidden;
	}
	return vec3(both.x, both.yz / share);
}

// One deck over what lies behind it. thin is one for ice cloud, which
// lets most light through and glows around the sun.
vec3 anka_cloud_deck(vec3 behind, vec3 air, vec3 dir, vec3 deck, float amount, float height, vec3 low, vec3 here, vec3 far, float thin, inout float veil) {
	float facing = max(0.0, dot(dir, anka_sun_dir));
	float path = min(height / max(dir.y, 0.01), 300000.0);
	float later = clamp(path * dot(dir.xz, normalize(anka_sun_dir.xz + 1.0e-5)) / 6.37e6 / 0.02, -1.0, 1.0);
	vec3 sunlight = later > 0.0 ? mix(here, far, later) : mix(here, low, -later);
	float covered = deck.x * amount * smoothstep(0.004, 0.07, dir.y) * mix(1.0, 0.45 + 0.4 * deck.z, thin);
	float bright = smoothstep(0.12, 0.78, deck.y);
	// Thin edges forward scatter. Thick cloud facing away from a low sun
	// keeps only the skylight.
	float lining = pow(facing, mix(10.0, 5.0, thin)) * (1.0 - mix(0.7, 0.35, thin) * deck.z);
	float side = mix(1.0, 0.35 + 0.65 * facing, 1.0 - smoothstep(0.05, 0.4, anka_sun_dir.y));
	vec3 lit = sunlight * (bright * side * (0.5 + 0.5 * bright) + mix(1.6, 1.1, thin) * lining)
			+ anka_cloud_ambient * (0.55 + 0.45 * bright);
	veil = max(veil, covered);
	return mix(behind, anka_aerial_height(lit, air, dir, height), covered);
}

// Everything above the horizon. Probes leave out the solar disc, which
// the directional light already supplies, and the stars.
vec3 anka_sky(vec3 view, bool probe) {
	vec3 dir = normalize(vec3(view.x, max(view.y, 0.0), view.z));
	vec3 air = anka_atmosphere(dir);
	vec3 c = air;
	float to_sun = distance(dir, anka_sun_dir);
	float veil = 0.0;
	if (!probe) {
		c += anka_stars(dir);
		float to_moon = distance(dir, anka_moon_dir);
		float rise = smoothstep(0.0, 0.05, anka_moon_dir.y);
		c += anka_moon_radiance * rise * (1.0 - smoothstep(0.0048, 0.0058, to_moon) + 0.03 * exp(-to_moon * 16.0));
	}
	float lod = probe ? 3.0 : 0.0;
	if (anka_high_amount > 0.0) {
		vec3 deck = anka_drift(anka_high_map, anka_high_yaw, anka_high_wind, dir, lod);
		c = anka_cloud_deck(c, air, dir, deck, anka_high_amount, anka_high_height, anka_high_sun[0], anka_high_sun[1], anka_high_sun[2], 1.0, veil);
	}
	if (anka_cloud_amount > 0.0) {
		vec3 deck = anka_drift(anka_cloud_map, anka_cloud_yaw, anka_cloud_wind, dir, lod);
		c = anka_cloud_deck(c, air, dir, deck, anka_cloud_amount, anka_cloud_height, anka_cloud_sun[0], anka_cloud_sun[1], anka_cloud_sun[2], 0.0, veil);
	}
	if (anka_overcast > 0.0) {
		vec3 texel = anka_deck_texel(anka_overcast_map, anka_overcast_frame, anka_overcast_yaw, dir);
		vec2 deck = anka_deck(texel, vec4(-1.0, 0.0, 0.0, 1.0));
		float shade = dot(texel, vec3(0.2126, 0.7152, 0.0722)) / anka_overcast_mean;
		vec3 grey = anka_overcast_light * mix(vec3(shade), texel / anka_overcast_mean, 0.5) * deck.x;
		if (!anka_overcast_drawn) grey = anka_overcast_light * (1.0 + 2.0 * max(dir.y, 0.0)) * 3.0 / 7.0;
		// Rain and mist close the gap between a photographed cloud base and the horizon.
		else grey = mix(anka_overcast_light * 0.86, grey, smoothstep(-0.02, 0.16, dir.y));
		float covered = 1.0 - (1.0 - anka_overcast) * (1.0 - anka_overcast);
		c = mix(c, grey, covered);
		veil = max(veil, covered);
	}
	// A broad aureole survives thin cloud. The disc itself does not.
	float glare = exp(-to_sun * 26.0) * 0.012 + exp(-to_sun * 95.0) * 0.06;
	c += anka_sun_radiance * glare * (1.0 - 0.8 * veil);
	if (!probe) {
		float limb = 1.0 - smoothstep(anka_sun_size * 0.8, anka_sun_size * 1.15, to_sun);
		float edge = clamp(to_sun / anka_sun_size, 0.0, 1.0);
		c += anka_sun_radiance * limb * (0.45 + 0.55 * sqrt(1.0 - edge * edge)) * (1.0 - veil);
	}
	return c;
}

// Level ground of the given radiance seen from eye_height metres.
vec3 anka_ground(vec3 view, vec3 radiance, float eye_height) {
	float reach = eye_height / max(-view.y, 1.0e-4);
	return anka_aerial(radiance, view, reach);
}
