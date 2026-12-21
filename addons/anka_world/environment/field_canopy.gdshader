shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
// Capture proxy for foliage that has no volume of its own, such as crossed
// cards. One point per crown: VERTEX is the top centre, UV.x the radius and
// UV.y the depth of the crown below its top, all in metres. Blue carries
// that depth so the crown needs no second capture from below.
uniform float floor_height = -64.0;
uniform float dome = 0.45;
varying float height;
varying vec2 shape;

void vertex() {
	vec4 world = MODEL_MATRIX * vec4(VERTEX, 1.0);
	height = world.y - floor_height;
	shape = UV;
	// Orthographic capture: diameter in texels.
	float size = 2.0 * UV.x * abs(PROJECTION_MATRIX[0][0]) * 0.5 * VIEWPORT_SIZE.x;
	vec4 clip = PROJECTION_MATRIX * (VIEW_MATRIX * world);
	if (size < 1.0) {
		// A crown smaller than a texel would otherwise fill one. Keep the
		// expected cover by drawing it only as often as its area.
		float chance = fract(sin(dot(world.xz, vec2(12.9898, 78.233))) * 43758.5453);
		if (chance > size * size * 0.785) {
			clip = vec4(0.0, 0.0, 2.0, 1.0);
		}
	}
	POSITION = clip;
	POINT_SIZE = max(size, 1.0);
}

void fragment() {
	vec2 c = POINT_COORD * 2.0 - 1.0;
	float rr = dot(c, c);
	if (rr > 1.0) {
		discard;
	}
	// Rounded crown: lower toward the rim, the underside stays put.
	float depth = shape.y * (1.0 - dome * rr);
	float u = clamp(height - shape.y * dome * rr, 0.004, 255.99);
	ALBEDO = vec3(floor(u) / 256.0, fract(u), clamp(depth / 64.0, 0.0005, 0.98));
}
