shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;
// Mask proxy for ground things may grow or lie on. Red is how plantable it
// is, green how worn (driven, walked or graded) and blue how steep, each 0
// to 1. A region whose ground mesh carries zones of its own supplies its
// own shader with the same three outputs.
uniform float plantable = 1.0;
uniform float worn = 0.0;
varying float steep;

void vertex() {
	steep = 1.0 - abs(normalize(MODEL_NORMAL_MATRIX * NORMAL).y);
}

void fragment() {
	ALBEDO = vec3(plantable, worn, steep);
}
