shader_type spatial;
// Lamps of traffic lights. INSTANCE_CUSTOM.x: 0 red, 1 amber, 2 green. y: which of two directions. Set `phase` from the traffic, or leave
// it below zero and they run by the clock.
uniform float phase = -1.0;
uniform float cycle = 60.0;
global uniform float anka_cloud_clock;
varying float on;
varying flat vec3 tone;
void vertex() {
	float t = phase >= 0.0 ? phase : fract(anka_cloud_clock / cycle);
	t = fract(t + INSTANCE_CUSTOM.y * 0.5);
	float now = t < 0.42 ? 2.0 : t < 0.48 ? 1.0 : 0.0;
	on = abs(now - INSTANCE_CUSTOM.x) < 0.5 ? 1.0 : 0.0;
	tone = INSTANCE_CUSTOM.x < 0.5 ? vec3(1.0, 0.03, 0.02) : INSTANCE_CUSTOM.x < 1.5 ? vec3(1.0, 0.42, 0.02) : vec3(0.02, 0.95, 0.42);
}
void fragment() {
	ALBEDO = tone * 0.08 + 0.01;
	ROUGHNESS = 0.3;
	EMISSION = tone * on * 2.6;
}
