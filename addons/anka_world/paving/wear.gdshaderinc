// How paint on a street wears, for every ground that has lines on it. The rule is that of the car parks: streets/lot.gdshaderinc and laid.gdshader
// both call it.
// Needs anka_wet_noise of ../weather/wet.gdshaderinc.

// Share of the paint that is left, 0 to 1. worn_share: 0 for fresh paint, 1 for nearly none. light: how light the grain is here against its mean, 1 being
// the same: paint goes first from the tops of the stones, and where tyres turn.
float anka_paint_left(vec2 metres, float worn_share, float light) {
	float patchy = mix(anka_wet_noise(metres * 0.9), anka_wet_noise(metres * 5.0), 0.45);
	float gone = worn_share * 1.25 - 0.55 * patchy + 0.22 * (light - 1.0);
	return 1.0 - smoothstep(0.28, 0.62, gone);
}
