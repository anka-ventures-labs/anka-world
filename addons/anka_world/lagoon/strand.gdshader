shader_type spatial;
render_mode world_vertex_coords, diffuse_lambert, cull_disabled;
// The shore between the land and the bed: sand, stones or concrete. UV.x is metres from the land's edge toward the water.
#include "../vegetation/vegetation.gdshaderinc"
#include "../finite.gdshaderinc"

uniform sampler2D scan : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float metres = 2.0;
uniform vec3 low = vec3(0.4, 0.36, 0.28);
uniform vec3 high = vec3(0.7, 0.66, 0.55);
uniform float relief = 1.0;
// How much stretches of some metres differ, as in paving/.
uniform float patches = 0.12;
uniform float level = -0.1;
// Metres above the water that stay wet.
uniform float soaked = 0.05;
varying vec3 at;
varying vec3 up;

void vertex() { at = VERTEX; up = NORMAL; }

void fragment() {
	vec3 here = anka_finite(at);
	vec3 a = texture(scan, here.xz / metres).rgb;
	vec3 b = texture(scan, vec2(here.x * 0.51 + here.z * 0.86, here.z * 0.51 - here.x * 0.86) / (metres * 1.31) + 0.37).rgb;
	vec3 got = mix(a, b, smoothstep(0.35, 0.65, anka_patch(here.xz, metres * 1.7, 11u)));
	vec3 colour = mix(low, high, clamp(got.b, 0.0, 1.0)) * mix(1.0 - patches, 1.0 + patches, anka_patch(here.xz, 7.0, 21u) * 0.6 + anka_patch(here.xz, 31.0, 22u) * 0.4);
	float wet = 1.0 - smoothstep(soaked * 0.6, soaked * 1.6, here.y - level + 0.03 * (anka_patch(here.xz, 1.3, 23u) - 0.5));
	ALBEDO = colour * mix(1.0, 0.62, wet);
	ROUGHNESS = mix(0.93, 0.28, wet);
	SPECULAR = mix(0.3, 0.5, wet);
	float show = smoothstep(0.03, 0.006, anka_bounded(length(fwidth(here.xz))));
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(up + vec3((got.r - 0.5) * 2.0, 0.0, (0.5 - got.g) * 2.0) * relief * show * (1.0 - 0.6 * wet)), 0.0)).xyz);
}
