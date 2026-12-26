// The air between the eye and what lies far off, for the FOG of a spatial shader whose material light_rig.gd has bound:
//   FOG = anka_air(world_position, CAMERA_POSITION_WORLD);
#include "sky.gdshaderinc"

// How much of it shows. 0 until somebody turns it up, since an unbound material knows no sky.
uniform float anka_air_share = 0.0;

vec4 anka_air(vec3 at, vec3 seen_from) {
	if (anka_air_share <= 0.0) return vec4(0.0);
	vec3 way = at - seen_from;
	return anka_distance(way, length(way) * anka_air_share);
}
