shader_type spatial;
render_mode skip_vertex_transform, cull_back;
// One bit of what a strike throws off: a chip, a splinter, a shard, a clod, a spark, a drop, a blade of grass or a thread.
// The instance's transform is not a place and a turn. Its columns are the speed at the start; when it meets the ground, how
// long it lasts and when it was born; the ground's normal (x, z) and its size; and where it starts.
// INSTANCE_CUSTOM: its own number, drag, kind. The way through the air is `flown` in impact.gd.

const float GRAVITY = 9.81;
// For each kind its shape, how much of its speed it keeps off the ground, and along it. By eye.
const vec3 SHAPE[7] = vec3[](vec3(1.0, 0.72, 0.45), vec3(1.0, 0.13, 0.09), vec3(1.0, 0.75, 0.07), vec3(1.0, 0.85, 0.75), vec3(1.0),
	vec3(1.0), vec3(1.0, 0.1, 0.03));
const float BOUNCE[7] = float[](0.3, 0.2, 0.3, 0.12, 0.45, 0.0, 0.0);
const float GRIP[7] = float[](0.55, 0.4, 0.6, 0.35, 0.7, 0.0, 0.0);
const float SHUTTER = 0.012; // s, how long a streak a spark or a drop leaves

uniform float clock = 0.0;
uniform float spark_light = 8.0; // in the scene's units of light
varying flat vec3 glow;
varying flat float kind;

mat3 turned(vec3 axis, float angle) {
	float c = cos(angle);
	float s = sin(angle);
	vec3 a = axis * (1.0 - c);
	return mat3(a * axis.x + vec3(c, axis.z * s, -axis.y * s), a * axis.y + vec3(-axis.z * s, c, axis.x * s), a * axis.z + vec3(axis.y * s, -axis.x * s, c));
}

void vertex() {
	vec3 speed = MODEL_MATRIX[0].xyz;
	float lands = MODEL_MATRIX[1].x;
	float last = MODEL_MATRIX[1].y;
	float age = clock - MODEL_MATRIX[1].z;
	float size = MODEL_MATRIX[2].z;
	vec3 at = MODEL_MATRIX[3].xyz;
	float some = INSTANCE_CUSTOM.x;
	float drag = INSTANCE_CUSTOM.y;
	kind = INSTANCE_CUSTOM.z;
	int k = int(kind + 0.5);
	bool streak = k == 4 || k == 5;

	float t = clamp(age, 0.0, lands);
	float e = exp(-drag * t);
	float s = (1.0 - e) / drag;
	at += speed * s - vec3(0.0, GRAVITY * (t - s) / drag, 0.0);
	speed = speed * e - vec3(0.0, GRAVITY * s, 0.0);
	float spin = t;
	bool alive = age >= 0.0 && age < last;
	if (age > lands) { // up once more, and then it lies there
		vec3 up = vec3(MODEL_MATRIX[2].x, 0.0, MODEL_MATRIX[2].y);
		up.y = sqrt(max(1.0 - dot(up, up), 0.0));
		float into = -dot(speed, up);
		speed = (speed + up * into) * GRIP[k] + up * into * BOUNCE[k];
		float again = 2.0 * into * BOUNCE[k] / (GRAVITY * up.y);
		float now = min(age - lands, again);
		at += speed * now - vec3(0.0, 0.5 * GRAVITY * now * now, 0.0);
		speed.y -= GRAVITY * now;
		spin += now * 0.5;
		if (streak && age - lands >= again) alive = false;
	}

	float share = clamp(age / last, 0.0, 1.0);
	vec4 seen = VIEW_MATRIX * vec4(at, 1.0);
	float pixel = 2.0 * max(-seen.z, 0.0) / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	glow = vec3(0.0);
	vec3 p;
	vec3 n;
	if (streak) {
		vec3 along = normalize(speed + vec3(0.0, -1e-4, 0.0));
		vec3 side = normalize(cross(along, abs(along.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
		mat3 to = mat3(along, side, cross(along, side));
		float thick = size * (1.0 - 0.6 * share);
		float wide = max(thick, pixel); // thinner than a pixel it would flicker: wider then, and dimmer
		vec3 shape = vec3(max(length(speed) * SHUTTER, wide), wide, wide);
		p = to * (VERTEX * shape);
		n = to * normalize(NORMAL / shape);
		if (k == 4) {
			float cool = share + 0.25 * some;
			glow = mix(vec3(1.0, 0.86, 0.6), vec3(1.0, 0.28, 0.05), smoothstep(0.15, 0.95, cool)) * COLOR.rgb;
			glow *= spark_light * (1.0 - smoothstep(0.5, 1.0, share)) * thick / wide;
		}
	} else {
		vec3 axis = normalize(vec3(sin(some * 91.7), sin(some * 57.3 + 1.0), sin(some * 33.1 + 2.0)) + 0.01);
		mat3 to = turned(axis, some * 40.0 + spin * mix(-28.0, 28.0, fract(some * 7.7)));
		vec3 shape = SHAPE[k] * size * smoothstep(1.0, 0.85, share); // it shrinks away, it does not vanish
		p = to * (VERTEX * shape);
		n = to * normalize(NORMAL / SHAPE[k]);
	}
	if (!alive) p = vec3(0.0) ;
	VERTEX = (VIEW_MATRIX * vec4(at + p, 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}

void fragment() {
	NORMAL = normalize(NORMAL);
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.9;
	SPECULAR = 0.3;
	if (kind > 1.5 && kind < 2.5) { // glass glitters as its faces turn past the sun
		ROUGHNESS = 0.12;
		SPECULAR = 1.0;
	} else if (kind > 4.5 && kind < 5.5) {
		ROUGHNESS = 0.2;
		SPECULAR = 0.6;
	}
	EMISSION = glow;
}
