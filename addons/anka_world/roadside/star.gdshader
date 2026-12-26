shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;
// The head of a lamp from afar: a point that never gets smaller than a pixel, and keeps the light it has.
uniform vec3 tone : source_color = vec3(1.0, 0.85, 0.65);
uniform float night = 0.0;
varying float share;
void vertex() {
	vec3 head = MODEL_MATRIX[3].xyz;
	float away = distance(head, CAMERA_POSITION_WORLD);
	// Metres that a pixel covers there, and a disc of 0.28 m.
	float pixel = away * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
	float wide = max(0.28, pixel * 1.3);
	share = 0.28 * 0.28 / max(wide * wide, 0.05) * smoothstep(25.0, 60.0, away) * exp(-away / 5000.0);
	VERTEX = (INV_VIEW_MATRIX * vec4(VERTEX.xy * wide, 0.0, 0.0)).xyz;
	VERTEX = (inverse(mat3(MODEL_MATRIX)) * VERTEX);
}
void fragment() {
	float r = length(UV - 0.5) * 2.0;
	ALBEDO = tone * night * share * (1.0 - smoothstep(0.2, 1.0, r));
}
