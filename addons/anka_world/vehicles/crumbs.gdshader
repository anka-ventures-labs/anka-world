shader_type spatial;
// Crumbs of a burst window. Each knows where it began and how fast it went: see crumbs.gd.
uniform float since;
uniform float ground;

void vertex() {
	vec3 from = (MODEL_MATRIX * vec4(0., 0., 0., 1.)).xyz;
	vec3 v = INSTANCE_CUSTOM.xyz;
	float seed = INSTANCE_CUSTOM.w;
	float down = max(from.y - ground - .003, 0.);
	float lands = (v.y + sqrt(v.y * v.y + 2. * 9.81 * down)) / 9.81;
	float t = min(since, lands);
	// It skids a little where it lands.
	float skid = (1. - exp(-6. * max(since - lands, 0.))) / 6. * .5;
	vec3 went = vec3(v.x, 0., v.z) * (t + skid);
	went.y = v.y * t - .5 * 9.81 * t * t;
	float a = t * (seed - .5) * 40.;
	mat2 turn = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	vec3 p = VERTEX, n = NORMAL;
	p.xy = turn * p.xy;
	n.xy = turn * n.xy;
	vec3 world = (MODEL_MATRIX * vec4(p, 1.)).xyz + went;
	VERTEX = (VIEW_MATRIX * vec4(world, 1.)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(mat3(MODEL_MATRIX) * n, 0.)).xyz);
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.);
}

void fragment() {
	ALBEDO = vec3(.46, .56, .53);
	ROUGHNESS = .08;
	SPECULAR = .7;
}
