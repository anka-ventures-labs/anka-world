shader_type spatial;
// A person from tools/people/stand.py. CUSTOM0 names four bones, each with its share: 12.75 is three quarters of bone 12.
// `motion` holds a turn and a way for each bone across, and a frame in each row.
render_mode cull_disabled;
uniform sampler2D map : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D motion : filter_nearest, repeat_disable;
// Where the hair cards start in the picture, from the left.
uniform float hair = 2.;
// The row, and how far on to the next.
instance uniform float row;

// Something else that they still do a little of, and how much: 0 for nobody who stands about.
instance uniform float before;
instance uniform float fading = 0.;
// How far ahead of its origin that had them, in metres, for who walked.
instance uniform float ahead = 0.;

void vertex() {
	vec3 at = vec3(0.), up = vec3(0.);
	for (int part = 0; part < (fading > 0. ? 2 : 1); part++) {
		float now = part == 0 ? row : before;
		float much = part == 0 ? 1. - fading : fading;
		int first = int(now);
		float on = now - float(first);
		for (int k = 0; k < 4; k++) {
			int bone = int(CUSTOM0[k]);
			float share = CUSTOM0[k] - float(bone);
			if (share < .002) continue;
			// Where the point is in both frames, and then between them. A turn and a way of their own, each halfway, would swing a hand round the feet.
			for (int f = 0; f < 2; f++) {
				vec4 q = texelFetch(motion, ivec2(bone * 2, first + f), 0);
				vec3 way = texelFetch(motion, ivec2(bone * 2 + 1, first + f), 0).xyz;
				float weight = much * share * (f == 0 ? 1. - on : on);
				if (part == 1) way.z += ahead;
				at += weight * (VERTEX + 2. * cross(q.xyz, cross(q.xyz, VERTEX) + q.w * VERTEX) + way);
				up += weight * (NORMAL + 2. * cross(q.xyz, cross(q.xyz, NORMAL) + q.w * NORMAL));
			}
		}
	}
	float whole = 0.;
	for (int k = 0; k < 4; k++) whole += fract(CUSTOM0[k]);
	VERTEX = at / whole;
	NORMAL = normalize(up);
}

void fragment() {
	vec4 seen = texture(map, UV);
	ALBEDO = seen.rgb;
	ALPHA = seen.a;
	ALPHA_SCISSOR_THRESHOLD = .4;
	ROUGHNESS = .7;
	SPECULAR = .3;
	// Cards of hair lie on each other and on the head, and neither is as dark as rays between them find it.
	AO = max(COLOR.r, UV.x > hair ? .65 : .4);
	AO_LIGHT_AFFECT = .3;
}
