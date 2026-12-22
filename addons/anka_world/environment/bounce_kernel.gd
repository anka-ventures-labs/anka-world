extends RefCounted
## Compute kernel for bounce.gd. Kept as text so an exported game carries it
## without an import step. Everything is in the volume's own frame, metres.
## Light is irradiance over pi: a white surface facing a sun of energy 1
## has radiance 1, the unit the renderer's lights use.

const CODE := """#version 450
layout(local_size_x = 64, local_size_y = 1, local_size_z = 1) in;

struct Tri { vec4 a; vec4 e1; vec4 e2; };
struct Hit { float t; uint tri; uint direct; uint spare; };
struct Box { vec4 low; vec4 step; ivec4 n; ivec4 first; };
struct Lamp { vec4 at; vec4 light; vec4 cone; };

layout(set = 0, binding = 0, std430) restrict readonly buffer Tris { Tri tris[]; };
layout(set = 0, binding = 1, std430) restrict readonly buffer Cells { uint cells[]; };
layout(set = 0, binding = 2, std430) restrict readonly buffer Refs { uint refs[]; };
layout(set = 0, binding = 3, std430) restrict buffer Hits { Hit hits[]; };
layout(set = 0, binding = 4, std140) uniform Setup {
	vec4 grid_low;    // xyz, cell side
	ivec4 grid_n;     // xyz, rays per probe
	vec4 sun_dir;     // towards the sun
	vec4 sun;
	vec4 sky;
	vec4 ground;      // albedo of whatever lies past the captured geometry
	ivec4 counts;     // lamps, boxes, atlas columns per side, probes
	vec4 atlas;       // one over the atlas size
	Box boxes[4];
	Lamp lamps[24];
};
layout(set = 0, binding = 5) uniform sampler3D before;
layout(set = 0, binding = 6, rgba16f) uniform restrict writeonly image3D after;

layout(push_constant, std430) uniform Push { int mode; int first; int count; int spare; } push;

const float PI = 3.14159265;

vec3 ray_dir(int i, int n) {
	float y = 1.0 - (2.0 * float(i) + 1.0) / float(n);
	float r = sqrt(max(1.0 - y * y, 0.0));
	float a = float(i) * 2.39996323;
	return vec3(cos(a) * r, y, sin(a) * r);
}

// Nearest triangle along a ray, or anything at all within reach for a
// shadow. Walks the cells of a uniform grid.
bool trace(vec3 from, vec3 dir, float reach, bool any_hit, out float t, out uint which) {
	t = reach;
	which = 0u;
	bool found = false;
	vec3 low = grid_low.xyz;
	float side = grid_low.w;
	vec3 high = low + vec3(grid_n.xyz) * side;
	vec3 inv = 1.0 / mix(dir, vec3(1e-7), lessThan(abs(dir), vec3(1e-7)));
	vec3 ta = (low - from) * inv;
	vec3 tb = (high - from) * inv;
	vec3 near = min(ta, tb);
	vec3 far = max(ta, tb);
	float enter = max(max(near.x, near.y), max(near.z, 0.0));
	float leave = min(min(far.x, far.y), far.z);
	if (leave <= enter) return false;
	vec3 p = from + dir * (enter + 1e-4);
	ivec3 c = clamp(ivec3(floor((p - low) / side)), ivec3(0), grid_n.xyz - 1);
	ivec3 turn = ivec3(sign(inv));
	vec3 next = (low + (vec3(c) + max(vec3(turn), 0.0)) * side - from) * inv;
	vec3 delta = abs(inv) * side;
	for (int guard = 0; guard < 1024; guard++) {
		int id = c.x + grid_n.x * (c.y + grid_n.y * c.z);
		for (uint k = cells[id]; k < cells[id + 1]; k++) {
			uint i = refs[k];
			vec3 e1 = tris[i].e1.xyz;
			vec3 e2 = tris[i].e2.xyz;
			vec3 q = cross(dir, e2);
			float det = dot(e1, q);
			if (abs(det) < 1e-12) continue;
			vec3 s = from - tris[i].a.xyz;
			float u = dot(s, q) / det;
			if (u < 0.0 || u > 1.0) continue;
			vec3 w = cross(s, e1);
			float v = dot(dir, w) / det;
			if (v < 0.0 || u + v > 1.0) continue;
			float d = dot(e2, w) / det;
			if (d > 1e-4 && d < t) {
				t = d;
				which = i;
				found = true;
				if (any_hit) return true;
			}
		}
		float exit = min(next.x, min(next.y, next.z));
		if (t <= exit || exit > leave) break;
		if (next.x <= next.y && next.x <= next.z) { c.x += turn.x; next.x += delta.x; }
		else if (next.y <= next.z) { c.y += turn.y; next.y += delta.y; }
		else { c.z += turn.z; next.z += delta.z; }
		if (any(lessThan(c, ivec3(0))) || any(greaterThanEqual(c, grid_n.xyz))) break;
	}
	return found;
}

vec3 probe_at(int probe, out ivec3 cell, out int box) {
	box = 0;
	for (int i = 1; i < counts.y; i++) if (probe >= boxes[i].first.x) box = i;
	int k = probe - boxes[box].first.x;
	ivec3 n = boxes[box].n.xyz;
	cell = ivec3(k % n.x, (k / n.x) % n.y, k / (n.x * n.y));
	return boxes[box].low.xyz + (vec3(cell) + 0.5) * boxes[box].step.xyz;
}

// Direct light on a surface, as the renderer's own lights would give it.
vec3 direct(vec3 at, vec3 normal) {
	vec3 sum = vec3(0.0);
	vec3 from = at + normal * 0.01;
	float t;
	uint tri;
	float facing = dot(normal, sun_dir.xyz);
	if (facing > 0.0 && dot(sun.rgb, vec3(1.0)) > 0.0 && !trace(from, sun_dir.xyz, 1e4, true, t, tri))
		sum += sun.rgb * facing;
	for (int i = 0; i < counts.x; i++) {
		vec3 to = lamps[i].at.xyz - from;
		float d = length(to);
		float range = lamps[i].at.w;
		to /= max(d, 1e-4);
		facing = dot(normal, to);
		if (d >= range || facing <= 0.0) continue;
		float fall = d / range;
		fall *= fall;
		fall = max(1.0 - fall * fall, 0.0);
		float level = fall * fall * pow(max(d, 1e-4), -lamps[i].cone.z);
		if (lamps[i].cone.x > -1.0) {
			float c = max(to.y, lamps[i].cone.x);
			level *= 1.0 - pow(max(1e-4, (1.0 - c) / (1.0 - lamps[i].cone.x)), lamps[i].cone.y);
		}
		// The shade of a fitting is not an obstacle to its own light.
		if (level * dot(lamps[i].light.rgb, vec3(1.0)) < 1e-4 || trace(from, to, d - 0.35, true, t, tri)) continue;
		sum += lamps[i].light.rgb * (level * facing);
	}
	return sum;
}

// Light arriving at a surface from everywhere but the sun and lamps, from
// the last pass. Outside every box it is open sky.
vec3 around(vec3 at, vec3 normal) {
	for (int i = 0; i < counts.y; i++) {
		vec3 q = (at + normal * 0.6 * min(boxes[i].step.x, min(boxes[i].step.y, boxes[i].step.z)) - boxes[i].low.xyz) / boxes[i].step.xyz;
		vec3 n = vec3(boxes[i].n.xyz);
		if (any(lessThan(q, vec3(-0.3))) || any(greaterThan(q, n + 0.3))) continue;
		q = clamp(q, vec3(0.5), n - 0.5);
		q.z += float(boxes[i].n.w);
		float wide = float(counts.z);
		vec3 share = normal * normal;
		vec4 sum = vec4(0.0);
		for (int k = 0; k < 3; k++) {
			float column = float(counts.z * (k * 2 + (normal[k] < 0.0 ? 1 : 0)));
			sum += share[k] * textureLod(before, (q + vec3(column, 0.0, 0.0)) * atlas.xyz, 0.0);
		}
		// Nothing yet on the first pass, and no guess at it.
		return sum.a < 1e-3 ? vec3(0.0) : sum.rgb / sum.a;
	}
	return sky.rgb * (0.5 + 0.5 * normal.y);
}

vec3 paint(uint i) { return vec3(tris[i].a.w, tris[i].e1.w, tris[i].e2.w); }

void main() {
	int id = int(gl_GlobalInvocationID.x);
	if (id >= push.count) return;
	id += push.first;
	int rays = grid_n.w;
	ivec3 cell;
	int box;
	// One direction across every probe, then the next. Costly places, such as
	// those under many lamps, are then shared out between frames.
	if (push.mode != 2) id = id % counts.w * rays + id / counts.w;
	if (push.mode == 0) {
		// Where each ray of each probe lands. Done once.
		vec3 from = probe_at(id / rays, cell, box);
		vec3 dir = ray_dir(id % rays, rays);
		float t;
		uint tri;
		bool hit = trace(from, dir, 1e4, false, t, tri);
		hits[id].t = hit ? t : -1.0;
		hits[id].tri = tri;
		hits[id].direct = 0u;
	} else if (push.mode == 1) {
		// Sun and lamps where the rays landed. Done when they change.
		float t = hits[id].t;
		if (t < 0.0) return;
		vec3 dir = ray_dir(id % rays, rays);
		uint i = hits[id].tri;
		vec3 normal = normalize(cross(tris[i].e1.xyz, tris[i].e2.xyz));
		if (dot(normal, dir) > 0.0) normal = -normal;
		vec3 light = direct(probe_at(id / rays, cell, box) + dir * t, normal);
		// Shared exponent, 9 bits a channel.
		float top = max(light.r, max(light.g, light.b));
		uint word = 0u;
		if (top > 1e-6) {
			int e = clamp(int(ceil(log2(top))), -15, 16);
			uvec3 m = uvec3(clamp(round(light * exp2(float(9 - e))), 0.0, 511.0));
			word = m.r | m.g << 9 | m.b << 18 | uint(e + 15) << 27;
		}
		hits[id].direct = word;
	} else {
		// Add up what each probe sees, reading the last pass for light that
		// has bounced before.
		vec3 from = probe_at(id, cell, box);
		vec3 sides[6] = vec3[6](vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0));
		int near = 0;
		for (int r = 0; r < rays; r++) {
			vec3 dir = ray_dir(r, rays);
			Hit hit = hits[id * rays + r];
			vec3 light;
			if (hit.t < 0.0) {
				light = dir.y > 0.0 ? sky.rgb : ground.rgb * (sky.rgb + sun.rgb * max(sun_dir.y, 0.0));
			} else {
				vec3 normal = normalize(cross(tris[hit.tri].e1.xyz, tris[hit.tri].e2.xyz));
				if (dot(normal, dir) > 0.0) normal = -normal;
				uint w = hit.direct;
				vec3 lit = vec3(uvec3(w, w >> 9, w >> 18) & 511u) * exp2(float(int(w >> 27) - 15 - 9));
				if (hit.t < 0.12) near++;
				light = paint(hit.tri) * (w == 0u ? around(from + dir * hit.t, normal) : lit + around(from + dir * hit.t, normal));
			}
			for (int k = 0; k < 3; k++) sides[k * 2 + (dir[k] < 0.0 ? 1 : 0)] += light * abs(dir[k]);
		}
		// A probe shut inside a counter or a pump has nothing to say. Its
		// neighbours speak for it, since weight is stored with the light.
		float weight = near * 2 > rays ? 0.0 : 1.0;
		// Irradiance over pi on a face looking down each axis: four times the
		// mean of light by cosine over the whole sphere.
		ivec3 at = cell + ivec3(0, 0, boxes[box].n.w);
		for (int k = 0; k < 6; k++)
			imageStore(after, at + ivec3(counts.z * k, 0, 0), vec4(sides[k] * (weight * 4.0 / float(rays)), weight));
	}
}
"""
