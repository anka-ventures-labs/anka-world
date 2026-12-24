extends RefCounted
## Long cracks and sealed seams of a road out of lines: rows of x, y, z, width and kind, five floats a point. Kind 0 is an open crack, 1 a sealed one, and 2 more
## starts a new line.
##
##   Seams.lay(self, rows, wet)        # one mesh for each 64 m square. `wet` may be null

const SQUARE := 64.0
const LIFT := 0.003


static func lay(parent: Node3D, rows: PackedFloat32Array, seen := 85.0) -> ShaderMaterial:
	var look := stuff()
	draw(parent, squares(rows), look, seen)
	return look


static func stuff() -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = preload("seam.gdshader")
	look.render_priority = 1
	return look


## The ribbons for each square as a mesh wants them. Takes a third of a second for a large town, on any thread.
static func squares(rows: PackedFloat32Array) -> Dictionary:
	var out := {}
	var n: int = rows.size() / 5
	var start := 0
	while start < n:
		var end: int = start + 1
		while end < n and rows[end * 5 + 4] < 1.5: end += 1
		if end - start > 1:
			var key := Vector2i(floori(rows[start * 5] / SQUARE), floori(rows[start * 5 + 2] / SQUARE))
			if not out.has(key): out[key] = [PackedVector3Array(), PackedVector2Array(), PackedVector2Array(), PackedInt32Array()]
			_ribbon(out[key], rows, start, end)
		start = end
	return out


static func draw(parent: Node3D, ribbons: Dictionary, look: ShaderMaterial, seen := 85.0) -> void:
	for made: Array in ribbons.values():
		var up := PackedVector3Array()
		up.resize(made[0].size())
		up.fill(Vector3.UP)
		var data := []
		data.resize(Mesh.ARRAY_MAX)
		data[Mesh.ARRAY_VERTEX] = made[0]
		data[Mesh.ARRAY_NORMAL] = up
		data[Mesh.ARRAY_TEX_UV] = made[1]
		data[Mesh.ARRAY_TEX_UV2] = made[2]
		data[Mesh.ARRAY_INDEX] = made[3]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.material_override = look
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = seen + SQUARE * 0.7
		parent.add_child(node)


static func _ribbon(made: Array, rows: PackedFloat32Array, start: int, end: int) -> void:
	var at: PackedVector3Array = made[0]
	var place: PackedVector2Array = made[1]
	var sort: PackedVector2Array = made[2]
	var index: PackedInt32Array = made[3]
	var along := 0.0
	var first: int = at.size()
	for i: int in range(start, end):
		var p := Vector3(rows[i * 5], rows[i * 5 + 1] + LIFT, rows[i * 5 + 2])
		var a: int = maxi(i - 1, start) * 5
		var b: int = mini(i + 1, end - 1) * 5
		var way := Vector2(rows[b] - rows[a], rows[b + 2] - rows[a + 2]).normalized()
		var wide: float = rows[i * 5 + 3]
		var kind: float = fmod(rows[i * 5 + 4], 2.0)
		if i > start: along += Vector2(p.x - rows[i * 5 - 5], p.z - rows[i * 5 - 3]).length()
		# Room for its ragged edge.
		var reach: float = wide * 0.75 + 0.004
		for side: float in [-1.0, 1.0]:
			at.append(p + Vector3(-way.y, 0, way.x) * reach * side)
			place.append(Vector2(reach * side, along))
			sort.append(Vector2(wide, kind))
		if i > start:
			var k: int = first + (i - start) * 2
			index.append_array(PackedInt32Array([k - 2, k, k - 1, k - 1, k, k + 1]))
	made[0] = at
	made[1] = place
	made[2] = sort
	made[3] = index
