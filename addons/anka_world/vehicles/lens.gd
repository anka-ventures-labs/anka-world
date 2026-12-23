extends RefCounted
## Cuts the part of a car's own lens that a lamp lights, so an indicator
## glows in the shape the car has instead of on a block stuck to it.


## The triangles under `root` whose centre is inside `box`, in root space,
## raised `lift` metres off the lens. `wanted(material)` picks the lens.
static func cut(root: Node3D, box: AABB, wanted: Callable, lift := 0.002) -> ArrayMesh:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	for part in root.find_children("*", "MeshInstance3D", true, false):
		var to := Transform3D.IDENTITY
		var node: Node3D = part
		while node != root:
			to = node.transform * to
			node = node.get_parent()
		if part.mesh == null: continue
		for s in part.mesh.get_surface_count():
			if part.mesh is ArrayMesh and part.mesh.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES: continue
			if not wanted.call(part.get_active_material(s)): continue
			var arrays: Array = part.mesh.surface_get_arrays(s)
			var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var index = arrays[Mesh.ARRAY_INDEX]
			var count: int = index.size() if index else at.size()
			for i in range(0, count, 3):
				var tri: Array[Vector3] = []
				for k in 3: tri.append(to * at[index[i + k] if index else i + k])
				if not box.has_point((tri[0] + tri[1] + tri[2]) / 3.0): continue
				# Godot winds front faces clockwise.
				var out := (tri[2] - tri[0]).cross(tri[1] - tri[0]).normalized()
				if out == Vector3.ZERO: continue
				for p in tri:
					points.append(p + out * lift)
					normals.append(out)
	var mesh := ArrayMesh.new()
	if points.is_empty(): return mesh
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
