shader_type spatial;
// Flat roofs: vertex colour names the palette and the slot.
#include "front.gdshaderinc"
varying flat ivec2 v_what;
varying vec3 v_world;
void vertex() {
	int what = int(UV.x + 0.5);
	v_what = ivec2(what % 16, what / 16);
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	AnkaPaint p = anka_paint(v_what.x, v_what.y, (v_world.xz - anka_front_zero), length(dFdx(v_world)));
	ALBEDO = p.color * (0.8 + 0.2 * anka_soft((v_world.xz - anka_front_zero) * 0.35)) * (0.85 + 0.15 * anka_soft((v_world.xz - anka_front_zero) * 1.7));
	ROUGHNESS = p.rough;
	METALLIC = p.metal;
}
