// The air between the eye and what lies far off, for the FOG of a spatial shader whose material light_rig.gd has bound:
//   FOG = anka_air(world_position, CAMERA_POSITION_WORLD);
#include "sky.gdshaderinc"

// How much of it shows. 0 until somebody turns it up, since an unbound material knows no sky.
uniform float anka_air_share = 0.0;

vec4 anka_air(vec3 at, vec3 seen_from) {
	if (anka_air_share <= 0.0) return vec4(0.0);
	vec3 way = at - seen_from;
	float far = length(way);
	way /= max(far, 0.01);
	vec3 gone = 1.0 - exp(-(anka_rayleigh + anka_mie) * far * anka_air_share);
	float share = dot(gone, vec3(0.3333));
	// The engine mixes with one share for all three bands. Blue goes first, which the colour makes up for.
	return vec4(anka_atmosphere(normalize(vec3(way.x, max(way.y, 0.012), way.z))) * gone / max(share, 1e-5), share);
}
