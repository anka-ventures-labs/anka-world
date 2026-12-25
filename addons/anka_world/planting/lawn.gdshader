shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert, specular_disabled;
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
	// Here and there a dry blade, and many among weeds.
	colour = mix(colour, vec3(0.32, 0.26, 0.12), step(mix(0.965, 0.5, weeds), k.z) * 0.6);
}

void fragment() {
	ALBEDO = colour;
	NORMAL = normalize((FRONT_FACING ? NORMAL : -NORMAL) + vec3(0.0, 1e-4, 1e-4));
	BACKLIGHT = colour * vec3(0.4, 0.45, 0.1);
	ROUGHNESS = 0.9;
	AO = sees;
}
