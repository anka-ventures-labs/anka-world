// Light inside foliage drawn as cards or shells, which cannot shade
// themselves. Reads the environment field where it reaches and falls back
// on how far up its own plant a fragment sits.
#include "field.gdshaderinc"

// world: fragment position. crown: 0 at the root of the plant and 1 at its
// tip when the mesh knows, otherwise 1. deep: the sky share at the foot of
// a plant beyond the field. Returns sky share and sun share.
vec2 anka_foliage_light(vec3 world, float crown, float deep) {
	// Where a card covers a sliver of a pixel, what its corners bring is carried on far beyond them.
	crown = clamp(crown, 0.0, 1.0);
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
