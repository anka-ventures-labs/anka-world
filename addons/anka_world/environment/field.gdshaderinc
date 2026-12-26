// Outdoor sky visibility and canopy shade for spatial shaders. Bind the
// material with field.gd bind(). Unbound, every lookup is fully open.
uniform sampler2D anka_field_near : filter_linear, repeat_disable;
uniform sampler2D anka_field_far : filter_linear, repeat_disable;
// Centre x, centre z, one over the side in metres, reference height.
uniform vec4 anka_field_near_frame = vec4(0.0);
uniform vec4 anka_field_far_frame = vec4(0.0);
// How far a closed-in sky also dims direct light, 0 to 1. Physically zero;
// a little stands in for the dirt and deep creases a field cannot see.
uniform float anka_field_contact = 0.0;
// How much of the canopy's sun shade applies now: zero under a full
// overcast, when there is no direct sun for a canopy to take away.
uniform float anka_field_sun = 1.0;
// The share that the ground at the foot of a lone wall still has. The wall takes the rest from the ground, but not from itself. 1 leaves it out, as before; still.gd sets it for its towns.
uniform float anka_field_foot = 1.0;
// The engine dims ambient light at least as much as direct light, so shade
// thrown across open ground by a low sun would dim its skylight too. Open
// ground therefore keeps this share of its sky as sun.
const float ANKA_FIELD_OPEN_SUN = 0.55;

// How much of the answer at this place comes from each level.
vec2 anka_field_reach(vec3 world) {
	vec2 far = abs(world.xz - anka_field_far_frame.xy) * anka_field_far_frame.z;
	vec2 near = abs(world.xz - anka_field_near_frame.xy) * anka_field_near_frame.z;
	return vec2(
		anka_field_near_frame.z > 0.0 ? 1.0 - smoothstep(0.37, 0.46, max(near.x, near.y)) : 0.0,
		anka_field_far_frame.z > 0.0 ? 1.0 - smoothstep(0.37, 0.46, max(far.x, far.y)) : 0.0);
}

// x: share of the sky a level patch of ground sees here.
// y: share of direct sun the canopy toward the sun lets through.
// z: height of the canopy or structure over the ground, metres.
// w: ground height, world metres.
vec4 anka_field(vec3 world) {
	vec4 field = vec4(1.0, 1.0, 0.0, world.y);
	vec2 reach = anka_field_reach(world);
	if (reach.y > 0.0) {
		vec2 uv = (world.xz - anka_field_far_frame.xy) * anka_field_far_frame.z + 0.5;
		vec4 far = textureLod(anka_field_far, uv, 0.0);
		far.w += anka_field_far_frame.w;
		field = mix(field, far, reach.y);
	}
	if (reach.x > 0.0) {
		vec2 uv = (world.xz - anka_field_near_frame.xy) * anka_field_near_frame.z + 0.5;
		vec4 near = textureLod(anka_field_near, uv, 0.0);
		near.w += anka_field_near_frame.w;
		field = mix(field, near, reach.x);
	}
	return field;
}

// Sky visibility for a point that is not on the ground: a wall, a trunk.
// It opens up with height over whatever is casting the occlusion.
float anka_field_sky(vec4 field, float height) {
	float lift = clamp((height - field.w) / max(field.z, 0.5), 0.0, 1.0);
	return mix(field.x, 1.0, lift * lift);
}

// Ambient occlusion and its effect on direct light for the built-in AO and
// AO_LIGHT_AFFECT outputs, from a sky share and a sun share. Direct light
// is scaled by sun, and by the contact share of sky. Ambient takes the
// darker of the two.
vec2 anka_field_occlusion(float sky, float sun) {
	sun = max(mix(1.0, sun, anka_field_sun), sky * ANKA_FIELD_OPEN_SUN);
	float ao = min(sky, sun);
	float direct = sun * mix(1.0, sky, anka_field_contact);
	return vec2(ao, clamp((1.0 - direct) / max(1.0 - ao, 1.0e-3), 0.0, 1.0));
}

// Sky share and canopy sun share for a surface that is not the ground: a
// wall, a slab, a prop, a rock. normal is in world space. A floor is read
// where it lies and opens up as it rises over whatever covers that spot,
// so a roof is open and the ground under it is not. A wall is read a step
// in front of itself, where the field measured the ground it faces, and
// opens up with height: quickly in the open, slowly where it is hemmed in.
vec2 anka_field_surface(vec3 world, vec3 normal) {
	float side = 1.0 - clamp(normal.y, 0.0, 1.0);
	vec4 field = anka_field(world + vec3(normal.x, 0.0, normal.z) * 0.45);
	field.x = mix(field.x, min(field.x / anka_field_foot, 1.0), side);
	float over = mix(max(field.z, 0.5), mix(2.5, 0.6, smoothstep(0.2, 0.6, field.x)), side);
	float lift = clamp((world.y - field.w) / over, 0.0, 1.0);
	return vec2(mix(field.x, 1.0, lift * lift), mix(field.y, 1.0, lift));
}

// The same for a tall plain wall, where the pattern in which the field was
// sampled would show as dark streaks standing on the ground. The pattern
// repeats every four texels, so four places along the wall, a texel apart
// and each between two texels, take it out whole. Close by, that is four
// lookups instead of the two above; past the fine level it is the above.
vec2 anka_field_wall(vec3 world, vec3 normal) {
	float across = length(normal.xz);
	float near = anka_field_reach(world).x;
	if (across < 0.5 || near <= 0.0) return anka_field_surface(world, normal);
	vec2 along = vec2(-normal.z, normal.x) / (max(abs(normal.x), abs(normal.z)) * float(textureSize(anka_field_near, 0).x));
	vec2 uv = (world.xz + normal.xz * 0.45 - anka_field_near_frame.xy) * anka_field_near_frame.z + 0.5;
	vec4 field = 0.25 * (textureLod(anka_field_near, uv - along * 1.5, 0.0) + textureLod(anka_field_near, uv - along * 0.5, 0.0)
		+ textureLod(anka_field_near, uv + along * 0.5, 0.0) + textureLod(anka_field_near, uv + along * 1.5, 0.0));
	field.w += anka_field_near_frame.w;
	if (near < 1.0) field = mix(anka_field(world + vec3(normal.x, 0.0, normal.z) * 0.45), field, near);
	float side = 1.0 - clamp(normal.y, 0.0, 1.0);
	field.x = mix(field.x, min(field.x / anka_field_foot, 1.0), side);
	float over = mix(max(field.z, 0.5), mix(2.5, 0.6, smoothstep(0.2, 0.6, field.x)), side);
	float lift = clamp((world.y - field.w) / over, 0.0, 1.0);
	return vec2(mix(field.x, 1.0, lift * lift), mix(field.y, 1.0, lift));
}
