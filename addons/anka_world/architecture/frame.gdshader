shader_type spatial;
render_mode cull_back;
// Window and door members from frames.gd. Vertex colour is the finish:
// rgb the tint, alpha 1 for anodised metal and 0 for paint. Bind with the
// environment field to stand in its sky share; unbound it is fully open.
#include "res://addons/anka_world/environment/field.gdshaderinc"

// Rain beads on metal and darkens paint a little.
uniform float rain = 0.0;
varying vec3 anka_place;

void vertex() {
	anka_place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float metal = COLOR.a;
	ALBEDO = COLOR.rgb * mix(1.0, 0.86, rain * (1.0 - metal));
	// Anodising is a satin oxide, not a mirror: wide soft highlights.
	METALLIC = metal * 0.82;
	ROUGHNESS = mix(0.58, 0.36, metal) - 0.12 * rain;
	SPECULAR = 0.5;
	vec2 light = anka_field_surface(anka_place, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 cover = anka_field_occlusion(light.x, light.y);
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
}
