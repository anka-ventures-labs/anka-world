extends RefCounted
## Smooth solids for things built from published dimensions: castings,
## slats, tubes, lamps, hulls and sails.
##
## Collects into one triangle surface in metres. Tints are given as they look
## and stored linear; alpha is free for the material. UV is metres along and across the part, so a timber
## or cast texture keeps its scale on every member.

var points := PackedVector3Array()
var normals := PackedVector3Array()
var colors := PackedColorArray()
var uvs := PackedVector2Array()
var indices := PackedInt32Array()


func _corner(at: Vector3, normal: Vector3, tint: Color, uv: Vector2) -> int:
	points.append(at)
	normals.append(normal.normalized())
	colors.append(tint.srgb_to_linear())
	uvs.append(uv)
	return points.size() - 1


# The renderer's front faces wind clockwise as seen from outside.
func _face(a: int, b: int, c: int) -> void:
	var out := (points[b] - points[a]).cross(points[c] - points[a])
	if out.length_squared() < 1e-14:
		return
	if out.dot(normals[a] + normals[b] + normals[c]) > 0.0:
		indices.append_array([a, c, b])
	else:
		indices.append_array([a, b, c])


## A flat plate cut to an outline, `width` thick across x and centred on the
## frame. The outline is (z, y). Edges turning less than `soft` degrees are
## shaded round. `bevel` eases the rim.
func plate(frame: Transform3D, outline: PackedVector2Array, width: float, tint: Color, bevel := 0.0, soft := 40.0) -> void:
	var n := outline.size()
	var area := 0.0
	for i in n:
		area += outline[i].cross(outline[(i + 1) % n])
	var turn := signf(area)
	var edge: Array[Vector2] = []
	for i in n:
		var d := (outline[(i + 1) % n] - outline[i]).normalized()
		edge.append(Vector2(d.y, -d.x) * turn)
	# Normals either side of each corner, and the inset corner.
	var before: Array[Vector2] = []
	var after: Array[Vector2] = []
	var inset := PackedVector2Array()
	for i in n:
		var a := edge[(i + n - 1) % n]
		var b := edge[i]
		var mean := (a + b).normalized()
		var round := a.dot(b) > cos(deg_to_rad(soft))
		before.append(mean if round else a)
		after.append(mean if round else b)
		inset.append(outline[i] - mean * (bevel / maxf(0.4, mean.dot(b))))
	var half := width * 0.5
	var run := 0.0
	for i in n:
		var j := (i + 1) % n
		var next := run + outline[i].distance_to(outline[j])
		for side in [-1.0, 1.0]:
			var rim: Array[int] = []
			var cap: Array[int] = []
			for k in [[i, after[i], run], [j, before[j], next]]:
				var p: Vector2 = outline[k[0]]
				var q: Vector2 = inset[k[0]]
				var out := Vector3(0.0, k[1].y, k[1].x)
				rim.append(_corner(frame * Vector3(side * (half - bevel), p.y, p.x), frame.basis * out, tint, Vector2(side * half, k[2])))
				cap.append(_corner(frame * Vector3(side * half, q.y, q.x), frame.basis * (out + Vector3(side, 0, 0)), tint, Vector2(side * half + side * bevel, k[2])))
			if bevel > 0.0:
				_face(rim[0], rim[1], cap[1])
				_face(rim[0], cap[1], cap[0])
			if side < 0.0:
				var far: Array[int] = []
				for k in [[i, after[i], run], [j, before[j], next]]:
					var p: Vector2 = outline[k[0]]
					far.append(_corner(frame * Vector3(half - bevel, p.y, p.x), frame.basis * Vector3(0.0, k[1].y, k[1].x), tint, Vector2(half, k[2])))
				_face(rim[0], rim[1], far[1])
				_face(rim[0], far[1], far[0])
		run = next
	var faces := Geometry2D.triangulate_polygon(inset)
	for side in [-1.0, 1.0]:
		var first := points.size()
		for p in inset:
			_corner(frame * Vector3(side * half, p.y, p.x), frame.basis * Vector3(side, 0, 0), tint, Vector2(p.x, p.y))
		for t in range(0, faces.size(), 3):
			_face(first + faces[t], first + faces[t + 1], first + faces[t + 2])


## A bar with eased edges, centred on the frame.
func bar(frame: Transform3D, size: Vector3, tint: Color, bevel := 0.004) -> void:
	var h := size * 0.5
	var e := minf(bevel, minf(h.y, h.z) * 0.9)
	var outline := PackedVector2Array()
	for c in [[1, 1], [1, -1], [-1, -1], [-1, 1]]:
		var z: float = c[0] * h.z
		var y: float = c[1] * h.y
		var a := Vector2(z - c[0] * e, y)
		var b := Vector2(z, y - c[1] * e)
		outline.append_array([a, b] if c[0] * c[1] > 0 else [b, a])
	plate(frame, outline, size.x, tint, e, 50.0)


## A round tube along a path. Radii may vary per point.
func tube(path: PackedVector3Array, radius: PackedFloat32Array, sides: int, tint: Color) -> void:
	var rings := []
	var side := Vector3.ZERO
	for i in path.size():
		var along := (path[mini(i + 1, path.size() - 1)] - path[maxi(i - 1, 0)]).normalized()
		if side == Vector3.ZERO:
			side = along.cross(Vector3.UP if absf(along.y) < 0.9 else Vector3.RIGHT)
		side = (side - along * side.dot(along)).normalized()
		var up := side.cross(along)
		var ring := PackedVector3Array()
		var r := radius[mini(i, radius.size() - 1)]
		for k in sides + 1:
			var a := TAU * k / sides
			ring.append(path[i] + (side * cos(a) + up * sin(a)) * r)
		rings.append(ring)
	skin(rings, tint, true, [], -1.0)


## A smooth sheet through rows of points, such as a hull, a dome or a sail.
## `wrap` joins the first and last column. `tints` gives a colour per point.
## `out` flips the sheet's shaded side.
func skin(rows: Array, tint: Color, wrap := false, tints: Array = [], out := 1.0) -> void:
	var first := points.size()
	var w: int = rows[0].size()
	var v := 0.0
	for j in rows.size():
		if j > 0:
			v += rows[j][w >> 1].distance_to(rows[j - 1][w >> 1])
		var u := 0.0
		for i in w:
			if i > 0:
				u += rows[j][i].distance_to(rows[j][i - 1])
			var left: int = i - 1 if i > 0 else (w - 2 if wrap else 0)
			var right: int = i + 1 if i < w - 1 else (1 if wrap else w - 1)
			var across: Vector3 = rows[j][right] - rows[j][left]
			var along: Vector3 = rows[mini(j + 1, rows.size() - 1)][i] - rows[maxi(j - 1, 0)][i]
			# A pole or a stem gathers a whole row in one point.
			if across.length_squared() < 1e-12:
				var k := 1 if j == 0 else rows.size() - 2
				across = rows[k][right] - rows[k][left]
			if along.length_squared() < 1e-12:
				along = Vector3.UP
			_corner(rows[j][i], across.cross(along) * out, tints[j][i] if tints else tint, Vector2(u, v))
	for j in rows.size() - 1:
		for i in w - 1:
			var a := first + j * w + i
			_quad(a, a + 1, a + w + 1, a + w)


func _quad(a: int, b: int, c: int, d: int) -> void:
	_face(a, b, c)
	_face(a, c, d)


## A turned shape around the frame's z axis. `profile` is (radius, z).
func turned(frame: Transform3D, profile: PackedVector2Array, sides: int, tint: Color) -> void:
	var rows := []
	for p in profile:
		var ring := PackedVector3Array()
		for k in sides + 1:
			var a := TAU * k / sides
			ring.append(frame * Vector3(cos(a) * p.x, sin(a) * p.x, p.y))
		rows.append(ring)
	skin(rows, tint, true)


func triangles() -> int:
	return indices.size() / 3


## Adds the collected solids to a mesh as one surface.
func add_to(mesh: ArrayMesh, material: Material = null) -> void:
	if indices.is_empty():
		return
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	if material:
		mesh.surface_set_material(mesh.get_surface_count() - 1, material)
