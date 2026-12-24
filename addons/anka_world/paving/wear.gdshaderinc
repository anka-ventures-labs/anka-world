// How paint on a street wears, for every ground that has lines on it. The rule is that of the car parks (streets/lot.gdshaderinc), which can
// include this file and call it once both are in one engine: with the same words it gives the same lines.
// Needs anka_wet_noise of ../weather/wet.gdshaderinc.

// Share of the paint that is left, 0 to 1. worn: 0 for fresh paint, 1 for nearly none. light: how light the grain is here against its mean, 1 being
// the same: paint goes first from the tops of the stones, and where tyres turn.
float anka_paint_left(vec2 metres, float worn, float light) {
	float patchy = mix(anka_wet_noise(metres * 0.9), anka_wet_noise(metres * 5.0), 0.45);
	float gone = worn * 1.25 - 0.55 * patchy + 0.22 * (light - 1.0);
	return 1.0 - smoothstep(0.28, 0.62, gone);
}
