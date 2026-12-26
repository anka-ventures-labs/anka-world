shader_type spatial;
render_mode cull_back;
// Concrete of a gutter, a kerb and a pavement, laid in pieces, and paint that comes off. kerb.gd sets it: UV is metres along and across, UV2 what it is and whether one drives over it,
// COLOR the paint and how much of it is left.
#include "res://addons/anka_world/environment/field.gdshaderinc"
#include "res://addons/anka_world/weather/wet.gdshaderinc"
uniform vec3 colour : source_color = vec3(0.7);
uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform vec3 mean = vec3(1.0);
uniform float metres = 2.0;
uniform float strength = 0.6;
// Metres between two joints of the pavement and of the kerb, and how broad the kerb is.
uniform vec3 joints = vec3(1.5, 3.0, 0.19);
// Clean concrete is 1. Tyres, water and leaves darken a gutter, hands and rain hardly a kerb.
uniform vec3 tones = vec3(0.7, 0.92, 1.0);
uniform vec3 bumps : source_color = vec3(0.83, 0.6, 0.13);
varying vec3 place;
varying flat vec2 what;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	what = UV2;
}

float joint(float at, float every, float wide) {
	float off = abs(fract(at / every + 0.5) - 0.5) * every;
	float soft = max(fwidth(at), 0.004);
	return (1.0 - smoothstep(wide, wide + soft, off)) * min(1.0, 2.0 * wide / soft);
}

void fragment() {
	vec3 up = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 lie = up.y > 0.5 ? place.xz + anka_origin : UV;
	vec2 b = mat2(vec2(0.79, 0.61), vec2(-0.61, 0.79)) * lie / (metres * 1.37) + 0.31;
	vec3 scan = mix(texture(grain, lie / metres).rgb, texture(grain, b).rgb, smoothstep(0.35, 0.65, anka_wet_noise(lie * 0.45))) / mean;
	float light = dot(scan, vec3(0.3333));
	int kind = int(what.x + 0.5);
	bool walk = kind == 2 || kind == 3;
	// Every piece was poured on its own, and some were broken up and poured again.
	float every = walk ? joints.x : joints.y;
	float piece = floor(UV.x / every) + 0.5;
	float dice = anka_wet_dice(vec2(floor(piece / 3.0) + (walk ? 0.0 : 71.0), 3.0)), own = anka_wet_dice(vec2(piece, walk ? 5.0 : 9.0));
	vec3 base = colour * mix(vec3(1.0), scan, strength) * (kind == 0 ? tones.x : (walk ? tones.z : tones.y));
	base *= mix(0.94, 1.06, own) * (dice > 0.9 ? 1.16 : mix(0.95, 1.03, dice));
	base *= mix(0.86, 1.08, anka_wet_noise(lie * 0.7)) * mix(0.95, 1.05, anka_wet_noise(lie * 3.1));
	float gap = joint(UV.x, every, 0.004);
	if (walk) gap = max(gap, joint(UV.x, every * 4.0, 0.008));
	// The seam between kerb and pavement, and between gutter and road.
	if (up.y > 0.5) gap = max(gap, (1.0 - smoothstep(0.004, 0.004 + max(fwidth(UV.y), 0.004), abs(UV.y - joints.z))) * min(1.0, 0.008 / max(fwidth(UV.y), 0.004)));
	base *= 1.0 - 0.6 * gap;
	if (kind == 0) {
		// Leaves, sand and tyre dust lie along the foot of the kerb, here more and there less.
		float lies = smoothstep(0.3, 0.75, anka_wet_noise(vec2(UV.x * 0.13, 4.0)) * 0.7 + anka_wet_noise(vec2(UV.x * 1.7, UV.y * 6.0)) * 0.3);
		float wide = mix(0.05, 0.34, anka_wet_noise(vec2(UV.x * 0.31, 8.0)));
		float dirt = lies * (1.0 - smoothstep(wide * 0.5, wide, -UV.y + 0.07 * anka_wet_noise(lie * 9.0)));
		base = mix(base, colour * vec3(0.26, 0.2, 0.145) * mix(0.7, 1.4, anka_wet_noise(lie * 31.0)), dirt * 0.8 * (1.0 - 0.7 * what.y));
	}
	if (kind == 4) {
		// Where tyres rubbed along the face.
		float rub = smoothstep(0.62, 0.86, anka_wet_noise(vec2(UV.x * 0.9, UV.y * 34.0)) * 0.6 + anka_wet_noise(vec2(UV.x * 0.21, 2.0)) * 0.4);
		base *= 1.0 - 0.5 * rub;
		base *= mix(0.72, 1.0, smoothstep(0.0, 0.07, UV.y));
	}
	if (walk) {
		// Chewing gum, near by only.
		vec2 cell = floor(lie * 2.7), in_cell = fract(lie * 2.7) - 0.5;
		float spot = anka_wet_dice(cell + 17.0);
		float r = length(in_cell - 0.6 * (vec2(anka_wet_dice(cell), anka_wet_dice(cell + 3.0)) - 0.5));
		base *= 1.0 - 0.35 * step(0.72, spot) * (1.0 - smoothstep(0.03, 0.05, r)) * (1.0 - smoothstep(6.0, 14.0, length(VERTEX)));
		// Where cars go in and out.
		base *= 1.0 - 0.13 * what.y * smoothstep(0.3, 0.7, anka_wet_noise(vec2(UV.x * 1.3, UV.y * 0.15)));
	}
	float rough = 0.92, specular = 0.4;
	if (COLOR.a > 0.0) {
		// It goes in flakes, first where tyres rub and from the edge. Far off only its share is left.
		float fine = 1.0 - smoothstep(0.004, 0.03, max(fwidth(UV.x), fwidth(UV.y)));
		float flake = anka_wet_noise(lie * 2.3 + 5.0) * 0.45 + mix(0.5, anka_wet_noise(vec2(UV.x * 13.0, UV.y * 27.0)), fine) * 0.4 + mix(0.5, clamp(light * 0.5, 0.0, 1.0), fine) * 0.15;
		// What such a sum is below in so many cases of a hundred.
		float limit = mix(0.24, 0.76, COLOR.a);
		float there = 1.0 - smoothstep(limit - 0.05, limit + 0.05, flake);
		vec3 dye = COLOR.rgb * mix(0.8, 1.12, anka_wet_noise(lie * 1.1)) * mix(1.0, light, 0.35) * mix(0.75, 1.0, COLOR.a);
		base = mix(base, mix(dye, base * vec3(1.05, 0.93, 0.9), 0.12), there);
		rough = mix(rough, 0.7, there);
	}
	vec3 lean = vec3(0.0);
	if (kind == 3) {
		// Cut cones a finger's breadth across, six centimetres apart.
		vec2 d = (fract(UV / 0.06) - 0.5) * 0.06;
		float r = length(d), near = 1.0 - smoothstep(0.006, 0.02, fwidth(UV.y));
		float rim = smoothstep(0.0065, 0.008, r) * (1.0 - smoothstep(0.0115, 0.013, r)) * near;
		base = mix(bumps * mix(0.8, 1.05, anka_wet_noise(lie * 2.0)) * mix(1.0, light, 0.3), base * 0.8, 0.12 + 0.2 * smoothstep(0.55, 0.8, anka_wet_noise(lie * 4.0)));
		base *= 1.0 - 0.18 * (1.0 - smoothstep(0.012, 0.018, r)) * smoothstep(0.011, 0.013, r) * near;
		rough = 0.75;
		vec2 slope = r > 0.0 ? d / r * rim : vec2(0.0);
		// Metres along and across, in the world.
		vec3 dx = dFdx(place), dy = dFdy(place);
		vec2 ux = dFdx(UV), uy = dFdy(UV);
		float det = ux.x * uy.y - ux.y * uy.x;
		if (abs(det) > 1e-12) lean = ((dx * uy.y - dy * ux.y) * slope.x + (dy * ux.x - dx * uy.x) * slope.y) / det;
	}
	vec2 water = anka_wet_water(place, up, clamp(light * 0.5, 0.0, 1.0));
	anka_wet_look(water, base, rough, specular);
	ALBEDO = base;
	ROUGHNESS = rough;
	SPECULAR = specular;
	if (up.y > 0.5 && falling > 0.0 && water.y > 0.05 && length(VERTEX) < 16.0) {
		vec2 ring = anka_wet_rings(place.xz) * water.y * (1.0 - smoothstep(8.0, 16.0, length(VERTEX))) * 0.35;
		lean += vec3(ring.x, 0.0, ring.y) * 0.5;
	}
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(lean, 0.0)).xyz);
	vec2 field = anka_field_surface(place, up);
	vec2 cover = anka_field_occlusion(field.x, field.y);
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
}
