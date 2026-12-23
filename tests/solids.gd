extends SceneTree
# Opens the mug that tests/solids.py wrote and looks into it with rays, as a player would.

# Godot draws a triangle whose corners run clockwise. A ray cannot tell, so compare corners and
# normals, and add up the volume: a body turned inside out as a whole has less than none.
func volume(a: Array) -> float:
	var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var i: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var sum := 0.0
	for t in range(0, i.size(), 3):
		var face := (p[i[t + 2]] - p[i[t]]).cross(p[i[t + 1]] - p[i[t]])
		if face.dot(n[i[t]] + n[i[t + 1]] + n[i[t + 2]]) <= 0.0:
			return -INF
		sum += face.dot(p[i[t]]) / 6.0
	return sum

func _init() -> void:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	assert(doc.append_from_file(OS.get_cmdline_user_args()[0] + "/mug.glb", state) == OK)
	var scene := doc.generate_scene(state)
	var found := scene.find_children("*", "MeshInstance3D", true, false)
	var mesh: Mesh = found[0].mesh if found else null
	var good := mesh != null and mesh.get_surface_count() == 2
	if good:
		var box := mesh.get_aabb()
		good = is_equal_approx(snappedf(box.size.y, .0001), .095) and absf(box.size.x - .082) < .001
		var tri := mesh.generate_triangle_mesh()
		# Down through the open mouth: the first thing is the floor, and it faces up.
		var floor_hit := tri.intersect_ray(Vector3(0, .2, 0), Vector3.DOWN)
		good = good and not floor_hit.is_empty() and absf(floor_hit.position.y - .00525) < .0002 and floor_hit.normal.y > .9
		# From inside to the side: the liner, and it faces the axis.
		var wall := tri.intersect_ray(Vector3(0, .05, 0), Vector3.RIGHT)
		good = good and not wall.is_empty() and wall.position.x < .0385 and wall.normal.x < -.9
		var clay := 0.0
		for s in mesh.get_surface_count():
			clay += volume(mesh.surface_get_arrays(s))
		good = good and clay > .00005 and clay < .0002
	scene.free()
	print("ANKA SOLIDS OK" if good else "ANKA SOLIDS FAILED")
	quit(0 if good else 1)
