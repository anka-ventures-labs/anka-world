shader_type spatial;
// A wiper drawn flat, x out from its spindle, y ahead of its sweep and z off
// the glass, then laid on the curved windscreen at its present angle.
render_mode cull_disabled;
#include "glass_space.gdshaderinc"
uniform vec2 spindle;
uniform float angle;
uniform vec3 pigment : source_color = vec3(.03);
uniform float rough : hint_range(0, 1) = .55;

void vertex() {
	vec2 way = vec2(cos(angle), sin(angle));
	vec2 ahead = vec2(-way.y, way.x);
	vec2 p = spindle + way * VERTEX.x + ahead * VERTEX.y;
	mat3 frame = glass_frame(p);
	vec3 n = NORMAL;
	VERTEX = glass_point(p) + frame[2] * VERTEX.z;
	NORMAL = normalize(frame * vec3(way * n.x + ahead * n.y, n.z));
}

void fragment() {
	ALBEDO = pigment;
	ROUGHNESS = rough;
	// A closed shape, mirrored on its way to the glass: undo the turn that
	// cull_disabled gives to back faces.
	if (!FRONT_FACING) NORMAL = -NORMAL;
}
