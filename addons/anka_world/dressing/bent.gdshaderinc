// Sheet metal that was pushed in: vehicles/wreck.gd gives how far each place of a car has gone, in a coarse grid, and every finish of the car follows it.
// xyz: metres it moved. w: above 0 how much it was squeezed along the car, which folds it, below 0 how much it was scraped.
uniform bool bends = false;
uniform sampler3D bent_grid : filter_linear, repeat_disable, hint_default_black;
// The hit changes the physical grid immediately. Ease the visible metal
// from the previous hit over the short collapse interval of the shell.
uniform sampler3D bent_before : filter_linear, repeat_disable, hint_default_black;
uniform float bent_fraction = 1.;
uniform bool bent_prior = false;
uniform vec3 bent_from;
uniform vec3 bent_step = vec3(1.);
// Metres from the middle to where a bonnet ends.
uniform float bent_lid = .7;

vec4 bent_by(vec3 p) {
	vec3 many = vec3(textureSize(bent_grid, 0));
	vec3 uvw = ((p - bent_from) / bent_step + .5) / many;
	vec4 now = textureLod(bent_grid, uvw, 0.);
	if (bent_fraction >= 1.) return now;
	vec4 previous = bent_prior ? textureLod(bent_before, uvw, 0.) : vec4(0.);
	return mix(previous, now, bent_fraction);
}

float bent_seed(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }

// Smooth hills and hollows from -1 to 1.
float bent_hills(vec3 p) {
	vec3 i = floor(p), f = p - i;
	f = f * f * f * (f * (f * 6. - 15.) + 10.);
	vec2 o = vec2(0., 1.);
	return mix(mix(mix(bent_seed(i), bent_seed(i + o.yxx), f.x), mix(bent_seed(i + o.xyx), bent_seed(i + o.yyx), f.x), f.y),
		mix(mix(bent_seed(i + o.xxy), bent_seed(i + o.yxy), f.x), mix(bent_seed(i + o.xyy), bent_seed(i + o.yyy), f.x), f.y), f.z) * 2. - 1.;
}

vec3 bent_place(vec3 p) {
	vec4 by = bent_by(p);
	// A sheet that gets shorter by the share e while its length stays is thrown into folds as high as wave / pi * sqrt(e). Steel takes a few wide ones with sharp backs, and no two are alike.
	float e = max(by.w, 0.);
	if (e > 0.) {
		const float WAVE = .42;
		vec3 q = p * vec3(.8, .8, 1.) / WAVE;
		float wide = bent_hills(q * 1.7);
		float back = 1. - 2.6 * abs(bent_hills(q * 1.3 + 7.3));
		vec3 away = vec3(p.x, (p.y - .55) * 1.2, 0.);
		by.xyz += away / (length(away) + .15) * (wide * .55 + max(back, -.4) * .45) * WAVE / PI * sqrt(e) * .8;
	}
	return p + by.xyz;
}

// The normal of the bent sheet from two neighbours on it.
// `creases` 0 for glass, which goes along with its frame and does not fold itself.
void bend(inout vec3 vertex, inout vec3 normal, float creases) {
	if (!bends) return;
	vec3 n = dot(normal, normal) > 1e-6 ? normalize(normal) : vec3(0., 1., 0.);
	vec3 a = normalize(cross(n, abs(n.y) < .9 ? vec3(0., 1., 0.) : vec3(1., 0., 0.)));
	vec3 b = cross(n, a);
	const float NEAR = .015;
	vec3 here = bent_place(vertex);
	vec3 u, v;
	if (creases > .5) {
		u = bent_place(vertex + a * NEAR) - here;
		v = bent_place(vertex + b * NEAR) - here;
	} else {
		vec3 by = bent_by(vertex).xyz;
		u = a * NEAR + bent_by(vertex + a * NEAR).xyz - by;
		v = b * NEAR + bent_by(vertex + b * NEAR).xyz - by;
	}
	vec3 now = cross(u, v);
	if (dot(now, now) > 1e-12) normal = normalize(now) * (dot(cross(a, b), n) < 0. ? -1. : 1.);
	vertex = here;
}

// A bonnet that folds up comes loose from the wings beside it: a long gap that is widest where it stands highest.
bool torn(vec3 at) {
	if (!bends) return false;
	float side = sign(at.x);
	float rise = bent_by(vec3(side * (bent_lid - .09), at.yz)).y - bent_by(vec3(side * (bent_lid + .09), at.yz)).y;
	if (rise < .1) return false;
	float edge = bent_lid + .012 * bent_hills(vec3(at.z * 5., side, 0.)) + .004 * bent_hills(vec3(at.z * 31., side, 3.));
	return abs(abs(at.x) - edge) < min((rise - .1) * .3, .032);
}

// 0 whole paint to 1 bare, where something hard went along it: thin streaks lengthwise, dense in the middle of the dent.
float scraped(vec3 at) {
	if (!bends) return 0.;
	float worn = max(-bent_by(at).w, 0.);
	if (worn < .02) return 0.;
	float across = at.y + .03 * bent_hills(at * 3.);
	float streak = bent_hills(vec3(at.x * 3., across * 160., at.z * 2.5)) * .6 + bent_hills(vec3(at.x * 9., across * 420., at.z * 7.)) * .4;
	float where = bent_hills(vec3(at.x * 2., across * 11., at.z * 1.6)) * .5 + .5;
	return smoothstep(.1, .3, streak + worn * where * .9 - .62) * .85;
}
