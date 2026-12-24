shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert;
// Leaves of a plant grown by tools/planting: pictures of twigs or fronds, lit through and shaded by their depth in the crown.
#include "sway.gdshaderinc"
#include "../roadside/lamplight.gdshaderinc"
#include "../environment/foliage.gdshaderinc"

uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float cutoff = 0.42;
uniform vec3 through = vec3(0.38, 0.46, 0.12);
uniform float rough = 0.6;
uniform float shine = 0.16;
// Light on level ground outside, for what of it comes through the leaves above. See grove.gd, light().
uniform vec3 daylight = vec3(0.0);
// Each plant brings its own tone in INSTANCE_CUSTOM.rgb, as thicket.gd reads it from a photograph.
uniform bool toned = false;
varying vec2 share;
varying float open;
varying vec3 tint;
varying vec3 at;

void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	share = anka_share(root);
	open = COLOR.b;
	VERTEX = anka_bend(VERTEX, root, COLOR, length(MODEL_MATRIX[1].xyz) * 10.0, anka_cloud_clock);
	at = VERTEX;
	// No two plants are the same green.
	vec4 dice = anka_plant_dice(root);
	tint = mix(vec3(0.86, 0.9, 0.84), vec3(1.14, 1.08, 1.02), dice.x) * mix(0.9, 1.08, dice.y);
	if (toned) tint = mix(vec3(1.0), tint, 0.5) * INSTANCE_CUSTOM.rgb;
}

void fragment() {
	if (!anka_mine(share, FRAGCOORD.xy)) discard;
	vec4 leaf = texture(map, UV);
	float smaller = max(textureQueryLod(map, UV).x, 0.0);
	vec3 colour = leaf.rgb * tint * mix(0.92, 1.1, open);
	ALBEDO = colour;
	// A smaller copy of a leafy picture is thinner than the leaves. This gives them their width back.
	ALPHA = clamp(leaf.a * (1.0 + 0.22 * smaller), 0.0, 1.0);
	// Not ALPHA_ANTIALIASING_EDGE: that would draw all leaves among the transparent things, at twice the price. README.md has the numbers.
	ALPHA_SCISSOR_THRESHOLD = cutoff;
	// NORMAL is already that of the crown. The engine turned it round on the far side of a pane: turn it back halfway.
	// Between two corners that look opposite ways it may have no length at all.
	NORMAL = normalize((FRONT_FACING ? NORMAL : -NORMAL) + vec3(0.0, 1e-4, 1e-4));
	BACKLIGHT = colour * through * mix(0.4, 1.5, open);
	// Street lamps stand below most of a crown: its underside is bright, its top is not.
	float under = 0.5 - 0.5 * (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	EMISSION = colour * (vec3(0.8) + 4.0 * through) * mix(0.25, 1.0, open) * mix(0.3, 1.0, under) * anka_lamplight((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD);
	float street = anka_crown_sky(at, 1.0);
	EMISSION += anka_through_leaves(colour, through, daylight * street, under);
	ROUGHNESS = rough;
	SPECULAR = shine * open;
	// tools/planting reckons it for each corner. Held against light through a round crown, it is right to 0.06.
	AO = open * street;
	AO_LIGHT_AFFECT = 0.15;
}
