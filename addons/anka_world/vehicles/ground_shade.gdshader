shader_type spatial;
// The dark under a car: how much sky the road loses to the body above it and to the tyres. A shadow map gives this only in the sun, and a car
// that stands in the shade of a house would float. It darkens what is drawn already and is one quad.
render_mode unshaded, blend_mul, depth_draw_never, shadows_disabled, fog_disabled;
// Half the body's width and length at the sill, metres, and the middle of its length from the origin.
uniform vec2 half_size = vec2(.85, 2.1);
uniform float middle;
// Half the track and both axles, for a car of four wheels. Two wheels stand on the middle line.
uniform float track = .8;
uniform vec2 axles = vec2(-1.4, 1.4);
// How much of the sky is left right under the body. A scooter lets more in from its sides.
uniform float left : hint_range(0, 1) = .03;
varying vec2 at;

void vertex() { at = VERTEX.xz; }

void fragment() {
	vec2 q = abs(at - vec2(0., middle)) - half_size + .25;
	float out_ = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - .25;
	// Traced under a body 1.8 m wide with 0.25 m below it: 0.54 of the light a hand outside the edge, 0.16 a hand and a half inside, 0.03 from 0.6 m inside on. Light thrown and taken on the
	// screen (lighting/light_rig.gd, depth) finds some of that by itself, 0.44, 0.22 and 0.32, and this comes on top: together 0.43, 0.13 and 0.02.
	float open = mix(left, 1., smoothstep(-.70, .20, out_));
	for (int i = 0; i < 2; i++) {
		vec2 tyre = max(abs(vec2(abs(at.x) - track, at.y - axles[i])) - vec2(.08, .05), 0.);
		open *= 1. - .62 * exp(-dot(tyre, tyre) / .011);
	}
	ALBEDO = vec3(open);
}
