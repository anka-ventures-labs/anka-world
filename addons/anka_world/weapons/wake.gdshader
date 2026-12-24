shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
// See wake.gd. Bends what is behind it across the line, brighter on one side and darker on the other.

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform float bend = 10.0; // pixels

void fragment() {
	float x = UV.x;
	float body = (1.0 - x * x);
	float slope = x * body * 2.6;
	float torn = 0.75 + 0.25 * sin(UV.y * 5.0 + x * 2.0 + TIME * 11.0);
	vec2 across = normalize(vec2(dFdx(x), dFdy(x)) + vec2(1e-6));
	vec3 behind = textureLod(screen, SCREEN_UV + across * slope * bend * torn * COLOR.a / VIEWPORT_SIZE, 0.0).rgb;
	ALBEDO = behind * (1.0 + slope * 0.45 * torn * COLOR.a) + vec3(0.09) * body * COLOR.a * torn;
	ALPHA = clamp(body * COLOR.a * 1.6, 0.0, 1.0);
}
