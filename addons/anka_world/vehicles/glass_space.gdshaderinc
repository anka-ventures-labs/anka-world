// A windscreen as a chart: x metres across from the middle, y metres up the
// glass from its lower edge. `glass_field` holds body positions on an even
// grid of shares, `glass_size` is (half width below, half width above, height).
uniform sampler2D glass_field : filter_nearest, repeat_disable;
uniform vec3 glass_size;

vec3 glass_cell(ivec2 i) { return texelFetch(glass_field, i, 0).xyz; }

// Past an edge the glass goes on the way it was going.
vec3 glass_point(vec2 p) {
	ivec2 size = textureSize(glass_field, 0);
	float up = p.y / glass_size.z;
	float across = p.x / mix(glass_size.x, glass_size.y, clamp(up, 0., 1.));
	vec2 q = vec2(across * .5 + .5, up) * vec2(size - 1);
	ivec2 i = clamp(ivec2(floor(q)), ivec2(0), size - 2);
	vec2 f = q - vec2(i);
	return mix(mix(glass_cell(i), glass_cell(i + ivec2(1, 0)), f.x),
			mix(glass_cell(i + ivec2(0, 1)), glass_cell(i + 1), f.x), f.y);
}

// Columns: across the glass, up it, and out of it.
mat3 glass_frame(vec2 p) {
	const float e = .03;
	vec3 x = normalize(glass_point(p + vec2(e, 0.)) - glass_point(p - vec2(e, 0.)));
	vec3 y = normalize(glass_point(p + vec2(0., e)) - glass_point(p - vec2(0., e)));
	// Seen from the front of the car, its right is on the left.
	vec3 z = normalize(cross(y, x));
	return mat3(x, normalize(cross(x, z)), z);
}
