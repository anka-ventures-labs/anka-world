shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled;
#include "res://addons/anka_world/weather/shelter.gdshaderinc"

// Drops hang in the world and fall through the box round the eye. In a moving car they come at the glass, because the car moves
// and not because they do. What is seen of one is how far it goes, against the eye, while a shutter is open.
uniform vec3 box;
uniform vec3 eye;
uniform vec3 fall;           // metres a second
uniform vec3 going;          // of the eye
uniform vec3 fallen;         // so far, within the box
uniform float amount;
uniform float shutter = 0.021;
uniform float bright = 1.0;
uniform float near = 2.2;    // nothing closer than this: the roof of a car, or a hat
varying vec3 at;
varying float shows;

void vertex() {
	vec3 p = VERTEX + fallen;
	p = mod(p - eye + box * 0.5, box) - box * 0.5;
	float across = length(p.xz) / (box.x * 0.5);
	shows = smoothstep(near, near + 0.9, length(p.xz)) * clamp(1.0 - across, 0.0, 1.0) * smoothstep(-0.5, -0.3, p.y / box.y) * (1.0 - smoothstep(0.3, 0.5, p.y / box.y));
	at = eye + p - UV.y * (fall - going) * shutter;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	if (anka_sheltered(at)) discard;
	ALBEDO = vec3(0.85, 0.9, 0.98) * bright;
	ALPHA = 0.32 * shows * amount;
}
