extends RefCounted
## Cuts a garment to a body. A band is a strip of cloth laid round a slice of
## the body and pulled tight, so it bridges hollows the way cloth does and
## never follows the skin. Bands stacked from top to bottom make a panel,
## which hangs from whatever holds it out furthest.
##
## The result is plain surface arrays skinned to the body's own bones. UV is
## in metres across and down the cloth. UV2 holds the distance to the nearest
## edge in metres.
const Body := preload("res://addons/anka_world/people/body.gd")

var body: Body
var up: Vector3
var ahead: Vector3
var side: Vector3
var metre := 1.0
var _at := PackedVector3Array()
var _uv := PackedVector2Array()
var _edge := PackedVector2Array()
var _index := PackedInt32Array()


func _init(on: Body, up_axis: Vector3, ahead_axis: Vector3, unit := 1.0) -> void:
	body = on
	up = up_axis
	ahead = ahead_axis
	side = up.cross(ahead)
	metre = unit


# The convex outline of polar samples about a centre, resampled at the same
# angles. radii are in mesh units.
static func _taut(angles: PackedFloat32Array, radii: PackedFloat32Array) -> PackedFloat32Array:
	var points: Array[Vector2] = []
	for i in angles.size():
		if radii[i] > 0.0: points.append(Vector2.from_angle(angles[i]) * radii[i])
	var hull := Geometry2D.convex_hull(PackedVector2Array(points))
	var out := PackedFloat32Array()
	for i in angles.size():
		var ray := Vector2.from_angle(angles[i])
		var far := maxf(radii[i], 0.0)
		for k in hull.size() - 1:
			var hit = Geometry2D.segment_intersects_segment(Vector2.ZERO, ray * 100.0 * maxf(1.0, far), hull[k], hull[k + 1])
			if hit != null: far = maxf(far, hit.length())
		out.append(far)
	return out


## Radii of the body round `centre` in the plane of two axes, pulled taut.
func outline(centre: Vector3, across: Vector3, along: Vector3, angles: PackedFloat32Array) -> PackedFloat32Array:
	var radii := PackedFloat32Array()
	for a in angles:
		radii.append(body.outer(centre, across * cos(a) + along * sin(a), 0.6 * metre))
	return _taut(angles, radii)


## A panel in front of the body. Rows run from top to bottom, each a height
## and half width in metres, with `wide` columns of cloth.
func panel(rows: Array, centre: Vector3, wide: int, gap: float, tie: float, fold := 0.0) -> void:
	var angles := PackedFloat32Array()
	for i in 181: angles.append(deg_to_rad(-180.0 + i * 2.0) + PI * 0.5)
	var rings := []
	for row in rows:
		rings.append(outline(centre + up * (row[0] * metre - centre.dot(up)), side, ahead, angles))
	# Below the chest cloth falls straight or swings in slowly, and it is
	# drawn to the body where it is tied.
	for r in range(1, rows.size()):
		var fall: float = (rows[r - 1][0] - rows[r][0]) * metre
		var free := 0.45 if rows[r][0] > tie else 0.12
		for i in angles.size():
			rings[r][i] = maxf(rings[r][i], rings[r - 1][i] - fall * free)
	for pass_ in 3:
		var next := rings.duplicate(true)
		for r in rings.size():
			for i in angles.size():
				var sum: float = 2.0 * rings[r][i]
				sum += rings[r][(i + 1) % 180] + rings[r][(i + 179) % 180]
				sum += rings[maxi(r - 1, 0)][i] + rings[mini(r + 1, rings.size() - 1)][i]
				next[r][i] = maxf(rings[r][i] - 0.002 * metre, sum / 6.0)
		rings = next
	var grid := []
	for r in rows.size():
		var half: float = rows[r][1]
		var middle: Vector3 = centre + up * (rows[r][0] * metre - centre.dot(up))
		var line := _walk(middle, rings[r], angles, half, wide, gap)
		if fold > 0.0 and rows[r][0] < tie:
			var loose := smoothstep(0.0, 0.3, tie - rows[r][0])
			for c in line.size():
				var x := lerpf(-half, half, float(c) / (wide - 1))
				var wave := sin(x * 41.0 + 0.7) * 0.6 + sin(x * 67.0 + 2.1) * 0.4
				line[c] += (line[c] - middle).normalized() * fold * loose * (0.5 + 0.5 * wave) * metre
		grid.append(line)
	_cloth(grid, centre, func(r, c): return Vector2(lerpf(-rows[r][1], rows[r][1], float(c) / (wide - 1)), rows[0][0] - rows[r][0]),
		func(r, c): return minf(rows[r][1] - absf(lerpf(-rows[r][1], rows[r][1], float(c) / (wide - 1))), minf(rows[0][0] - rows[r][0], rows[r][0] - rows[-1][0])))


# Points along a taut outline at equal lengths of cloth either side of the front.
func _walk(middle: Vector3, radii: PackedFloat32Array, angles: PackedFloat32Array, half: float, wide: int, gap: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	out.resize(wide)
	var place := func(i: int) -> Vector3:
		return middle + (side * cos(angles[i]) + ahead * sin(angles[i])) * (radii[i] + gap * metre)
	for way in [-1, 1]:
		var i := 90
		var here: Vector3 = place.call(i)
		var run := 0.0
		# Even widths straddle the centre, odd widths share a centre vertex.
		for step in range((wide + 1) / 2):
			var offset := step + (0.5 if wide % 2 == 0 else 0.0)
			var want := half * metre * offset / ((wide - 1) / 2.0)
			while run < want and i + way >= 0 and i + way < angles.size():
				var next: Vector3 = place.call(i + way)
				var length := here.distance_to(next)
				if run + length >= want:
					here = here.lerp(next, (want - run) / length)
					run = want
				else:
					here = next
					run += length
					i += way
			# Angles grow toward the character's own left, which is -side.
			out[roundi((wide - 1) * 0.5 - way * offset)] = here
	return out


## A strap over the shoulder in a plane of constant offset to the side, from
## one angle to another about `centre`, both measured from straight ahead
## and up. `width` in metres.
func strap(centre: Vector3, offsets: PackedFloat32Array, width: float, from: float, to: float, gap: float, steps := 48) -> void:
	var angles := PackedFloat32Array()
	for i in steps: angles.append(lerpf(from, to, float(i) / (steps - 1)))
	var columns := []
	for c in 3:
		var radii := PackedFloat32Array()
		for i in steps:
			var x: float = lerpf(offsets[0], offsets[1], float(i) / (steps - 1)) + (c - 1) * width * 0.5
			radii.append(body.outer(centre + side * x * metre, ahead * cos(angles[i]) + up * sin(angles[i]), 0.6 * metre))
		columns.append(_taut(angles, radii))
	var grid := []
	var run := PackedFloat32Array([0.0])
	for i in steps:
		var line := PackedVector3Array()
		for c in 3:
			var x: float = lerpf(offsets[0], offsets[1], float(i) / (steps - 1)) + (c - 1) * width * 0.5
			var r := maxf(columns[c][i], maxf(columns[0][i], columns[2][i]) - 0.004 * metre)
			line.append(centre + side * x * metre + (ahead * cos(angles[i]) + up * sin(angles[i])) * (r + gap * metre))
		if i: run.append(run[-1] + line[1].distance_to(grid[-1][1]) / metre)
		grid.append(line)
	_cloth(grid, centre, func(r, c): return Vector2((c - 1) * width * 0.5, run[r]), func(r, c): return width * 0.5 - absf((c - 1) * width * 0.5))


## A tie all the way round at one height.
func belt(centre: Vector3, height: float, width: float, gap: float, steps := 72) -> void:
	var angles := PackedFloat32Array()
	for i in steps + 1: angles.append(TAU * i / steps)
	var grid := []
	for c in 3:
		var middle := centre + up * ((height + (1 - c) * width * 0.5) * metre - centre.dot(up))
		var radii := outline(middle, side, ahead, angles)
		var line := PackedVector3Array()
		for i in steps + 1:
			line.append(middle + (side * cos(angles[i]) + ahead * sin(angles[i])) * (radii[i] + gap * metre))
		line.reverse()
		grid.append(line)
	var run := PackedFloat32Array([0.0])
	for i in steps: run.append(run[-1] + grid[1][i].distance_to(grid[1][i + 1]) / metre)
	_cloth(grid, centre, func(r, c): return Vector2(run[c], r * width * 0.5), func(r, c): return width * 0.5 - absf((r - 1) * width * 0.5))


# Triangles and measurements from a grid of points round a middle.
func _cloth(grid: Array, about: Vector3, where: Callable, edge: Callable) -> void:
	var rows := grid.size()
	var columns: int = grid[0].size()
	var base := _at.size()
	for r in rows:
		for c in columns:
			_at.append(grid[r][c])
			_uv.append(where.call(r, c))
			_edge.append(Vector2(edge.call(r, c), 1.0))
	var faces := PackedInt32Array()
	var facing := 0.0
	for r in rows - 1:
		for c in columns - 1:
			var i := base + r * columns + c
			faces.append_array([i, i + 1, i + columns, i + 1, i + columns + 1, i + columns])
			var out := (_at[i + columns] - _at[i]).cross(_at[i + 1] - _at[i])
			facing += out.dot(_at[i] - about)
	# Outer face forward, whichever way the grid was laid.
	if facing < 0.0:
		for t in range(0, faces.size(), 3):
			var swap := faces[t]
			faces[t] = faces[t + 1]
			faces[t + 1] = swap
	_index.append_array(faces)


## Surface arrays for everything cut so far, skinned to the body.
func arrays() -> Array:
	var normals := PackedVector3Array()
	normals.resize(_at.size())
	for t in range(0, _index.size(), 3):
		var n := (_at[_index[t + 2]] - _at[_index[t]]).cross(_at[_index[t + 1]] - _at[_index[t]])
		for k in 3: normals[_index[t + k]] += n
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for v in _at.size():
		normals[v] = normals[v].normalized()
		var four := body.weigh(_at[v])
		bones.append_array(four.bones)
		weights.append_array(four.weights)
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = _at
	out[Mesh.ARRAY_NORMAL] = normals
	out[Mesh.ARRAY_TEX_UV] = _uv
	out[Mesh.ARRAY_TEX_UV2] = _edge
	out[Mesh.ARRAY_BONES] = bones
	out[Mesh.ARRAY_WEIGHTS] = weights
	out[Mesh.ARRAY_INDEX] = _index
	return out


## Mark the colours of body vertices that lie under the cloth, so the shader
## can tuck them in and they never show through.
static func cover(garment: Array, arrays: Array, colors: PackedColorArray, reach: float) -> void:
	var cloth := TriangleMesh.new()
	var faces := PackedVector3Array()
	for i in garment[Mesh.ARRAY_INDEX]: faces.append(garment[Mesh.ARRAY_VERTEX][i])
	cloth.create_from_faces(faces)
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normal: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	for v in at.size():
		var n := normal[v].normalized()
		var hit := cloth.intersect_ray(at[v] - n * reach * 0.3, n)
		if hit and hit.position.distance_to(at[v]) < reach: colors[v].a = 1.0
