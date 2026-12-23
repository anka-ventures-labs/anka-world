shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;

// Rain running down a pane, seen from inside, in metres across and up the glass. Only a windscreen is swept.
// The arcs, the runnels and the wet film come from the time of the simulation, so a paused picture stands still.
uniform bool unswept = false;
uniform bool driver = false;
// The driver's pane sinks along its own curve, as in glazing.gdshader.
uniform float open;
uniform vec2 axis;
uniform float travel;
uniform vec2 belt = vec2(-10., 0.);
varying vec3 at;
uniform vec4 left_pivot;
uniform vec4 right_pivot;
uniform vec2 arc;
uniform vec4 sweep; // phase, rate, age at park, previous return rate
uniform float seconds;
uniform float rain;
uniform float drift;
uniform float travel_phase;
uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;

// Forward+ uses reversed Z. Reject the entire bilinear footprint if even
// one texel belongs to the cockpit or to a blade just outside the pane.
bool beyond_glass(vec2 uv, float limit) {
	ivec2 size = textureSize(scene_depth, 0);
	ivec2 p = ivec2(floor(uv * vec2(size) - 0.5));
	if (any(lessThan(p, ivec2(0))) || any(greaterThanEqual(p + 1, size))) return false;
	float a = max(texelFetch(scene_depth, p, 0).r, texelFetch(scene_depth, p + ivec2(1, 0), 0).r);
	float b = max(texelFetch(scene_depth, p + ivec2(0, 1), 0).r, texelFetch(scene_depth, p + 1, 0).r);
	return max(a, b) < limit;
}

float sweep_age(vec2 pos, vec4 pivot) {
	vec2 d = pos - pivot.xy;
	float r = length(d);
	if (r < pivot.z || r > pivot.w) return 20.0;
	// How far along its stroke, 0 to 2, whichever way it goes.
	float a = (mod(atan(d.y, d.x) - arc.x + PI, TAU) - PI) / arc.y;
	if (a < 0.0 || a > 2.0) return 20.0;
	float pass_phase = acos(clamp(1.0 - a, -1.0, 1.0));
	if (sweep.y < 0.1 || sweep.x < pass_phase) return sweep.z + pass_phase / sweep.w;
	float last = sweep.x < TAU - pass_phase ? pass_phase : TAU - pass_phase;
	return (sweep.x - last) / sweep.y;
}

vec3 water_hash(vec2 p) {
	vec3 v = fract(p.xyx * vec3(0.1031, 0.103, 0.0973));
	v += dot(v, v.yzx + 33.33);
	return fract((v.xxy + v.yzz) * v.zyx);
}

vec3 bead(vec2 pos, float density, float run, float offset_y, float age, float strength) {
	vec2 cell = pos * density;
	cell.y -= offset_y;
	cell.x += 0.17 * sin(cell.y * 0.88 + cell.x * 0.21) * abs(run);
	vec3 rnd = water_hash(floor(cell));
	vec2 d = fract(cell) - 0.5 - (rnd.yz - 0.5) * 0.69;
	float life = fract(seconds * (0.42 + 0.3 * rnd.x) + rnd.z * 8.0);
	float wet = smoothstep(0.0, 0.09, life) * (1.0 - smoothstep(0.62, 1.0, life));
	float fresh = smoothstep(0.04, 0.21, age - rnd.y * (1.29 - 0.92 * rain));
	float radius = (0.056 + 0.14 * rnd.x * rnd.x) * sqrt(wet * fresh);
	d.y *= 0.80 + 0.35 * rnd.z;
	d.x += 0.015 * sin(d.y * 31.0 + rnd.x * 76.0);
	float alpha = (1.0 - smoothstep(radius * 0.36, radius + 0.029, length(d)))
		* smoothstep(0.009, 0.041, radius) * strength;
	float tail = d.y * sign(run);
	if (tail < 0.0) alpha += 0.23 * exp(-abs(d.x) * 40.0 + tail * 6.0) * abs(run) * fresh * wet;
	return vec3(d / max(0.047, radius), alpha);
}

void vertex() {
	// The drops ride the glass: the pattern keeps its place on it.
	if (driver) {
		float a = travel * open;
		vec2 d = VERTEX.xy - axis;
		VERTEX.xy = axis + vec2(cos(a) * d.x - sin(a) * d.y, sin(a) * d.x + cos(a) * d.y);
	}
	at = VERTEX;
}

void fragment() {
	vec2 pos = UV;
	if (at.y < belt.x + belt.y * at.z) discard;
	float age = unswept ? 20.0 : min(sweep_age(pos, left_pivot), sweep_age(pos, right_pivot));
	vec3 b = bead(pos, 43.0, 0.0, 0.0, age, 0.97);
	vec3 c = bead(pos + 42.4, 93.0, 0.02, seconds * 0.02, age, 0.68);
	if (c.z > b.z) b = c;
	c = bead(pos + 18.0, 26.0, drift, travel_phase, age, 0.92);
	if (c.z > b.z) b = c;

	vec3 seed = water_hash(vec2(floor(pos.x * 17.0), 41.7));
	float u = fract(pos.x * 17.0) - 0.22 - 0.56 * seed.y
		+ 0.031 * sin(pos.y * 53.0 + seed.z * 41.0) + 0.056 * sin(pos.y * 17.0);
	float v = fract(pos.y * 2.86 - travel_phase * (0.27 + seed.x * 0.43) + seed.z);
	if (drift < 0.0) v = 1.0 - v;
	float trail = exp(-abs(u) * 36.0) * smoothstep(0.58, 0.98, v);
	float head = exp(-length(vec2(u * 15.0, (v - 0.977) * 57.0)));
	float flow = smoothstep(0.02, 0.74, age) * smoothstep(0.29, 0.77, seed.x)
		* smoothstep(0.1, 0.52, abs(drift));
	float runnel = (0.53 * trail + 1.5 * head) * flow;
	if (runnel > b.z) b = vec3(u * 13.0, head * 0.54, runnel);

	float water = clamp(b.z * rain, 0.0, 1.0);
	float ring = floor(length(pos - left_pivot.xy) * 900.0);
	float film = unswept ? 0.0 : rain * 0.047 * exp(-age * 4.0) * (0.26 + water_hash(vec2(ring)).x);
	if (water <= 0.015) water = 0.0;
	if (water == 0.0 && film < 0.0001) discard;

	vec4 guard = PROJECTION_MATRIX * vec4(0.0, 0.0, VERTEX.z - 0.08, 1.0);
	float limit = guard.z / guard.w;
	if (textureLod(scene_depth, SCREEN_UV, 0.0).r >= limit) discard;

	vec3 here = textureLod(scene_color, SCREEN_UV, 0.0).rgb;
	// Keep highlights and streaks dim on unlit sections of the road.
	float light = mix(0.09, 1.0, smoothstep(0.0, 0.22, dot(here, vec3(0.21, 0.72, 0.07))));
	vec3 lens = vec3(0.0);
	if (water > 0.0) {
		// Screen Y runs down.
		vec2 offset = clamp(b.xy, vec2(-1.0), vec2(1.0)) * vec2(-0.006, 0.012);
		vec2 uv = SCREEN_UV + offset;
		vec3 through = beyond_glass(uv, limit) ? textureLod(scene_color, uv, 0.0).rgb : here;
		float glint = exp(-6.0 * length(b.xy - vec2(-0.18, -0.49)));
		lens = through * clamp(0.77 - 0.3 * b.y, 0.0, 1.2)
			+ vec3(0.82, 0.92, 1.0) * (0.021 + glint * 1.06) * light;
	}
	// Apply the residual film after the lens. Leave transparent scenery
	// and falling rain underneath everywhere else.
	float weight = water * (1.0 - film);
	ALPHA = weight + film;
	ALBEDO = (lens * weight + vec3(0.53, 0.63, 0.68) * light * film) / ALPHA;
}
