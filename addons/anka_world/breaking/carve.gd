extends RefCounted
## Cuts an upright rectangle out of the triangles of a drawn wall: what lies in it goes, what crosses its edge is cut, with all that a corner carries. For whoever puts something that breaks in its place.
##
##   arrays = Carve.out(arrays, place, size)      # a surface's arrays. `place`: the lower middle of the rectangle, X along it, Y up, Z out of the wall
##
## Only what lies within `near` metres of the rectangle's plane is touched, and with `one_side` only what looks out along Z: of two houses wall to wall the other one keeps its own. Knows no walls, towns or materials.


const SEEN := -1.0 # which way round a triangle's corners run on the side that is drawn: Godot's


static func out(arrays: Array, place: Transform3D, size: Vector2, near := 0.05, one_side := false) -> Array:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(points.size()))
	var to := place.affine_inverse()
	var flat := PackedVector2Array()
	flat.resize(points.size())
	var there := PackedByteArray()
	there.resize(points.size())
	for i in points.size():
		var p := to * points[i]
		flat[i] = Vector2(p.x, p.y)
		there[i] = 1 if absf(p.z) < near else 0
	var kept := PackedInt32Array()
	var new := [] # corners of what was cut: [a, b, c, weights]
	var low := Vector2(-size.x * 0.5, 0.0)
	var high := Vector2(size.x * 0.5, size.y)
	for t in range(0, index.size(), 3):
		var a := index[t]
		var b := index[t + 1]
		var c := index[t + 2]
		if not (there[a] and there[b] and there[c]) or _beside(flat[a], flat[b], flat[c], low, high) or one_side and (flat[b] - flat[a]).cross(flat[c] - flat[a]) * SEEN < 0.0:
			kept.append_array([a, b, c])
			continue
		# Side after side: what lies beyond it stays, and the rest goes on to the next.
		var rest := [Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1)]
		for side in 4:
			var parts := _split(rest, flat[a], flat[b], flat[c], side, low, high)
			for i in range(1, parts[0].size() - 1): for corner in [parts[0][0], parts[0][i], parts[0][i + 1]]: new.append([a, b, c, corner])
			rest = parts[1]
			if rest.size() < 3: break
	var made := []
	made.resize(Mesh.ARRAY_MAX)
	for kind in Mesh.ARRAY_MAX:
		if arrays[kind] == null or kind == Mesh.ARRAY_INDEX: continue
		made[kind] = _grown(arrays[kind], new, points.size())
	for i in new.size(): kept.append(points.size() + i)
	made[Mesh.ARRAY_INDEX] = kept
	return made


## Without all triangles that `gone` takes: a Callable that is given the middle of one and the way it looks.
static func without(arrays: Array, gone: Callable) -> Array:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(points.size()))
	var kept := PackedInt32Array()
	for t in range(0, index.size(), 3):
		var a := points[index[t]]
		var b := points[index[t + 1]]
		var c := points[index[t + 2]]
		if not gone.call((a + b + c) / 3.0, (b - a).cross(c - a).normalized() * SEEN): kept.append_array([index[t], index[t + 1], index[t + 2]])
	var made := arrays.duplicate()
	made[Mesh.ARRAY_INDEX] = kept
	return made


## The corners of its triangles, three by three, for a shape.
static func faces(arrays: Array) -> PackedVector3Array:
	if not arrays[Mesh.ARRAY_INDEX]: return arrays[Mesh.ARRAY_VERTEX] if arrays[Mesh.ARRAY_INDEX] == null else PackedVector3Array()
	var out_ := PackedVector3Array()
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in arrays[Mesh.ARRAY_INDEX]: out_.append(points[i])
	return out_


static func _beside(a: Vector2, b: Vector2, c: Vector2, low: Vector2, high: Vector2) -> bool:
	const HAIR := 1e-4
	for k in 2:
		if maxf(maxf(a[k], b[k]), c[k]) <= low[k] + HAIR or minf(minf(a[k], b[k]), c[k]) >= high[k] - HAIR: return true
	return false


# A polygon of a triangle's weights, cut by one side of the rectangle: [beyond it, within].
static func _split(shape: Array, a: Vector2, b: Vector2, c: Vector2, side: int, low: Vector2, high: Vector2) -> Array:
	var k := side >> 1
	var beyond := []
	var within := []
	for i in shape.size():
		var p: Vector3 = shape[i]
		var q: Vector3 = shape[(i + 1) % shape.size()]
		var dp: float = _over(a[k] * p.x + b[k] * p.y + c[k] * p.z, side, low[k], high[k])
		var dq: float = _over(a[k] * q.x + b[k] * q.y + c[k] * q.z, side, low[k], high[k])
		if dp >= 0.0: beyond.append(p)
		if dp <= 0.0: within.append(p)
		if dp * dq < 0.0:
			var cut := p.lerp(q, dp / (dp - dq))
			beyond.append(cut)
			within.append(cut)
	return [beyond if beyond.size() > 2 else [], within]


static func _over(at: float, side: int, low: float, high: float) -> float:
	var d := low - at if side & 1 == 0 else at - high
	return 0.0 if absf(d) < 1e-5 else d


static func _grown(from, new: Array, count: int):
	var out_ = from.duplicate()
	var wide: int = from.size() / count
	for row in new:
		var w: Vector3 = row[3]
		for k in wide:
			var x = from[row[0] * wide + k]
			var y = from[row[1] * wide + k]
			var z = from[row[2] * wide + k]
			# The hand of a tangent, numbers of bones and bytes are not mixed.
			if from is PackedInt32Array or from is PackedByteArray: out_.append(x)
			elif from is PackedColorArray: out_.append(x * w.x + y * w.y + z * w.z)
			else: out_.append(x * w.x + y * w.y + z * w.z)
	return out_
