shader_type spatial;
// A whole car in one surface, for traffic some way off: every finish is a few numbers at its corners. See distant.gd.
render_mode cull_disabled;
varying flat vec4 look;     // rough, metal, what it is, and which of `others` it may take, from 1
varying flat vec3 coat;
varying flat float lamps;
varying flat vec4 other;
varying float tall;
// Four for each set of colours: linear, and w 0 as the file has it, 1 this colour, 2 the car's paint. Set 0 is always the file's.
uniform vec4 others[64];
// How rough the clear coat of a copy is. Its normals are right to a degree, but turn at each edge of its triangles, and a coat as sharp as a real one mirrors that as crumpled foil.
uniform float coat_rough = .35;

// Mesh colours are stored as sRGB bytes. Instance paints and secondary
// colours arrive in linear space. Match source_color on a whole vehicle.
vec3 paint_space(vec3 linear) {
	if (!OUTPUT_IS_SRGB) return linear;
	return mix(12.92 * linear, 1.055 * pow(max(linear, vec3(0.)), vec3(1. / 2.4)) - .055, step(.0031308, linear));
}

void vertex() {
	look = CUSTOM0;
	tall = VERTEX.y;
	// INSTANCE_CUSTOM: the paint, and which lamps are lit: 1 lights, 2 brakes, 4 left, 8 right, 16 low beam. From 32 on, the set of other colours.
	coat = paint_space(INSTANCE_CUSTOM.rgb);
	int said = int(INSTANCE_CUSTOM.a + .5), slot = int(look.w * 255. + .5);
	lamps = float(said % 32);
	other = slot > 0 ? others[said / 32 * 4 + slot - 1] : vec4(0.);
	if (other.w == 1.) other.rgb = paint_space(other.rgb);
}

void fragment() {
	int kind = int(look.z * 255. + .5), lit = int(lamps + .5);
	vec3 own = OUTPUT_IS_SRGB ? COLOR.rgb : pow(COLOR.rgb, vec3(2.2));
	float open = COLOR.a;
	ALBEDO = kind == 1 || other.w > 1.5 ? coat : other.w > .5 ? other.rgb : own;
	ROUGHNESS = look.x;
	METALLIC = look.y;
	SPECULAR = .5 * open;
	AO = open;
	if (kind == 1 || kind == 10) {
		CLEARCOAT = 1.;
		CLEARCOAT_ROUGHNESS = coat_rough;
	} else if (kind == 2) {
		// Dark glass. What is inside is not seen from here.
		ALBEDO = vec3(.012, .014, .015);
		ROUGHNESS = .05;
		METALLIC = 0.;
		SPECULAR = .8;
	} else if (kind == 11) {
		// A window of a bus, lit from within once its headlamps burn: light above, seats and people below.
		ALBEDO = vec3(.012, .014, .015);
		ROUGHNESS = .05;
		METALLIC = 0.;
		SPECULAR = .8;
		if ((lit & 16) != 0) EMISSION = vec3(.93, .97, 1.) * mix(.03, .13, smoothstep(1.1, 2.3, tall));
	} else if (kind >= 3) {
		bool on = (lit & 1) != 0, slow = (lit & 2) != 0;
		vec3 glow = vec3(0.);
		// As bright as lights.gd has them on a whole car.
		if ((kind == 3 || kind == 12 || kind == 13) && on) glow = vec3(.92, .96, 1.) * 2.2;
		if (kind == 8 && (lit & 16) != 0) glow = vec3(.92, .96, 1.) * 5.;
		if (kind == 4 || kind == 14 || kind == 15) glow = vec3(1., .02, .01) * (slow ? 2.4 : on ? .6 : 0.);
		if (kind >= 16 && kind <= 18 && on) glow = vec3(1., .02, .01) * .6;
		if (kind == 5 || kind == 6 || (kind >= 12 && kind <= 15) || kind == 17 || kind == 18) {
			// A lamp at the front is white and one at the back is red until it blinks.
			bool left = kind == 5 || kind == 12 || kind == 14 || kind == 17;
			if ((lit & (left ? 4 : 8)) != 0) glow = vec3(1., .1, .002) * 3.;
		}
		if (kind == 7) glow = slow ? vec3(1., .02, .01) * 2.6 : vec3(0.);
		EMISSION = glow;
	}
	if (!FRONT_FACING) NORMAL = -NORMAL;
}
