shader_type spatial;
render_mode cull_back, depth_draw_never;
// Paint on the ground of lot.gdshader. It lets what it has lost show through, which the ground itself must not pay for.
#define LOT_PAINT
#include "res://addons/anka_world/streets/lot.gdshaderinc"
