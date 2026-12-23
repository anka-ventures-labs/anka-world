extends RefCounted
## Tells a material that uses windows.gdshaderinc where the panes are.
## `corners` are four for each pane, in order around it, and `passing` is the
## share of light each lets through.

static func glaze(mat: ShaderMaterial, corners: PackedVector3Array, passing: PackedFloat32Array) -> void:
	# What every spot would otherwise work out again: each pane's plane, and for
	# each edge the plane through it that stands on the pane, facing inward.
	var planes := PackedVector4Array()
	var sides := PackedVector4Array()
	for i in passing.size():
		var a := corners[i * 4]
		var out := (corners[i * 4 + 2] - a).cross(corners[i * 4 + 3] - corners[i * 4 + 1]).normalized()
		planes.append(Vector4(out.x, out.y, out.z, out.dot(a)))
		for j in 4:
			var from := corners[i * 4 + j]
			var inward := out.cross((corners[i * 4 + (j + 1) % 4] - from).normalized())
			sides.append(Vector4(inward.x, inward.y, inward.z, -inward.dot(from)))
	mat.set_shader_parameter("anka_window_corner", corners)
	mat.set_shader_parameter("anka_window_plane", planes)
	mat.set_shader_parameter("anka_window_side", sides)
	mat.set_shader_parameter("anka_window_pass", passing)
	mat.set_shader_parameter("anka_windows", passing.size())
