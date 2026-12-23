extends SceneTree
# Opens the mug that tests/solids.py wrote and looks into it with rays, as a player would.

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
		good = good and not floor_hit.is_empty() and floor_hit.position.y < .01 and floor_hit.normal.y > .9
		# From inside to the side: the liner, and it faces the axis.
		var wall := tri.intersect_ray(Vector3(0, .05, 0), Vector3.RIGHT)
		good = good and not wall.is_empty() and wall.position.x < .0385 and wall.normal.x < -.9
	scene.free()
	print("ANKA SOLIDS OK" if good else "ANKA SOLIDS FAILED")
	quit(0 if good else 1)
