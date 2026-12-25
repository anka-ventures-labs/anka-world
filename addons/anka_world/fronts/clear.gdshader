shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// Rails: glass, with what lies behind it tinted and the sky in front, or bars and balusters as gaps in a sheet.
#include "front.gdshaderinc"

varying flat ivec2 v_what;   // palette, slot
varying vec3 v_cell;
varying vec3 v_world;
varying flat vec3 v_right;      // along the wall, in the world. In a fragment MODEL_MATRIX lacks the instance's turn

void vertex() {
	vec3 size = INSTANCE_CUSTOM.xyz;
	VERTEX += CUSTOM0.xyz * size;
	int what = int(CUSTOM0.w + 0.5), option = what / 32;
	v_what = ivec2(int(COLOR.g + 0.5), what - option * 32);
	v_cell = VERTEX;
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 foot = (MODEL_MATRIX * vec4(size.x * 0.5, 0.0, 0.0, 1.0)).xyz;
	if (distance(foot.xz, MAIN_CAM_INV_VIEW_MATRIX[3].xz) > anka_front_near || (option > 1 && !anka_added(int(COLOR.r + 0.5), option, INSTANCE_CUSTOM.w))) VERTEX = vec3(0.0);
	v_right = normalize(MODEL_MATRIX[0].xyz);
	COLOR = vec4(1.0);
}

void fragment() {
#ifdef ANKA_HOLES
	if (anka_hole(v_world)) discard;
#endif
	if (v_what.y != 11) {
		vec3 right = normalize((VIEW_MATRIX * vec4(v_right, 0.0)).xyz);
		float across = abs(dot(NORMAL, right)) > 0.7 ? v_cell.z : v_cell.x;
		float pixel = max(length(dFdx(v_world)), length(dFdy(v_world)));
		// A turned baluster swells twice between its ends.
		bool bars = v_what.y == 16 || v_what.y == 18;
		float wide = bars ? 0.022 : 0.075 + 0.04 * sin(v_cell.y * 14.0);
		AnkaPaint p = anka_paint(4, v_what.x, vec2(across, v_cell.y), pixel);
		ALBEDO = p.color;
		ROUGHNESS = p.rough;
		ALPHA = anka_stripe(across, v_what.y == 16 ? 0.11 : (bars ? 0.13 : 0.17), wide, pixel);
	} else {
	vec4 tint = texelFetch(anka_front_paint, ivec2(11, v_what.x), 0);
	ALBEDO = tint.rgb;
	ROUGHNESS = 0.08;
	SPECULAR = 0.6;
	float edge = 1.0 - abs(dot(NORMAL, VIEW));
	ALPHA = mix(0.22, 0.85, edge * edge * edge);
	}
}
