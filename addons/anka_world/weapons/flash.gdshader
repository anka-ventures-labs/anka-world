shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
// Burning gas at a muzzle: white and hot at the middle, orange where it thins out, torn by noise. Two shapes share it:
// a tongue ahead of the muzzle (`round` 0, UV.y runs forward) and the ball seen from in front or behind (`round` 1).

uniform float power = 0.0;
uniform float shot = 0.0; // another number for each shot
uniform float round_shape : hint_range(0.0, 1.0) = 0.0;

float grain(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float cloud(vec2 p) {
	float sum = 0.0;
	float part = 0.55;
	for (int i = 0; i < 4; i++) {
		vec2 c = floor(p);
		vec2 f = smoothstep(0.0, 1.0, fract(p));
		sum += part * mix(mix(grain(c), grain(c + vec2(1, 0)), f.x), mix(grain(c + vec2(0, 1)), grain(c + vec2(1, 1)), f.x), f.y);
		p = p * 2.13 + 7.7;
		part *= 0.5;
	}
	return sum;
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	float torn = cloud(vec2(UV.x * 5.0, UV.y * 4.0) + shot * 13.7);
	float along = UV.y;
	float body = 1.0 - abs(at.x) / max(0.75 * sqrt(along) * (1.0 - along * 0.75), 0.02);
	float turn = atan(at.y, at.x);
	float ray = 0.45 + 0.55 * cloud(vec2(turn * 1.6 + shot * 3.1, shot));
	float ball = 1.0 - length(at) / ray;
	float heat = clamp(mix(body * smoothstep(1.0, 0.35, along), ball, round_shape), 0.0, 1.0);
	heat = clamp(heat * (0.35 + 1.5 * torn) - 0.12, 0.0, 1.0);
	ALBEDO = mix(vec3(1.0, 0.32, 0.06), vec3(1.0, 0.86, 0.62), smoothstep(0.15, 0.7, heat)) * heat * heat * power;
}
