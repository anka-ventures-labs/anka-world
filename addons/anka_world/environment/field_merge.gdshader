shader_type canvas_item;
render_mode blend_disabled;
// Joins the three captures into heights relative to the level's reference:
// red ground, green top of whatever stands or hangs there, blue its
// underside (or SOLID when it reaches the ground), alpha how much light a
// canopy lets through. Where nothing stands, green and blue equal the ground.
uniform sampler2D ground_map : filter_nearest, repeat_disable;
uniform sampler2D top_map : filter_nearest, repeat_disable;
uniform sampler2D under_map : filter_nearest, repeat_disable;
// Reference height above the field floor.
uniform float base = 64.0;
uniform float porosity = 0.3;
// Anything that reaches the ground and rises less than this is a step in
// the ground itself: a kerb, a slab, a deck board.
uniform float ground_step = 0.3;
const float NONE = -999.0;

float metres(vec4 c) {
	return c.r * 256.0 + c.g;
}

void fragment() {
	vec2 at = SCREEN_UV;
	float g = metres(texture(ground_map, at));
	vec4 t = texture(top_map, at);
	float top = metres(t);
	// The upward camera sees the world mirrored in Z.
	float under = metres(texture(under_map, vec2(at.x, 1.0 - at.y)));
	bool grounded = g > 0.002;
	float ground = grounded ? g - base : NONE;
	vec4 o = vec4(ground, ground, ground, 0.0);
	if (top > 0.002 && (!grounded || top > g + 0.03)) {
		o.g = top - base;
		if (t.b > 0.99) {
			o.b = NONE;
		} else if (t.b > 0.0) {
			o.b = top - t.b * 64.0 - base;
			o.a = porosity;
		} else {
			o.b = under > 0.002 ? min(under, top) - base : NONE;
		}
		if (grounded && o.b <= ground + 0.06) {
			o.b = NONE;
			if (o.a == 0.0 && top - g < ground_step) {
				o = vec4(top - base, top - base, top - base, 0.0);
			}
		}
	}
	COLOR = o;
}
