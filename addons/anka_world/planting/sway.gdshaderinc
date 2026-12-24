// How a plant grown by tools/planting moves, and which of its three forms draws a pixel.
// COLOR of a corner: how far it leans with the plant, its own phase, how much sky it sees, how it trembles.
#include "../vegetation/vegetation.gdshaderinc"
#include "../onward/origin.gdshaderinc"

uniform vec3 eye = vec3(0.0);
// This form is drawn from x to y metres from the eye. Over the last `band` metres before each it trades pixels with the next form.
uniform vec2 span = vec2(0.0, 1e6);
uniform float band = 6.0;
// Metres that the top of a ten metre tree moves in this wind, and seconds.
uniform float breeze = 0.10;
#ifndef ANKA_CLOUD_CLOCK
#define ANKA_CLOUD_CLOCK
global uniform float anka_cloud_clock;
#endif

// How far this form has come and how far it has gone, 0 to 1 each.
vec2 anka_share(vec3 root) {
	float d = distance(root, eye);
	return vec2(span.x <= 0.0 ? 1.0 : smoothstep(span.x - band, span.x, d), smoothstep(span.y - band, span.y, d));
}

// The form that comes takes exactly the pixels which the one that goes gives up.
bool anka_mine(vec2 share, vec2 pixel) {
	float d = anka_dither(pixel);
	return share.x > d && share.y <= d;
}

// The same dice for the same plant wherever the world's zero lies.
vec4 anka_plant_dice(vec3 root) { return anka_cell_hash(ivec2(floor(root.xz * 10.0 + 0.5)) + ivec2(anka_origin) * 10, 5u); }

vec3 anka_bend(vec3 at, vec3 root, vec4 told, float plant_height, float seconds) {
	root.xz += anka_origin;
	float gust = 0.6 + 0.4 * sin(seconds * 0.43 + dot(root.xz, vec2(0.031, 0.047)));
	float slow = sin(seconds * 1.21 + dot(root.xz, vec2(0.24, 0.39)));
	float own = sin(seconds * 3.3 + told.y * 6.2832 + root.x) + 0.5 * sin(seconds * 7.1 + told.y * 17.0);
	float lean = told.x * plant_height * 0.1 * breeze * gust;
	return at + vec3(lean * (0.7 + slow), -abs(own) * told.w * breeze * 0.12, lean * 0.6 * (0.5 + slow))
			+ vec3(0.55, 0.5, -0.4) * own * told.w * breeze * 0.35 * gust;
}
