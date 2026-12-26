shader_type spatial;
// Hide, cloth, carpet and moulded trim inside a car, from a scanned relief.
// COLOR.r is how open each spot is. COLOR.g and b are the square roots of its
// shares of the sky's and the ground's light, traced through the car's glass
// and off its own surfaces by tools/vehicles/skylit.py. interior/windows
// .gdshaderinc leans that light with the relief and draws what surfaces
// mirror. The sun comes from the scene, with its shadows,
// and at night by the car's own light lines and screen. All in body metres.
render_mode cull_disabled;
#include "bent.gdshaderinc"
#include "../interior/windows.gdshaderinc"
#include "../lamplight.gdshaderinc"
uniform vec3 pigment : source_color = vec3(.1);
uniform float metal : hint_range(0, 1);
uniform float rough : hint_range(0, 1) = .6;
// A scan: red and green lean the surface, blue is how light each spot is
// against its neighbourhood, one half being the same.
uniform sampler2D scan : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float scan_size = .3;
uniform float relief = 0.;
uniform float fleck : hint_range(0, 2) = 0.;
// Punched hide: holes in staggered rows, this far apart in the pattern's own
// metres (UV). Nothing when 0.
uniform float punched = 0.;
uniform float hole = .00072;
// Light of the open sky on a level white card, and of the sun on one facing it.
uniform vec3 skylight = vec3(1.);
uniform vec3 sunlight = vec3(0.);
// Toward the sun in body space. w is 0 when it is not there.
uniform vec4 sun;
// Light on level ground outside times its colour, as a white card would show.
uniform vec3 groundlight = vec3(.2);
// What a town throws about by night, windows, signs and the sky over it, on a card outside. Street lamps come from their own map, for materials
// that Lamps.reach() was given.
uniform vec3 nightlight = vec3(0.);
// The eye opens to a cabin that is darker than the road.
uniform float adapted = 1.;
// And more so to its darkest corners: 0 for not at all.
uniform float lifted : hint_range(0, 1) = 0.;
// Lit lines: ends in body metres, and what they give off.
const int LINES = 6;
uniform vec3 line_from[LINES];
uniform vec3 line_to[LINES];
uniform vec3 line_glow = vec3(0.);
uniform int lines = 0;
// One lit panel, such as the centre screen.
uniform vec3 panel_corner[4];
uniform vec3 panel_glow = vec3(0.);
// Share of the screen's light that seats, people and lining hand back to what does not face it, the wheel and the dashboard around it.
uniform float panel_back = 0.;
// Where this copy stands in the body, for a mesh that is used twice.
instance uniform vec3 place = vec3(0.);
varying vec3 at;
varying vec3 facing;

void vertex() {
	at = VERTEX + place;
	facing = NORMAL;
	if (bends) {
		vec3 there = at;
		bend(there, NORMAL, 1.);
		VERTEX = there - place;
	}
}

void fragment() {
	// At the rim of a sliver a sample may lie outside its triangle, and what
	// the corners carry is drawn out past them.
	vec3 traced = clamp(COLOR.rgb, 0., 1.);
	float open = traced.r;
	vec3 p = clamp(at, -99., 99.);
	vec3 side = FRONT_FACING ? vec3(1.) : vec3(-1.);
	// Across a hair-thin fold opposite directions can cancel. One pixel
	// without a direction would spoil the light the whole picture shares.
	vec3 n = dot(facing, facing) > 1e-4 ? normalize(facing) * side : vec3(0., 1., 0.);
	vec3 lean = vec3(0.);
	float shade = 1.;
	if (relief + fleck > 0.) {
		vec3 w = abs(n);
		w *= w * w;
		w /= w.x + w.y + w.z;
		vec3 a = texture(scan, p.zy / scan_size).xyz * 2. - 1.;
		vec3 b = texture(scan, p.xz / scan_size).xyz * 2. - 1.;
		vec3 c = texture(scan, p.xy / scan_size).xyz * 2. - 1.;
		lean = (vec3(0., a.y, a.x) * w.x + vec3(b.x, 0., b.y) * w.y + vec3(c.xy, 0.) * w.z) * relief;
		shade = 1. + (a.z * w.x + b.z * w.y + c.z * w.z) * fleck;
	}
	if (punched > 0.) {
		vec2 st = UV / vec2(punched, punched * .866);
		st.x += .5 * mod(floor(st.y), 2.);
		vec2 d = (fract(st) - .5) * vec2(punched, punched * .866);
		float far = length(d);
		float px = max(length(fwidth(UV)) * .7, 1e-6);
		float near = 1. - smoothstep(.25, .6, px / punched);
		float inside = 1. - smoothstep(hole - px, hole + px, far);
		float share = 3.1416 * hole * hole / (punched * punched * .866);
		shade *= 1. - .94 * mix(share, inside, near);
	}
	ALBEDO = pigment * max(shade, 0.);
	METALLIC = metal;
	// Relief too fine for a pixel is roughness.
	float finer = clamp(length(fwidth(p)) / (scan_size * .012), 0., 1.) * relief * .12;
	ROUGHNESS = clamp(rough + finer - (shade - 1.) * .25 * (1. - metal), .05, 1.);
	SPECULAR = .5 * mix(1., open, .7);
	vec3 bent = normalize(n + clamp(lean, -.9, .9) + n * .01);
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(bent, 0.)).xyz);

	vec2 seen = anka_window_pair(p, bent, n);
	float windows = seen.x;
	// The trace knows how much; the relief only turns toward or away from it.
	float turned = clamp((windows + .04) / (seen.y + .04), .4, 1.8);
	vec3 day = skylight * traced.g * traced.g + groundlight * traced.b * traced.b;
	// What sunlit seats and floor hand on to the rest.
	vec3 passed = sunlight * sun.w * .035 * open;
	vec3 lit = vec3(0.);
	bool glowing = line_glow.r + line_glow.g + line_glow.b > 0.;
	for (int i = 0; i < lines && glowing; i++) {
		vec3 along = line_to[i] - line_from[i];
		vec3 to = line_from[i] + along * clamp(dot(p - line_from[i], along) / dot(along, along), 0., 1.) - p;
		float d = length(to) + 1e-4;
		// A thin line falls off as its distance; its own channel hides it below.
		lit += line_glow * max(0., .15 + .85 * dot(bent, to / d)) * .006 / (d + .012);
	}
	if (panel_glow.r + panel_glow.g + panel_glow.b > 0.) {
		// It comes from behind, where the seats are.
		lit += panel_glow * panel_back * (.65 + .35 * bent.z);
		vec3 a = panel_corner[0] - p, b = panel_corner[1] - p, c = panel_corner[2] - p, e = panel_corner[3] - p;
		// Only from the side it shows its picture to.
		if (dot(cross(b, e), a) > 0.) {
			a = normalize(a); b = normalize(b); c = normalize(c); e = normalize(e);
			vec3 f = anka_window_edge(a, b) + anka_window_edge(b, c) + anka_window_edge(c, e) + anka_window_edge(e, a);
			f *= sign(dot(f, a + b + c + e));
			lit += panel_glow * max(0., dot(f, bent));
		}
	}
	vec3 town = nightlight + anka_lamplight((INV_VIEW_MATRIX * vec4(VERTEX, 1.)).xyz, CAMERA_POSITION_WORLD);
	// It comes from the side as much as from above, so more of it reaches seats and doors than the sky's alone.
	day += town * (traced.g * traced.g + .5 * traced.b * traced.b);
	vec3 around = (day * turned + passed) * adapted;
	float share = dot(day, vec3(.3333)) / max(dot(skylight + town, vec3(.3333)), 1e-4);
	around *= pow(clamp(share * 4., .01, 1.), -lifted);
	IRRADIANCE = vec4(around + lit * mix(1., open, .5), 1.);
	vec3 mirror = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.)).xyz * mat3(MODEL_MATRIX);
	// What is quite rough mirrors no single pane.
	float blurred = clamp(ROUGHNESS * 1.1, 0., 1.);
	float clear = windows;
	if (blurred < 1.) clear = mix(anka_window_ray(p, normalize(mirror), .004 + .25 * ROUGHNESS * ROUGHNESS), windows, blurred);
	RADIANCE = vec4((around + lit * .3) * .6, 1. - clear * open);
	AO = open;
	AO_LIGHT_AFFECT = 0.;
}

void light() {
	float cosine = clamp(dot(NORMAL, LIGHT), 0., 1.);
	if (cosine > 0. && ATTENUATION > 0.) {
		// The sun's shadow stops at the pillars. A street lamp often casts none,
		// so only what comes in line with a pane may pass.
		float through = 0.;
		if (!LIGHT_IS_DIRECTIONAL) through = anka_window_ray(at, transpose(mat3(MODEL_MATRIX)) * (INV_VIEW_MATRIX * vec4(LIGHT, 0.)).xyz, .07);
		else if (sun.w > 0.) through = anka_window_exit(at, sun.xyz) * sun.w;
		vec3 energy = LIGHT_COLOR * ATTENUATION * cosine * through * adapted;
		DIFFUSE_LIGHT += energy / PI;
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0., 1.);
		float nv = clamp(dot(NORMAL, VIEW), .02, 1.);
		// A mirror-smooth trim would throw back more sun than a picture holds.
		float a = max(ROUGHNESS * ROUGHNESS, .05);
		float d = (nh * nh) * (a * a - 1.) + 1.;
		float shape = a * a / (PI * d * d);
		float k = .5 / mix(2. * cosine * nv, cosine + nv, a);
		float fresnel = .04 + .96 * pow(1. - clamp(dot(LIGHT, h), 0., 1.), 5.);
		// One pixel of glare would be spread over the cabin by indirect light.
		SPECULAR_LIGHT += energy * min(shape * k, 4.) * mix(vec3(fresnel), ALBEDO, METALLIC) * SPECULAR_AMOUNT;
	}
}
