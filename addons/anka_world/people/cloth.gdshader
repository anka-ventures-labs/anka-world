shader_type spatial;
render_mode cull_disabled;
// Woven cloth cut by drape.gd. UV is metres of cloth, UV2.x the distance to
// the nearest edge, so the hem and its stitching keep their real size.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "res://addons/anka_world/environment/bounce.gdshaderinc"

uniform vec4 color : source_color = vec4(0.2, 0.3, 0.25, 1.0);
uniform float hem = 0.012;
// Threads per metre. Heavy cotton twill has about two thousand.
uniform float thread = 1900.0;

varying vec3 anka_place;

void vertex() {
	anka_place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float anka_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec4 v = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7)), dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7)))) * 43758.5453);
	return mix(mix(v.x, v.y, f.x), mix(v.z, v.w, f.x), f.y);
}

// Height of the cloth in metres: soft creases and the turned, stitched hem.
float anka_relief(vec2 at, float edge) {
	float crease = anka_noise(at * vec2(19.0, 7.0)) * 0.0022 + anka_noise(at * vec2(47.0, 21.0) + 9.0) * 0.0007;
	float fold = smoothstep(hem + 0.0012, hem - 0.0012, edge) * 0.0009;
	float line = smoothstep(0.0012, 0.0, abs(edge - hem + 0.002)) * 0.0005;
	return crease * smoothstep(0.0, 0.03, edge) + fold - line;
}

void fragment() {
	float edge = UV2.x;
	vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	// Relief from the height itself, so it needs no tangents.
	vec3 px = dFdx(VERTEX);
	vec3 py = dFdy(VERTEX);
	float hh = anka_relief(UV, edge);
	vec3 rx = cross(py, n);
	vec3 ry = cross(n, px);
	float det = dot(px, rx);
	vec3 slope = sign(det) * (dFdx(hh) * rx + dFdy(hh) * ry);
	NORMAL = normalize(abs(det) * n - slope);

	float footprint = max(length(dFdx(UV)), length(dFdy(UV))) * thread;
	float twill = sin((UV.x + UV.y) * thread * TAU * 0.5) * (1.0 - smoothstep(0.25, 0.7, footprint));
	float wear = anka_noise(UV * 31.0) * 0.5 + anka_noise(UV * 90.0) * 0.5;
	float seam = smoothstep(0.0016, 0.0, abs(edge - hem + 0.002)) * step(0.35, fract((UV.x + UV.y) * 260.0));
	ALBEDO = color.rgb * (0.9 + 0.16 * wear + 0.1 * twill) * (1.0 + 0.35 * seam);
	ALBEDO *= 0.86 + 0.14 * smoothstep(0.0, 0.004, edge);
	ROUGHNESS = 0.86;
	SPECULAR = 0.35;

	vec3 out_normal = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
	vec2 light = anka_field_surface(anka_place, out_normal);
	vec2 cover = anka_field_occlusion(light.x, light.y);
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
	AnkaBounce near = anka_bounce_at(anka_place, out_normal);
	IRRADIANCE = vec4(anka_bounce_light(near, out_normal), near.weight);
	RADIANCE = vec4(anka_bounce_light(near, reflect(-(INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, out_normal)), near.weight);
	AO = mix(AO, 1.0, near.weight);
}
