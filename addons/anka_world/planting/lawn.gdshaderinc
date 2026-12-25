// Mown grass at the eye's feet. A fixed grid of tufts travels with the eye. Each stands for whatever the whole-number cell
// under it holds, so a cell keeps its tuft whenever the eye comes back. lawn.gd fills in the numbers.
#include "sway.gdshaderinc"
#include "../environment/field.gdshaderinc"

// Red: metres into the lawn over 2.55. Green: whether it lies raised by `ground`. Blue: whether it is
// weeds and long grass. And what the picture covers: corner and size.
uniform sampler2D lawn : filter_linear, repeat_disable;
uniform vec4 town;
uniform float spacing = 0.14;
uniform float radius = 13.0;
uniform vec2 tall = vec2(0.03, 0.065);
uniform float ground = 0.125;
uniform vec3 low : source_color = vec3(0.2, 0.28, 0.1);
uniform vec3 high : source_color = vec3(0.42, 0.5, 0.2);
varying vec3 colour;
// Sky that a blade sees between the others, and over the street.
varying float sees;
#ifdef PICTURED
// Strips of scanned turf, tools/planting/turf.py: how many across and down, metres of one, and the mean colour of each row: green, half dry, dry, broad-leaved weeds.
uniform sampler2D turf : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 strip = vec4(4.0, 4.0, 0.26, 0.1);
uniform vec3 means[4] : source_color;
// How much of the lawn is worn: thin, dry and low in patches some metres wide. 0 for a green like carpet.
uniform float worn = 0.35;
varying vec2 place;
varying flat vec3 mean;
#endif

void vertex() {
	vec3 slot = MODEL_MATRIX[3].xyz;
	vec3 blade = VERTEX - slot;
	ivec2 cell = ivec2(floor(eye.xz / spacing)) + ivec2(round(slot.xz));
	vec4 h = anka_cell_hash(cell, 101u);
	vec4 k = anka_cell_hash(cell, 102u);
	vec2 root = (vec2(cell) + h.xy) * spacing;
	vec4 told = texture(lawn, (root - town.xy) / town.zw);
	float into = told.r * 2.55;
	float away = distance(root, eye.xz);
	float there = step(0.3, into) * (1.0 - smoothstep(0.55 * radius, radius, away + h.z * 2.0));
	float weeds = step(0.5, told.b);
	float drift = anka_patch(root, 2.3, 7u);
	// Weeds stand in clumps with bare ground between them.
	there *= mix(1.0, step(h.y, smoothstep(0.35, 0.7, drift + 0.25 * (k.w - 0.5))), weeds);
	float size = mix(tall.x, tall.y, h.w) * there * mix(0.75, 1.3, drift) * mix(1.0, 1.6 + 3.2 * h.w * h.w, weeds);
#ifdef PICTURED
	// Feet wear it out in patches, and shorter where it is dry.
	float dry = clamp((anka_patch(root, 3.1, 33u) + 0.5 * anka_patch(root, 0.9, 34u) - 1.05 + 0.6 * worn) * 1.8 + 0.7 * (k.y - 0.5) + 0.35 * weeds, 0.0, 1.0);
	there *= step(0.55 * dry, h.x);
	float row = dry > 0.62 ? 2.0 : dry > 0.25 ? 1.0 : 0.0;
	if (k.w > mix(0.994, 0.93, weeds)) row = 3.0;
	mean = means[int(row)];
	// Half a strip on each card: a whole one lies on the ground like a worm.
	place = (vec2(floor(k.z * 2.0 * strip.x) * 0.5, row) + clamp(UV * vec2(0.5, 1.0), 0.004, 0.996)) / strip.xy;
	size *= mix(1.0, 0.7, dry);
	blade = vec3(blade.x * strip.z * mix(0.45, 0.65, h.w), blade.y, blade.z * strip.z * mix(0.45, 0.65, h.w)) / vec3(spacing * 1.5, 1.0, spacing * 1.5);
	size *= strip.w / 0.07;
#endif
	float a = 6.2832 * k.x;
	blade.xz = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * blade.xz;
	vec3 at = vec3(root.x, told.g > 0.5 ? ground : 0.0, root.y) + blade * vec3(spacing * 1.5, size, spacing * 1.5) * step(0.001, there);
	float gust = sin(anka_cloud_clock * 2.1 + dot(root, vec2(0.7, 0.4)));
	at.x += blade.y * blade.y * size * 0.25 * gust;
	VERTEX = at;
	sees = mix(0.4, 1.0, clamp(blade.y, 0.0, 1.0)) * anka_field(at).x;
	// Lit as the lawn it stands in.
	NORMAL = normalize(vec3(blade.x * 0.5, 1.0, blade.z * 0.5));
	colour = mix(low, high, clamp(blade.y * 0.75 + 0.35 * (k.y - 0.5) + 0.25 * (anka_patch(root, 7.0, 21u) - 0.5), 0.0, 1.0));
#ifdef PICTURED
	colour = mix(low, high, clamp(0.45 + 0.4 * (k.y - 0.5) + 0.5 * (anka_patch(root, 7.0, 21u) - 0.5), 0.0, 1.0));
	colour = mix(colour, vec3(0.20, 0.16, 0.07), row == 2.0 ? 0.65 : row == 1.0 ? 0.25 : 0.0);
#else
	// Here and there a dry blade, and many among weeds.
	colour = mix(colour, vec3(0.32, 0.26, 0.12), step(mix(0.965, 0.5, weeds), k.z) * 0.6);
#endif
}

void fragment() {
#ifdef PICTURED
	vec4 got = texture(turf, place);
	// The picture gives the blade, the place its green.
	// Its tips are lighter than its mean and hide the dark between them from any eye but one that looks down.
	vec3 green = colour * 0.72 * got.rgb / max(mean, vec3(0.01));
	ALPHA = clamp(got.a * (1.0 + 0.25 * max(textureQueryLod(turf, place).x, 0.0)), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.4;
#else
	vec3 green = colour;
#endif
	ALBEDO = green;
	NORMAL = normalize((FRONT_FACING ? NORMAL : -NORMAL) + vec3(0.0, 1e-4, 1e-4));
	BACKLIGHT = green * vec3(0.4, 0.45, 0.1);
	ROUGHNESS = 0.9;
	AO = sees;
}
