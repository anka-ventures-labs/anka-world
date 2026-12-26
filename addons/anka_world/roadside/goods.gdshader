shader_type spatial;
#include "../lamplight.gdshaderinc"
// Pictures of things on trays, or menus on boards: `count` of them below each other, and INSTANCE_CUSTOM.x says which one a copy shows.
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable, hint_default_black;
uniform float count = 1.0;
varying vec3 at;
varying flat float which;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	which = floor(INSTANCE_CUSTOM.x + 0.5);
}

void fragment() {
	// Off the edge of its neighbour, however small it is drawn.
	vec2 px = fwidth(UV) * 0.5;
	vec2 uv = clamp(UV, min(px, vec2(0.5)), max(1.0 - px, vec2(0.5)));
	ALBEDO = texture(picture, vec2(uv.x, (uv.y + which) / count)).rgb;
	ROUGHNESS = 0.6;
	EMISSION = ALBEDO * anka_lamplight(at, CAMERA_POSITION_WORLD);
}
