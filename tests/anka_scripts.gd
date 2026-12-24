extends SceneTree
# Every script of the engine compiles, also one that builds on another which has changed. godot --headless --path . --script tests/anka_scripts.gd


func _initialize() -> void:
	var bad := 0
	var many := 0
	var folders := ["res://addons/anka_world"]
	while folders:
		var folder: String = folders.pop_back()
		for name in DirAccess.get_directories_at(folder): folders.append(folder.path_join(name))
		for name in DirAccess.get_files_at(folder):
			if name.get_extension() != "gd": continue
			many += 1
			var script = load(folder.path_join(name))
			if script is GDScript and script.can_instantiate(): continue
			push_error("Does not compile: " + folder.path_join(name))
			bad += 1
	if bad == 0 and many > 100: print("ANKA SCRIPTS OK: %d" % many)
	quit(1 if bad or many <= 100 else 0)
