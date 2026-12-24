shader_type canvas_item;
render_mode unshaded;
// See scope.gd. Everything is worked out in heights of half a screen, so it is round in any window.

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform vec2 screen_size = vec2(1920.0, 1080.0);
uniform float tangent = 0.1; // of half the field, upright
uniform float shown = 1.0;
uniform vec2 eye = vec2(0.0); // where the eye is beside the middle, in radii of the bright disc behind the glass
uniform float close_in = 0.0; // the ring of shadow when it is too near or too far
uniform float blur = 0.0;
uniform float mirage = 0.0;
uniform vec4 ink : source_color = vec4(0.0, 0.0, 0.0, 0.92);
uniform vec4 lamp : source_color = vec4(0.9, 0.03, 0.02, 0.0); // alpha lights the middle of the cross

const float EDGE = 0.93; // radius of the eyepiece

float stroke(float d, float wide, float pixel) {
	return 1.0 - smoothstep(wide * 0.5 - pixel * 0.5, wide * 0.5 + pixel * 0.5, abs(d));
}

// Marks along one axis: `a` along, `b` across, both in mil.
float marks(float a, float b, float px) {
	float close = clamp(0.35 / max(px * 9.0, 0.001), 0.0, 1.0); // strokes go when they would run into each other
	float n = round(a);
	float five = step(abs(mod(n + 0.5, 5.0) - 0.5), 0.01);
	float line = stroke(a - n, px * 1.4, px) * step(0.5, abs(n)) * step(abs(n), 10.5);
	line *= step(abs(b), mix(0.16, 0.32, five) + px * 1.5) * max(close, five);
	return line;
}

void fragment() {
	vec2 p = (UV - 0.5) * screen_size / (screen_size.y * 0.5);
	float r = length(p);
	vec2 uv = SCREEN_UV;
	vec2 half_screen = vec2(screen_size.y / screen_size.x, 1.0) * 0.5;
	// The glass bends a little towards its edge, and the air shimmers.
	float rim = smoothstep(0.55, EDGE, r);
	uv += p * half_screen * rim * rim * 0.02 * vec2(1.0, 1.0);
	vec2 wave = vec2(sin(p.y * 38.0 + TIME * 5.0) + sin(p.x * 23.0 - TIME * 7.0 + p.y * 17.0), sin(p.x * 31.0 + TIME * 4.0) + sin(p.y * 47.0 - TIME * 9.0));
	uv += wave * mirage / max(tangent, 0.001) * half_screen * 0.1;
	vec3 seen;
	vec2 split = p * half_screen * rim * 0.006;
	seen.r = textureLod(screen, uv + split, 0.0).r;
	seen.g = textureLod(screen, uv, 0.0).g;
	seen.b = textureLod(screen, uv - split, 0.0).b;
	if (blur > 0.01) {
		vec3 sum = seen;
		for (int i = 1; i <= 6; i++) {
			float k = (float(i) - 3.5) * 0.012 * blur;
			sum += textureLod(screen, uv + vec2(k * 0.35, k) * half_screen * 2.0, 0.0).rgb;
		}
		seen = sum / 7.0;
	}
	// The cross stays with the tube, in the middle.
	vec2 mil = p * tangent * 1000.0;
	float px = tangent * 1000.0 * 2.0 / screen_size.y;
	float gap = max(0.22, px * 5.0);
	float cross = stroke(mil.y, px * 1.3, px) * step(gap, abs(mil.x)) + stroke(mil.x, px * 1.3, px) * step(gap, abs(mil.y));
	cross = max(cross, max(marks(mil.x, mil.y, px), marks(mil.y, mil.x, px)));
	// Heavy posts far out, and none above: the target stays free.
	float heavy = tangent * 1000.0 * 0.62;
	cross = max(cross, stroke(mil.y, heavy * 0.022, px) * step(heavy, abs(mil.x)));
	cross = max(cross, stroke(mil.x, heavy * 0.022, px) * step(heavy, mil.y));
	float dot = 1.0 - smoothstep(px * 1.2, px * 2.0, length(mil));
	cross = max(cross, dot);
	seen = mix(seen, ink.rgb, min(cross, 1.0) * ink.a);
	seen = mix(seen, lamp.rgb, dot * lamp.a);
	// What the eye gets: the eyepiece, and the disc of light that has moved away from the eye.
	float open = mix(0.25, 1.0, shown) * EDGE;
	float glass = 1.0 - smoothstep(open - 0.006, open + 0.006, r);
	float moved = length(p + eye * 0.9);
	float reach = EDGE * (1.3 - close_in);
	float light = 1.0 - smoothstep(reach - 0.22, reach + 0.02, moved);
	light *= 1.0 - 0.18 * smoothstep(EDGE * 0.82, EDGE, r);
	seen *= glass * light;
	COLOR = vec4(seen, max(shown, glass * shown));
}
