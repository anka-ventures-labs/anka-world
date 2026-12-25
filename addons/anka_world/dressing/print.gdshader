shader_type spatial;
// A printed or lit face under a clear cover: signs, buttons, a price in figures. What glows is where the picture's alpha is below 1.
render_mode cull_back;
#include "bent.gdshaderinc"
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// Times the brightness of a white card in the same scene.
uniform float power = .8;
uniform float rough : hint_range(0, 1) = .3;

void vertex() { bend(VERTEX, NORMAL, 1.); }

void fragment() {
	float open = clamp(COLOR.r, 0., 1.);
	vec4 seen = texture(picture, UV);
	float lit = 1. - seen.a;
	ALBEDO = seen.rgb * (1. - lit);
	EMISSION = seen.rgb * lit * power;
	ROUGHNESS = rough;
	SPECULAR = .5 * open;
	AO = open;
	AO_LIGHT_AFFECT = .35;
}
