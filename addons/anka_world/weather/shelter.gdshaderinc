// Static roof volumes. Clip fragments rather than the whole rain system so
// the outdoor scene remains visible through windows and open doors.
uniform int shelter_count = 0;
uniform vec4 shelter_centers[8];
uniform vec4 shelter_axes[8];
bool anka_sheltered(vec3 world) {
	for (int i = 0; i < shelter_count; ++i) {
		vec4 p = shelter_centers[i];
		vec4 a = shelter_axes[i];
		vec2 delta = world.xz - p.xy;
		if (world.y >= p.z && world.y <= p.w &&
				abs(dot(delta,a.xy)) <= a.z && abs(dot(delta,vec2(-a.y,a.x))) <= a.w) {
			return true;
		}
	}
	return false;
}
