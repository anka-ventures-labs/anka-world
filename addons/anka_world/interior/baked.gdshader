shader_type spatial;
// A finish with its picture in baked light. Gloss, relief and mirrors are left to a shader of the place's own.
render_mode ambient_light_disabled;
#include "../roomlight/roomlight.gdshaderinc"
uniform vec4 tint : source_color = vec4(1.);
uniform sampler2D picture : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D light_page : hint_default_black, filter_linear, repeat_disable;
uniform sampler2D tint_page : hint_default_white, filter_linear, repeat_disable;
uniform vec3 light_scale = vec3(1.);
uniform vec3 sky_light = vec3(1.);
uniform vec3 lamp_light = vec3(0.);

void fragment() {
	RoomLight baked = room_light(light_page, tint_page, UV2, light_scale);
	vec3 arriving = baked.tone*(baked.light.x*sky_light+baked.light.y*lamp_light)+baked.light.z*lamp_light;
	vec3 drawn = texture(picture, UV).rgb;
	ALBEDO = vec3(0.);
	SPECULAR = 0.;
	ROUGHNESS = 1.;
	EMISSION = OUTPUT_IS_SRGB ? to_emission(to_linear(tint.rgb)*to_linear(drawn)*arriving) : tint.rgb*drawn*arriving;
}
