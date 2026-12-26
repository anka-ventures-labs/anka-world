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
// As the ground below has it: see anka_lawn_tint().
uniform vec4 tinge = vec4(0.0);
// The share of it from place to place, and what that map covers: laid.gdshader's `drifts`.
uniform sampler2D drifts : hint_default_white, filter_linear, repeat_disable;
uniform vec4 drifts_town = vec4(0.0, 0.0, 1.0, 1.0);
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
// How light the picture is let be beside the ground: one sees more of its tips than of the dark between them.
uniform float tips = 0.95;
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
	// Patches of some metres are worn: paler, shorter and thinner. Where the mower does not reach, at kerbs and walls, a few stand longer.
	float dry = clamp((anka_patch(root, 3.1, 33u) + 0.5 * anka_patch(root, 0.9, 34u) - 1.05 + 0.6 * worn) * 1.5 + 0.5 * (k.y - 0.5) + 0.35 * weeds, 0.0, 1.0);
	float row = dry > 0.72 ? 2.0 : dry > 0.35 ? 1.0 : 0.0;
	if (k.w > mix(0.9985, 0.93, weeds)) row = 3.0;
	mean = means[int(row)];
	// Half a strip on each card.
	place = (vec2(floor(k.z * 2.0 * strip.x) * 0.5, row) + clamp(UV * vec2(0.5, 1.0), 0.004, 0.996)) / strip.xy;
	float edge = 1.0 - smoothstep(0.3, 0.55, into);
	// It thins out into the ground, whose colour it has, over more than half of its reach.
	float left = 1.0 - smoothstep(0.35 * radius, radius, away);
	there = step(0.3, into) * step(h.z, left * 1.4) * step(0.5 * dry * dry, h.x) * mix(1.0, step(h.y, smoothstep(0.35, 0.7, drift + 0.25 * (k.w - 0.5))), weeds);
	size = strip.w * mix(0.75, 1.2, h.w) * mix(1.0, 0.65, dry) * (1.0 + edge * step(0.45, k.z) * 1.3) * mix(1.0, 1.3 + 1.6 * h.w * h.w, weeds) * mix(0.55, 1.0, left) * there;
#endif
	float a = 6.2832 * k.x;
#ifdef PICTURED
	// Each card leans over, for blades of a lawn do, and so covers the ground also from above.
	vec2 along = vec2(cos(a), sin(a)) * strip.z * mix(0.5, 0.75, h.w), aside = vec2(-sin(a), cos(a)) * mix(0.5, 1.2, k.y) * size;
	vec3 at = vec3(root.x, told.g > 0.5 ? ground : 0.0, root.y) + vec3(along.x * blade.x + aside.x * blade.y, size * blade.y, along.y * blade.x + aside.y * blade.y) * step(0.001, there);
#else
	blade.xz = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * blade.xz;
	vec3 at = vec3(root.x, told.g > 0.5 ? ground : 0.0, root.y) + blade * vec3(spacing * 1.5, size, spacing * 1.5) * step(0.001, there);
#endif
	float gust = sin(anka_cloud_clock * 2.1 + dot(root, vec2(0.7, 0.4)));
	at.x += blade.y * blade.y * size * 0.25 * gust;
	VERTEX = at;
	sees = mix(0.4, 1.0, clamp(blade.y, 0.0, 1.0)) * anka_field(at).x;
	// Lit as the lawn it stands in.
	NORMAL = normalize(vec3(blade.x * 0.5, 1.0, blade.z * 0.5));
	colour = mix(low, high, clamp(blade.y * 0.75 + 0.35 * (k.y - 0.5) + 0.25 * (anka_patch(root, 7.0, 21u) - 0.5), 0.0, 1.0));
#ifdef PICTURED
	// The ground's own mean, a little lighter and yellower where it is worn, and more alike the farther it is.
	colour = mix(low, high, 0.5) * (1.0 + left * (0.24 * (k.y - 0.5) + 0.3 * (anka_patch(root, 4.3, 21u) - 0.5)));
	colour = mix(colour, colour * vec3(1.5, 1.2, 1.1), dry * dry * left);
#else
	// Here and there a dry blade, and many among weeds.
	colour = mix(colour, vec3(0.32, 0.26, 0.12), step(mix(0.965, 0.5, weeds), k.z) * 0.6);
#endif
	colour *= anka_lawn_tint(root, tinge, textureLod(drifts, (root - drifts_town.xy) / drifts_town.zw, 0.0).r);
}

void fragment() {
#ifdef PICTURED
	vec4 got = texture(turf, place);
	// The picture gives the blade, the place its green.
	// Its tips are lighter than its mean and hide the dark between them from any eye but one that looks down.
	vec3 green = colour * tips * got.rgb / max(mean, vec3(0.01));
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
