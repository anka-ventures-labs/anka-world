shader_type spatial;
// Car glass. It passes a share of what is behind it and mirrors the rest of
// the world at full strength, so the shine does not thin out with the tint.
render_mode cull_disabled, depth_draw_never, blend_premul_alpha, shadows_disabled;
#include "wet.gdshaderinc"
#include "bent.gdshaderinc"
#include "broken.gdshaderinc"
// Visible light passed, as printed on the pane.
uniform float passes : hint_range(0, 1) = .7;
// Ahead of ahead.x the panes pass ahead.y instead, where one finish covers clear front windows and dark rear ones.
uniform vec2 ahead = vec2(-1000., 1.);
uniform vec3 tint : source_color = vec3(.80, .90, .86);
uniform float wet : hint_range(0, 1);
// An outer lamp cover needs a different highlight from the windshield.
uniform float outside_specular : hint_range(0, 1) = .72;
// A side window sinks by `open` along its own curve: about this axis, which
// runs along the car, in body metres (x, y), by `travel` radians.
uniform float open : hint_range(0, 1);
uniform vec2 axis;
uniform float travel;
// Below this line, a + b z, the pane is inside the door.
uniform vec2 belt = vec2(-10., 0.);
// As in paint.gdshader. The far windows of an empty car would be drawn over the near one from inside.
uniform bool lined;
varying vec3 at;
varying vec3 whole;
varying vec3 stood;

void vertex() {
	whole = VERTEX;
	stood = NORMAL;
	float a = travel * open;
	float s = sin(a), c = cos(a);
	vec2 d = VERTEX.xy - axis;
	VERTEX.xy = axis + vec2(c * d.x - s * d.y, s * d.x + c * d.y);
	NORMAL.xy = vec2(c * NORMAL.x - s * NORMAL.y, s * NORMAL.x + c * NORMAL.y);
	at = VERTEX;
	bend(VERTEX, NORMAL, 0.);
}

void fragment() {
	if (at.y < belt.x + belt.y * at.z || (lined && !FRONT_FACING) || is_gone(whole)) discard;
	float split = cracks > 0 ? cracked(whole, normalize(stood)) : 0.;
	float passed = max(at.z < ahead.x ? ahead.y : passes, .001);
	vec3 water = beads(at, wet);
	vec3 n = normalize(NORMAL);
	bool within = !FRONT_FACING;
	if (dot(n, VIEW) < 0.) n = -n;
	NORMAL = normalize(n + vec3(water.xy * water.z * 1.4, 0.));
	// Both faces reflect, and the light crosses more glass at a slant.
	float slant = clamp(dot(n, VIEW), .05, 1.);
	float mirror = .04 + .96 * pow(1. - slant, 5.);
	float through = pow(passed, .5 + .5 / sqrt(1. - (1. - slant * slant) / 2.31)) * (1. - mirror);
	if (within) {
		// From the seats the glass mirrors only the dim cabin, and the eye
		// has opened to the light that it passes.
		mirror *= .12;
		through = pow(passed, .35) * (1. - mirror);
	}
	ALBEDO = tint * .004;
	METALLIC = 0.;
	SPECULAR = within ? .06 : outside_specular;
	// Rough enough that the sun's highlight fits in a picture.
	ROUGHNESS = within ? .3 : mix(.035, .06, wet);
	ALPHA = clamp(1. - through + .15 * water.z, 0., 1.);
#if CURRENT_RENDERER != RENDERER_COMPATIBILITY
	PREMUL_ALPHA_FACTOR = 1.;
#endif
	if (split > 0.) {
		// Glass dust and torn film: white in the light.
		ALBEDO = mix(ALBEDO, vec3(.62, .66, .66), split);
		ROUGHNESS = mix(ROUGHNESS, .5, split);
		ALPHA = mix(ALPHA, 1., split * .85);
		// It scatters the light that falls on it from outside, also towards the seats.
		if (within) {
			if (split > .1) NORMAL = -NORMAL;
			ALPHA = mix(ALPHA, 1., split);
		}
	}
}
