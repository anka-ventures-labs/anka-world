// A person: skin, hair, eyes and painted cloth from one atlas, told apart by
// the maps tools/person_maps.py makes and the colours bake.gd leaves on the
// vertices. person.gd picks the variant and binds everything.
// Variants: ANKA_HAIR_CARD (cut out by alpha), ANKA_HAIR_FRINGE (the soft
// edge of the same cards, blended over the cut).
//
// Skin   Light spreads sideways under the surface, further for red than for
//        blue. Seen on a curved face this wraps it round the terminator by
//        about free path over radius, so the bake supplies the curvature.
//        Free paths from Jensen et al. 2001, table 2, skin1: 3.67, 1.37 and
//        0.68 mm. Energy is kept: the wrapped cosine is divided by (1+w)^2.
//        Two gloss lobes stand for the oil film and the skin under it.
// Hair   The fibre lobes of Marschner et al. 2003 in Karis's 2016 real-time
//        fit: a white highlight, a coloured one behind it, and light
//        passing through from behind.
// Eye    The cornea stands proud of the eyeball, so its highlight is sharper
//        and moves differently from a ball's.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "res://addons/anka_world/environment/bounce.gdshaderinc"
#include "res://addons/anka_world/interior/windows.gdshaderinc"

uniform sampler2D texture_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D texture_normal : hint_roughness_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D texture_surface : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform sampler2D texture_flow : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform bool has_normal = false;
uniform float normal_scale = 1.0;
// Iris centre on the atlas, atlas per metre of eye, iris radius in metres.
uniform vec4 iris = vec4(0.0, 0.0, 1.0, 0.0);
uniform float cut = 0.4;
// Another colour for cloth and hair. The pattern keeps its light and dark
// about dye_from, the mean luminance of the source. dye.a is how far to go.
uniform vec4 dye : source_color = vec4(1.0, 1.0, 1.0, 0.0);
uniform float dye_from = 0.2;
// Hair made by tools/people: tangents run along the strands, COLOR.g is how
// light the card is beside its texture (times 2.5), and the red of
// texture_surface is the root of the lightness round about, which a dye
// evens out, as dyed grey hair is evened out.
uniform bool grown = false;
// How unruly the hair is. Straight hair shines in one band; short or curly
// hair turns every way and scatters the band into threads.
uniform float loose = 0.0;
// How far the tips trail behind the head, world space, from hair.gd. COLOR.b
// says how much of it a vertex takes.
uniform vec3 swing = vec3(0.0);
// How far clothing tucks in under a garment laid over it, metres.
uniform float tuck = 0.008;
// In a car or a small cabin: set the openings of windows.gdshaderinc, the
// way from the world into their space, the light on level white outside,
// and what the cabin itself passes on. anka_windows = 0 is the open air.
uniform mat4 cabin = mat4(1.0);
uniform vec3 cabin_sky = vec3(0.0);
uniform vec3 cabin_fill = vec3(0.0);

const vec3 FREE_PATH = vec3(0.00367, 0.00137, 0.00068);
const float SHARPEST = 200.0;

varying vec3 anka_place;
varying vec4 anka_part;    // skin, hair, eye, cloth
varying vec3 anka_smooth;  // the surface without its fine relief
varying vec3 anka_strand;  // hair direction, view space
varying vec3 anka_wrap;    // how far light spreads round the curve, by colour
varying vec3 anka_misc;    // open share of the sky, how sure the strands are,
                           // and how this strand differs from its neighbours

void vertex() {
	VERTEX -= NORMAL * COLOR.a * tuck;
	if (grown) {
		vec3 drift = (inverse(mat3(MODEL_MATRIX)) * swing) * COLOR.b;
		VERTEX += drift - NORMAL * min(dot(drift, NORMAL), 0.0);
	}
	anka_place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 base = texture(texture_albedo, UV);
	vec4 surface = texture(texture_surface, UV);
#if defined(ANKA_HAIR_CARD) || defined(ANKA_HAIR_FRINGE)
	// A card is lit as the scalp under it, whichever side of it shows. The
	// engine has turned the normal round on the back.
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
#endif
	vec3 smooth_normal = normalize(NORMAL);
	float gloss = grown ? 0.0 : surface.r;
	if (grown) {
		base.rgb *= COLOR.g * 2.5;
	}
	float eye = grown ? 0.0 : smoothstep(0.4, 0.6, COLOR.b);
	float lid = 1.0;       // how much sky an upper lid leaves an eye
#if defined(ANKA_HAIR_CARD) || defined(ANKA_HAIR_FRINGE)
	float skin = 0.0;
	float hair = 1.0;
	// Averaging thins strands with distance. Give back what the mips take.
	float a = clamp(base.a * (1.0 + 0.12 * max(textureQueryLod(texture_albedo, UV).x, 0.0)), 0.0, 1.0);
#ifdef ANKA_HAIR_CARD
	ALPHA = a;
	ALPHA_SCISSOR_THRESHOLD = cut;
#else
	// Painted alpha is seldom quite zero between strands.
	if (a >= cut || a < (grown ? 0.02 : 0.1)) {
		discard;
	}
	ALPHA = grown ? a * mix(1.0, 1.0 / cut, a * a / (cut * cut)) : smoothstep(0.1, cut, a);
#endif
#else
	float skin = surface.g * (1.0 - eye);
	float hair = surface.b * (1.0 - eye);
#endif
	float cloth = clamp(1.0 - skin - hair - eye, 0.0, 1.0);
	ALBEDO = base.rgb;
	if (dye.a > 0.0) {
		float tone = dot(base.rgb, vec3(0.2126, 0.7152, 0.0722)) / (grown ? max(surface.r * surface.r, 0.01) : dye_from);
		ALBEDO = mix(ALBEDO, min(dye.rgb * tone, vec3(0.92)), dye.a * clamp(cloth + hair, 0.0, 1.0));
	}

	if (has_normal && eye < 0.5) {
		// Compressed relief has two channels.
		vec3 n = vec3(texture(texture_normal, UV).rg * 2.0 - 1.0, 0.0);
		n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.0));
		n.xy *= normal_scale;
		n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.0));
		NORMAL = normalize(TANGENT * n.x + BINORMAL * n.y + smooth_normal * n.z);
	}
	if (eye >= 0.5 && iris.w > 0.0) {
		// Metres across the front of the eye, from the middle of the iris.
		vec2 off = (UV - iris.xy) / iris.z;
		float r = length(off);
		// The cornea is a cap of 7.8 mm on a ball of 12 mm.
		float cap = 1.0 - smoothstep(iris.w * 0.85, iris.w * 1.2, r);
		vec2 lean = off * (1.0 / 0.0078 - 1.0 / 0.012) * cap;
		// The atlas runs down and the binormal runs up.
		NORMAL = normalize(smooth_normal + TANGENT * lean.x - BINORMAL * lean.y);
		// The white of an eye is wet tissue in the shade of its own lids, and a white that
		// glows evenly is a stare. The upper lid and its lashes keep the sky off what lies
		// under them, iris and all, and the corners lie deepest. The lids are not known
		// here, but they follow the gaze, so they are taken from the middle of the iris.
		float white = smoothstep(iris.w * 0.9, iris.w * 1.1, r);
		float under = smoothstep(-0.1, 1.0, -off.y / iris.w);
		float corner = smoothstep(0.95, 2.1, abs(off.x) / iris.w);
		ALBEDO *= mix(vec3(1.0), vec3(0.62, 0.57, 0.55), white) * mix(1.0, 0.36, under) * mix(1.0, 0.55, corner * white);
		lid = 1.0 - 0.75 * under;
	}

	vec2 turn = texture(texture_flow, UV).rg * 2.0 - 1.0;
	// Half of the double angle. The sign of a strand does not matter.
	vec2 along = normalize(vec2(1.0 + turn.x + 1e-4, turn.y));
	along = turn.x < -0.98 ? vec2(0.0, 1.0) : along;
	anka_strand = normalize(TANGENT * along.x - BINORMAL * along.y + 1e-5);
	const vec3 luma = vec3(0.2126, 0.7152, 0.0722);
	float strand = dot(base.rgb, luma);
	float lock = dot(textureLod(texture_albedo, UV, textureQueryLod(texture_albedo, UV).x + 3.5).rgb, luma);
	strand = clamp((sqrt(strand) - sqrt(lock)) / max(sqrt(lock), 0.05), -1.0, 1.0);
	anka_misc = vec3(COLOR.r, texture(texture_flow, UV).b, strand);
	anka_smooth = smooth_normal;
	anka_part = vec4(skin, hair, eye, cloth);
	if (grown) {
		// A strand is a thread: seen from anywhere it shows the side turned
		// to the eye, so the sky slides along the hair as a band. The tilt of
		// single strands breaks the band into threads.
		vec3 thread = normalize(VIEW - anka_strand * dot(VIEW, anka_strand) + smooth_normal * 1e-3);
		NORMAL = normalize(mix(NORMAL, thread, mix(0.45, 0.25, loose)) + anka_strand * (mix(0.10, 0.30, loose) * strand));
	}
	float curve = COLOR.g * SHARPEST;
	anka_wrap = clamp(FREE_PATH * max(curve, 12.0), vec3(0.0), vec3(0.42, 0.40, 0.38));

	// Light and shadow are judged a little off the skin. Seen from the skin
	// itself, the flat facets of the mesh shade one another in dots along
	// the edge of the light.
	// Hair lets light in between its strands, so one bump of it does not throw a
	// hard shadow on the next.
	LIGHT_VERTEX = VERTEX + smooth_normal * (grown ? 0.03 : 0.012);

	METALLIC = 0.0;
	// Reflectance at normal incidence: skin 0.028, tears 0.025. Hair and cloth
	// reflect the sky less than a smooth surface would, because fibres hide
	// one another. A head of hair does so by less than half: with more, dark brown
	// hair turned grey, whose darkest colour in photographs leaves no room for it. Lamps and the sun use the fibre's own 0.046 in light().
	SPECULAR = 0.418 * skin + (grown ? 0.2 * clamp(1.0 + 0.9 * strand, 0.3, 1.9) : 0.2) * hair + 0.395 * eye + 0.3 * cloth;
	// Where no light finds its way in, as at the back of a mouth, there is no sky to mirror.
	if (!grown) SPECULAR *= smoothstep(0.0, 0.25, COLOR.r);
	// Hair seen from inside, as behind a neck: the light of its outer side does not
	// reach the eye, and a surface turned away would mirror the sky as grey as at its rim.
	float inside = grown ? smoothstep(0.05, -0.45, dot(smooth_normal, VIEW)) : 0.0;
	SPECULAR *= 1.0 - inside;
	if (eye >= 0.5) SPECULAR *= lid;
	ROUGHNESS = mix(0.62, 0.36, smoothstep(0.02, 0.4, gloss)) * skin + (grown ? mix(0.48, 0.58, loose) : 0.6) * hair + 0.07 * eye + mix(0.9, 0.42, smoothstep(0.08, 0.6, gloss)) * cloth;

	vec3 out_normal = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	vec2 light = anka_field_surface(anka_place, out_normal);
	vec2 cover = anka_field_occlusion(light.x, light.y);
	AnkaBounce near = anka_bounce_at(anka_place, out_normal);
	IRRADIANCE = vec4(anka_bounce_light(near, out_normal), near.weight);
	RADIANCE = vec4(anka_bounce_light(near, reflect(-(INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, out_normal)), near.weight);
	// The place shades the sky, then the body shades itself.
	float open = mix(cover.x, 1.0, near.weight);
	float direct = mix(1.0 - cover.y * (1.0 - cover.x), 1.0, near.weight);
	if (anka_windows > 0) {
		vec3 p = (cabin * vec4(anka_place, 1.0)).xyz;
		vec3 from;
		vec3 in_cabin = normalize(mat3(cabin) * out_normal);
		float seen = anka_window_light(p, in_cabin, from);
		vec3 mirror = mat3(cabin) * reflect(-(INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, out_normal);
		float clear = mix(anka_window_ray(p, normalize(mirror), 0.05), seen, clamp(ROUGHNESS * 1.15, 0.0, 1.0));
		IRRADIANCE = vec4(cabin_sky * seen + cabin_fill, 1.0);
		RADIANCE = vec4(cabin_fill * 0.5, 1.0 - clear);
		open = 1.0;
		direct = 1.0;
	}
	float self = mix(0.2, 1.0, COLOR.r);
	direct *= mix(1.0, self, 0.3 + 0.4 * eye);
	AO = open * self * (1.0 - 0.35 * inside);
	AO_LIGHT_AFFECT = clamp((1.0 - direct) / max(1.0 - AO, 1e-3), 0.0, 1.0);
}

float anka_ggx(float nh, float nv, float nl, float rough) {
	float a = rough * rough;
	float a2 = a * a;
	float d = (nh * a2 - nh) * nh + 1.0;
	float v = 0.5 / max(mix(2.0 * nl * nv, nl + nv, a), 1e-4);
	return a2 / (PI * d * d) * v;
}

float anka_schlick(float f0, float c) {
	float m = clamp(1.0 - c, 0.0, 1.0);
	float m2 = m * m;
	return f0 + (1.0 - f0) * m2 * m2 * m;
}

float anka_gauss(float b, float x) {
	return exp(-0.5 * x * x / (b * b)) / (sqrt(TAU) * b);
}

void light() {
	// Backlighting can put the view exactly opposite the light.
	vec3 h = LIGHT + VIEW;
	h *= inversesqrt(max(dot(h, h), 1e-12));
	float vh = clamp(dot(VIEW, h), 0.0, 1.0);
	float nv = max(dot(NORMAL, VIEW), 1e-3);
	float nl = dot(NORMAL, LIGHT);
	float soft_nl = dot(anka_smooth, LIGHT);
	float through_glass = 1.0;
	if (anka_windows > 0) {
		through_glass = anka_window_ray((cabin * vec4(anka_place, 1.0)).xyz, mat3(cabin) * (INV_VIEW_MATRIX * vec4(LIGHT, 0.0)).xyz, 0.012);
	}
	vec3 energy = LIGHT_COLOR * ATTENUATION * through_glass;
	vec3 diffuse = vec3(0.0);
	vec3 shine = vec3(0.0);

	if (anka_part.x > 0.01) {
		// Relief blurs under the surface too, most of all in red.
		vec3 c = mix(vec3(nl), vec3(soft_nl), vec3(0.55, 0.35, 0.22));
		vec3 w = anka_wrap;
		vec3 lit = max((c + w) / ((1.0 + w) * (1.0 + w)), 0.0);
		// The edge of a shadow on skin is red for the same reason.
		vec3 shade = pow(vec3(clamp(ATTENUATION, 0.0, 1.0)), vec3(0.86, 1.0, 1.04));
		if (LIGHT_IS_DIRECTIONAL) {
			diffuse += anka_part.x * lit * shade * through_glass * LIGHT_COLOR / PI;
		} else {
			diffuse += anka_part.x * lit * energy / PI;
		}
		float c0 = max(nl, 0.0);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float film = anka_ggx(nh, nv, c0, ROUGHNESS * 0.72);
		float under = anka_ggx(nh, nv, c0, min(ROUGHNESS * 1.25, 1.0));
		shine += anka_part.x * mix(under, film, 0.35) * anka_schlick(0.028, vh) * c0 * energy;
	}
	if (anka_part.y > 0.01) {
		vec3 t = anka_strand;
		float sl = clamp(dot(t, LIGHT), -1.0, 1.0);
		float sv = clamp(dot(t, VIEW), -1.0, 1.0);
		float cl = sqrt(1.0 - sl * sl);
		float cv = sqrt(1.0 - sv * sv);
		float cd = max(cos(0.5 * abs(asin(sv) - asin(sl))), 1e-4);
		float cos_phi = clamp(dot(LIGHT - sl * t, VIEW - sv * t) / max(cl * cv, 1e-3), -1.0, 1.0);
		float half_phi = sqrt(clamp(0.5 + 0.5 * cos_phi, 0.0, 1.0));
		float vl = dot(VIEW, LIGHT);
		vec3 pigment = clamp(ALBEDO, vec3(0.004), vec3(0.95));
		float b = mix(0.1, 0.24, loose);
		// Neighbouring strands tilt a little differently, which breaks the
		// highlight into threads.
		// The first lobe is under its fitted 0.25, since a card is one flat
		// sheet where real strands scatter it.
		float tilt = mix(0.16, 0.5, clamp(loose + (grown ? 0.35 : 0.0), 0.0, 1.0)) * anka_misc.z;
		float first = anka_gauss(b, sl + sv + 0.07 + tilt) * 0.14 * half_phi * anka_schlick(0.046, sqrt(clamp(0.5 + 0.5 * vl, 0.0, 1.0)));
		float f = anka_schlick(0.046, cd * 0.5);
		vec3 second = anka_gauss(b * 2.0, sl + sv - 0.14 + tilt) * exp(17.0 * cos_phi - 16.78) * (1.0 - f) * (1.0 - f) * f * pow(pigment, vec3(0.8 / cd));
		vec3 through = anka_gauss(b * 0.5 + 0.06, sl + sv - 0.035) * exp(-3.65 * cos_phi - 3.98) * (1.0 - f) * (1.0 - f) * pow(pigment, vec3(0.5 / cd));
		// A head of hair is not one fibre: the side away from the light sits
		// behind the rest of it.
		// Light that only grazes it is caught by the first strands it meets, and
		// a shadow map cannot draw that: it cuts a bright patch out of the shade.
		float reach = grown ? smoothstep(0.0, 0.5, soft_nl) : 1.0;
		float body = clamp((soft_nl + 0.35) / 1.35, 0.0, 1.0) * reach;
		float sure = mix(0.35, 1.0, smoothstep(0.15, 0.6, anka_misc.y)) * anka_misc.x * clamp(1.0 + 0.9 * anka_misc.z, 0.15, 2.0);
		shine += anka_part.y * sure * ((first + second) * body + through * (grown ? 0.2 * reach : 0.6)) * energy;
		diffuse += anka_part.y * reach * clamp((mix(soft_nl, nl, 0.5) + 0.3) / 1.69, 0.0, 1.0) * mix(1.0, cl, 0.5) * energy / PI;
	}
	float rest = anka_part.z + anka_part.w;
	if (rest > 0.01) {
		float c0 = max(nl, 0.0);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float lit = mix(c0, max((soft_nl + 0.2) / 1.44, 0.0), anka_part.z);
		diffuse += rest * lit * energy / PI;
		float f0 = mix(0.032, 0.025, anka_part.z);
		// The sun and a lamp are discs, not points: on a wet eye they show as a small round light.
		shine += rest * anka_ggx(nh, nv, c0, mix(ROUGHNESS, max(ROUGHNESS, 0.16), anka_part.z)) * anka_schlick(f0, vh) * c0 * energy;
	}
	DIFFUSE_LIGHT += diffuse;
	SPECULAR_LIGHT += shine * SPECULAR_AMOUNT;
}
