// Optics for a flat pane of architectural glass.
//
// Real glazing never reads as one sheet: every pane sits at its own slight
// angle, sealed units bow with the weather and toughened glass keeps a
// faint roller wave. Reflections therefore break at each joint. By day a
// room is lit only through its own window and sits far below the sky that
// the glass reflects; after dark the balance turns over.

// A pane's own normal. normal, across and up are unit vectors in one
// space, at is the place on the pane in metres from its centre, seed is
// the pane's own fraction. Angles are small: a few milliradians.
vec3 anka_pane_normal(vec3 normal, vec3 across, vec3 up, vec2 at, float seed) {
	float a = fract(seed * 7.13 + 0.31);
	float b = fract(seed * 13.7 + 0.67);
	// Setting tolerance, then the bow of a sealed unit, then roller wave.
	vec2 lean = (vec2(a, b) - 0.5) * 0.011;
	float bow = (fract(seed * 3.77) - 0.35) * 0.012;
	lean += at * bow;
	lean.y += 0.0012 * sin(at.y * 20.9 + seed * 40.0);
	return normalize(normal + across * lean.x + up * lean.y);
}

// What a viewer sees in a pane: the room behind, the reflection in front.
// room and mirror are radiances in the scene's own units, mirror being
// whatever a shader adds by hand beyond the renderer's own reflection.
// daylight runs from 0 at night to 1; facing is the cosine to the normal.
vec3 anka_pane_view(vec3 room, vec3 mirror, float daylight, float facing) {
	// Daylight reaching a room is a few percent of the sky's, and neutral:
	// drop the lamp-lit warmth a photographed interior carries.
	float grey = dot(room, vec3(0.2126, 0.7152, 0.0722));
	vec3 day_room = mix(vec3(grey), room, 0.55) * vec3(0.92, 0.97, 1.0) * 0.5;
	room = mix(room, day_room, daylight);
	// Coated glass: about a tenth head on, everything at a grazing angle.
	float f = 1.0 - clamp(facing, 0.0, 1.0);
	float fresnel = 0.1 + 0.9 * f * f * f * f * f;
	return room * (1.0 - fresnel) + mirror * fresnel;
}
