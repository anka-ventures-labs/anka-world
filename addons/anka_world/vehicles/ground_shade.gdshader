shader_type spatial;
// The dark under and beside a car: how much sky the road loses to the body over it and to the tyres. A shadow map gives this only in the sun, and a car that stands in the shade of a house, or anywhere by
// night, would float. It darkens what is drawn already and is one quad. It is right by itself: what else finds shade on the screen comes on top, is not always there and does not know an underside that the
// eye does not see. Do not share the work out between the two. tests/ground_shade.gd holds `open_sky` against light traced under real cars.
//
// It is lit, to leave the sun alone: where that shines beside a car, the road loses only its share of the sky.
render_mode blend_mul, depth_draw_never, ambient_light_disabled, specular_disabled, fog_disabled, diffuse_lambert;
// Half the body's width and length at the sill, metres, and the middle of its length from the origin.
uniform vec2 half_size = vec2(.90, 2.12);
uniform float middle;
// How high the underside lies, and how high the sides stand as far as the road is concerned, less than the roof, since they lean in.
uniform vec2 heights = vec2(.20, .78);
// How much of the body is there at all. One sees through a scooter.
uniform float solid : hint_range(0, 1) = 1.;
// Half the track and both axles, for a car of four wheels. Two wheels stand on the middle line.
uniform float track = .8;
uniform vec2 axles = vec2(-1.4, 1.4);
// How far beyond the body it reaches, metres: gone there. The quad is larger by as much.
uniform float rim = 1.75;
// Light of the open sky on level ground, in display units: what the rig gives between morning and evening. The sun comes to eight times that at noon.
uniform float sky = .25;
varying vec2 at;
varying float lost;

// The share of the sky between two opposite edges, `p` from their middle, `far` off the other two: from the far one's lower edge to the near one's upper edge, or lower if one is below it.
float between(float p, float half_, float far) {
	float a = half_ + abs(p), b = half_ - abs(p), high = b > 0. ? heights.x : heights.y;
	return .5 * (a / sqrt(a * a + heights.x * heights.x + far * far) + b / sqrt(b * b + high * high + far * far));
}

float takes(vec2 p) {
	vec2 off = max(abs(p) - half_size, 0.);
	float body = solid * between(p.x, half_size.x, off.y) * between(p.y, half_size.y, off.x);
	return body * (1. - smoothstep(rim * .6, rim, length(off)));
}

float open_sky(vec2 p) {
	float open = 1. - takes(p - vec2(0., middle));
	for (int i = 0; i < 2; i++) {
		vec2 tyre = max(abs(vec2(abs(p.x) - track, p.y - axles[i])) - vec2(.08, .05), 0.);
		open *= 1. - .62 * exp(-dot(tyre, tyre) / .011);
	}
	return open;
}

void vertex() {
	at = VERTEX.xz;
	// A shallow dish, or a road with a camber would come through it.
	VERTEX.y += .03 * length(max(abs(at - vec2(0., middle)) - half_size, 0.));
}

void fragment() {
	float open = open_sky(at);
	lost = 1. - open;
	ALBEDO = vec3(1.);
	ROUGHNESS = 1.;
	EMISSION = vec3(open);
}

void light() {
	// Lamps give nothing back: whichever stands over a car, its body is between.
	if (LIGHT_IS_DIRECTIONAL) {
		float sun = dot(LIGHT_COLOR, vec3(.2126, .7152, .0722)) * max(dot(NORMAL, LIGHT), 0.) * ATTENUATION / PI;
		DIFFUSE_LIGHT = min(DIFFUSE_LIGHT + vec3(lost * sun / (sky + sun)), vec3(lost));
	}
}
