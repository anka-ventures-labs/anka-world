extends RefCounted
## Rounds part of a skinned character that is seen close up, such as the
## hands on a wheel. Each triangle becomes four per level, and new points
## swell out to the curve their normals describe (Phong tessellation, Boubekeur
## and Alexa 2008). Texture, tangents and skin weights are carried along.
##
## Points that share a place share one displacement, so texture seams stay
## shut.

const SWELL := 0.75
## Facets that meet at less than this are one curved surface, in radians.
const CREASE := 0.9


## region is a list of words. A vertex belongs if its strongest bone's name
## holds one of them. names come from Person.bone_names().
static func surface(arrays: Array, names: Array, region: Array, levels := 1) -> Array:
	var per: int = arrays[Mesh.ARRAY_BONES].size() / arrays[Mesh.ARRAY_VERTEX].size()
	var inside := PackedByteArray()
	for v in arrays[Mesh.ARRAY_VERTEX].size():
		var best := 0
		for j in per:
			if arrays[Mesh.ARRAY_WEIGHTS][v * per + j] > arrays[Mesh.ARRAY_WEIGHTS][v * per + best]: best = j
		var bone: String = names[arrays[Mesh.ARRAY_BONES][v * per + best]]
		inside.append(1 if region.any(func(word): return word in bone) else 0)
	var out := arrays.duplicate(true)
	_smooth(out, inside)
	for level in levels: _split(out, inside, per)
	return out


static func _key(p: Vector3) -> Vector3i:
	return Vector3i((p * 1e5).round())


## Average normals across facets of a curved surface, and keep true creases.
static func _smooth(arrays: Array, inside: PackedByteArray) -> void:
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var groups := {}
	for v in vertices.size():
		if inside[v]: groups.get_or_add(_key(vertices[v]), []).append(v)
	var softened := normals.duplicate()
	for group in groups.values():
		for v in group:
			var sum := Vector3.ZERO
			for o in group:
				if normals[v].angle_to(normals[o]) < CREASE: sum += normals[o]
			softened[v] = sum.normalized()
	arrays[Mesh.ARRAY_NORMAL] = softened


static func _split(arrays: Array, inside: PackedByteArray, per: int) -> void:
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT] if arrays[Mesh.ARRAY_TANGENT] else PackedFloat32Array()
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var bones: PackedInt32Array = PackedInt32Array(arrays[Mesh.ARRAY_BONES])
	var weights: PackedFloat32Array = PackedFloat32Array(arrays[Mesh.ARRAY_WEIGHTS])
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	# One outward direction per place, whatever the seams there, and every
	# edge that a triangle inside the region divides. Triangles beside the
	# region are cut along the same edges, so no gap can open.
	var out_at := {}
	var cut := {}
	for t in range(0, index.size(), 3):
		var whole := inside[index[t]] and inside[index[t + 1]] and inside[index[t + 2]]
		for k in 3:
			var a := index[t + k]
			var b := index[t + (k + 1) % 3]
			if inside[a]: out_at[_key(vertices[a])] = out_at.get(_key(vertices[a]), Vector3.ZERO) + normals[a]
			if whole: cut[_edge(vertices[a], vertices[b])] = true
	var middle := {}
	var next := PackedInt32Array()
	for t in range(0, index.size(), 3):
		var c := [index[t], index[t + 1], index[t + 2]]
		var m := [-1, -1, -1]
		for k in 3:
			var a: int = mini(c[k], c[(k + 1) % 3])
			var b: int = maxi(c[k], c[(k + 1) % 3])
			if not cut.has(_edge(vertices[a], vertices[b])): continue
			var id := Vector2i(a, b)
			if not middle.has(id):
				middle[id] = vertices.size()
				var p := (vertices[a] + vertices[b]) * 0.5
				var na: Vector3 = out_at[_key(vertices[a])].normalized()
				var nb: Vector3 = out_at[_key(vertices[b])].normalized()
				p -= (na * na.dot(p - vertices[a]) + nb * nb.dot(p - vertices[b])) * 0.5 * SWELL
				vertices.append(p)
				normals.append((normals[a] + normals[b]).normalized())
				uvs.append((uvs[a] + uvs[b]) * 0.5)
				inside.append(1)
				if tangents.size():
					var along := Vector3(tangents[a * 4] + tangents[b * 4], tangents[a * 4 + 1] + tangents[b * 4 + 1], tangents[a * 4 + 2] + tangents[b * 4 + 2]).normalized()
					tangents.append_array(PackedFloat32Array([along.x, along.y, along.z, tangents[a * 4 + 3]]))
				var share := {}
				for j in per:
					share[bones[a * per + j]] = share.get(bones[a * per + j], 0.0) + weights[a * per + j]
					share[bones[b * per + j]] = share.get(bones[b * per + j], 0.0) + weights[b * per + j]
				var order := share.keys()
				order.sort_custom(func(x, y): return share[x] > share[y] or (share[x] == share[y] and x < y))
				order.resize(mini(order.size(), per))
				var total := 0.0
				for bone in order: total += share[bone]
				for j in per:
					bones.append(order[j] if j < order.size() else 0)
					weights.append(share[order[j]] / total if j < order.size() else 0.0)
			m[k] = middle[id]
		var cuts := m.count(-1)
		if cuts == 3:
			next.append_array(PackedInt32Array(c))
		elif cuts == 0:
			next.append_array(PackedInt32Array([c[0], m[0], m[2], m[0], c[1], m[1], m[2], m[1], c[2], m[0], m[1], m[2]]))
		else:
			# Turn the triangle until its first edge is cut and its last is not.
			var r := 0
			while m[r] < 0 or m[(r + 2) % 3] >= 0: r += 1
			var a: int = c[r]
			var b: int = c[(r + 1) % 3]
			var d: int = c[(r + 2) % 3]
			var ab: int = m[r]
			var bd: int = m[(r + 1) % 3]
			if bd < 0: next.append_array(PackedInt32Array([a, ab, d, ab, b, d]))
			else: next.append_array(PackedInt32Array([a, ab, d, ab, bd, d, ab, b, bd]))
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	if tangents.size(): arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	arrays[Mesh.ARRAY_INDEX] = next
	for other in [Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV2]: arrays[other] = null


static func _edge(a: Vector3, b: Vector3) -> Array:
	var p := _key(a)
	var q := _key(b)
	return [p, q] if p < q else [q, p]
