extends Node3D
## What carries a road over a valley, made by tools/streets/bridge.py. The town draws the road on it.
##
##   var bridge := Bridge.new()
##   add_child(bridge)
##   bridge.materials = {"concrete": concrete, "masonry": stone}      # laid out by place in the world, or by the pieces' own metres
##   bridge.open("res://data/bridges/bixby", town.footing)            # its railings stop feet and wheels

var materials := {}
var _plain := StandardMaterial3D.new()


func open(folder: String, footing: Object = null) -> bool:
	var read = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("bridge.json")))
	if not read is Dictionary or read.get("version") != 1.0:
		push_error("No bridge of version 1 in " + folder)
		return false
	_plain.albedo_color = Color(0.42, 0.4, 0.36)
	for name: String in read.pieces:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_buffer(FileAccess.get_file_as_bytes(folder.path_join(name)), "", state) != OK:
			push_error("Unreadable piece " + name)
			return false
		# As they were read and not back from the graphics card, which would wait for a frame: this also runs on other threads.
		for one: GLTFMesh in state.meshes: add_child(_lighter(one.mesh))
	if footing: footing.add_walls(read.walls)
	return true


# The same mesh with fewer triangles for far away, which the engine picks by itself.
func _lighter(from: ImporterMesh) -> MeshInstance3D:
	var to := ImporterMesh.new()
	var names := []
	for i in from.get_surface_count():
		to.add_surface(Mesh.PRIMITIVE_TRIANGLES, from.get_surface_arrays(i))
		names.append(from.get_surface_material(i).resource_name)
	to.generate_lods(25.0, 60.0, [])
	var node := MeshInstance3D.new()
	node.mesh = to.get_mesh()
	for i in names.size(): node.set_surface_override_material(i, materials.get(names[i], _plain))
	return node
