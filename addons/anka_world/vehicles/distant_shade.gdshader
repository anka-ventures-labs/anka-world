shader_type spatial;
render_mode cull_disabled, unshaded;
// What a light copy throws as a shadow: for itself, and for the whole vehicle in whose place it stands. See distant.gd.
// Drawn in by a finger or two along its normals, so that it stays inside the body that it falls from, whose panels lie elsewhere by as much.
uniform float inset = 0.025;

void vertex() {
	VERTEX -= NORMAL * inset;
}

void fragment() {
	ALBEDO = vec3(0.0);
}
