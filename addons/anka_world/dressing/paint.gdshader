shader_type spatial;
// Car paint: a pigment coat with metal or mica flake in it, under a clear coat.
render_mode cull_disabled;
#include "wet.gdshaderinc"
#include "bent.gdshaderinc"
uniform vec3 pigment : source_color = vec3(.8);
// 0 is a solid colour, about .8 a silver.
uniform float metal : hint_range(0, 1) = .1;
uniform float flake : hint_range(0, 1) = .3;
uniform float rough : hint_range(0, 1) = .45;
// The back of a panel is dark lining. For a car that nobody sits in and whose cabin is not drawn.
uniform bool lined;
uniform float wet : hint_range(0, 1);
// How dark: as a gap of so many times 15 mm would be, half of it to each side. 0 draws nothing from afar but the dark lip.
uniform float gap = .35;
// Dry topcoat. Existing finishes retain the original sharp highlight.
uniform float coat_roughness : hint_range(0, 1) = .03;
varying vec3 at;

void vertex() {
	at = VERTEX;
	bend(VERTEX, NORMAL, 1.);
}

void fragment() {
	if (torn(at)) discard;
	// What share of the sky a point sees: the car's own gaps and hollows are dark.
	float open = clamp(COLOR.r, 0., 1.);
	// A shut line is thinner than a pixel from a few metres on, and would fall apart into dashes. COLOR.a rises from 0 at a gap to 1 some 15 mm beside it
	// (tools/vehicles/seams.py), so how fast it changes tells how wide a pixel is there. The paint next to the gap darkens over most of a pixel, less the wider that is:
	// nothing to be seen near by, a thin line from afar that does not break. Its rounded lip, two millimetres that shine, goes dark once a pixel is wider than that.
	float beside = max(COLOR.a, 0.);
	float pixel = max(fwidth(COLOR.a), 1e-5);
	open *= 1. - (1. - smoothstep(.5, 1.2, beside / pixel)) * min(gap / pixel, 1.);
	open *= 1. - (1. - smoothstep(.17, .3, beside)) * smoothstep(.2, .5, pixel) * min(.6 / pixel, 1.);
	// Flakes are about 0.4 mm here, finer than any pixel past arm's length,
	// where they stop being points and become the coat's own sheen.
	vec2 st = (at.xy + at.z * vec2(.47, .82)) * 2400.;
	float seen = (1. - smoothstep(.5, 1.4, length(fwidth(st)))) * flake;
	vec2 id = floor(st);
	vec2 lean = vec2(bead_seed(id), bead_seed(id + 71.)) - .5;
	vec3 water = beads(at, wet);
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) n = -n;
	// Between two corners a bent sheet may turn its back on the eye, which would then see nothing but mirror.
	if (bends) n = normalize(n + VIEW * max(.12 - dot(n, VIEW), 0.));
	NORMAL = normalize(n + vec3(lean * seen * .35 + water.xy * water.z * 1.4, 0.));
	ALBEDO = pigment * (1. - .25 * water.z);
	METALLIC = metal;
	ROUGHNESS = rough;
	SPECULAR = .5 * open;
	AO = open;
	// A shadow map cannot find a gap a few millimetres wide.
	AO_LIGHT_AFFECT = 1. - smoothstep(.3, .7, open);
	CLEARCOAT = smoothstep(.1, .5, open);
	CLEARCOAT_ROUGHNESS = mix(coat_roughness, .015, wet);
	float bare = scraped(at);
	if (bare > 0.) {
		// Grey filler first, then metal.
		ALBEDO = mix(ALBEDO, mix(vec3(.21), vec3(.42), smoothstep(.6, 1., bare)), min(1., bare * 1.6));
		METALLIC = mix(METALLIC, .8, smoothstep(.6, 1., bare));
		ROUGHNESS = mix(ROUGHNESS, .55, bare);
		CLEARCOAT *= 1. - bare;
	}
	if (lined && !FRONT_FACING) {
		ALBEDO = vec3(.004);
		METALLIC = 0.;
		ROUGHNESS = .9;
		SPECULAR = CLEARCOAT = 0.;
	}
}
