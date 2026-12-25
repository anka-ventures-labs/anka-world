// What all street lamps together throw on walls, trees and people, from a map of the town that lamps.gd draws once.
// Include it, add anka_lamplight() times the surface's colour to EMISSION, and give the material to Lamps.reach().
uniform sampler2D anka_lamp_map : filter_linear, repeat_disable, hint_default_black;
uniform vec4 anka_lamp_box = vec4(0.0, 0.0, 1.0, 1.0);      // corner and size, metres
uniform vec3 anka_lamp_tone = vec3(0.0);                    // of the lamps, times how far they are up
uniform float anka_lamp_from = 45.0;                        // nearer than this the real lights do it

vec3 anka_lamplight(vec3 at, vec3 from) {
	vec2 uv = (at.xz - anka_lamp_box.xy) / anka_lamp_box.zw;
	if (anka_lamp_tone.r <= 0.0 || any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) return vec3(0.0);
	// A lamp shines down: what stands above its head gets a little from the bright ground.
	float high = mix(0.12, 1.0, (1.0 - smoothstep(6.0, 13.0, at.y))) * exp(-max(at.y - 11.0, 0.0) / 14.0);
	return anka_lamp_tone * texture(anka_lamp_map, uv).r * high * mix(0.6, 1.0, smoothstep(anka_lamp_from * 0.5, anka_lamp_from, distance(at, from)));
}
