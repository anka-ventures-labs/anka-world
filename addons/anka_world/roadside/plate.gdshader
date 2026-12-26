shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;
// Signs, names and boards out of one picture. INSTANCE_CUSTOM is the place in it: corner and size. The back is plain metal.
uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// Retroreflective sheet and lit boards are seen at night.
uniform float glow = 0.0;
varying vec4 cell;

void vertex() { cell = INSTANCE_CUSTOM; }

void fragment() {
	vec4 got = texture(map, cell.xy + UV * cell.zw);
	ALPHA = got.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * cell.zw * vec2(textureSize(map, 0));
	ALBEDO = FRONT_FACING ? got.rgb : vec3(0.32, 0.33, 0.34);
	ROUGHNESS = FRONT_FACING ? 0.45 : 0.5;
	METALLIC = FRONT_FACING ? 0.0 : 0.6;
	EMISSION = FRONT_FACING ? got.rgb * glow : vec3(0.0);
}
