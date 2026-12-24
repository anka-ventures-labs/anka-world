// Light inside foliage drawn as cards or shells, which cannot shade
// themselves. Reads the environment field where it reaches and falls back
// on how far up its own plant a fragment sits.
#include "field.gdshaderinc"

// world: fragment position. crown: 0 at the root of the plant and 1 at its
// tip when the mesh knows, otherwise 1. deep: the sky share at the foot of
// a plant beyond the field. Returns sky share and sun share.
vec2 anka_foliage_light(vec3 world, float crown, float deep) {
	vec4 field = anka_field(world);
	vec2 reach = anka_field_reach(world);
	float known = max(reach.x, reach.y);
	// Depth below the top of the canopy standing here: 1 at the ground.
	float depth = 1.0 - clamp((world.y - field.w) / max(field.z, 0.4), 0.0, 1.0);
	// Open ground between plants still sits in their shade.
	float sky = mix(1.0, field.x, depth * 0.85 + 0.15);
	float sun = mix(1.0, field.y, depth);
	// The plant's own leaves above the fragment.
	float own = mix(deep, 1.0, crown);
	sky = min(sky, mix(own, mix(0.62 + 0.38 * crown, 1.0, crown), known));
	sun = min(sun, mix(mix(deep + 0.25, 1.0, crown), 1.0, known));
	return vec2(sky, sun);
}

// Leaves of a crown whose mesh knows how much of the sky each of them sees through the others, `open`, which holds for the side that looks out. The street round it takes its share besides.
float anka_crown_sky(vec3 world, float open) {
	return open * anka_field_surface(world, vec3(0.0, 1.0, 0.0)).x;
}

// Light that has come through a leaf from its other side, for EMISSION: all plants use this one. A leaf lets through about as much as it throws back, yellower. `daylight` is the light on level
// ground outside, `under` 0 for a leaf that looks up and 1 for one that looks down. What looks up has the whole crown and the ground behind it, so next to nothing comes through. Reckoned
// for a round crown that lets 5 to 12 % of the sky through: 0.03 above, 0.12 at the side, 0.3 below, in its middle and at its rim alike.
vec3 anka_through_leaves(vec3 colour, vec3 through, vec3 daylight, float under) {
	return colour * (0.35 + 1.6 * through) * daylight * (0.025 + 0.07 * under + 0.2 * under * under);
}
