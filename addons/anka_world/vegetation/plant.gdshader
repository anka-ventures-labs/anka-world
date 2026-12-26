shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, world_vertex_coords;
// A plant drawn as a kit: many small cards cut from one atlas plate and set
// in the round by kit.gd, instanced by stand.gd. One instance is one plant.
// Its transform puts the kit's unit dome over the plant (x and z scale to
// its radius, y to its height), its colour is the plant's tint and its
// custom data is a seed, how cured it is, and two spare values.
//
// Light comes from the environment field, from the shadow map and from how
// deep inside the dome a card sits, which the mesh knows. Nothing is
// darkened by a painted gradient.
#include "res://addons/anka_world/environment/foliage.gdshaderinc"
#include "vegetation.gdshaderinc"
#include "cover.gdshaderinc"

uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float cutoff = 0.25;
// Region art: how the plate's flat-lit colour becomes a leaf in the sun.
uniform float leaf_power = 1.0;
uniform vec3 leaf_filter = vec3(1.0);
// Fresh and cured ends of the instance's cure value.
uniform vec3 cured_filter = vec3(1.0);
// Albedo from the foot of the plant to its tips. Wood and old growth below.
uniform vec2 leaf_tone = vec2(0.85, 1.1);
uniform vec3 backlight = vec3(0.29, 0.34, 0.13);
// Light of the sky that comes through a leaf from behind, as planting/leaf.gdshader has it: light on level ground, none unless a place brings it.
uniform vec3 daylight = vec3(0.0);
// Sky and sun a leaf at the very core of the dome still receives, and how
// far from the core, in dome units, a leaf is in the open.
uniform vec2 core_light = vec2(0.42, 0.5);
uniform vec2 core_reach = vec2(0.12, 0.8);
// Sky share at the foot of a plant the field does not reach.
uniform float deep = 0.55;
// Tip travel in a steady breeze, metres, and how much the whole plant
// leans with a slow gust against how much each card flutters.
uniform float sway = 0.055;
uniform float flutter = 0.35;
uniform float seconds = 0.0;
uniform float storm = 0.0;
// How fully a part of the plant that would stand in or beyond a wall or
// building is held back on its own side of it, and how far its low parts
// fold back off paving. Zero leaves the kit as built. Needs the cover mask
// bound (cover.gd bind); without it nothing gives way.
uniform vec2 give_way = vec2(1.0, 0.8);
// How far the foot may be raised to meet the ground the field measured,
// as a share of the plant's height. Far forms are often rooted below it.
uniform float plant_lift = 0.5;
// How far a plant follows the ground it spreads over: 1 for a mat that
// creeps, 0 for one that stands on its stem. Up to a steep dune's slope.
uniform float drape = 0.0;

varying vec3 crown_normal;
varying vec3 place;
varying vec4 detail;
varying float far_share;
varying float cure;

void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	float height = length(MODEL_MATRIX[1].xyz);
	detail = CUSTOM0;
	cure = INSTANCE_CUSTOM.y;
	far_share = anka_stand_far(root);
	// Stand the kit on the measured ground where the field reaches.
	vec2 reach = anka_field_reach(root);
	if (reach.x > 0.0) {
		float ground = anka_field(root).w;
		float lift = clamp(ground - root.y, 0.0, plant_lift * height) * reach.x;
		float share = clamp((VERTEX.y - root.y) / max(height, 0.01), 0.0, 1.0);
		VERTEX.y += lift * (1.0 - share);
		if (drape > 0.0) {
			float far = length(VERTEX.xz - root.xz) * 0.7;
			VERTEX.y += drape * reach.x * clamp(anka_field(vec3(VERTEX.x, root.y, VERTEX.z)).w - ground, -far, far);
		}
	}
	// A plant rooted on open ground does not grow through a wall beside it
	// or lie on the paving at its foot. One rooted on a structure or on
	// paving (a roof garden, a planter) was put there and is left alone.
	// Each point is walked out from the stem and stops short of the first
	// structure on its way, so a card cannot step over a thin wall.
	float free = 1.0 - anka_cover_blocked(root.xz).y;
	if (free > 0.5 && give_way.x + give_way.y > 0.0) {
		float limit = 1.0;
		vec2 blocked = vec2(0.0);
		for (int i = 1; i <= 4; i++) {
			blocked = anka_cover_blocked(mix(root.xz, VERTEX.xz, float(i) * 0.25));
			if (blocked.x > 0.5) {
				limit = mix(1.0, float(i - 1) * 0.25, give_way.x);
				blocked.y = 0.0;
				break;
			}
		}
		float low = 1.0 - smoothstep(0.12, 0.45, CUSTOM0.w);
		limit *= 1.0 - blocked.y * low * give_way.y;
		VERTEX.xz = mix(root.xz, VERTEX.xz, limit);
	}
	// The same gusts as far forms that sway on world position, so a plant
	// does not change its motion when it changes form.
	vec2 p = root.xz;
	float gust = sin(seconds * 1.36 + dot(p, vec2(0.24, 0.39)));
	float own = sin(seconds * 3.7 + dot(VERTEX.xz, vec2(1.14, 0.66)) + 6.2832 * CUSTOM0.z);
	float tip = CUSTOM0.y * CUSTOM0.y * (1.0 + storm * 2.61);
	VERTEX.x += tip * sway * (gust + flutter * sin(seconds * 3.48 + p.y + 4.0 * CUSTOM0.z));
	VERTEX.z += tip * sway * (0.67 * gust + flutter * 0.6 * own);
	place = VERTEX;
	// The leaves of a mat look up, not outward like those of a round bush.
	float mat_ = drape * clamp(1.0 - height / max(length(MODEL_MATRIX[0].xyz), 0.01), 0.0, 1.0);
	NORMAL = normalize(mix(normalize(NORMAL), vec3(0.0, 1.0, 0.0), mat_));
	crown_normal = (VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
}

void fragment() {
	// The far form keeps the other fragments of this plant.
	if (far_share > anka_dither(FRAGCOORD.xy)) {
		discard;
	}
	vec4 leaf = texture(atlas, UV, -0.5);
	float crown = detail.w;
	vec3 tint = pow(leaf.rgb * COLOR.rgb, vec3(leaf_power));
	tint *= mix(leaf_filter, cured_filter, cure) * mix(leaf_tone.x, leaf_tone.y, crown);
	ALBEDO = tint;
	// Rounded over the dome on both faces of a card, as far forms are.
	NORMAL = normalize(crown_normal);
	BACKLIGHT = tint * backlight;
	EMISSION = anka_through_leaves(tint, backlight, daylight * anka_field_surface(place, vec3(0.0, 1.0, 0.0)).x, 0.5 - 0.5 * (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	ALPHA = leaf.a;
	ALPHA_SCISSOR_THRESHOLD = cutoff;
	vec2 light = anka_foliage_light(place, crown, deep);
	// Leaves nearer the core have more of the plant between them and the
	// sky. Measured across the dome at this fragment, so one wide card is
	// deep in its middle and open at its edges and top.
	float open = smoothstep(core_reach.x, core_reach.y, length(vec3(UV2.x, crown * 0.9, UV2.y)));
	light *= mix(core_light, vec2(1.0), open);
	vec2 cover = anka_field_occlusion(light.x, light.y);
	AO = cover.x;
	AO_LIGHT_AFFECT = cover.y;
}
