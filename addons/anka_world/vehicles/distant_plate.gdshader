shader_type spatial;
render_mode cull_back;
// Number plates some way off: one draw for all of them, each a cell of one picture. See distant.gd.
uniform sampler2D plates : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 cells = vec2(1.0);
varying flat float glows;

void vertex() {
	glows = INSTANCE_CUSTOM.z;
	UV = (INSTANCE_CUSTOM.xy + vec2(0.01) + UV * 0.98) / cells;
}

void fragment() {
	ALBEDO = texture(plates, UV).rgb;
	ROUGHNESS = 0.45;
	SPECULAR = 0.4;
	EMISSION = ALBEDO * glows;
}
