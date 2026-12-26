shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled, cull_back;
// The light of a far lamp on the ground.
uniform vec3 tone : source_color = vec3(1.0, 0.85, 0.65);
uniform float night = 0.0;
uniform vec2 begin = vec2(40.0, 60.0);
uniform vec3 eye;
varying float share;
void vertex() { share = smoothstep(begin.x, begin.y, distance(MODEL_MATRIX[3].xyz, eye)); }
void fragment() {
	float r = length(UV - 0.5) * 2.0;
	// Inverse square from a head at 1/2.4 of the pool's radius above the ground.
	float fall = pow(1.0 + r * r * 5.8, -1.5) * smoothstep(1.0, 0.6, r);
	ALBEDO = tone * night * fall * share;
}
