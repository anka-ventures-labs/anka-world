shader_type spatial;
render_mode cull_disabled, unshaded;
// The outline of a house as it stands in the way of the sun: one quad for each of its walls. Only shadow maps see it. fronts.gd, boxes().
#include "front.gdshaderinc"

void vertex() {
	// UV: the middle of the wall. Nearer than `shade` the cells of the wall throw shadows themselves.
	if (distance(UV, MAIN_CAM_INV_VIEW_MATRIX[3].xz) <= anka_front_shade) VERTEX = vec3(0.0);
}
