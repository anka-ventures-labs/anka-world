shader_type spatial;
render_mode cull_back;
// A light fitting from entry_lights.gd. Vertex alpha marks the lit strip
// (1 in use, near 0 dark); the housing has alpha 0.
uniform vec3 glow : source_color = vec3(1.0, 0.78, 0.56);
// Emitted light at full night, and the night level from 0 to 1.
uniform float power = 9.0;
uniform float night = 0.0;

void fragment() {
	float strip = step(0.01, COLOR.a);
	ALBEDO = mix(COLOR.rgb, vec3(0.82, 0.8, 0.76), strip);
	ROUGHNESS = mix(0.5, 0.3, strip);
	METALLIC = 0.0;
	EMISSION = glow * power * night * COLOR.a;
}
