shader_type spatial;
render_mode cull_disabled, diffuse_lambert, world_vertex_coords;
// One layer of what the sea leaves on a beach: wrack, its broken pieces,
// pebbles, shells, driftwood. strand.gd draws a fixed grid of instances
// that travels with the eye. An instance carries only its place in that
// grid. Everything else is worked out here from the whole-number cell it
// stands for, so a cell holds the same thing each time the eye returns and
// nothing is stored or rebuilt as the eye moves.
//
// The sea sorts what it leaves by height: each tide lays a line where its
// last waves stopped. A layer therefore lives in a band of height above a
// datum, the band wanders a little along the shore, and long things lie
// along the contour the water left them on. Ground height comes from the
// near level of the environment field.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "res://addons/anka_world/vegetation/vegetation.gdshaderinc"
// For anka_sand_patch: a ground shader that draws the tide line with the
// same function and the same two numbers puts its line under this layer.
#include "sand.gdshaderinc"

uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
// Alpha below this is cut away. Zero for a solid mesh.
uniform float cutoff = 0.0;
// Each instance samples the map from its own corner of it.
uniform float map_shift = 0.0;
// Cell side and reach of the layer, metres, and a salt for its hashes.
uniform float spacing = 1.0;
uniform float radius = 20.0;
uniform int salt = 1;
// World height of the still water the bands are measured from.
uniform float datum = 0.0;
// Middle of the band above the datum and half its width, metres of height.
uniform vec2 band = vec2(1.0, 0.2);
// Metres of height the band's middle wanders by along the shore, and the
// distance over which it does.
uniform vec2 wander = vec2(0.1, 9.0);
// Share of cells in the band that hold something.
uniform float density = 0.5;
// Patches this many metres across, and how empty the gaps between are.
uniform float patch_scale = 6.0;
uniform float patchiness = 0.6;
// Nothing lies where the ground is closed in beneath something: under a
// deck, a rock, a hull. Least share of sky a place needs.
uniform float sky_least = 0.35;
// Least and greatest size in metres per mesh unit, and a power above one
// for many small and few large.
uniform vec2 size = vec2(0.1, 0.3);
uniform float size_bias = 2.0;
// How much each instance is stretched across and squashed in height.
uniform vec2 shape = vec2(0.0, 0.0);
// Share of its size set into the sand, and how far it tips with the slope.
uniform float sink = 0.1;
uniform float align = 1.0;
// How strongly its long axis (mesh x) lies along the contour, 0 to 1.
uniform float comb = 0.0;
// Two linear multipliers an instance lies between.
uniform vec3 tone_a = vec3(1.0);
uniform vec3 tone_b = vec3(1.0);
// Below this height above the datum a thing is still wet from the last
// tide, and over this many metres of height it dries.
uniform vec2 wet_line = vec2(-10.0, 0.1);
// Multiplier and roughness when wet, roughness when dry, and how much
// light passes through a thin part (a kelp blade against the sun).
uniform vec3 wet_tone = vec3(0.6);
uniform vec2 rough = vec2(0.9, 0.35);
uniform vec3 backlight = vec3(0.0);
// Rain wets everything.
uniform float rain = 0.0;
uniform float sway = 0.0;
uniform float seconds = 0.0;
uniform float storm = 0.0;

varying vec3 tint;
varying vec3 lit_normal;
varying vec2 light;
varying float wet;

float ground_height(vec2 at) {
	vec2 uv = (at - anka_field_near_frame.xy) * anka_field_near_frame.z + 0.5;
	return textureLod(anka_field_near, uv, 0.0).w + anka_field_near_frame.w;
}

void vertex() {
	vec3 slot = MODEL_MATRIX[3].xyz;
	vec3 local = VERTEX - slot;
	ivec2 cell = ivec2(floor(anka_stand_eye.xz / spacing)) + ivec2(round(slot.xz));
	vec4 h = anka_cell_hash(cell, uint(salt));
	vec2 root = (vec2(cell) + 0.15 + 0.7 * h.xy) * spacing;

	// The field's near level knows the ground here, or nothing is drawn.
	vec2 fuv = (root - anka_field_near_frame.xy) * anka_field_near_frame.z + 0.5;
	vec2 edge = abs(fuv - 0.5);
	float known = anka_field_near_frame.z > 0.0 ? 1.0 - smoothstep(0.4, 0.45, max(edge.x, edge.y)) : 0.0;
	vec4 env = textureLod(anka_field_near, fuv, 0.0);
	float ground = env.w + anka_field_near_frame.w;

	// The band this layer was left in, wandering as each wave's reach did.
	float rise = ground - datum;
	float middle = band.x + wander.x * (2.0 * anka_sand_patch(root, wander.y) - 1.0);
	float inside = 1.0 - smoothstep(0.55 * band.y, band.y, abs(rise - middle));
	float clump = smoothstep(0.5 - 0.3 * patchiness, 0.5 + 0.3 * patchiness, anka_patch(root, patch_scale, uint(salt)));
	float want = density * mix(1.0, clump, patchiness) * inside;
	float away = distance(root, anka_stand_eye.xz);
	float keep = h.z < want && away < radius ? known : 0.0;
	// Most slots hold nothing: the band is a strip and the grid is a disc.
	// Those end here, as a point the rasteriser throws away.
	VERTEX = vec3(root.x, ground - 4.0, root.y);
	tint = vec3(0.0);
	lit_normal = vec3(0.0, 1.0, 0.0);
	light = vec2(1.0);
	wet = 0.0;
	if (keep > 0.0) {
		vec4 k = anka_cell_hash(cell, uint(salt) + 977u);
		float step_x = ground_height(root + vec2(0.4, 0.0)) - ground;
		float step_z = ground_height(root + vec2(0.0, 0.4)) - ground;
		// A step, a wall foot or a rock face is no place to lie.
		float even = 1.0 - smoothstep(0.3, 0.42, max(abs(step_x), abs(step_z)));
		vec3 slope = normalize(vec3(-step_x, 0.4, -step_z));
		float open = smoothstep(sky_least, sky_least + 0.15, env.x);
		float fade = (1.0 - smoothstep(0.72 * radius, radius, away)) * keep * even * open;
		float scale = mix(size.x, size.y, pow(h.w, size_bias)) * smoothstep(0.0, 0.8, fade);

		// Water lays long things along the line it stopped at.
		float fall = length(vec2(step_x, step_z));
		vec2 contour = fall > 0.004 ? vec2(-step_z, step_x) / fall : vec2(1.0, 0.0);
		float turn = 6.2832 * k.x;
		vec2 loose = vec2(sin(turn), cos(turn));
		vec2 heading = normalize(mix(loose, contour * (k.x < 0.5 ? 1.0 : -1.0) + 0.35 * (k.zw - 0.5), comb * smoothstep(0.004, 0.03, fall)) + vec2(1.0e-4, 0.0));
		vec3 up = normalize(mix(vec3(0.0, 1.0, 0.0), slope, align));
		vec3 right = normalize(vec3(heading.x, 0.0, heading.y) - up * dot(vec3(heading.x, 0.0, heading.y), up));
		vec3 ahead = cross(right, up);
		local.xz *= 1.0 + shape.x * (k.y - 0.5);
		local.y *= 1.0 + shape.y * (k.z - 0.5);
		local.x *= 1.0 + shape.x * (k.w - 0.5);
		vec3 offset = (right * local.x + up * local.y + ahead * local.z) * scale;
		vec3 world = vec3(root.x, ground, root.y) + offset - up * (sink * scale);

		if (sway > 0.0) {
			// Only the loose ends lift: CUSTOM0.y is how far a vertex may travel.
			float gust = sin(seconds * 1.36 + dot(root, vec2(0.24, 0.39)));
			float own = sin(seconds * 3.7 + dot(root, vec2(1.14, 0.66)) + 6.2832 * CUSTOM0.z);
			float tip = CUSTOM0.y * (1.0 + storm * 2.2) * scale;
			world.y += tip * sway * max(0.0, 0.5 * gust + 0.5 * own);
			world.xz += tip * sway * 0.4 * vec2(gust, own);
		}
		VERTEX = world;
		NORMAL = normalize(right * NORMAL.x + up * NORMAL.y + ahead * NORMAL.z);
		lit_normal = (VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
		wet = max(rain, 1.0 - smoothstep(wet_line.x, wet_line.x + wet_line.y, rise));
		tint = mix(tone_a, tone_b, k.y) * COLOR.rgb * mix(vec3(1.0), wet_tone, wet);
		// Low things take the ground's own share of sky and sun, less where
		// they lie under their own heap.
		light = vec2(env.x * mix(0.62, 1.0, CUSTOM0.x), env.y);
		UV += map_shift * k.zw;
	}
}

void fragment() {
	vec4 texel = texture(map, UV);
	ALBEDO = texel.rgb * tint;
	// A strand thinner than a pixel would vanish from a smaller copy of
	// the picture. Further off it counts for more, so a heap stays a heap.
	ALPHA = texel.a * (1.0 + 1.2 * smoothstep(5.0, 30.0, -VERTEX.z));
	ALPHA_SCISSOR_THRESHOLD = cutoff;
	NORMAL = normalize(lit_normal) * (FRONT_FACING ? 1.0 : -1.0);
	BACKLIGHT = ALBEDO * backlight;
	ROUGHNESS = mix(rough.x, rough.y, wet);
	SPECULAR = mix(0.12, 0.25, wet);
	vec2 cover = anka_field_occlusion(light.x, light.y);
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
}
