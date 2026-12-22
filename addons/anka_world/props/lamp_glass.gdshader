shader_type spatial;
render_mode cull_back;
// The dome of a bulkhead lamp. Vertex alpha rises toward the bulb behind it.
uniform vec3 glow : source_color = vec3(1.0, 0.72, 0.34);
uniform float power = 5.0;
uniform float night = 0.0;

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.22;
	// Frosted glass passes daylight from behind.
	BACKLIGHT = COLOR.rgb * 0.25;
	EMISSION = glow * power * night * COLOR.a * COLOR.a;
}
