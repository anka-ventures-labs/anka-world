shader_type spatial;
// Number plates: up to nine signs of an alphabet, set in one or two rows. Everything about one plate is in its instance. See plates.gd.
uniform sampler2D letters : filter_linear_mipmap, repeat_disable;
varying flat vec4 code;
varying flat vec4 more;

void vertex() {
	code = INSTANCE_CUSTOM;
	more = COLOR;
}

// One sign, `at` from 0 to 1 across its box. 0 is nothing.
float sign_(int which, vec2 at, float lod) {
	if (which < 1 || at.x < 0. || at.x > 1. || at.y < 0. || at.y > 1.) return 0.;
	vec2 cell = vec2(float((which - 1) % 8), float((which - 1) / 8));
	return textureLod(letters, (cell + at) / vec2(8., 5.), lod).r;
}

void fragment() {
	int c[9];
	for (int i = 0; i < 4; i++) {
		int both = int(code[i] + .5);
		c[i * 2] = both / 40;
		c[i * 2 + 1] = both % 40;
	}
	int extra = int(more.a * 255. + .5);
	c[8] = extra % 40;
	int shape = extra / 40;                 // 0 one row, 1 two rows with three signs above, 2 two rows with four
	vec2 p = UV;
	vec2 fine = fwidth(UV) * vec2(500., 350.);
	float lod = clamp(log2(max(fine.x, fine.y)) - .6, 0., 5.);
	float ink = 0.;
	int top = shape == 2 ? 4 : 3;
	int all = shape == 2 ? 9 : 8;
	if (shape == 0) {
		// 30K-123.45
		float x = (p.x - .05) / .90 * 9.3;
		float y = (p.y - .14) / .72;
		for (int i = 0; i < 8; i++) {
			float from = float(i) + (i > 2 ? .85 : 0.) + (i > 5 ? .45 : 0.);
			ink = max(ink, sign_(c[i], vec2(x - from, y), lod));
		}
		if (abs(x - 3.42) < .24 && abs(y - .5) < .055) ink = 1.;
		if (length(vec2(x - 7.08, (y - .88) * 1.2)) < .11) ink = 1.;
	} else {
		bool above = p.y < .5;
		float y = above ? (p.y - .09) / .37 : (p.y - .53) / .38;
		if (above) {
			float wide = float(top) + .6;
			float x = (p.x - .5) * 6.2 + wide * .5;
			int two = 2;
			for (int i = 0; i < top; i++) ink = max(ink, sign_(c[i], vec2(x - float(i) - (i >= two ? .6 : 0.), y), lod));
			if (abs(x - 2.3) < .17 && abs(y - .5) < .055) ink = 1.;
		} else {
			float x = (p.x - .5) * 6.2 + 2.72;
			for (int i = top; i < all; i++) ink = max(ink, sign_(c[i], vec2(x - float(i - top) - (i - top > 2 ? .44 : 0.), y), lod));
			if (length(vec2(x - 3.21, (y - .9) * 1.2)) < .11) ink = 1.;
		}
	}
	// A pressed edge all round.
	vec2 edge = min(p, 1. - p) * vec2(shape == 0 ? 4.7 : shape == 1 ? 2. : 1.36, 1.);
	float line = 1. - smoothstep(.012, .03, abs(min(edge.x, edge.y) - .035));
	ink = max(ink, line * .85);
	ALBEDO = mix(more.rgb, vec3(.012), ink);
	ROUGHNESS = .45;
	SPECULAR = .4;
}
