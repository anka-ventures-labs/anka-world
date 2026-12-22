// Vessels mirrored in open water.
//
// The water is drawn without screen-space reflections, so boats leave no
// mark on it. Here the reflected ray is met with an upright card through
// each vessel, holding its hull and one tapering sail. Ripples in the
// normal then break the image up the way real water does.
//
// anka_vessels: x, z on the water, metres of hull across the view, and
// height of the sails, 0 for a bare pole.
#ifndef ANKA_VESSELS
#define ANKA_VESSELS
const int ANKA_VESSEL_COUNT = 6;
uniform vec4 anka_vessels[ANKA_VESSEL_COUNT];
// Freeboard, half width of the sails at the foot, light on hull, light on sail.
uniform vec4 anka_vessel_look[ANKA_VESSEL_COUNT];
uniform vec3 anka_vessel_light = vec3(1.0);

// What ray r from water point p sees. rgb is light, a how much of the sky
// it covers. `rough` widens edges with distance.
vec4 anka_vessel_mirror(vec3 p, vec3 r, float rough) {
	vec4 seen = vec4(0.0);
	float flat_run = max(length(r.xz), 1e-4);
	vec2 dir = r.xz / flat_run;
	for (int i = 0; i < ANKA_VESSEL_COUNT; i++) {
		vec4 v = anka_vessels[i];
		if (v.z <= 0.0) continue;
		vec2 to = v.xy - p.xz;
		float run = dot(to, dir);
		if (run < 0.0 || run > 220.0) continue;
		float across = abs(dot(to, vec2(-dir.y, dir.x)));
		float high = max(r.y, 0.0) / flat_run * run;
		vec4 look = anka_vessel_look[i];
		float soft = 0.12 + rough * run;
		float hull = (1.0 - smoothstep(v.z * 0.5 - soft, v.z * 0.5 + soft, across)) * (1.0 - smoothstep(look.x - soft, look.x + soft, high));
		float sail = 0.0;
		if (v.w > 0.0) {
			float up = clamp((high - look.x) / v.w, 0.0, 1.0);
			float wide = look.y * (1.0 - up);
			sail = (1.0 - smoothstep(wide - soft, wide + soft, across)) * smoothstep(look.x - soft, look.x + soft, high) * step(high, look.x + v.w);
		} else {
			sail = 0.5 * (1.0 - smoothstep(0.03, 0.05 + soft, across)) * step(high, 13.0);
		}
		float share = max(hull, sail);
		if (share > seen.a) seen = vec4(anka_vessel_light * (hull > sail ? look.z : look.w), share);
	}
	return seen;
}
#endif
