extends SceneTree
## Reads captured clips out of FBX files: godot --headless --path STAGE --script clips.gd -- IN_DIR OUT_DIR
## For each file writes NAME.json (bone names, parents, frames per second, frame
## count) and NAME.bin: per frame and bone the pose in the clip's own space,
## x y z in metres then quaternion x y z w. Frame -1 (the first) is the rest pose.

const FPS := 30.0


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	for file in DirAccess.get_files_at(args[0]):
		if file.get_extension().to_lower() != "fbx": continue
		var doc := FBXDocument.new()
		var state := FBXState.new()
		if doc.append_from_file(args[0].path_join(file), state) != OK:
			push_error("cannot read " + file)
			continue
		var scene := doc.generate_scene(state, FPS, false, false)
		root.add_child(scene)
		var players := scene.find_children("*", "AnimationPlayer", true, false)
		var rigs := scene.find_children("*", "Skeleton3D", true, false)
		var player: AnimationPlayer = players[0]
		var longest := ""
		for name in player.get_animation_list():
			if longest.is_empty() or player.get_animation(name).length > player.get_animation(longest).length: longest = name
		# Clip files carry bones as a skeleton or as plain nodes.
		var rig: Skeleton3D = rigs[0] if rigs else null
		var nodes: Array[Node] = []
		var names := []
		var parents := []
		if rig:
			for i in rig.get_bone_count():
				names.append(rig.get_bone_name(i))
				parents.append(rig.get_bone_parent(i))
		else:
			nodes = scene.find_children("*", "Node3D", true, false)
			for n in nodes:
				names.append(String(n.name))
				parents.append(nodes.find(n.get_parent()))
		var count := int(player.get_animation(longest).length * FPS) + 1
		var out := PackedFloat32Array()
		for f in range(-1, count):
			if f >= 0:
				player.play(longest)
				player.seek(f / FPS, true)
			for i in names.size():
				var t: Transform3D
				if rig:
					t = rig.global_transform * (rig.get_bone_global_rest(i) if f < 0 else rig.get_bone_global_pose(i))
				else:
					t = (nodes[i] as Node3D).global_transform
				var q := t.basis.orthonormalized().get_rotation_quaternion()
				out.append_array([t.origin.x, t.origin.y, t.origin.z, q.x, q.y, q.z, q.w])
		var id := file.get_slice(".", 0)
		var info := {bones = names, parents = parents, fps = FPS, frames = count, source = file}
		FileAccess.open(args[1].path_join(id + ".json"), FileAccess.WRITE).store_string(JSON.stringify(info))
		FileAccess.open(args[1].path_join(id + ".bin"), FileAccess.WRITE).store_buffer(out.to_byte_array())
		print(id, " ", names.size(), " bones ", count, " frames")
		scene.free()
	quit()
