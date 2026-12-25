shader_type spatial;
// Car paint: a pigment coat with metal or mica flake in it, under a clear coat.
render_mode cull_disabled;
#include "wet.gdshaderinc"
uniform vec3 pigment : source_color = vec3(.8);
// 0 is a solid colour, about .8 a silver.
uniform float metal : hint_range(0, 1) = .1;
uniform float flake : hint_range(0, 1) = .3;
uniform float rough : hint_range(0, 1) = .45;
// The back of a panel is dark lining. For a car that nobody sits in and whose cabin is not drawn.
uniform bool lined;
uniform float wet : hint_range(0, 1);
varying vec3 at;

void vertex() { at = VERTEX; }

void fragment() {
	// What share of the sky a point sees: the car's own gaps and hollows are dark.
	float open = clamp(COLOR.r, 0., 1.);
	// Flakes are about 0.4 mm here, finer than any pixel past arm's length,
	// where they stop being points and become the coat's own sheen.
	vec2 st = (at.xy + at.z * vec2(.47, .82)) * 2400.;
	float seen = (1. - smoothstep(.5, 1.4, length(fwidth(st)))) * flake;
	vec2 id = floor(st);
	vec2 lean = vec2(bead_seed(id), bead_seed(id + 71.)) - .5;
	vec3 water = beads(at, wet);
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) n = -n;
	NORMAL = normalize(n + vec3(lean * seen * .35 + water.xy * water.z * 1.4, 0.));
	ALBEDO = pigment * (1. - .25 * water.z);
	METALLIC = metal;
	ROUGHNESS = rough;
	SPECULAR = .5 * open;
	AO = open;
	// A shadow map cannot find a gap a few millimetres wide.
	AO_LIGHT_AFFECT = 1. - smoothstep(.3, .7, open);
	CLEARCOAT = smoothstep(.1, .5, open);
	CLEARCOAT_ROUGHNESS = mix(.03, .015, wet);
	if (lined && !FRONT_FACING) {
		ALBEDO = vec3(.004);
		METALLIC = 0.;
		ROUGHNESS = .9;
		SPECULAR = CLEARCOAT = 0.;
	}
}
