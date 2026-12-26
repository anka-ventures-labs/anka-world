shader_type spatial;
render_mode cull_back;
#include "../lamplight.gdshaderinc"
#include "../environment/field.gdshaderinc"
// Painted and bare metal, plastic, concrete and timber of street furniture, in the colour of each corner.
// COLOR.a is roughness. Below 0.02 it is the glass of a lamp and shines by `lit`. Below 0.3 it is bare metal.
uniform float lit = 0.0;
// How grainy earth, stone and concrete are, which is to say all with a roughness over 0.8. Off for places that were judged without.
uniform float grain = 0.0;
uniform vec3 lamp : source_color = vec3(1.0, 0.86, 0.66);
varying vec3 at;
varying float dice;

float speck(vec3 p) {
	vec3 i = floor(p), f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	vec4 x = i.x + vec4(0.0, 1.0, 0.0, 1.0), y = i.y + vec4(0.0, 0.0, 1.0, 1.0);
	vec4 a = fract(sin(x * 12.99 + y * 78.23 + i.z * 37.72) * 43758.5), b = fract(sin(x * 12.99 + y * 78.23 + (i.z + 1.0) * 37.72) * 43758.5);
	vec4 c = mix(a, b, f.z);
	return mix(mix(c.x, c.y, f.x), mix(c.z, c.w, f.x), f.y) - 0.5;
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	dice = fract(sin(dot(floor(MODEL_MATRIX[3].xz * 4.0), vec2(12.99, 78.23))) * 43758.5);
}

void fragment() {
	float a = COLOR.a;
	AO = anka_field_surface(at, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz).x;
	// Rain dust on what looks up, splashes near the ground.
	float up = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, 0.0, 1.0);
	float low = smoothstep(0.6, 0.0, fract(at.y / 50.0) * 50.0 - 0.1);
	vec3 colour = COLOR.rgb * mix(0.93, 1.05, dice);
	colour = mix(colour, vec3(0.24, 0.21, 0.17), 0.16 * up + 0.14 * low);
	if (grain > 0.0 && a > 0.8) {
		float pixel = max(length(dFdx(at)), length(dFdy(at))), earth = smoothstep(0.93, 0.96, a);
		vec3 q = fract(at / 64.0) * 64.0;
		float g = speck(q * 9.0) * 0.5 + speck(q * 41.0) * smoothstep(0.03, 0.01, pixel) + speck(q * 170.0) * smoothstep(0.008, 0.002, pixel);
		colour *= 1.0 + g * grain * mix(0.45, 1.1, earth);
	}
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
