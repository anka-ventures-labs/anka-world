# Every car as the wreck code sees it: its panes by kind, which way windscreens and roofs look, the room before and behind. From the root of the engine: godot --headless --path . --script panes.gd
extends SceneTree
const Wreck := preload("res://addons/anka_world/vehicles/wreck.gd")
func _init() -> void:
	for name in DirAccess.get_directories_at("res://assets/cars"):
		if not FileAccess.file_exists("res://assets/cars/%s/far.glb.bin" % name): continue
		var w = Wreck.new("res://assets/cars/" + name)
		var n := {}
		var s := []
		for p in w.form.panes:
			n[p.what] = n.get(p.what, 0) + 1
			if p.what == "laminated": s.append("%s %.2f" % ["screen" if absf(p.normal.z) >= 0.15 and p.box.get_center().z < 0.1 else "roof" if absf(p.normal.z) < 0.15 else "other", p.normal.z])
		s.sort()
		print("PANE ", name, " | ", w.form.panes.size(), " | tempered ", n.get("tempered", 0), " lamp ", n.get("lamp", 0), " lens ", n.get("lens", 0), " laminated ", n.get("laminated", 0), " ", s, " | room %.3f %.3f" % [w.form.room[0], w.form.room[1]], " | holds ", w.form.holds)
	quit()
