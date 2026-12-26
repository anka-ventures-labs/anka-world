shader_type spatial;
// A whole car in one surface, for traffic some way off: every finish is a few numbers at its corners. See distant.gd.
render_mode cull_disabled;
varying flat vec4 look;     // rough, metal, what it is, flake
varying flat vec3 coat;
varying flat float lamps;

// Mesh colours are stored as sRGB bytes. Instance paints and secondary
// colours arrive in linear space. Match source_color on a whole vehicle.
vec3 paint_space(vec3 linear) {
	if (!OUTPUT_IS_SRGB) return linear;
	return mix(12.92 * linear, 1.055 * pow(max(linear, vec3(0.)), vec3(1. / 2.4)) - .055, step(.0031308, linear));
}

void vertex() {
	look = CUSTOM0;
	// INSTANCE_CUSTOM: the paint, and which lamps are lit: 1 lights, 2 brakes, 4 left, 8 right, 16 low beam.
	coat = paint_space(INSTANCE_CUSTOM.rgb);
	lamps = INSTANCE_CUSTOM.a;
}

void fragment() {
	int kind = int(look.z * 255. + .5), lit = int(lamps + .5);
	vec3 own = OUTPUT_IS_SRGB ? COLOR.rgb : pow(COLOR.rgb, vec3(2.2));
	float open = COLOR.a;
	ALBEDO = kind == 1 ? coat : own;
	ROUGHNESS = look.x;
	METALLIC = look.y;
	SPECULAR = .5 * open;
	AO = open;
	if (kind == 1 || kind == 10) {
		CLEARCOAT = 1.;
		CLEARCOAT_ROUGHNESS = .05;
	} else if (kind == 2) {
		// Dark glass. What is inside is not seen from here.
		ALBEDO = vec3(.012, .014, .015);
		ROUGHNESS = .05;
		METALLIC = 0.;
		SPECULAR = .8;
	} else if (kind >= 3) {
		bool on = (lit & 1) != 0, slow = (lit & 2) != 0;
		vec3 glow = vec3(0.);
		// As bright as lights.gd has them on a whole car.
		if ((kind == 3 || kind == 12 || kind == 13) && on) glow = vec3(.92, .96, 1.) * 2.2;
		if (kind == 8 && (lit & 16) != 0) glow = vec3(.92, .96, 1.) * 5.;
		if (kind == 4 || kind == 14 || kind == 15) glow = vec3(1., .02, .01) * (slow ? 2.4 : on ? .8 : 0.);
		if (kind == 5 || kind == 6 || (kind >= 12 && kind <= 15)) {
			// A lamp at the front is white and one at the back is red until it blinks.
			bool left = kind == 5 || kind == 12 || kind == 14;
			if ((lit & (left ? 4 : 8)) != 0) glow = vec3(1., .1, .002) * 3.;
		}
		if (kind == 7) glow = slow ? vec3(1., .02, .01) * 2.6 : vec3(0.);
		EMISSION = glow;
	}
	if (!FRONT_FACING) NORMAL = -NORMAL;
}
