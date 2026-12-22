// Bounced light inside the boxes of a bounce.gd volume. Unbound, or
// outside every box, the weight is zero and nothing changes.
uniform sampler3D anka_bounce_map : filter_linear, repeat_disable;
uniform mat4 anka_bounce_frame = mat4(1.0);
uniform int anka_bounce_boxes = 0;
// Low corner and metres per probe; probes per axis and first atlas layer;
// metres over which each low and high side hands over to the sky field.
uniform vec4 anka_bounce_low[4];
uniform vec4 anka_bounce_step[4];
uniform vec4 anka_bounce_n[4];
uniform vec4 anka_bounce_fade_low[4];
uniform vec4 anka_bounce_fade_high[4];
// One over the atlas size, and its columns per side.
uniform vec4 anka_bounce_atlas = vec4(1.0);

struct AnkaBounce {
	// Where to read the map, and how much of the answer it gives.
	vec3 at;
	float weight;
};

AnkaBounce anka_bounce_at(vec3 world, vec3 normal) {
	AnkaBounce b;
	b.at = vec3(0.0);
	b.weight = 0.0;
	if (anka_bounce_boxes == 0) return b;
	vec3 place = (anka_bounce_frame * vec4(world, 1.0)).xyz;
	vec3 out_ = mat3(anka_bounce_frame) * normal;
	for (int i = 0; i < anka_bounce_boxes; i++) {
		vec3 step_ = anka_bounce_step[i].xyz;
		vec3 n = anka_bounce_n[i].xyz;
		// Read a step off the surface. The outer face of a wall reads the
		// open air in front of it and never the room behind.
		vec3 p = place + out_ * 0.6 * min(step_.x, min(step_.y, step_.z)) - anka_bounce_low[i].xyz;
		vec3 a = (p + 0.02) / max(anka_bounce_fade_low[i].xyz, 0.04);
		vec3 c = (n * step_ - p + 0.02) / max(anka_bounce_fade_high[i].xyz, 0.04);
		float share = clamp(min(min(a.x, min(a.y, a.z)), min(c.x, min(c.y, c.z))), 0.0, 1.0);
		if (share <= 0.0) continue;
		vec3 q = clamp(p / step_, vec3(0.5), n - 0.5);
		q.z += anka_bounce_n[i].w;
		b.at = q * anka_bounce_atlas.xyz;
		b.weight = share * share * (3.0 - 2.0 * share);
		break;
	}
	return b;
}

// Irradiance over pi on a surface facing a world direction. Each probe holds
// it for the six directions along the volume's axes, so floors, walls and
// ceilings are exact and anything between is a blend of three.
vec3 anka_bounce_light(AnkaBounce b, vec3 world_normal) {
	if (b.weight <= 0.0) return vec3(0.0);
	vec3 n = normalize(mat3(anka_bounce_frame) * world_normal);
	vec3 share = n * n;
	float column = anka_bounce_atlas.w * anka_bounce_atlas.x;
	vec4 sum = share.x * textureLod(anka_bounce_map, b.at + vec3(n.x < 0.0 ? column : 0.0, 0.0, 0.0), 0.0);
	sum += share.y * textureLod(anka_bounce_map, b.at + vec3(column * (n.y < 0.0 ? 3.0 : 2.0), 0.0, 0.0), 0.0);
	sum += share.z * textureLod(anka_bounce_map, b.at + vec3(column * (n.z < 0.0 ? 5.0 : 4.0), 0.0, 0.0), 0.0);
	return sum.rgb / max(sum.a, 1e-3);
}
