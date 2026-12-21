shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
// Capture proxy for a mesh. Writes world height above the field floor as
// whole metres and their fraction, so a half-float target keeps millimetres
// across 256 m. Blue is 1 for a structure that is solid down to the ground
// and 0 for one whose underside is measured by the upward capture.
uniform float floor_height = -64.0;
uniform float solid = 0.0;
varying float height;

void vertex() {
	height = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y - floor_height;
}

void fragment() {
	float u = clamp(height, 0.004, 255.99);
	ALBEDO = vec3(floor(u) / 256.0, fract(u), solid);
}
