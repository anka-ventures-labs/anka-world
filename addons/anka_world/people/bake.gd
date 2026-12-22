extends RefCounted
## Offline bake of what a character's own shape does to its light. Writes one
## colour per vertex, read by person.gdshaderinc:
##
##   R  open share of the sky over the surface, from rays at rest
##   G  convex curvature, 0 to 1 for 0 to 1/5 per mm
##   B  1 on an eyeball
##   A  1 where a garment lies over the surface
const Body := preload("res://addons/anka_world/people/body.gd")
const RAYS := 64
const REACH := 0.6
const SHARPEST := 200.0


static func _directions(count: int) -> PackedVector3Array:
	# Cosine weighted, about +Z.
	var out := PackedVector3Array()
	for i in count:
		var u := (i + 0.5) / count
		var a := i * 2.399963
		out.append(Vector3(cos(a) * sqrt(u), sin(a) * sqrt(u), sqrt(1.0 - u)))
	return out


static func open_sky(body: Body, at: Vector3, normal: Vector3, metre: float, lift := 0.0015) -> float:
	var frame := Basis.looking_at(-normal, Vector3.UP if absf(normal.y) < 0.9 else Vector3.RIGHT)
	var clear := 0.0
	var from := at + normal * lift * metre
	for way in _directions(RAYS):
		var d := body.hit(from, frame * way) / metre
		# A near surface blocks. A far one across the body still passes some.
		clear += smoothstep(0.02, REACH, d) if d < REACH else 1.0
	return clear / RAYS


static func curvature(arrays: Array, metre: float) -> PackedFloat32Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normal: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var total := PackedFloat32Array()
	var count := PackedFloat32Array()
	total.resize(at.size())
	count.resize(at.size())
	for t in range(0, index.size(), 3):
		for k in 3:
			var a := index[t + k]
			var b := index[t + (k + 1) % 3]
			var edge := (at[b] - at[a]) / metre
			var bend := (normal[b] - normal[a]).dot(edge) / maxf(edge.length_squared(), 1e-7)
			for v in [a, b]:
				total[v] += bend
				count[v] += 1.0
	for v in at.size(): total[v] = maxf(total[v] / maxf(count[v], 1.0), 0.0)
	return total


## Normals for hair cards, borrowed from the nearest solid surface. Cards face
## any way that suited the modeller, and hair is lit as the head it lies on.
static func scalp(body: Body, arrays: Array, metre := 1.0) -> PackedVector3Array:
	var out := PackedVector3Array()
	var used := {}
	for i in body.triangles: used[i] = true
	var seen := {}
	for p in arrays[Mesh.ARRAY_VERTEX]:
		if not seen.has(p):
			var sum := Vector3.ZERO
			for i in used:
				var d := body.vertices[i].distance_squared_to(p)
				if d < 0.0025 * metre * metre: sum += body.normals[i] / (d * d + 1e-9)
			seen[p] = sum.normalized() if sum.length() > 0.0 else Vector3.UP
		out.append(seen[p])
	return out


## The colours for one surface of `body`. `eyes` names the eyeball bones.
static func surface(body: Body, arrays: Array, bone_names: Array, eyes: Array, metre := 1.0, lift := 0.0015) -> PackedColorArray:
	var out := PackedColorArray()
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normal: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var four := Body._four(arrays, bone_names)
	var bend := curvature(arrays, metre)
	var seen := {}
	for v in at.size():
		# Split vertices share a place and a normal.
		var key := [at[v], normal[v]]
		if not seen.has(key): seen[key] = open_sky(body, at[v], normal[v].normalized(), metre, lift)
		var eye := 0.0
		for k in 4:
			if bone_names[four.bones[v * 4 + k]] in eyes: eye += four.weights[v * 4 + k]
		out.append(Color(seen[key], clampf(bend[v] / SHARPEST, 0.0, 1.0), float(eye > 0.5), 0.0))
	return out


## Where the iris sits on the eyeball's texture: its centre, how far the
## texture runs in one metre of eye, and the radius of the iris in metres.
## Clears the eyeball mark from anything too far from it to be one.
static func iris(arrays: Array, colors: PackedColorArray, ahead: Vector3, metre: float, radius := 0.0059) -> Vector4:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var front := -1
	var best := -INF
	for v in at.size():
		if colors[v].b < 0.5 or at[v].dot(ahead) <= best: continue
		# A stray lid vertex tied to the same bone sits elsewhere on the atlas.
		var close := 0
		for other in at.size():
			if colors[other].b > 0.5 and uv[other].distance_to(uv[v]) < 0.04: close += 1
		if close < 12: continue
		best = at[v].dot(ahead)
		front = v
	if front < 0: return Vector4.ZERO
	var run := 0.0
	var span := 0.0
	for v in at.size():
		if colors[v].b > 0.5 and uv[v].distance_to(uv[front]) < 0.04 and at[v].distance_to(at[front]) < 0.009 * metre:
			run += uv[v].distance_to(uv[front])
			span += at[v].distance_to(at[front]) / metre
	if run <= 0.0 or span <= 1e-6: return Vector4.ZERO
	var out := Vector4(uv[front].x, uv[front].y, run / span, radius)
	for v in at.size():
		if uv[v].distance_to(uv[front]) > out.z * 0.04: colors[v].b = 0.0
	return out
