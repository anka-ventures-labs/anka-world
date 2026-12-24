shader_type canvas_item;
render_mode unshaded, blend_disabled;
// One-off bake of measured relief: a height picture that repeats, made by
// tools/measuring/relief.py from a scan. Drawn once by sand_relief.gd.
// Channels as sand_tread.gdshader. With `crest` above zero alpha is one on
// crests and zero in troughs, as sand_ripple.gdshader has it.
uniform sampler2D heights : filter_linear, repeat_enable;
uniform float tile = 20.0;
uniform float span = 0.16;
uniform float height_range = 0.16;
uniform float texel = 0.001;
// Metres of height that count as a crest.
uniform float crest = 0.0;

float surface(vec2 uv) {
	return (textureLod(heights, uv, 0.0).r - 0.5) * span;
}

// How much of the sky a point sees past the relief round it.
float seen(vec2 uv, float here) {
	float open = 0.0;
	for (int i = 0; i < 8; i++) {
		float a = (float(i) + 0.5) * TAU / 8.0;
		float climb = 0.0;
		for (int j = 0; j < 5; j++) {
			float reach = 0.025 * pow(1.8, float(j));
			climb = max(climb, (surface(uv + vec2(cos(a), sin(a)) * reach / tile) - here) / reach);
		}
		open += 1.0 / (1.0 + climb * climb);
	}
	return open / 8.0;
}

void fragment() {
	float here = surface(UV);
	float dx = (surface(UV + vec2(texel, 0.0)) - surface(UV - vec2(texel, 0.0))) / (2.0 * texel * tile);
	float dy = (surface(UV + vec2(0.0, texel)) - surface(UV - vec2(0.0, texel))) / (2.0 * texel * tile);
	float last = crest > 0.0 ? smoothstep(-crest, crest, here) : seen(UV, here);
	COLOR = clamp(vec4(0.5 + 0.5 * dx, 0.5 + 0.5 * dy, 0.5 + here / height_range, last), 0.0, 1.0);
}
