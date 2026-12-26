extends SceneTree
# Every script and every shader of the engine compiles, also one that builds on another which has changed, and scripts wait for other threads in the one way that cannot stand still. godot --headless --path . --script tests/anka_scripts.gd


func _initialize() -> void:
	var bad := 0
	var many := 0
	var shaders := 0
	var folders := ["res://addons/anka_world", "res://starter"]
	while folders:
		var folder: String = folders.pop_back()
		for name in DirAccess.get_directories_at(folder): folders.append(folder.path_join(name))
		for name in DirAccess.get_files_at(folder):
			if name.get_extension() == "gdshader":
				# A shader that does not compile is a white thing on a screen, and without one nobody notices: then Godot knows none of its uniforms.
				var shader: Shader = load(folder.path_join(name))
				if shader.get_shader_uniform_list().is_empty() and shader.code.contains("\nuniform "):
					push_error("Does not compile: " + folder.path_join(name))
					bad += 1
				shaders += 1
			if name.get_extension() != "gd": continue
			many += 1
			var script = load(folder.path_join(name))
			if name != "threads.gd":
				var row := 0
				for line in FileAccess.get_file_as_string(folder.path_join(name)).split("\n"):
					row += 1
					# Where a thread asks the renderer while the first one simply waits for it, a game stands still for ever, and only with a screen.
					if line.contains("WorkerThreadPool.wait_for_") or line.contains(".wait_to_finish(") or line.contains("OS.delay_"):
						push_error("%s:%d waits for a thread without answering it. Use Threads.finish() or finish_group()" % [folder.path_join(name), row])
						bad += 1
			if script is GDScript and script.can_instantiate(): continue
			push_error("Does not compile: " + folder.path_join(name))
			bad += 1
	if bad == 0 and many > 100 and shaders > 50: print("ANKA SCRIPTS OK: %d, and %d shaders" % [many, shaders])
	quit(1 if bad or many <= 100 or shaders <= 50 else 0)
