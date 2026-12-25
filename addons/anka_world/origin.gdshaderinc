// Patterns that lie still in the world while the world moves under the eye: onward/road.gd keeps the numbers small on a long road by moving everything back now and then.
#ifndef ANKA_ORIGIN
#define ANKA_ORIGIN
// Where the world's zero lies on the road's own map, in whole metres east and south. 0 for a place that never moves.
uniform vec2 anka_origin = vec2(0.0);

// Where a point lies in a pattern that repeats every `size` metres. The whole tiles between are left out, or 400 km from the first place nothing finer than 3 cm would be left.
vec2 anka_tile(vec2 at, float size) { return at / size + fract(anka_origin / size); }

// How many whole cells of `size` metres lie before this world's zero, for a pattern that throws dice for each: the part of a cell that is left is in anka_tile().
ivec2 anka_cells(float size) { return ivec2(floor(anka_origin / size)); }
#endif
