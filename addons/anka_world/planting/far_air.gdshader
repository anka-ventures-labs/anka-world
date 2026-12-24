shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert, alpha_to_coverage;
// In open country, with the air of lighting/air.gdshaderinc. A shader that writes FOG gets no other haze, not even where it writes none.
#define ANKA_AIR_BEFORE
#include "../lighting/air.gdshaderinc"
#include "far.gdshaderinc"
