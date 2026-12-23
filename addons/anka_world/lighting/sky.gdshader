shader_type sky;
render_mode disable_fog;
// Ready-made sky for a region without its own horizon features. Regions
// that draw distant relief or open water write their own sky() around the
// same include.
#include "res://addons/anka_world/lighting/sky.gdshaderinc"

// Set by the rig from the light and the profile's `land`.
uniform vec3 anka_ground_radiance = vec3(0.1);
// Metres above the ground. A uniform, not POSITION: a sky shader that reads
// POSITION has its light probe rebuilt every frame the camera moves.
uniform float anka_eye_height = 2.0;

void sky() {
	vec3 c = anka_sky(EYEDIR, AT_CUBEMAP_PASS);
	if (EYEDIR.y < 0.0) {
		c = anka_ground(EYEDIR, anka_ground_radiance, max(anka_eye_height, 1.5));
	}
	COLOR = c;
}
