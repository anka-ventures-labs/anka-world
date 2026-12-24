extends RefCounted
## One thing in many places, in squares of the town, so that what is far or behind costs nothing.
##
##   Spread.lay(self, Kit.bin(), poses, ware, 120.0)

const LARGEST := 200.0


## `seen`: metres to which it is drawn. `custom`: INSTANCE_CUSTOM of each, and `tints`: a colour of each, if wanted. Returns how many nodes it took.
static func lay(parent: Node3D, mesh: Mesh, poses: Array[Transform3D], look: Material, seen: float, shade := true, custom := PackedColorArray(), title := "", tints := PackedColorArray()) -> int:
	var blocks := {}
	var side := clampf(seen * 0.6, 48.0, LARGEST)
	for i in poses.size():
		var key := Vector2i(floori(poses[i].origin.x / side), floori(poses[i].origin.z / side))
		if not blocks.has(key): blocks[key] = []
		blocks[key].append(i)
	for key in blocks:
		var rows: Array = blocks[key]
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.use_custom_data = not custom.is_empty()
		many.use_colors = not tints.is_empty()
		many.mesh = mesh
		many.instance_count = rows.size()
		for k in rows.size():
			many.set_instance_transform(k, poses[rows[k]])
			if custom.size(): many.set_instance_custom_data(k, custom[rows[k]])
			if tints.size(): many.set_instance_color(k, tints[rows[k]])
		var node := MultiMeshInstance3D.new()
		if title: node.name = title
		node.multimesh = many
		node.material_override = look
		# Distance is measured to the middle of the square.
		node.visibility_range_end = seen + side * 0.7
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shade else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(node)
	return blocks.size()
