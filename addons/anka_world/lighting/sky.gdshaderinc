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
uniform float anka_mie = 8.3e-5;
uniform vec2 anka_scale_height = vec2(8000.0, 1200.0);

// Cloud decks are equirectangular photographs or paintings of the upper
// hemisphere. Coverage comes from how white a texel is and shading from
// its brightness, so one daytime deck can be relit at any hour.
// Frame: u at azimuth zero, v at the horizon, v per radian of elevation.
uniform sampler2D anka_cloud_map : source_color, filter_linear, repeat_enable, hint_default_black;
uniform vec3 anka_cloud_frame = vec3(0.0, 0.0, 0.6366);
// Whiteness from x to y becomes coverage. Luminance from z to w is shade.
uniform vec4 anka_cloud_key = vec4(0.6, 0.82, 0.18, 0.62);
uniform float anka_cloud_yaw = 0.0;
uniform float anka_cloud_amount = 0.0;
uniform float anka_cloud_height = 1800.0;
uniform sampler2D anka_overcast_map : source_color, filter_linear, repeat_enable, hint_default_black;
uniform vec3 anka_overcast_frame = vec3(0.0, 0.0, 0.6366);
uniform float anka_overcast_yaw = 0.0;
uniform float anka_overcast_mean = 0.3;
uniform float anka_overcast = 0.0;
// Light on the sunward and shaded sides of a cloud and under a full deck.
uniform vec3 anka_cloud_sun = vec3(1.0);
uniform vec3 anka_cloud_ambient = vec3(0.2);
uniform vec3 anka_overcast_light = vec3(0.4);

const float ANKA_PI = 3.14159265;

vec3 anka_panel(vec3 dir, vec3 light, float panel) {
	float elevation = asin(clamp(dir.y, 0.0, 1.0));
	vec2 a = dir.xz, b = light.xz;
	float span = length(a) * length(b);
	float azimuth = span > 1.0e-6 ? acos(clamp(dot(a, b) / span, -1.0, 1.0)) : 0.0;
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
	vec3 through = exp(-(anka_rayleigh + anka_mie) * path);
	vec3 level = normalize(vec3(dir.x, max(dir.y, 0.012), dir.z));
	return radiance * through + anka_atmosphere(level) * (1.0 - through);
}

// The same for something at a height above the observer, such as cloud.
// air is anka_atmosphere(dir), which the caller usually has already.
vec3 anka_aerial_height(vec3 radiance, vec3 air, vec3 dir, float height) {
	vec2 column = anka_scale_height * (1.0 - exp(-height / anka_scale_height));
	vec3 depth = (anka_rayleigh * column.x + anka_mie * column.y) / max(dir.y, 0.02);
	vec3 through = exp(-depth);
	return radiance * through + air * (1.0 - through);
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

// Everything above the horizon. Probes leave out the solar disc, which
// the directional light already supplies, and the stars.
vec3 anka_sky(vec3 view, bool probe) {
	vec3 dir = normalize(vec3(view.x, max(view.y, 0.0), view.z));
	vec3 air = anka_atmosphere(dir);
	vec3 c = air;
	float to_sun = distance(dir, anka_sun_dir);
	float facing = max(0.0, dot(dir, anka_sun_dir));
	float veil = 0.0;
	if (!probe) {
		c += anka_stars(dir);
		float to_moon = distance(dir, anka_moon_dir);
		float rise = smoothstep(0.0, 0.05, anka_moon_dir.y);
		c += anka_moon_radiance * rise * (1.0 - smoothstep(0.0048, 0.0058, to_moon) + 0.03 * exp(-to_moon * 16.0));
	}
	if (anka_cloud_amount > 0.0) {
		vec2 deck = anka_deck(anka_deck_texel(anka_cloud_map, anka_cloud_frame, anka_cloud_yaw, dir), anka_cloud_key);
		// Thin edges forward scatter. Thick cloud facing away from a low
		// sun keeps only the skylight.
		float covered = deck.x * anka_cloud_amount * smoothstep(0.004, 0.07, dir.y);
		float lining = pow(facing, 10.0) * (1.0 - 0.7 * deck.x);
		float side = mix(1.0, 0.35 + 0.65 * facing, 1.0 - smoothstep(0.05, 0.4, anka_sun_dir.y));
		vec3 lit = anka_cloud_sun * (deck.y * side * (0.55 + 0.45 * deck.y) + 1.6 * lining)
				+ anka_cloud_ambient * (0.6 + 0.4 * deck.y);
		c = mix(c, anka_aerial_height(lit, air, dir, anka_cloud_height), covered);
		veil = covered;
	}
	if (anka_overcast > 0.0) {
		vec3 texel = anka_deck_texel(anka_overcast_map, anka_overcast_frame, anka_overcast_yaw, dir);
		vec2 deck = anka_deck(texel, vec4(-1.0, 0.0, 0.0, 1.0));
		float shade = dot(texel, vec3(0.2126, 0.7152, 0.0722)) / anka_overcast_mean;
		vec3 grey = anka_overcast_light * mix(vec3(shade), texel / anka_overcast_mean, 0.5) * deck.x;
		// Rain and mist close the gap between cloud base and horizon.
		grey = mix(anka_overcast_light * 0.86, grey, smoothstep(-0.02, 0.16, dir.y));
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
