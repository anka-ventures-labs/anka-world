shader_type spatial;
// Car glass. It passes a share of what is behind it and mirrors the rest of
// the world at full strength, so the shine does not thin out with the tint.
render_mode cull_disabled, depth_draw_never, blend_premul_alpha, shadows_disabled;
#include "wet.gdshaderinc"
// Visible light passed, as printed on the pane.
uniform float passes : hint_range(0, 1) = .7;
uniform vec3 tint : source_color = vec3(.80, .90, .86);
uniform float wet : hint_range(0, 1);
// A side window sinks by `open` along its own curve: about this axis, which
// runs along the car, in body metres (x, y), by `travel` radians.
uniform float open : hint_range(0, 1);
uniform vec2 axis;
uniform float travel;
// Below this line, a + b z, the pane is inside the door.
uniform vec2 belt = vec2(-10., 0.);
varying vec3 at;

void vertex() {
	float a = travel * open;
	float s = sin(a), c = cos(a);
	vec2 d = VERTEX.xy - axis;
	VERTEX.xy = axis + vec2(c * d.x - s * d.y, s * d.x + c * d.y);
	NORMAL.xy = vec2(c * NORMAL.x - s * NORMAL.y, s * NORMAL.x + c * NORMAL.y);
	at = VERTEX;
}

void fragment() {
	if (at.y < belt.x + belt.y * at.z) discard;
	vec3 water = beads(at, wet);
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) n = -n;
	NORMAL = normalize(n + vec3(water.xy * water.z * 1.4, 0.));
	// Both faces reflect, and the light crosses more glass at a slant.
	float slant = clamp(dot(n, VIEW), .05, 1.);
	float mirror = .04 + .96 * pow(1. - slant, 5.);
	float through = pow(max(passes, .001), .5 + .5 / sqrt(1. - (1. - slant * slant) / 2.31)) * (1. - mirror);
	ALBEDO = tint * .004;
	METALLIC = 0.;
	SPECULAR = .72;
	ROUGHNESS = mix(.02, .06, wet);
	ALPHA = clamp(1. - through + .15 * water.z, 0., 1.);
	PREMUL_ALPHA_FACTOR = 1.;
}
