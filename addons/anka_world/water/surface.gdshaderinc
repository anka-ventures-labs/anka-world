// How wind-roughened water mirrors the sky when most of its ripples are
// smaller than a pixel.
//
// Treating each pixel as one flat facet makes gravel: a ripple that leans
// away from the eye reflects like a sheet of metal, its neighbour hardly at
// all, and the edge between them is as sharp as the pixel. Here the ripples
// a pixel cannot show are averaged instead.
//
// Slope statistics from Cox and Munk 1954. Mean Fresnel reflectance over
// them from Bruneton, Neyret and Holzschuch 2010, equation 13.
#ifndef ANKA_WATER_SURFACE
#define ANKA_WATER_SURFACE

// Standard deviation of slope for wind in metres per second at mast height.
float anka_water_slope(float metres_a_second) {
	return sqrt((0.003 + 0.00512 * metres_a_second) * 0.5);
}

// The part of that slope lost inside one pixel. `span` is the longer side
// of the pixel on the water in metres. Capillaries of a few centimetres
// carry most of the slope, so half is gone by a span of 6 cm.
float anka_water_hidden(float slope, float span) {
	return slope * sqrt(span / (span + 0.06));
}

// Turn a normal that faces away from the eye back into view, as the slope
// in front of it would hide it. Returns the usable normal.
vec3 anka_water_visible(vec3 n, vec3 eye, float hidden) {
	float need = 0.02 + 0.7 * hidden;
	float c = dot(n, eye);
	// Smooth maximum, so that no edge marks where it begins.
	float lack = 0.5 * (need - c + sqrt((need - c) * (need - c) + 0.004));
	return normalize(n + eye * lack);
}

float anka_water_fresnel(float cosine, float hidden) {
	float c = clamp(cosine, 0.0, 1.0);
	return 0.02 + 0.98 * pow(1.0 - c, 5.0 * exp(-2.69 * hidden)) / (1.0 + 22.7 * pow(hidden, 1.5));
}

// Where the mirrored sky lies on average. Rays below the horizon have met
// another wave and gone up from there.
vec3 anka_water_mirror(vec3 n, vec3 eye, float hidden) {
	vec3 r = reflect(-eye, n);
	r.y = sqrt(r.y * r.y + 0.6 * hidden * hidden + 1e-5);
	return normalize(r);
}
#endif
