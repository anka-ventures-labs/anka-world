shader_type spatial;
// A person from tools/people/seat.py: COLOR.r is the open sky, COLOR.g how far a corner goes with the head.
render_mode cull_disabled;
uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic;
// Where the neck starts, from between the eyes.
uniform vec3 neck;
// Where the hair cards start in the picture, from the left.
uniform float hair = 2.;
instance uniform float turn;
instance uniform float shade = 1.;

void vertex() {
	float a = turn * COLOR.g;
	float s = sin(a), c = cos(a);
	vec3 p = VERTEX - neck;
	VERTEX = neck + vec3(c * p.x + s * p.z, p.y, c * p.z - s * p.x);
	NORMAL = vec3(c * NORMAL.x + s * NORMAL.z, NORMAL.y, c * NORMAL.z - s * NORMAL.x);
}

void fragment() {
	vec4 seen = texture(map, UV);
	ALBEDO = seen.rgb;
	ALPHA = seen.a;
	ALPHA_SCISSOR_THRESHOLD = .4;
	ROUGHNESS = .7;
	SPECULAR = .3;
	// Cards of hair lie on each other, and none of them is as dark as rays between them find it.
	AO = clamp(max(COLOR.r, UV.x > hair ? .65 : 0.), 0., 1.) * shade;
	AO_LIGHT_AFFECT = .3;
	if (!FRONT_FACING) NORMAL = -NORMAL;
}
