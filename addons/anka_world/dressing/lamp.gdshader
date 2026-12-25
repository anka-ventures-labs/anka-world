shader_type spatial;
// A light guide or a lens that is lit from behind. Unlit it is milky plastic, or with `metal` the mirror behind a clear lens.
render_mode cull_disabled;
uniform vec3 pigment : source_color = vec3(.62);
uniform vec3 glow : source_color = vec3(1.);
// Times the brightness of a white card in the same scene.
uniform float power;
uniform float rough : hint_range(0, 1) = .25;
uniform float metal : hint_range(0, 1);
// As in paint.gdshader. Tail lamps would glow into the cabin.
uniform bool lined;

void fragment() {
	ALBEDO = pigment;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = .5;
	if (!FRONT_FACING) NORMAL = -NORMAL;
	// A guide is brightest square on.
	EMISSION = glow * power * mix(.55, 1., clamp(dot(NORMAL, VIEW), 0., 1.));
	if (lined && !FRONT_FACING) {
		ALBEDO = vec3(.004);
		EMISSION = vec3(0.);
		SPECULAR = 0.;
		METALLIC = 0.;
	}
}
