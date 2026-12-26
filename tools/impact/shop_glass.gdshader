shader_type spatial;
// Safety decals in the sheet's rest coordinates stay attached to each shard.
varying vec2 sheet;
void vertex() { sheet = VERTEX.xy; }
void fragment() {
	float band = abs(sheet.y - 1.05);
	float thin = 1. - smoothstep(.012, .018, abs(band - .069));
	float lozenge = 1. - smoothstep(.043, .051, band + abs(fract(sheet.x * 2.5 + .5) - .5) * .4);
	float paint = max(thin, lozenge);
	float fresnel = pow(1. - max(0., dot(NORMAL, VIEW)), 3.);
	ALBEDO = mix(vec3(.12, .48, .53), mix(vec3(.91, .82, .56), vec3(1., .56, .10), lozenge), paint);
	ALPHA = mix(.27 + .46 * fresnel, .91, paint);
	EMISSION = paint * vec3(.16, .09, .03);
	ROUGHNESS = .08 + .46 * paint;
	SPECULAR = .86;
}
