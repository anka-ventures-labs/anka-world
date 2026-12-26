shader_type spatial;
render_mode cull_disabled, shadows_disabled;
// What a traffic light shows. One quad each. INSTANCE_CUSTOM.x: 0 red, 1 amber, 2 green, 3 what people see, 4 no lamp but the yellow sign that warns of them. y: how brightly it burns, 0 to 1. For people z is 1 for the hand and
// 2 for the one who walks, and w the number of seconds beside it, or -1.
// Times a white card in the same light.
uniform float power = 3.0;
varying flat vec4 says;

const vec3 RED = vec3(1.0, 0.03, 0.012);
const vec3 AMBER = vec3(1.0, 0.33, 0.0);
const vec3 GREEN = vec3(0.0, 0.92, 0.52);
const vec3 HAND = vec3(1.0, 0.24, 0.01);
const vec3 WALKER = vec3(0.92, 0.97, 1.0);

void vertex() {
	says = INSTANCE_CUSTOM;
	// A lamp that burns is never smaller than a pixel and a half: it is what one looks for from afar.
	if (says.x < 2.5 && says.y > 0.01) {
		float away = distance(MODEL_MATRIX[3].xyz, CAMERA_POSITION_WORLD);
		float pixel = away * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
		VERTEX.xy *= max(1.0, pixel * 1.5 / length(MODEL_MATRIX[0].xyz));
	}
}

// Distance to a stroke from a to b that is r thick.
float stroke(vec2 p, vec2 a, vec2 b, float r) {
	vec2 d = b - a;
	return length(p - a - d * clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0)) - r;
}

float person(vec2 p) {
	float d = length(p - vec2(0.03, 0.40)) - 0.065;
	d = min(d, stroke(p, vec2(0.02, 0.24), vec2(-0.01, 0.0), 0.062));          // trunk
	d = min(d, stroke(p, vec2(0.03, 0.27), vec2(-0.14, 0.15), 0.028));         // arms
	d = min(d, stroke(p, vec2(-0.14, 0.15), vec2(-0.17, 0.02), 0.024));
	d = min(d, stroke(p, vec2(0.04, 0.27), vec2(0.13, 0.13), 0.028));
	d = min(d, stroke(p, vec2(0.13, 0.13), vec2(0.21, 0.08), 0.024));
	d = min(d, stroke(p, vec2(-0.01, -0.02), vec2(-0.05, -0.22), 0.04));       // legs
	d = min(d, stroke(p, vec2(-0.05, -0.22), vec2(-0.12, -0.42), 0.032));
	d = min(d, stroke(p, vec2(0.0, -0.02), vec2(0.09, -0.2), 0.04));
	return min(d, stroke(p, vec2(0.09, -0.2), vec2(0.13, -0.42), 0.032));
}

float hand(vec2 p) {
	float d = stroke(p, vec2(-0.02, -0.06), vec2(-0.02, -0.2), 0.13);
	d = min(d, stroke(p, vec2(-0.125, 0.0), vec2(-0.155, 0.26), 0.029));
	d = min(d, stroke(p, vec2(-0.055, 0.02), vec2(-0.065, 0.38), 0.031));
	d = min(d, stroke(p, vec2(0.02, 0.02), vec2(0.03, 0.39), 0.031));
	d = min(d, stroke(p, vec2(0.09, 0.0), vec2(0.115, 0.31), 0.029));
	d = min(d, stroke(p, vec2(0.08, -0.16), vec2(0.23, 0.08), 0.034));         // thumb
	return min(d, stroke(p, vec2(-0.02, -0.25), vec2(-0.02, -0.38), 0.105));
}

// Seven strokes, as such a display has them.
float digit(vec2 p, int n) {
	int lit[10] = {63, 6, 91, 79, 102, 109, 125, 7, 127, 111};
	vec2 at[6] = {vec2(-0.075, 0.17), vec2(0.075, 0.17), vec2(0.075, 0.0), vec2(0.075, -0.17), vec2(-0.075, -0.17), vec2(-0.075, 0.0)};
	float d = 1.0;
	for (int k = 0; k < 7; k++) {
		if ((lit[n] >> k & 1) == 0) continue;
		vec2 a = k == 6 ? at[5] : at[k];
		vec2 b = k == 6 ? at[2] : at[(k + 1) % 6];
		d = min(d, stroke(p, mix(a, b, 0.12), mix(a, b, 0.88), 0.014));
	}
	return d;
}

void fragment() {
	vec2 p = vec2(UV.x - 0.5, 0.5 - UV.y);
	ROUGHNESS = 0.2;
	if (says.x > 3.5) {
		// A square on its corner, with a black line round it, in the yellow-green that American roads keep for people.
		float edge = 0.5 - abs(p.x) - abs(p.y);
		if (edge < 0.0) discard;
		float soft = fwidth(p.y);
		float black = min(person(p * 1.55), abs(edge - 0.045) - 0.011);
		ALBEDO = mix(vec3(0.42, 0.66, 0.02), vec3(0.01), smoothstep(soft, -soft, black));
		ROUGHNESS = 0.5;
	} else if (says.x > 2.5) {
		float soft = fwidth(p.y);
		vec2 q = vec2(p.x * 1.15 + 0.27, p.y);
		float shape = says.z > 1.5 ? person(q) : says.z > 0.5 ? hand(q) : 1.0;
		ALBEDO = vec3(0.006);
		EMISSION = (says.z > 1.5 ? WALKER : HAND) * smoothstep(soft, -soft, shape);
		int n = int(says.w + 0.5);
		if (says.w >= 0.0) {
			float left = n >= 10 ? digit(vec2(p.x * 1.15 - 0.13, p.y), n / 10 % 10) : 1.0;
			EMISSION += HAND * smoothstep(soft, -soft, min(left, digit(vec2(p.x * 1.15 - 0.36, p.y), n % 10)));
		}
		EMISSION *= power * says.y;
	} else {
		float r = length(p) * 2.0;
		if (r > 1.0) discard;
		vec3 tone = says.x < 0.5 ? RED : says.x < 1.5 ? AMBER : GREEN;
		// Unlit glass is nearly black under its visor, with a hint of its colour.
		ALBEDO = tone * 0.05 + 0.012;
		EMISSION = tone * power * says.y * mix(1.0, 0.75, r * r);
	}
}
