shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert;
// In the air of lighting/air.gdshaderinc, which somebody has to bind and turn up.
#define FAR_AIR
#include "far.gdshaderinc"
