shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, specular_disabled, skip_vertex_transform;
// One soft disc of a burst, facing the eye: smoke and dust lit by the scene like a torn ball, fire that glows by its heat,
// or the flash. INSTANCE_CUSTOM: its own number, heat, age in seconds, kind (0 smoke, 1 dust, 2 fire, 3 flash).

uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform sampler2D depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform float fire_light = 9.0; // in the scene's units of light
uniform float flash_light = 30.0;

varying flat vec4 own;
varying flat float size;

void vertex() {
	own = INSTANCE_CUSTOM;
	size = length(MODEL_MATRIX[0].xyz);
	float turn = own.x * 6.2832 + (own.x - 0.5) * 0.25 * log(1.0 + own.z) * 3.0;
	vec2 at = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * VERTEX.xy * 2.0 * size;
	VERTEX = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz + vec3(at, 0.0);
	NORMAL = vec3(cos(turn), sin(turn), 0.0); // carries the turn: the ball's own normal is made below
}

float grain(vec2 at) {
	return texture(noise, at).r * 0.75 + texture(noise, at * 2.7 + own.x * 5.0).r * 0.25;
}

void fragment() {
	vec2 at = UV * 2.0 - 1.0;
	vec2 look = UV * 0.42 + vec2(own.x * 7.31, own.x * 3.17) + own.z * 0.004;
	float torn = grain(look);
	float off = length(at) + (0.5 - torn) * 0.75;
	float body = 1.0 - smoothstep(0.45, 1.0, off);
	body *= 1.0 - smoothstep(0.8, 1.0, length(at)); // never cut by the disc's square
	// A ball with lumps on it.
	vec2 slope = vec2(grain(look + vec2(0.03, 0.0)) - torn, grain(look + vec2(0.0, 0.03)) - torn) * 3.5;
	vec2 lean = (at + slope) * vec2(1.0, -1.0);
	vec2 turn = normalize(NORMAL.xy);
	lean = vec2(lean.x * turn.x - lean.y * turn.y, lean.x * turn.y + lean.y * turn.x);
	NORMAL = normalize(vec3(lean, 0.75));

	float alpha = body * COLOR.a;
	ALBEDO = COLOR.rgb * (0.75 + 0.5 * torn);
	if (own.w > 2.5) {
		// Torn into tongues of unlike length, white inside and orange where it ends. A plain ball looks like a lamp.
		float ray = texture(noise, at / max(length(at), 0.001) * 0.13 + own.x * 3.7).r;
		float reach = mix(0.4, 1.0, smoothstep(0.3, 0.7, ray)) - (0.5 - torn) * 0.5;
		float heart = max(1.0 - length(at) / max(reach, 0.1), 0.0);
		alpha = smoothstep(0.0, 0.35, heart) * (1.0 - smoothstep(0.8, 1.0, length(at)));
		ALBEDO = vec3(0.0);
		EMISSION = mix(vec3(1.0, 0.42, 0.12), vec3(1.0, 0.97, 0.92), smoothstep(0.1, 0.55, heart)) * flash_light * (0.05 + heart * heart);
	} else if (own.w > 1.5) {
		// Hot in the folds, dark where it has cooled.
		float heat = clamp(own.y * 1.5 + (torn - 0.55) * 1.6 - 0.35 * dot(at, at), 0.0, 1.0);
		EMISSION = mix(vec3(1.0, 0.2, 0.03), vec3(1.0, 0.78, 0.42), smoothstep(0.3, 1.0, heat)) * heat * heat * fire_light;
	}
	// Soft where it meets the ground and walls, and just before the eye.
	float seen = texture(depth, SCREEN_UV).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec4 there = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, seen * 2.0 - 1.0, 1.0);
#else
	vec4 there = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, seen, 1.0);
#endif
	float gap = VERTEX.z - there.z / there.w;
	alpha *= smoothstep(0.0, own.w > 1.5 && own.w < 2.5 ? 0.1 : size * 0.4, gap) * smoothstep(0.1, 0.5, -VERTEX.z);
	ALPHA = alpha;
}

void light() {
	// Light goes round and through smoke, so the far side is dim and not black.
	DIFFUSE_LIGHT += (0.25 + 0.75 * clamp(dot(NORMAL, LIGHT) * 0.5 + 0.5, 0.0, 1.0)) * ATTENUATION * LIGHT_COLOR / PI;
}
