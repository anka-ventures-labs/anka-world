shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
// Mask proxy for anything that is not plantable ground: paving, a slab, a
// wall, a rock, a trunk. Drawn from straight above with the plantable
// ground, nearest the camera wins, so whatever lies on the ground blocks it.
// Parts more than `clearance` over the ground do not: a wire, an eave or a
// lamp arm leaves the ground under it plantable. A solid shell (a building
// drawn as walls and a roof) blocks its whole footprint.
uniform sampler2D ground_map : filter_nearest, repeat_disable;
uniform float floor_height = -64.0;
uniform float clearance = 1.2;
uniform float solid = 0.0;
varying float height;

void vertex() {
	height = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y - floor_height;
}

void fragment() {
	vec4 g = texture(ground_map, SCREEN_UV);
	float ground = g.r * 256.0 + g.g;
	if (solid < 0.5 && ground > 0.002 && height - ground > clearance) {
		discard;
	}
	// Not plantable. A solid structure also says so in green and blue, which
	// plantable ground never sets together at full strength.
	ALBEDO = vec3(0.0, solid, solid);
}
