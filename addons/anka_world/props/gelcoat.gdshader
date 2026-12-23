shader_type spatial;
render_mode cull_disabled;
// Hull paint and metal of a vessel: the tint in COLOR, its roughness in alpha.
void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = clamp(COLOR.a, 0.05, 1.0);
	SPECULAR = 0.5;
}
