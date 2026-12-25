shader_type spatial;
render_mode cull_disabled, world_vertex_coords, diffuse_lambert, shadows_disabled, depth_draw_never;
#include "../lighting/air.gdshaderinc"
// Where falling water lands: a white boil in the middle, rings that run outwards and lose their foam, and the thin sheet that runs off. fall.gd builds it.

uniform float clock = 0.0;
uniform float salt = 0.0;
// Metres to the edge of the ring, and metres a second at which it spreads.
uniform float pool = 2.0;
uniform float pace = 0.9;
varying vec3 at;

float dice(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p)) + 32768);
	uint h = q.x * 1597334677u ^ q.y * 3812015801u;
	h = (h ^ (h >> 15u)) * 2246822519u;
	return float((h ^ (h >> 13u)) & 65535u) / 65535.0;
}

float cloud(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y);
}

// UV: metres from the foot, east and south, in the ring. UV2.x: 1 in the ring. In what runs off UV is metres along and across from -1 to 1, and UV2.y how much of it is left.
void vertex() { at = VERTEX; }

void fragment() {
	float foam;
	float wet;
	if (UV2.x > 0.5) {
		float far = length(UV) / pool;
		// One wave after another, a foot and a half apart, each with a ragged front of foam that tears into beads as it goes out.
		vec2 out_ = UV - normalize(UV + 1e-4) * clock * pace;
		float ragged = cloud(UV * 2.1 + salt) * 0.5 + cloud(UV * 5.3 - salt) * 0.3;
		// Two trains that cross, since a splash is not a stone in a pond.
		float ring = fract((length(UV) + ragged * 0.45 - clock * pace) / 0.34);
		float other = fract((length(UV + vec2(0.11, -0.07)) + ragged * -0.38 - clock * pace * 0.86) / 0.47);
		float beads = cloud(out_ * 17.0) * 0.45 + cloud(out_ * 37.0 + 5.0) * 0.55;
		float front = max(ring * ring * ring * (1.0 - smoothstep(0.88, 1.0, ring)), 0.8 * other * other * other * (1.0 - smoothstep(0.86, 1.0, other)));
		float lace = front * smoothstep(0.25, 0.75, beads) * 1.5 + 0.22 * smoothstep(0.55, 0.8, beads);
		float boil = exp(-far * far * 16.0) * (0.45 + 1.1 * (cloud(UV * 9.0 + clock * 7.0) * 0.5 + cloud(UV * 21.0 - clock * 9.0) * 0.5));
		float edge = smoothstep(0.7, 1.0, far + ragged * 0.3 - 0.1);
		foam = clamp(boil + lace * (1.0 - 0.55 * far), 0.0, 1.0) * (1.0 - edge);
		wet = 1.0 - edge;
	} else {
		float edge = abs(UV.y) + (cloud(vec2(UV.x * 0.8, UV.y * 1.5 + salt)) - 0.5) * 0.6 * (1.0 - UV.y * UV.y);
		wet = (1.0 - smoothstep(0.25, 0.95, edge)) * UV2.y;
		// Threads of foam that lie along the way it runs.
		float threads = cloud(vec2(UV.x * 3.5 - clock * 2.2, UV.y * 23.0)) * 0.5 + cloud(vec2(UV.x * 11.0 - clock * 7.0, UV.y * 47.0)) * 0.5;
		foam = smoothstep(0.55, 1.0, threads) * 0.3 * wet * wet;
	}
	// Wet sand and rock are darker, and mirror the sky.
	ALBEDO = mix(vec3(0.05, 0.05, 0.045), vec3(0.8, 0.84, 0.85), foam);
	ALPHA = clamp(max(foam, wet * 0.42), 0.0, 1.0);
	ROUGHNESS = mix(0.08, 0.9, foam);
	SPECULAR = 0.35;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(0.0, 1.0, 0.0) + vec3(cloud(at.xz * 6.0 + clock) - 0.5, 0.0, cloud(at.zx * 6.0 - clock) - 0.5) * 0.12), 0.0)).xyz);
	FOG = anka_air(at, CAMERA_POSITION_WORLD);
}
