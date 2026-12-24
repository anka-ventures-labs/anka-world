// Weathering for a rendered wall that knows where it is on its own block.
// No texture and no state: every function is a pure rule in metres, so the
// same wall weathers the same way wherever a place is built.
//
// place.xy  metres along the face, and up from the block's foot
// place.zw  the face's width and the block's height. A cap (a roof or a
//           soffit) carries its depth as a negative height. Zero width
//           means nothing is known and every function returns none.

float anka_wall_hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float anka_wall_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(anka_wall_hash(i), anka_wall_hash(i + vec2(1.0, 0.0)), f.x),
		mix(anka_wall_hash(i + vec2(0.0, 1.0)), anka_wall_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

// Share of a pixel `across` metres wide that a line `width` wide covers
// at distance `d` from its centre. A joint thins out with distance
// instead of flickering.
float anka_wall_line(float d, float width, float across) {
	float half_w = width * 0.5;
	float half_a = max(across, 1e-5) * 0.5;
	return clamp((min(d + half_a, half_w) - max(d - half_a, -half_w)) / (2.0 * half_a), 0.0, 1.0);
}

// Control joints: a long face is rendered in panels, split evenly, and a
// tall one at each storey. Returns how much of the pixel is joint.
// spacing: the longest panel in metres along, and the storey height up.
float anka_wall_joints(vec4 place, vec2 spacing, float width) {
	if (place.z <= 0.0 || place.w <= 0.0) {
		return 0.0;
	}
	vec2 across = fwidth(place.xy);
	float joint = 0.0;
	float bays = floor(place.z / spacing.x + 0.5);
	if (place.z > spacing.x * 1.35 && bays > 1.0) {
		float pitch = place.z / bays;
		float d = abs(fract(place.x / pitch + 0.5) - 0.5) * pitch;
		// No joint on the block's own corners.
		float inner = step(pitch * 0.5, place.x) * step(pitch * 0.5, place.z - place.x);
		joint = anka_wall_line(d, width, across.x) * inner;
	}
	float storeys = floor(place.w / spacing.y + 0.5);
	if (place.w > spacing.y * 1.35 && storeys > 1.0) {
		float pitch = place.w / storeys;
		float d = abs(fract(place.y / pitch + 0.5) - 0.5) * pitch;
		float inner = step(pitch * 0.5, place.y) * step(pitch * 0.5, place.w - place.y);
		joint = max(joint, anka_wall_line(d, width, across.y) * inner);
	}
	return joint;
}

// Dirt that rain carries down from the top edge: narrow streaks of
// uneven length, heavier on some walls than others. 0 to 1.
float anka_wall_runoff(vec4 place, float seed) {
	if (place.z <= 0.0 || place.w < 0.4) {
		return 0.0;
	}
	float drop = place.w - place.y;
	float column = place.x + seed * 37.0;
	// Where water gathers along the edge, and how far each trail runs.
	float source = anka_wall_noise(vec2(column * 9.0, seed * 11.0));
	float wide = anka_wall_noise(vec2(column * 1.3, 4.7 + seed * 5.0));
	float trail = smoothstep(0.52, 0.86, source) * (0.35 + 0.65 * wide);
	float length_m = mix(0.18, 1.5, anka_wall_noise(vec2(column * 3.1, 17.0)) * wide);
	float streak = trail * exp(-drop / max(length_m, 0.05));
	// A soft band right under the edge where the whole length stays damp.
	float band = (0.25 + 0.5 * wide) * exp(-drop / 0.09);
	float heavy = smoothstep(0.15, 0.85, fract(seed * 7.31));
	return clamp((streak + band) * mix(0.35, 1.0, heavy), 0.0, 1.0);
}

// Splash and dust where a wall stands on the ground or a deck.
// height: metres over what it stands on. reach: how high splash carries.
float anka_wall_foot(float height, float along, float seed, float reach) {
	float ragged = anka_wall_noise(vec2(along * 1.7 + seed * 19.0, 2.3));
	float fine = anka_wall_noise(vec2(along * 13.0, height * 9.0 + seed * 3.0));
	float edge = reach * (0.45 + 0.75 * ragged);
	return (1.0 - smoothstep(0.0, edge, height)) * (0.65 + 0.35 * fine);
}

// The same runoff out of a photograph: `streaks` is dark where dirt has run down from its upper edge, two metres across, and tiles along the
// wall. drop: metres below the edge that sheds the water. reach: how far the longest trails run. 0 to 1.
float anka_wall_trails(sampler2D streaks, float along, float drop, float reach, float seed) {
	if (drop < 0.0 || drop > reach) return 0.0;
	// Trails are longer under some stretches of the edge than under others.
	float own = reach * mix(0.35, 1.0, anka_wall_noise(vec2(along * 0.45 + seed * 23.0, 9.1)));
	float down = clamp(drop / own, 0.0, 1.0);
	return texture(streaks, vec2(along * 0.5 + floor(seed * 7.0) * 0.37, down * 0.96 + 0.01)).r * step(drop, own);
}

// What the years do to paint: runoff, splash at the foot and joints as darker, browner paint. This is the one place that says so, for walls
// that know their block (architecture/) and for fronts of a town (fronts/). Returns how much rougher the wall gets.
float anka_wall_age(inout vec3 colour, float streak, float splash, float joint) {
	colour = mix(colour, colour * vec3(0.5, 0.47, 0.42), streak * 0.62);
	colour = mix(colour, mix(colour * 0.6, vec3(0.29, 0.24, 0.18), 0.45), splash * 0.5);
	colour *= 1.0 - 0.55 * joint;
	return 0.08 * splash;
}
