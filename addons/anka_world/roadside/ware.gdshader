shader_type spatial;
render_mode cull_back;
#include "lamplight.gdshaderinc"
// Painted and bare metal, plastic, concrete and timber of street furniture, in the colour of each corner.
// COLOR.a is roughness. Below 0.02 it is the glass of a lamp and shines by `lit`. Below 0.3 it is bare metal.
uniform float lit = 0.0;
uniform vec3 lamp : source_color = vec3(1.0, 0.86, 0.66);
varying vec3 at;
varying float dice;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	dice = fract(sin(dot(floor(MODEL_MATRIX[3].xz * 4.0), vec2(12.99, 78.23))) * 43758.5);
}

void fragment() {
	float a = COLOR.a;
	// Rain dust on what looks up, splashes near the ground.
	float up = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0);
	float low = smoothstep(0.6, 0.0, fract(at.y / 50.0) * 50.0 - 0.1);
	vec3 colour = COLOR.rgb * mix(0.93, 1.05, dice);
	colour = mix(colour, vec3(0.24, 0.21, 0.17), 0.16 * up + 0.14 * low);
	if (a < 0.02) {
		ALBEDO = vec3(0.6);
		ROUGHNESS = 0.2;
		EMISSION = lamp * lit;
	} else {
		ALBEDO = colour;
		ROUGHNESS = clamp(a + 0.15 * low, 0.2, 1.0);
		METALLIC = a < 0.3 ? 0.85 : 0.0;
		EMISSION = colour * anka_lamplight(at, CAMERA_POSITION_WORLD);
	}
}
