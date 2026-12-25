shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert, specular_disabled;
// Mown and worn grass out of scanned turf, on crossed cards. tools/planting/turf.py makes the picture, lawn.gd sets it.
#define PICTURED
#include "lawn.gdshaderinc"
