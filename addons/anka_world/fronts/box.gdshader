shader_type spatial;
render_mode cull_disabled, unshaded;
// The outline of a house as it stands in the way of the sun: one quad for each of its walls. Only shadow maps see it. fronts.gd, boxes().
#include "front.gdshaderinc"

void vertex() {
	// UV: the middle of the wall. Nearer than `shade` the cells of the wall throw shadows themselves.
	// Only so high, though: over UV2.x the box always does.
	if (distance((MODEL_MATRIX * vec4(UV.x, 0.0, UV.y, 1.0)).xz, MAIN_CAM_INV_VIEW_MATRIX[3].xz) <= anka_front_shade) VERTEX = UV2.x < 1e5 ? vec3(VERTEX.x, max(VERTEX.y, UV2.x), VERTEX.z) : vec3(0.0);
}
