extends SceneTree
const Bodywork := preload("res://addons/anka_world/dressing/bodywork.gd")
const Folder := preload("res://addons/anka_world/vehicles/folder.gd")
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
func box(folder, f) -> AABB:
	var m := Bodywork.read(Folder.file(folder, f + ".glb.bin"))
	var out := AABB()
	var first := true
	for n in m.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = n.transform * n.mesh.get_aabb()
		out = b if first else out.merge(b)
		first = false
	m.free()
	return out
func _init():
	var d := Distant.new()
	root.add_child(d)
	for c in DirAccess.get_directories_at("res://assets/cars"):
		var folder := "res://assets/cars/" + c
		var b := box(folder, "body")
		var row := []
		for f in ["mid", "far"]:
			var o := box(folder, f)
			row.append("%s left %+.0f right %+.0f long %+.0f high %+.0f" % [f, (o.position.x - b.position.x) * 1000, (o.end.x - b.end.x) * 1000, (o.size.z - b.size.z) * 1000, (o.size.y - b.size.y) * 1000])
		var hull := ""
		if d.add(folder):
			var w: AABB = d.models[folder].node.multimesh.mesh.get_aabb()
			var h: AABB = d.models[folder].plain.multimesh.mesh.get_aabb()
			hull = "hull %s %s" % [((h.position - w.position) * 1000).round(), ((h.end - w.end) * 1000).round()]
		print("CAR %-18s %s | %s" % [c, " | ".join(row), hull])
	quit()
