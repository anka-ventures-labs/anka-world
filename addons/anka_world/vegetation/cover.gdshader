shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, world_vertex_coords;
// One layer of ground cover: stones, litter, tufts, seedlings, dry stalks.
// cover.gd draws a fixed grid of instances that travels with the eye. An
// instance carries only its place in that grid. Everything else is worked
// out here from the whole-number cell it currently stands for, so a cell
// holds the same thing each time the eye returns and nothing is stored or
// rebuilt as the eye moves.
//
// The ground's height, slope and shade come from the near level of the
// environment field. Where things may stand comes from the cover mask
// (cover_ground and cover_block): only on plantable ground, never where
// paving, a slab, a wall or a rock lies on it.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "vegetation.gdshaderinc"
#include "cover.gdshaderinc"

uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float cutoff = 0.0;
// Each instance samples the map from its own corner of it.
uniform float map_shift = 0.0;
// Cell side and reach of the layer, metres, and a salt for its hashes.
uniform float spacing = 1.0;
uniform float radius = 20.0;
uniform int salt = 1;
// Share of cells that hold something before the habitat is asked.
uniform float density = 0.5;
// Patches this many metres across, and how empty the gaps between are.
uniform float patch_scale = 9.0;
uniform float patchiness = 0.6;
// What the layer likes, each -1 (avoids) to 1 (needs): worn ground, shade
// under something, steep ground.
uniform vec3 habitat = vec3(0.0);
// Least and greatest size in metres per mesh unit, and a power above one
// for many small and few large.
uniform vec2 size = vec2(0.1, 0.3);
uniform float size_bias = 2.0;
// How much each instance is stretched across and squashed in height.
uniform vec2 shape = vec2(0.0, 0.0);
// Share of its size set into the ground, and how far it tips with the slope.
uniform float sink = 0.1;
uniform float align = 1.0;
// Two linear multipliers an instance lies between, and how much it
// brightens upward.
uniform vec3 tone_a = vec3(1.0);
uniform vec3 tone_b = vec3(1.0);
uniform vec2 tone_rise = vec2(1.0, 1.0);
uniform float leaf_power = 1.0;
uniform vec3 backlight = vec3(0.0);
// Lit as the ground it lies on (1) or by its own faces (0).
uniform float ground_normal = 0.0;
uniform float sway = 0.0;
uniform float seconds = 0.0;
uniform float storm = 0.0;

varying vec3 tint;
varying vec3 lit_normal;
varying vec2 light;
varying float crown;

float ground_height(vec2 at) {
	vec2 uv = (at - anka_field_near_frame.xy) * anka_field_near_frame.z + 0.5;
	return textureLod(anka_field_near, uv, 0.0).w + anka_field_near_frame.w;
}

float liking(float value, float want) {
	return want >= 0.0 ? mix(1.0, value, want) : mix(1.0, 1.0 - value, -want);
}

void vertex() {
	vec3 slot = MODEL_MATRIX[3].xyz;
	vec3 local = VERTEX - slot;
	ivec2 cell = ivec2(floor(anka_stand_eye.xz / spacing)) + ivec2(round(slot.xz));
	vec4 h = anka_cell_hash(cell, uint(salt));
	vec4 k = anka_cell_hash(cell, uint(salt) + 977u);
	vec2 root = (vec2(cell) + 0.15 + 0.7 * h.xy) * spacing;

	// The field's near level knows the ground here, or nothing is drawn.
	vec2 fuv = (root - anka_field_near_frame.xy) * anka_field_near_frame.z + 0.5;
	vec2 edge = abs(fuv - 0.5);
	float known = anka_field_near_frame.z > 0.0 ? 1.0 - smoothstep(0.4, 0.45, max(edge.x, edge.y)) : 0.0;
	vec4 env = textureLod(anka_field_near, fuv, 0.0);
	float ground = env.w + anka_field_near_frame.w;
	float step_x = ground_height(root + vec2(0.4, 0.0)) - ground;
	float step_z = ground_height(root + vec2(0.0, 0.4)) - ground;
	// A kerb, a wall foot or a cut bank is no place to stand.
	float even = 1.0 - smoothstep(0.34, 0.46, max(abs(step_x), abs(step_z)));
	vec3 slope = normalize(vec3(-step_x, 0.4, -step_z));

	vec4 mask = anka_cover(root);
	float inside = mask.a;
	// Filtering spreads a blocked texel one texel outward: that margin
	// keeps cover off the edge of paving and the foot of a wall.
	float plantable = smoothstep(0.93, 0.995, mask.r) * inside;

	float shade = clamp((1.0 - env.x) * 2.4, 0.0, 1.0);
	float steep = clamp(mask.b * 3.0, 0.0, 1.0);
	float clump = smoothstep(0.5 - 0.3 * patchiness, 0.5 + 0.3 * patchiness, anka_patch(root, patch_scale, uint(salt)));
	float want = density * mix(1.0, clump, patchiness);
	want *= liking(mask.g, habitat.x) * liking(shade, habitat.y) * liking(steep, habitat.z);
	float away = distance(root, anka_stand_eye.xz);
	float fade = (1.0 - smoothstep(0.72 * radius, radius, away)) * known * even * plantable;
	float keep = h.z < want ? 1.0 : 0.0;
	float scale = mix(size.x, size.y, pow(h.w, size_bias)) * keep * smoothstep(0.0, 0.8, fade);

	float turn = 6.2832 * k.x;
	vec3 up = normalize(mix(vec3(0.0, 1.0, 0.0), slope, align));
	vec3 right = normalize(cross(up, vec3(sin(turn), 0.0, cos(turn))));
	vec3 ahead = cross(right, up);
	local.xz *= 1.0 + shape.x * (k.y - 0.5);
	local.y *= 1.0 + shape.y * (k.z - 0.5);
	local.x *= 1.0 + shape.x * (k.w - 0.5);
	vec3 offset = (right * local.x + up * local.y + ahead * local.z) * scale;
	vec3 world = vec3(root.x, ground, root.y) + offset - up * (sink * scale);

	if (sway > 0.0) {
		float gust = sin(seconds * 1.36 + dot(root, vec2(0.24, 0.39)));
		float own = sin(seconds * 3.7 + dot(root, vec2(1.14, 0.66)) + 6.2832 * CUSTOM0.z);
		float tip = CUSTOM0.y * CUSTOM0.y * (1.0 + storm * 2.61) * scale;
		world.x += tip * sway * (gust + 0.35 * own);
		world.z += tip * sway * (0.67 * gust - 0.2 * own);
	}
	VERTEX = world;
	vec3 face = normalize(right * NORMAL.x + up * NORMAL.y + ahead * NORMAL.z);
	NORMAL = normalize(mix(face, slope, ground_normal));
	lit_normal = (VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	crown = CUSTOM0.w;
	tint = mix(tone_a, tone_b, k.y) * COLOR.rgb * mix(tone_rise.x, tone_rise.y, CUSTOM0.w);
	// Low things take the ground's own share of sky and sun. Taller ones
	// rise out of the shade at their foot.
	float lift = clamp(offset.y / max(env.z, 0.4), 0.0, 1.0);
	light = vec2(mix(env.x, 1.0, lift * lift), mix(env.y, 1.0, lift));
	light.x *= mix(0.78, 1.0, CUSTOM0.x);
	UV += map_shift * k.zw;
}

void fragment() {
	vec4 texel = texture(map, UV);
	ALBEDO = pow(texel.rgb, vec3(leaf_power)) * clamp(tint, vec3(0.0), vec3(4.0));
	ALPHA = texel.a;
	ALPHA_SCISSOR_THRESHOLD = cutoff;
	NORMAL = normalize(lit_normal);
	BACKLIGHT = ALBEDO * backlight;
	ROUGHNESS = 0.94;
	// What the corners of a sliver bring may lie far beyond them.
	vec2 cover = anka_field_occlusion(clamp(light.x, 0.0, 1.0), clamp(light.y, 0.0, 1.0));
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
}
