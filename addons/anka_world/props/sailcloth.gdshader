shader_type spatial;
render_mode cull_disabled, diffuse_lambert;
// Woven polyester. It glows when the sun is behind it.
uniform float through = 0.42;
void fragment() {
	ALBEDO = COLOR.rgb * 0.86;
	ROUGHNESS = 0.62;
	SPECULAR = 0.3;
	BACKLIGHT = COLOR.rgb * through;
}
