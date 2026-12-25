// A place in the world that a pixel can count with. Where a triangle is a sliver, as water, shores and seams are on the horizon, the picture asks at a point beside it, which lies
// beyond the horizon and has no place at all: not a number, or infinite. Whatever is worked out of that has no value either, and glow makes a ball of light of the one pixel.
// Derivatives come from the neighbours: take them of what this returns, and bound them, for a neighbour may be such a one.
#ifndef ANKA_FINITE
#define ANKA_FINITE

bool anka_somewhere(vec3 at) { return all(lessThan(abs(at), vec3(1e6))); }

vec3 anka_finite(vec3 at) { return anka_somewhere(at) ? at : vec3(0.0); }

// Metres that a pixel is wide, or any other size taken from neighbours.
float anka_bounded(float size) { return size >= 0.0 && size < 1e4 ? size : 1e4; }
#endif
