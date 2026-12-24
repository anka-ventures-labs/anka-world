shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_back;
// What an open and lit shop throws on the pavement before it. A quad for each, INSTANCE_CUSTOM: seed, kind, palette, and 1 behind a pane or 0 behind a shutter.
// Whether the shutter is up and the lamp on is asked of the same dice as in cell.gdshader, so a dark shop throws nothing.
#include "front.gdshaderinc"
varying flat vec3 tone;
varying vec2 lie;       // metres from the middle of the door, and from the wall
varying flat float wide;

void vertex() {
	float seed = INSTANCE_CUSTOM.x;
	int kind = int(INSTANCE_CUSTOM.y + 0.5), palette = int(INSTANCE_CUSTOM.z + 0.5);
	bool pane = INSTANCE_CUSTOM.w > 0.5;
	float lit = texelFetch(anka_front_kinds, ivec2(6, kind), 0).z;
	float share = pane ? anka_front_lit * lit * texelFetch(anka_front_paint, ivec2(15, palette), 0).r : max(anka_front_lit * lit, 0.0) + step(0.02, anka_front_lit) * 0.6;
	bool on = anka_dice(vec2(seed * 613.0, seed * 271.0 + 1.0)) < share && (pane || anka_dice(vec2(seed * 431.0, 6.0)) < anka_front_open);
	int said = anka_front_word_rows > 0.0 ? anka_front_trade[min(anka_row(seed), 47)] : -1;
	wide = length(MODEL_MATRIX[0].xyz);
	lie = vec2(VERTEX.x * wide, VERTEX.z * length(MODEL_MATRIX[2].xyz));
	tone = anka_shop_lamp(said, seed) * anka_front_lamp * smoothstep(0.12, 0.5, anka_front_lamp);
	// It widens as it goes, and is wide enough for its soft edges.
	lie.x = sign(VERTEX.x) * (wide * 0.5 * (1.0 + 0.35 * lie.y) + 0.13 + 0.32 * lie.y);
	VERTEX.x = lie.x / wide;
	if (!on || tone.r + tone.b < 0.01) VERTEX = vec3(0.0);
	vec4 seen = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	seen.xyz *= 1.0 - 0.002;
	POSITION = PROJECTION_MATRIX * seen;
}

void fragment() {
	// From a lamp under the ceiling, a step behind the opening. Its edges are the shadows of the piers, softer further out.
	float back = lie.y + 1.1, fall = 6.0 / pow(2.4 + back * back, 1.5);
	float half_ = wide * 0.5 * (1.0 + 0.35 * lie.y), soft = 0.12 + 0.32 * lie.y;
	float side = smoothstep(half_ + soft, half_ - soft, abs(lie.x));
	ALBEDO = tone * fall * side * smoothstep(3.2, 1.8, lie.y) * smoothstep(0.0, 0.06, lie.y) * 0.32;
}
