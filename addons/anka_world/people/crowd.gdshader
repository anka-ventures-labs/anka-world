shader_type spatial;
// Many people in one draw. Bones are texels: three to a bone, one row to a moment. See crowd.gd.
render_mode cull_disabled;
#include "../environment/field.gdshaderinc"
uniform sampler2D page : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
// Metres by which the whole body is drawn in, for one that only throws a shadow.
uniform float inset = 0.0;
uniform sampler2D bones : filter_nearest, repeat_disable;
// Joints as shares of 255, weights, and whether a point belongs to the helmet.
varying float hat;
varying vec3 cap;
varying vec3 tint;
varying vec3 straw;
// Sky over the street where one stands.
varying float street;

vec4 row(ivec4 j, vec4 w, int y, int k) {
	return texelFetch(bones, ivec2(j.x * 3 + k, y), 0) * w.x + texelFetch(bones, ivec2(j.y * 3 + k, y), 0) * w.y
		+ texelFetch(bones, ivec2(j.z * 3 + k, y), 0) * w.z + texelFetch(bones, ivec2(j.w * 3 + k, y), 0) * w.w;
}

void vertex() {
	// INSTANCE_CUSTOM: two rows, the share of the second, and 1 with a helmet or 2 with a hat of palm leaves.
	ivec4 j = ivec4(CUSTOM0 * 255. + .5);
	vec4 w = CUSTOM1;
	int a = int(INSTANCE_CUSTOM.x + .5), b = int(INSTANCE_CUSTOM.y + .5);
	vec4 x = mix(row(j, w, a, 0), row(j, w, b, 0), INSTANCE_CUSTOM.z);
	vec4 y = mix(row(j, w, a, 1), row(j, w, b, 1), INSTANCE_CUSTOM.z);
	vec4 z = mix(row(j, w, a, 2), row(j, w, b, 2), INSTANCE_CUSTOM.z);
	vec4 at = vec4(VERTEX, 1.);
	street = anka_field(MODEL_MATRIX[3].xyz + vec3(0., 1., 0.)).x;
	hat = UV2.x;
	straw = VERTEX;
	VERTEX = vec3(dot(x, at), dot(y, at), dot(z, at));
	NORMAL = normalize(vec3(dot(x.xyz, NORMAL), dot(y.xyz, NORMAL), dot(z.xyz, NORMAL)));
	VERTEX -= NORMAL * inset;
	// Whoever wears none has it folded into a point.
	if (hat > .25 && abs(INSTANCE_CUSTOM.w - (hat > .75 ? 1. : 2.)) > .5) VERTEX = vec3(0., -10., 0.);
	cap = COLOR.rgb;
	tint = mix(vec3(1.), COLOR.rgb * 1.6, COLOR.a);
}

void fragment() {
	vec4 seen = texture(page, UV);
	if (hat > .25 && hat < .75) {
		// Rings of bamboo under the leaves, and the leaves' own ribs.
		float ring = abs(fract(straw.y * 62.) - .5), rib = abs(fract(atan(straw.x, straw.z) * 9.) - .5);
		ALBEDO = vec3(.60, .47, .27) * (1. - .22 * smoothstep(.32, .5, ring) - .12 * smoothstep(.3, .5, rib));
		ROUGHNESS = .7;
		SPECULAR = .3;
	} else if (hat > .5) {
		ALBEDO = cap;
		ROUGHNESS = .28;
		SPECULAR = .5;
	} else {
		if (seen.a < .45) discard;
		// Cloth takes the tint, skin and hair, on the right half of the page, do not.
		ALBEDO = seen.rgb * (UV.x < .5 ? tint : vec3(1.));
		ROUGHNESS = UV.x < .5 ? .85 : .62;
		SPECULAR = .35;
	}
	if (!FRONT_FACING) NORMAL = -NORMAL;
	AO = street;
}
