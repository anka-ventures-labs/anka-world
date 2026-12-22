extends RefCounted
## The shape of a skinned character at rest: rays against it, nearest points
## and skin weights. Used offline by bake.gd and drape.gd.
##
## Everything is in the space of the mesh. A frame says which way is up,
## which way the character faces and how many mesh units make a metre.

var vertices := PackedVector3Array()
var normals := PackedVector3Array()
var bones := PackedInt32Array()      # four per vertex
var weights := PackedFloat32Array()  # four per vertex, sum one
var triangles := PackedInt32Array()
var solid: TriangleMesh
var names: Array = []


static func _four(arrays: Array, rig_names: Array) -> Dictionary:
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	var b: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var w: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var per := b.size() / count
	var out_b := PackedInt32Array()
	var out_w := PackedFloat32Array()
	for v in count:
		var rows := []
		for i in per: rows.append([w[v * per + i], b[v * per + i]])
		rows.sort_custom(func(x, y): return x[0] > y[0])
		var total := 0.0
		for i in 4: total += rows[i][0]
		for i in 4:
			out_b.append(rows[i][1])
			out_w.append(rows[i][0] / maxf(total, 1e-6))
	return {"bones": out_b, "weights": out_w}


## Add one surface. Vertices mostly carried by a bone whose name contains one
## of `without` are left out, with every triangle that uses them.
func add(arrays: Array, bone_names: Array, without: Array = []) -> void:
	names = bone_names
	var four := _four(arrays, bone_names)
	var base := vertices.size()
	var keep := PackedByteArray()
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for v in at.size():
		var lead: String = bone_names[four.bones[v * 4]]
		keep.append(0 if without.any(func(part): return lead.contains(part)) else 1)
	vertices.append_array(at)
	normals.append_array(arrays[Mesh.ARRAY_NORMAL])
	bones.append_array(four.bones)
	weights.append_array(four.weights)
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for t in range(0, index.size(), 3):
		if keep[index[t]] and keep[index[t + 1]] and keep[index[t + 2]]:
			for k in 3: triangles.append(base + index[t + k])


func finish() -> void:
	var faces := PackedVector3Array()
	for i in triangles: faces.append(vertices[i])
	solid = TriangleMesh.new()
	solid.create_from_faces(faces)


## Distance along a ray to the first surface, or INF.
func hit(from: Vector3, way: Vector3) -> float:
	var found := solid.intersect_ray(from, way)
	return from.distance_to(found.position) if found else INF


## The furthest surface a ray crosses within `limit`, found from outside, or -1.
func outer(from: Vector3, way: Vector3, limit: float) -> float:
	var back := hit(from + way * limit, -way)
	return limit - back if back < limit else -1.0


## Skin weights for a loose point, blended from the nearest body vertices.
func weigh(point: Vector3, count := 6) -> Dictionary:
	var used := {}
	var near := []
	for i in triangles: used[i] = true
	for i in used:
		var d := vertices[i].distance_squared_to(point)
		if near.size() < count or d < near[-1][0]:
			near.append([d, i])
			near.sort_custom(func(a, b): return a[0] < b[0])
			if near.size() > count: near.pop_back()
	var share := {}
	for row in near:
		var w := 1.0 / maxf(row[0], 1e-8)
		for k in 4:
			var b := bones[row[1] * 4 + k]
			share[b] = share.get(b, 0.0) + w * weights[row[1] * 4 + k]
	var rows := []
	for b in share: rows.append([share[b], b])
	rows.sort_custom(func(a, b): return a[0] > b[0])
	rows.resize(4)
	var total := 0.0
	for row in rows: total += row[0] if row else 0.0
	var out := {"bones": PackedInt32Array(), "weights": PackedFloat32Array()}
	for row in rows:
		out.bones.append(row[1] if row else 0)
		out.weights.append(row[0] / total if row else 0.0)
	return out
