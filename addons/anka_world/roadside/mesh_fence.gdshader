shader_type spatial;
render_mode cull_disabled, diffuse_lambert, depth_draw_never;
// Wire mesh or a net, metres in UV. Where the wires are thinner than a pixel, a veil stands for them.
uniform vec3 tone : source_color = vec3(0.1, 0.32, 0.2);
uniform float open = 0.05;
uniform float wire = 0.004;
uniform bool slanted = true;

void fragment() {
	vec2 p = slanted ? vec2(UV.x + UV.y, UV.x - UV.y) * 0.7071 : UV;
	vec2 d = abs(fract(p / open) - 0.5) * open;
	float near = open * 0.5 - max(d.x, d.y);
	float seen = length(fwidth(UV)) * 0.7;
	float cover = clamp((wire * 0.5 - near) / max(seen, 1e-5) + 0.5, 0.0, 1.0);
	float mean = 1.0 - pow(1.0 - wire / open, 2.0);
	cover = mix(cover, mean, smoothstep(0.15, 0.6, seen / open));
	ALPHA = cover;
	ALBEDO = tone;
	ROUGHNESS = 0.6;
}
