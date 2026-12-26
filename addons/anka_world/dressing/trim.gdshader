shader_type spatial;
// Moulded plastic, rubber, bare and coated metal on a car's outside.
render_mode cull_disabled;
#include "bent.gdshaderinc"
uniform vec3 pigment : source_color = vec3(.1);
uniform float metal : hint_range(0, 1);
uniform float rough : hint_range(0, 1) = .6;
// The leather-like stipple of a textured moulding, about 1 mm across.
uniform float stipple : hint_range(0, 1);
// As in paint.gdshader.
uniform bool lined;
// Ground-facing contact plane in the spinning tyre's own space.
// Only the rubber on a deflated wheel receives a nonzero normal.
uniform vec4 tyre_plane = vec4(0.);
varying vec3 at;

float height(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3. - 2. * f);
	vec4 h = fract(sin(vec4(0., 1., 57., 58.) + dot(i, vec2(1., 57.))) * 43758.5453);
	return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}

void vertex() {
	at = VERTEX;
	bend(VERTEX, NORMAL, 1.);
	float crush = dot(tyre_plane.xyz, VERTEX) - tyre_plane.w;
	if (crush > 0.) {
		VERTEX -= tyre_plane.xyz * crush;
		VERTEX.x += NORMAL.x * min(.017, .38 * crush);
	}
}

void fragment() {
	float open = clamp(COLOR.r, 0., 1.);
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) n = -n;
	if (stipple > 0.) {
		vec2 st = (at.yz + at.x * vec2(.71, .53)) * 1100.;
		float seen = stipple * (1. - smoothstep(.3, .9, length(fwidth(st))));
		if (seen > .01) n = normalize(n + seen * .5 * vec3(height(st) - height(st + vec2(.6, 0.)), height(st + 9.) - height(st + vec2(9., 9.6)), 0.));
	}
	NORMAL = n;
	// Bare metal has only its mirror image to darken.
	ALBEDO = pigment * mix(1., open * open, metal);
	METALLIC = metal;
	ROUGHNESS = rough;
	SPECULAR = .5 * open;
	AO = open;
	AO_LIGHT_AFFECT = .35;
	if (lined && !FRONT_FACING) {
		ALBEDO = vec3(.004);
		METALLIC = SPECULAR = 0.;
	}
}
