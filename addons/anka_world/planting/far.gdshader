shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert, alpha_to_coverage;
// A plant from afar: one pane that turns to the eye and one that lies flat for whoever looks down. In the shadow pass it turns to the sun.
#include "sway.gdshaderinc"
#include "../roadside/lamplight.gdshaderinc"

uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D faces : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 cells = vec2(6.0, 8.0);
uniform vec3 through = vec3(0.34, 0.42, 0.12);
uniform vec3 daylight = vec3(0.0);
varying vec2 share;
varying vec3 tint;
varying vec3 right;
varying vec3 up;
varying vec3 out_;

// INSTANCE_CUSTOM: number of the plant's picture, its side in metres, how many plants lie beside each other in the picture.
void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	share = anka_share(root);
	float side = INSTANCE_CUSTOM.y * length(MODEL_MATRIX[1].xyz);
	vec3 to = CAMERA_POSITION_WORLD - root;
	// A light far away has no place, only a direction.
	if (PROJECTION_MATRIX[3][3] > 0.5) to = INV_VIEW_MATRIX[2].xyz * 100.0;
	vec3 ahead = normalize(vec3(to.x, 0.0, to.z) + vec3(1e-4, 0.0, 0.0));
	float picture = 0.0;
	vec2 at = UV;
	if (UV2.x < 0.5) {
		right = normalize(vec3(ahead.z, 0.0, -ahead.x));
		up = vec3(0.0, 1.0, 0.0);
		out_ = ahead;
		vec3 own = normalize(MODEL_MATRIX[0].xyz);
		picture = abs(dot(own, right)) > 0.7071 ? 0.0 : 1.0;
		if (dot(own, right) + dot(normalize(MODEL_MATRIX[2].xyz), right) < 0.0) { at.x = 1.0 - at.x; right = -right; }
		float lean = (1.0 - UV.y) * (1.0 - UV.y) * side * 0.1 * breeze * sin(anka_cloud_clock * 1.21 + dot(root.xz, vec2(0.24, 0.39)));
		VERTEX = root + right * ((UV2.x < 0.5 ? at.x : UV.x) - 0.5) * side * 1.0 + up * (1.0 - UV.y) * side + right * lean;
	} else {
		right = normalize(MODEL_MATRIX[0].xyz);
		up = -normalize(MODEL_MATRIX[2].xyz);
		out_ = vec3(0.0, 1.0, 0.0);
		picture = 2.0;
		VERTEX = root + (right * (UV.x - 0.5) + up * (0.5 - UV.y)) * side + vec3(0.0, side * 0.62, 0.0);
	}
	NORMAL = out_;
	float n = floor(INSTANCE_CUSTOM.x + 0.5);
	float across = floor(INSTANCE_CUSTOM.z + 0.5);
	UV = (vec2(mod(n, across) * 3.0 + picture, floor(n / across)) + clamp(at, 0.004, 0.996)) / cells;
	vec4 dice = anka_cell_hash(ivec2(root.xz * 10.0), 5u);
	tint = mix(vec3(0.86, 0.9, 0.84), vec3(1.14, 1.08, 1.02), dice.x) * mix(0.9, 1.08, dice.y);
}

void fragment() {
	if (!anka_mine(share, FRAGCOORD.xy)) discard;
	vec4 leaf = texture(map, UV);
	float smaller = max(textureQueryLod(map, UV).x, 0.0);
	ALBEDO = leaf.rgb * tint;
	ALPHA = clamp(leaf.a * (1.0 + 0.3 * smaller), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(map, 0));
	vec3 n = texture(faces, UV).rgb * 2.0 - 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(right * n.x + up * n.y + out_ * (n.z + 1e-3), 0.0)).xyz);
	BACKLIGHT = ALBEDO * through;
	float under = 0.5 - 0.5 * normalize(right * n.x + up * n.y + out_ * (n.z + 1e-3)).y;
	EMISSION = ALBEDO * (vec3(0.8) + 4.0 * through) * 0.55 * mix(0.3, 1.0, under) * anka_lamplight((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD);
	EMISSION += ALBEDO * (0.35 + 1.6 * through) * daylight * 0.22 * mix(0.35, 1.0, under);
	ROUGHNESS = 0.6;
	SPECULAR = 0.2;
}
