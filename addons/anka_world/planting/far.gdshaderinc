// A plant from afar: one pane that turns to the eye and one that lies flat for whoever looks down. In the shadow pass it turns to the sun.
#include "sway.gdshaderinc"
#include "../lamplight.gdshaderinc"
#include "../environment/foliage.gdshaderinc"

uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// The way each spot faces, and in alpha 1 for a leaf and 0.5 for wood.
uniform sampler2D faces : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 cells = vec2(6.0, 8.0);
uniform vec3 through = vec3(0.34, 0.42, 0.12);
uniform vec3 daylight = vec3(0.0);
// Each plant brings its own tone in INSTANCE_CUSTOM.w: three bytes, 128 for a share of one.
uniform bool toned = false;
// How far each spot is lit like level ground instead of like a ball. Plants that close into a cover shade each other's sides.
uniform float level = 0.0;
varying vec2 share;
varying vec3 tint;
varying vec3 right;
varying vec3 up;
varying vec3 out_;
// Sky over the street that it stands in, asked once at its middle.
varying float street;

// INSTANCE_CUSTOM: number of the plant's picture, its side in metres, how many plants lie beside each other in the picture.
void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	share = anka_share(root);
	float side = INSTANCE_CUSTOM.y * length(MODEL_MATRIX[1].xyz);
	// Without what the slope adds: thicket.gd, _lean().
	vec3 to_x = MODEL_MATRIX[0].xyz;
	vec3 to_z = MODEL_MATRIX[2].xyz;
	float turn = to_x.x * to_z.z - to_x.z * to_z.x;
	float broad = sqrt(max(abs(turn), 1e-8));
	float wide = INSTANCE_CUSTOM.y * broad;
	vec3 to = CAMERA_POSITION_WORLD - root;
	// A light far away has no place, only a direction.
	if (PROJECTION_MATRIX[3][3] > 0.5) to = INV_VIEW_MATRIX[2].xyz * 100.0;
	vec3 ahead = normalize(vec3(to.x, 0.0, to.z) + vec3(1e-4, 0.0, 0.0));
	float picture = 0.0;
	street = anka_crown_sky(root + vec3(0.0, side * 0.5, 0.0), 1.0);
	vec2 at = UV;
	// A bush is as round from above as from the side: its one pane turns up to the eye and no other is needed. A tree has a stem, which stays upright.
	float above = level > 0.0 ? clamp(to.y / length(to), 0.0, 1.0) : 0.0;
	if (UV2.x < 0.5) {
		right = normalize(vec3(ahead.z, 0.0, -ahead.x));
		up = normalize(vec3(0.0, sqrt(1.0 - above * above) + 1e-3, 0.0) - ahead * above);
		out_ = normalize(ahead * sqrt(1.0 - above * above) + vec3(0.0, above, 0.0));
		vec3 own = normalize(vec3(to_x.x, 0.0, to_x.z) + vec3(1e-6, 0.0, 0.0));
		picture = abs(dot(own, right)) > 0.7071 ? 0.0 : 1.0;
		if (dot(own, right) + dot(vec3(to_z.x, 0.0, to_z.z) / broad, right) < 0.0) { at.x = 1.0 - at.x; right = -right; }
		float lean = (1.0 - UV.y) * (1.0 - UV.y) * side * 0.1 * breeze * sin(anka_cloud_clock * 1.21 + dot(root.xz + anka_origin, vec2(0.24, 0.39)));
		VERTEX = root + right * (at.x - 0.5) * wide + up * (1.0 - UV.y) * side + right * lean;
		vec2 climbs = vec2(to_x.y * to_z.z - to_z.y * to_x.z, to_z.y * to_x.x - to_x.y * to_z.x) / (abs(turn) < 1e-8 ? 1.0 : turn);
		VERTEX.y += dot(climbs, VERTEX.xz - root.xz);
	} else {
		right = normalize(MODEL_MATRIX[0].xyz);
		up = -normalize(MODEL_MATRIX[2].xyz);
		out_ = vec3(0.0, 1.0, 0.0);
		picture = 2.0;
		VERTEX = root + (right * (UV.x - 0.5) + up * (0.5 - UV.y)) * wide + vec3(0.0, side * 0.62, 0.0);
	}
	NORMAL = out_;
	float n = floor(INSTANCE_CUSTOM.x + 0.5);
	float across = floor(INSTANCE_CUSTOM.z + 0.5);
	UV = (vec2(mod(n, across) * 3.0 + picture, floor(n / across)) + clamp(at, 0.004, 0.996)) / cells;
	vec4 dice = anka_plant_dice(root);
	tint = mix(vec3(0.86, 0.9, 0.84), vec3(1.14, 1.08, 1.02), dice.x) * mix(0.9, 1.08, dice.y);
	if (toned) {
		float told = INSTANCE_CUSTOM.w;
		tint = mix(vec3(1.0), tint, 0.5) * vec3(floor(told / 65536.0), mod(floor(told / 256.0), 256.0), mod(told, 256.0)) / 128.0;
	}
	// Another form draws all of it: no pane needs to be filled.
	if (share.x <= 0.0 || share.y >= 1.0 || level > 0.0 && UV2.x > 0.5) VERTEX = root;
}

void fragment() {
	if (!anka_mine(share, FRAGCOORD.xy)) discard;
	vec4 leaf = texture(map, UV);
	float smaller = max(textureQueryLod(map, UV).x, 0.0);
	vec4 facing = texture(faces, UV);
	float green = clamp(facing.a * 2.0 - 1.0, 0.0, 1.0);
	ALBEDO = leaf.rgb * mix(vec3(1.0), tint, green);
	ALPHA = clamp(leaf.a * (1.0 + 0.3 * smaller), 0.0, 1.0);
	// Not ALPHA_ANTIALIASING_EDGE: that would draw all leaves among the transparent things, at twice the price. README.md has the numbers.
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	vec3 n = facing.rgb * 2.0 - 1.0;
	vec3 passes = through * green;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(normalize(right * n.x + up * n.y + out_ * (n.z + 1e-3)), vec3(0.0, 1.0, 0.0), level), 0.0)).xyz);
	BACKLIGHT = ALBEDO * passes;
	float under = 0.5 - 0.5 * normalize(right * n.x + up * n.y + out_ * (n.z + 1e-3)).y;
	EMISSION = ALBEDO * (vec3(0.8) + 4.0 * passes) * 0.55 * mix(0.3, 1.0, under) * anka_lamplight((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD);
	EMISSION += anka_through_leaves(ALBEDO, passes, daylight * street, under);
	AO = street;
	ROUGHNESS = mix(0.6, 1.0, level);
	SPECULAR = 0.2 * (1.0 - level);
#ifdef ANKA_AIR_BEFORE
	FOG = anka_air((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD);
#endif
}
