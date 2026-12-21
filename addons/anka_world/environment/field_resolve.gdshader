shader_type canvas_item;
render_mode blend_disabled;
// Turns merged heights into what a surface shader needs:
//   red    share of the sky a level patch of ground still sees
//   green  share of direct sun left after the canopy toward the sun
//   blue   height of the canopy or structure over the ground, metres
//   alpha  ground height relative to the level's reference, metres
// Sky visibility is horizon based around each texel, but in elevation
// sectors rather than one horizon angle, so a wire, a canopy roof or a tree
// crown blocks only the band of sky it really covers.
uniform sampler2D merged : filter_nearest, repeat_disable;
// Metres per texel and texels across.
uniform float texel = 0.1875;
uniform float size = 1024.0;
// Direction to the sun, world space.
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
// Metres of canopy the sun term looks through, and its extinction per metre.
uniform float sun_reach = 14.0;
uniform float canopy_density = 1.1;
uniform float sun_floor = 0.16;
uniform float visibility_floor = 0.1;

const float NONE = -900.0;
const int DIRECTIONS = 12;
const int STEPS = 5;
const int SECTORS = 6;
const int SUN_STEPS = 10;
// Texels. Each step stands for the ring from 0.69 to 1.45 times its radius.
const float REACH[5] = float[5](1.5, 3.2, 6.7, 14.0, 30.0);

// Squared sine of the elevation of a point rise above and run away. A level
// patch receives sky light in proportion to it.
float sine2(float rise, float run) {
	float h = max(rise, 0.0);
	return h * h / (h * h + run * run);
}

void fragment() {
	// The pass is drawn in strips over several frames, so take the place
	// from the target and not from the strip's own rectangle.
	vec2 at = SCREEN_UV;
	vec4 here = texture(merged, at);
	if (here.r < NONE) {
		// No ground was captured here: open water or the edge of the world.
		COLOR = vec4(1.0, 1.0, 0.0, 0.0);
	} else {
		vec2 px = vec2(1.0 / size);
		// Measure heights from the plane of the ground itself, so a smooth
		// slope does not shade itself. The sky probe already lights by normal.
		vec2 grade = vec2(0.0);
		float east = texture(merged, at + vec2(3.0, 0.0) * px).r;
		float west = texture(merged, at - vec2(3.0, 0.0) * px).r;
		float south = texture(merged, at + vec2(0.0, 3.0) * px).r;
		float north = texture(merged, at - vec2(0.0, 3.0) * px).r;
		if (east > NONE && west > NONE) grade.x = (east - west) / (6.0 * texel);
		if (south > NONE && north > NONE) grade.y = (south - north) / (6.0 * texel);
		grade = clamp(grade, vec2(-1.2), vec2(1.2));

		bool covered = here.g > here.r + 0.02;
		float open = here.a;
		float self_low = 0.0;
		float self_weight = 0.0;
		if (covered) {
			self_weight = 1.0 - open;
			self_low = here.b < NONE ? 0.0 : sine2(here.b - here.r, texel * 0.75);
		}
		float visible = 0.0;
		// Turn the fan a little from texel to texel in a 4 by 4 pattern, so
		// twelve spokes read as a soft falloff and not as a star.
		ivec2 cell = ivec2(FRAGCOORD.xy) & ivec2(3);
		float turn = float((cell.x * 5 + cell.y * 7 + cell.x * cell.y * 2) & 15) / 16.0;
		// And slide the taps along their rings, so a fence thinner than a
		// ring is found by its share of texels instead of by none or all.
		float slide = 0.84 + 0.32 * float((cell.x * 3 + cell.y * 13 + 5) & 15) / 16.0;
		for (int d = 0; d < DIRECTIONS; d++) {
			float angle = (float(d) + turn) * TAU / float(DIRECTIONS);
			vec2 dir = vec2(cos(angle), sin(angle));
			vec2 side = vec2(-dir.y, dir.x);
			float slope = dot(grade, dir);
			float cover[6] = float[6](0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
			for (int k = 0; k < SECTORS; k++) {
				float lo = float(k) / float(SECTORS);
				cover[k] = self_weight * clamp((lo + 1.0 / float(SECTORS) - max(self_low, lo)) * float(SECTORS), 0.0, 1.0);
			}
			for (int j = 0; j < STEPS; j++) {
				float reach = REACH[j] * slide;
				vec4 m = texture(merged, at + dir * reach * px);
				if (j == 2 || j == 3) {
					// The middle rings are where a wall or hedge a couple of
					// texels thick hides between taps. Look twice.
					float further = reach * 1.3;
					vec4 n = texture(merged, at + dir * further * px);
					if (n.g > max(n.r, NONE) + 0.02 && n.g > m.g) {
						m = n;
						reach = further;
					}
				}
				float run = texel * reach;
				if (m.r < NONE && m.g < NONE) continue;
				float plane = here.r + slope * run + 0.015;
				// Rising ground is a solid horizon.
				float ground_high = m.r < NONE ? 0.0 : sine2(m.r - plane, run);
				float low = 0.0;
				float high = 0.0;
				float weight = 0.0;
				if (m.g > max(m.r, NONE) + 0.02) {
					float top = m.g;
					if (j >= 3) {
						// Far steps stand for a wide arc. A pole or a wire that
						// one tap happens to hit must not shade all of it, and
						// the edge of a wall still must: take the middle of
						// three tops across the arc.
						float span = reach * 0.3;
						float a = texture(merged, at + (dir * reach + side * span) * px).g;
						float b = texture(merged, at + (dir * reach - side * span) * px).g;
						top = max(min(top, a), min(max(top, a), b));
					}
					weight = 1.0 - m.a;
					// The tap stands for its ring: the near edge of what it
					// found lies closer, the far edge of its underside farther.
					if (m.b < NONE) {
						high = sine2(top - plane, run * 0.72);
					} else {
						low = sine2(m.b - plane, run * 1.45);
						high = sine2(top - plane, run * 0.69);
					}
				}
				for (int k = 0; k < SECTORS; k++) {
					float lo = float(k) / float(SECTORS);
					float hi = lo + 1.0 / float(SECTORS);
					float solid = clamp((min(ground_high, hi) - lo) * float(SECTORS), 0.0, 1.0);
					float band = weight * clamp((min(high, hi) - max(low, lo)) * float(SECTORS), 0.0, 1.0);
					cover[k] = max(cover[k], max(solid, band));
				}
			}
			float blocked = 0.0;
			for (int k = 0; k < SECTORS; k++) blocked += cover[k];
			visible += 1.0 - blocked / float(SECTORS);
		}
		visible = max(visible / float(DIRECTIONS), visibility_floor);

		// Sunlight thinned by the canopy between this patch and the sun.
		// Solid structures are left to the shadow map, which draws them
		// sharply. Cards cannot cast a pool of shade, so the field does.
		float shade = 1.0;
		float level = length(sun.xz);
		if (sun.y > 0.03 && level > 1.0e-4 && sun_reach > 0.0) {
			vec2 toward = sun.xz / level;
			float climb = sun.y / level;
			float path = 0.0;
			float t = 0.0;
			float stride = texel * 0.8;
			for (int i = 0; i < SUN_STEPS; i++) {
				float mid = t + stride * 0.5;
				if (mid > sun_reach) break;
				vec4 m = texture(merged, at + toward * mid / texel * px);
				if (m.a > 0.0) {
					float y = here.r + 0.06 + mid * climb;
					float bottom = m.b < NONE ? m.r : m.b;
					float inside = smoothstep(bottom - 0.15, bottom + 0.2, y) * (1.0 - smoothstep(m.g - 0.3, m.g + 0.05, y));
					path += inside * stride * sqrt(1.0 + climb * climb) * (1.0 - m.a);
				}
				t += stride;
				stride *= 1.5;
			}
			shade = max(exp(-canopy_density * path), sun_floor);
			// A low sun rakes through far more leaf than the march covers.
			shade = mix(1.0, shade, smoothstep(0.03, 0.2, sun.y));
		}

		// Local height of whatever stands here, for shading foliage by its
		// depth below the crown. Widened so it does not flicker leaf to leaf.
		float rise = max(here.g - here.r, 0.0);
		for (int i = 0; i < 4; i++) {
			float angle = float(i) * TAU * 0.25;
			vec4 m = texture(merged, at + vec2(cos(angle), sin(angle)) * 2.0 * px);
			if (m.r > NONE && m.a > 0.0) rise = max(rise, (m.g - here.r) * 0.85);
		}
		COLOR = vec4(visible, shade, rise, here.r);
	}
}
