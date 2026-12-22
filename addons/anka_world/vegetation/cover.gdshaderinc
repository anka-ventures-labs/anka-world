// Where ground cover may stand, for any shader that must respect it.
// cover.gd captures the mask from straight above and publishes it to every
// material it binds. Red is plantable ground. Green and blue are worn and
// steep ground where red is set, and both are one where a solid structure
// (a wall, a building) stands and red is clear.
uniform sampler2D anka_cover_mask : filter_linear, repeat_disable;
// Centre x, centre z, one over the side in metres.
uniform vec4 anka_cover_frame = vec4(0.0);

// The mask at a place, with alpha one where the mask reaches.
vec4 anka_cover(vec2 at) {
	vec2 uv = (at - anka_cover_frame.xy) * anka_cover_frame.z + 0.5;
	vec2 edge = abs(uv - 0.5);
	float inside = anka_cover_frame.z > 0.0 && max(edge.x, edge.y) < 0.49 ? 1.0 : 0.0;
	return vec4(textureLod(anka_cover_mask, uv, 0.0).rgb, inside);
}

// x: share of a place inside a solid structure. y: share of it on anything
// that is not plantable ground. Both zero where the mask does not reach.
vec2 anka_cover_blocked(vec2 at) {
	vec4 m = anka_cover(at);
	float blocked = (1.0 - smoothstep(0.3, 0.7, m.r)) * m.a;
	return vec2(blocked * smoothstep(0.5, 0.9, min(m.g, m.b)), blocked);
}
