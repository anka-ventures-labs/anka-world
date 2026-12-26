shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx;
// A cell of a front as geometry. Vertices are shares of the cell's size plus metres: see cells.gd.
#include "front.gdshaderinc"
#include "../lamplight.gdshaderinc"

varying vec3 v_cell;          // where in the cell, metres
varying vec3 v_size;
varying flat ivec3 v_what;    // slot, palette, kind
varying flat float v_seed;
varying vec2 v_along;         // metres along the wall and up
varying vec3 v_world;
varying flat vec3 v_right;      // along the wall, in the world. In a fragment MODEL_MATRIX lacks the instance's turn

void vertex() {
	vec3 size = INSTANCE_CUSTOM.xyz;
	int what = int(CUSTOM0.w + 0.5), option = what / 32;
	int kind = int(COLOR.r + 0.5);
	vec4 last = texelFetch(anka_front_kinds, ivec2(7, kind), 0);
	v_seed = INSTANCE_CUSTOM.w;
	v_what = ivec3(what - option * 32, int(COLOR.g + 0.5), kind);
	VERTEX += CUSTOM0.xyz * size;
	v_cell = VERTEX;
	v_size = size;
	vec3 along = normalize(MODEL_MATRIX[0].xyz);
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_along = vec2(dot(v_world - vec3(anka_front_zero.x, 0.0, anka_front_zero.y), along), v_world.y);
	if (last.z < 0.5) {
		// Cells far from the eye are drawn by the shell.
		vec3 foot = (MODEL_MATRIX * vec4(size.x * 0.5, 0.0, 0.0, 1.0)).xyz;
		bool gone = distance(foot.xz, MAIN_CAM_INV_VIEW_MATRIX[3].xz) > (IN_SHADOW_PASS ? min(anka_front_near, anka_front_shade) : anka_front_near);
		gone = gone || (option == 1 && anka_dice(vec2(v_seed * 771.0, 4.0)) > last.y);
		if (option > 1) gone = gone || !anka_added(kind, option, v_seed);
		if (gone) VERTEX = vec3(0.0);
	}
	v_right = normalize(MODEL_MATRIX[0].xyz);
	COLOR = vec4(1.0);
}

void fragment() {
#ifdef ANKA_HOLES
	if (anka_hole(v_world)) discard;
#endif
	int slot = v_what.x, palette = v_what.y;
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	vec3 n = NORMAL;
	float level = abs(dot(n, up));
	vec3 own = v_world - vec3(anka_front_zero.x, 0.0, anka_front_zero.y);
	vec2 m = level > 0.75 ? own.xz : vec2(dot(own, normalize(cross((INV_VIEW_MATRIX * vec4(up, 0.0)).xyz, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz) + vec3(1e-5))), v_world.y);
	float pixel = max(length(dFdx(v_world)), length(dFdy(v_world)));
	vec4 t0 = texelFetch(anka_front_kinds, ivec2(0, v_what.z), 0), t4 = texelFetch(anka_front_kinds, ivec2(4, v_what.z), 0), t6 = texelFetch(anka_front_kinds, ivec2(6, v_what.z), 0), t7 = texelFetch(anka_front_kinds, ivec2(7, v_what.z), 0);
	// A shutter that is up shows the shop behind it, without a pane.
	bool rolled = slot == 8 && t4.x > 1.5 && t4.x < 2.5 && t4.w > 7.0 && v_cell.z < -0.02 && anka_dice(vec2(v_seed * 431.0, 6.0)) < anka_front_open;
	if (rolled && abs(dot(n, normalize((VIEW_MATRIX * vec4(v_right, 0.0)).xyz))) < 0.5 && level < 0.5) {
		vec3 T = normalize((VIEW_MATRIX * vec4(v_right, 0.0)).xyz);
		vec3 d = vec3(-dot(VIEW, T), -dot(VIEW, up), dot(VIEW, n));
		// The curtain hangs rolled up under the lintel.
		float under = v_size.y - t0.w - v_cell.y;
		vec4 t9 = texelFetch(anka_front_kinds, ivec2(9, v_what.z), 0);
		if (under < 0.28) {
			AnkaPaint p = anka_paint(8, palette, m, pixel);
			ALBEDO = p.color * (0.55 + 0.45 * fract(under / 0.07));
			ROUGHNESS = p.rough;
		} else {
			ALBEDO = vec3(0.0);
			SPECULAR = 0.0;
			ROUGHNESS = 1.0;
			EMISSION = anka_shop(v_cell.xy, d, vec3(v_size.xy, t4.w), v_seed, max(anka_front_lit * t6.z, 0.0) + step(0.02, anka_front_lit) * 0.6, t9.w, pixel) * mix(1.25, 0.6, smoothstep(0.02, 0.3, anka_front_lit));
		}
	} else if (slot == 18) {
		ALBEDO = vec3(0.70, 0.70, 0.68);
		vec2 c = v_cell.xy - vec2(t0.x + 0.12, 0.0);
		// The fan's grille, wherever the unit hangs.
		if (n.z > 0.5 || abs(dot(n, up)) < 0.2) {
			float around = length(vec2(c.x - 0.32, fract((v_cell.y - (t0.z > 0.3 ? max(t0.z - 0.85, 0.25) : t0.z + 0.08)) / 0.6) * 0.6 - 0.28));
			ALBEDO *= mix(1.0, 0.25 + 0.35 * step(0.5, fract(around * 28.0)), step(around, 0.23));
		}
		ROUGHNESS = 0.45;
	} else if (slot == 27) {
		// An awning: stripes of the shop's own colour and white, with a scalloped edge that the light comes through.
		float stripe = step(0.5, fract(v_cell.x / 0.42)), dice = anka_dice(vec2(v_seed * 733.0, 4.0));
		vec3 own = texelFetch(anka_front_paint, ivec2(1, palette), 0).rgb;
		vec3 c = mix(dice < 0.4 ? own : (dice < 0.6 ? vec3(0.30, 0.03, 0.03) : (dice < 0.8 ? vec3(0.03, 0.12, 0.07) : vec3(0.05, 0.08, 0.20))), vec3(0.62, 0.60, 0.55), dice < 0.75 ? stripe : 0.0);
		ALBEDO = c;
		ROUGHNESS = 0.9;
		BACKLIGHT = c * 0.5;
		EMISSION = c * anka_lamplight(v_world, CAMERA_POSITION_WORLD);
	} else if (slot >= 23 && slot <= 26) {
		// Pots, cloths, leaves and blinds, each in a colour of its own.
		float piece = slot == 26 ? 0.0 : floor(v_cell.x / 0.31 + 0.5);
		float a = anka_dice(vec2(v_seed * 389.0 + piece, 2.0)), b = anka_dice(vec2(v_seed * 389.0 + piece, 7.0));
		vec3 c = slot == 23 ? mix(vec3(0.36, 0.15, 0.08), vec3(0.42, 0.41, 0.38), step(0.55, a)) : (slot == 25 ? mix(vec3(0.045, 0.11, 0.03), vec3(0.13, 0.22, 0.05), a) * (0.7 + 0.6 * b) : (slot == 26 ? mix(vec3(0.36, 0.27, 0.15), vec3(0.16, 0.26, 0.22), step(0.6, a)) : mix(vec3(a, b, anka_dice(vec2(v_seed * 389.0 + piece, 12.0))) * 0.45 + 0.03, vec3(0.62, 0.61, 0.58), step(0.6, b))));
		if (slot == 26) c *= mix(0.88, 0.7 + 0.3 * smoothstep(0.0, 0.4, fract(v_cell.y / 0.035)), 1.0 - smoothstep(0.01, 0.03, pixel));
		if (slot == 24) c *= 0.82 + 0.18 * sin(v_cell.x * 46.0 + v_seed * 60.0);
		ALBEDO = c;
		ROUGHNESS = 0.85;
		EMISSION = c * anka_lamplight(v_world, CAMERA_POSITION_WORLD);
	} else if (slot == 19) {
		vec4 lamp = texelFetch(anka_front_paint, ivec2(19, palette), 0);
		ALBEDO = vec3(0.6);
		EMISSION = lamp.rgb * lamp.a * anka_front_show;
	} else if (slot == 10) {
		vec3 T = normalize((VIEW_MATRIX * vec4(v_right, 0.0)).xyz);
		vec3 d = vec3(-dot(VIEW, T), -dot(VIEW, up), dot(VIEW, n));
		vec4 tint = texelFetch(anka_front_paint, ivec2(10, palette), 0);
		vec4 t3 = texelFetch(anka_front_kinds, ivec2(3, v_what.z), 0);
		vec4 t9 = texelFetch(anka_front_kinds, ivec2(9, v_what.z), 0);
		vec2 fold = t9.x > 0.0 ? anka_facet(v_along, t9.x, t9.yz) : vec2(0.0);
		bool dark = v_cell.y < t0.z + t7.x && t7.x > 0.0;
		float share = anka_front_lit * t6.z * texelFetch(anka_front_paint, ivec2(15, palette), 0).r * anka_floor_in(v_along - v_cell.xy + v_size.xy * 0.5);
		vec3 room = t4.w > 7.0 ? anka_shop(v_cell.xy, d, vec3(v_size.xy, t4.w), v_seed, share, t9.w, pixel) : anka_room(v_cell.xy, d, vec3(v_size.xy, t4.w), v_seed, share, texelFetch(anka_front_paint, ivec2(15, palette), 0).a);
		// A mirror as strong as the glass and its coating are, seen straight on. What passes comes back from the room.
		float mirror;
		vec3 street = anka_pane(d, vec2(v_along.x, v_world.y - (anka_field_far_frame.z > 0.0 ? anka_field(v_world).w : 0.0)), tint.a, v_seed, anka_front_afar > 0.0 ? anka_lamplight(v_world, CAMERA_POSITION_WORLD) : vec3(0.0), mirror);
		ALBEDO = vec3(mirror);
		METALLIC = 1.0;
		EMISSION = street + (dark ? anka_front_outside * tint.rgb * 0.03 : room * anka_through(tint));
		vec4 t10 = texelFetch(anka_front_kinds, ivec2(10, v_what.z), 0), t11 = texelFetch(anka_front_kinds, ivec2(11, v_what.z), 0);
		EMISSION += anka_led(v_along, t10.zw, t11.w, pixel, palette);
		// No two panes hang quite alike.
		vec2 pane = floor(vec2((v_cell.x - t0.x) / max((v_size.x - t0.x - t0.y) / max(t3.x, 1.0), 0.3), dark ? 1.0 : 0.0)) + v_seed * 97.0;
		NORMAL = normalize(n + T * (fold.x + (anka_dice(pane) - 0.5) * 0.02) + up * (fold.y + (anka_dice(pane + 3.0) - 0.5) * 0.02));
		ROUGHNESS = 0.06;
	} else {
		AnkaPaint p = anka_paint(slot, palette, m, pixel);
		if (slot == 9) {
			float slat = fract(v_cell.y / 0.09);
			float seen = 1.0 - smoothstep(0.02, 0.06, pixel);
			p.color *= mix(0.6, 0.35 + 0.65 * slat, seen);
			NORMAL = normalize(n + up * 0.6 * seen);
		} else if (slot == 8) {
			// The slats of a roller shutter, or the few sections of a garage door: the groove is 24 mm either way.
			float every = max(texelFetch(anka_front_kinds, ivec2(20, v_what.z), 0).y, 0.02);
			float rib = fract(v_cell.y / every) * every;
			p.color *= mix(1.0 - 0.008 / every, 0.75 + 0.25 * smoothstep(0.0, 0.024, rib), 1.0 - smoothstep(0.02, 0.06, pixel));
		} else if (slot == 7) {
			// Signs: one colour a shop, lettering is not attempted beyond bars that read as writing from the road.
			vec4 t5 = texelFetch(anka_front_kinds, ivec2(5, v_what.z), 0);
			vec2 board_size = vec2(v_size.x - t0.x - t0.y, max(t5.z, 0.05));
			vec4 board = anka_board((v_cell.xy - vec2(t0.x, v_size.y - t0.w)) / board_size, board_size, v_seed);
			board = anka_unsigned(board, v_seed, texelFetch(anka_front_kinds, ivec2(13, v_what.z), 0).x);
			p.color = board.rgb;
			EMISSION = board.rgb * board.a * (anka_front_lamp * smoothstep(0.03, 0.2, anka_front_lit) * 1.3 + anka_front_outside * anka_front_sign_day);
			p.rough = 0.4;
		}
		if (slot == 0 || slot == 1 || slot == 2 || slot == 5) {
			float age = texelFetch(anka_front_paint, ivec2(15, palette), 0).g;
			p.color *= anka_grime(v_along, age);
			vec4 t13 = texelFetch(anka_front_kinds, ivec2(13, v_what.z), 0);
			if (level < 0.3 && v_cell.z > -0.02 && slot == int(t4.y + 0.5)) anka_worked(p.color, p.tilt, v_cell.xy, v_size.xy, vec4(t0.x, t0.z, v_size.x - t0.y, v_size.y - t0.w), t13.zw, texelFetch(anka_front_kinds, ivec2(14, v_what.z), 0).xy, pixel);
			vec3 out_ = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
			if (level < 0.3 && v_cell.z > -0.02) p.rough += anka_front_age(p.color, v_cell.xy, v_size.xy, vec4(t0.x, t0.z, v_size.x - t0.y, v_size.y - t0.w), t4.x < 2.5 || t4.x > 3.5, v_along, v_world, out_, 0.5, age, pixel);
			if (level < 0.3 && t4.x > 2.5 && anka_field_far_frame.z > 0.0) anka_bills(p.color, v_along, v_world.y - anka_field(v_world + out_ * 0.6).w, pixel);
			p.color *= 1.0 - 0.22 * anka_front_wet;
			p.rough = mix(p.rough, 0.4, 0.6 * anka_front_wet);
		}
		ALBEDO = p.color;
		ROUGHNESS = p.rough;
		METALLIC = p.metal;
		float flood = texelFetch(anka_front_paint, ivec2(15, palette), 0).b;
		if (flood > 0.0) EMISSION += ALBEDO * texelFetch(anka_front_paint, ivec2(22, palette), 0).rgb * flood * anka_front_show * (level > 0.75 ? 0.15 : 1.0);
		EMISSION += ALBEDO * anka_lamplight(v_world, CAMERA_POSITION_WORLD) * (level > 0.75 ? 0.6 : 1.0);
		vec3 side = normalize(cross(up, n) + vec3(1e-5));
		NORMAL = normalize(NORMAL + (side * p.tilt.x + (level > 0.75 ? cross(n, side) : up) * p.tilt.y) * 0.7);
		// Corners where a slab meets a wall stay darker than the open sky would have them.
		float depth = max(-v_cell.z, 0.0);
		AO = depth > 0.05 ? mix(1.0, 0.55, smoothstep(0.0, 1.5, depth)) : 1.0;
		if (anka_field_far_frame.z > 0.0 || anka_field_near_frame.z > 0.0) AO *= anka_field_wall(v_world, (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz).x;
		if (anka_front_dusk > 0.0) AO *= anka_dusk(dot(n, up), v_world.y - (anka_field_far_frame.z > 0.0 ? anka_field(v_world).w : 0.0));
		AO_LIGHT_AFFECT = 0.0;
	}
	EMISSION = clamp(mix(vec3(0.0), EMISSION, vec3(equal(EMISSION, EMISSION))), vec3(0.0), vec3(40.0));
}
