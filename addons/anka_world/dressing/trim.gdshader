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
// Optional mould lines as fractions of tyre radius, and centre Y, Z, radius.
uniform vec2 sidewall;
uniform vec3 axle;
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
	if (axle.z > 0.) {
		vec2 offset = at.yz - axle.xy;
		float r = length(offset);
		vec2 gap = r - sidewall * axle.z;
		float d = abs(gap.x) < abs(gap.y) ? gap.x : gap.y;
		// Estimated 2.4 mm half-width. Fade before a line fits inside a pixel.
		float relief = 1. - smoothstep(.0012, .0038, fwidth(r));
		if (abs(d) < .0024 && relief > 0.) {
			vec3 radial = mat3(VIEW_MATRIX * MODEL_MATRIX) * vec3(0., offset / max(r, .001));
			float u = d / .0024;
			n = normalize(n + radial * (.72 * u * (1. - u * u) * relief));
		}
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
