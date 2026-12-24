extends RefCounted
# Cuts a convex thing into convex pieces that fill it exactly: each piece is what lies nearer to its own site than to any other. How a
# material breaks is in where the sites lie (`patterns.gd`) and in `grain`, which makes pieces long one way, as wood splits.
# Nothing is lost however small or thin the thing is, and each face knows which piece lies behind it.
#
# Written after measuring VoronoiShatter (MIT, github.com/robertvaradan/voronoishatter, cfce8cf): a 10 cm tile came out as nothing, a
# window pane lost up to a quarter, and a cut took 70 to 320 ms. The idea to clip things of any shape by Godot's own CSG is from there.

class Face:
	var points: PackedVector3Array # round, seen from outside against the clock as Godot's front faces are
	var to := -1 # the piece behind it. -1: the skin of the thing
	var area := 0.0
	var normal := Vector3.UP

class Piece:
	var faces: Array[Face] = []
	var centre := Vector3.ZERO # of its mass
	var volume := 0.0
	var corners: PackedVector3Array


# The planes of a box about the origin, looking outwards.
static func box(size: Vector3) -> Array[Plane]:
	var out: Array[Plane] = []
	for axis in 3:
		for s in [-1.0, 1.0]:
			var n := Vector3.ZERO
			n[axis] = s
			out.append(Plane(n, size[axis] / 2.0))
	return out


# `planes` bound the thing, looking outwards. `sites` lie in it. `grain`: a basis whose axes say how long pieces are each way.
# Sites that lie on each other or outside give no piece, so there may be fewer than sites; `to` counts the pieces that came out.
static func cut(planes: Array[Plane], sites: PackedVector3Array, grain := Basis.IDENTITY) -> Array[Piece]:
	var back := grain.inverse()
	var whole := _solid(planes, back)
	if whole.is_empty(): return []
	var wide := 0.0
	for f in whole:
		for p in f[0]: wide = maxf(wide, p.length())
	var near := wide * 2e-6
	var at := PackedVector3Array()
	for s in sites: at.append(back * s)
	var made: Array[Piece] = []
	var place := {}
	for i in at.size():
		var left := []
		for j in at.size():
			var d := at[i].distance_squared_to(at[j])
			if j == i: continue
			if d < near * near and j < i: # two in one place: only the first counts
				left = []
				break
			left.append([d, j])
		if left.is_empty() and at.size() > 1: continue
		left.sort()
		var solid := whole
		for pair in left:
			var reach := 0.0
			for f in solid:
				for p in f[0]: reach = maxf(reach, p.distance_squared_to(at[i]))
			if pair[0] > 4.0 * reach: break # nobody farther away can cut it
			if pair[0] < near * near: continue
			var n := (at[pair[1]] - at[i]).normalized()
			solid = _clip(solid, n, n.dot((at[i] + at[pair[1]]) * 0.5), pair[1], near)
			if solid.is_empty(): break
		var piece := _finish(solid, grain)
		if not piece: continue
		place[i] = made.size()
		made.append(piece)
	for piece in made:
		for f in piece.faces: f.to = place.get(f.to, -1)
	return made


# A solid is a list of [points, what lies behind].
static func _solid(planes: Array[Plane], back: Basis) -> Array:
	var turned: Array[Plane] = []
	for p in planes:
		# A plane goes by the transposed inverse.
		var n := p.normal * back.inverse()
		turned.append(Plane(n / n.length(), p.d / n.length()))
	var wide := 0.0
	for p in turned: wide = maxf(wide, absf(p.d))
	wide = maxf(wide * 40.0, 1e-3)
	var out := []
	for axis in 3:
		for s in [-1.0, 1.0]:
			var n := Vector3.ZERO
			n[axis] = s
			var u := Vector3(n.y, n.z, n.x)
			var v := n.cross(u)
			out.append([PackedVector3Array([(n + u + v) * wide, (n - u + v) * wide, (n - u - v) * wide, (n + u - v) * wide]), -2])
	for p in turned:
		out = _clip(out, p.normal, p.d, -1, wide * 1e-7)
		if out.is_empty(): return []
	return out.filter(func(f): return f[1] == -1)


# What of a solid lies on the near side of a plane, with a new face where it was cut.
static func _clip(solid: Array, n: Vector3, d: float, tag: int, near: float) -> Array:
	var out := []
	var rim := PackedVector3Array()
	var cuts := false
	for f in solid:
		var points: PackedVector3Array = f[0]
		var count := points.size()
		var off := PackedFloat32Array()
		off.resize(count)
		var above := false
		for i in count:
			off[i] = n.dot(points[i]) - d
			if off[i] > near: above = true
		if not above:
			out.append(f)
			continue
		cuts = true
		var kept := PackedVector3Array()
		for i in count:
			var k := (i + 1) % count
			if off[i] <= near:
				kept.append(points[i])
				if off[i] >= -near: rim.append(points[i])
			if (off[i] < -near and off[k] > near) or (off[i] > near and off[k] < -near):
				var x := points[i].lerp(points[k], off[i] / (off[i] - off[k]))
				kept.append(x)
				rim.append(x)
		if kept.size() > 2: out.append([kept, f[1]])
	if not cuts: return solid
	var middle := Vector3.ZERO
	for p in rim: middle += p / rim.size()
	var u := n.cross(Vector3.RIGHT if absf(n.x) < 0.8 else Vector3.UP).normalized()
	var v := n.cross(u)
	var round_ := []
	for p in rim: round_.append([atan2((p - middle).dot(v), (p - middle).dot(u)), p])
	round_.sort_custom(func(a, b): return a[0] < b[0])
	var face := PackedVector3Array()
	for r in round_:
		if face.is_empty() or (face[-1].distance_to(r[1]) > near * 2.0 and face[0].distance_to(r[1]) > near * 2.0): face.append(r[1])
	if face.size() > 2: out.append([face, tag])
	return out


static func _finish(solid: Array, grain: Basis) -> Piece:
	if solid.size() < 4: return null
	var piece := Piece.new()
	var any: Vector3 = grain * (solid[0][0] as PackedVector3Array)[0]
	for f in solid:
		var face := Face.new()
		for p in f[0]: face.points.append(grain * p)
		var n := Vector3.ZERO
		for i in range(1, face.points.size() - 1): n += (face.points[i] - face.points[0]).cross(face.points[i + 1] - face.points[0])
		face.area = n.length() / 2.0
		if face.area <= 0.0: continue
		face.normal = n.normalized()
		face.to = f[1]
		piece.faces.append(face)
		for i in range(1, face.points.size() - 1):
			var part := (face.points[0] - any).dot((face.points[i] - any).cross(face.points[i + 1] - any)) / 6.0
			piece.volume += part
			piece.centre += part * (any + face.points[0] + face.points[i] + face.points[i + 1]) / 4.0
		piece.corners.append_array(face.points)
	if piece.volume <= 0.0: return null
	piece.centre /= piece.volume
	return piece


# Adds a piece to two surfaces, skin and inside. `from` becomes the origin. Texture places are metres along each face.
static func add(piece: Piece, skin: SurfaceTool, inside: SurfaceTool, from := Vector3.ZERO) -> void:
	for f in piece.faces:
		var tool := skin if f.to == -1 else inside
		var u := f.normal.cross(Vector3.UP if absf(f.normal.y) < 0.8 else Vector3.RIGHT).normalized()
		var v := u.cross(f.normal)
		tool.set_normal(f.normal)
		tool.set_tangent(Plane(u, 1.0))
		for i in range(1, f.points.size() - 1):
			for k in [0, i + 1, i]: # Godot's front is with the clock
				tool.set_uv(Vector2(f.points[k].dot(u), -f.points[k].dot(v)))
				tool.add_vertex(f.points[k] - from)
