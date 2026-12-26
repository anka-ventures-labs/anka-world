extends SceneTree
## Where the joints of somebody are when every correction has been applied, in the mean of a clip:
## godot --headless --path STAGE --fixed-fps 60 --script stance.gd -- LIBRARY VERSION NAME,NAME PEOPLE Idle,Walk
## PEOPLE holds NAME/look.json. A line "STANCE {who, action, own, at}" for each. What a skeleton says before its modifiers
## ran is the clip, not the person: read that way, a stoop went unseen.
const People := preload("res://addons/anka_world/people/people.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var people = People.new(args[0], args[1])
	for spec in args[2].split(","):
		var one = people.person(JSON.parse_string(FileAccess.get_file_as_string(args[3].path_join(spec).path_join("look.json"))))
		root.add_child(one)
		for action in args[4].split(","):
			one.play(action, 0.0)
			var sum := {}
			var skin := {}
			var n := [0]
			var take := func():
				n[0] += 1
				if n[0] < 20: return
				for b in one.rig.get_bone_count():          # and what moves the skin: rows of three by four, summed
					var t: Transform3D = one.rig.get_bone_global_pose(b) * one.rig.get_bone_global_rest(b).affine_inverse()
					var row := [t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x, t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y, t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z]
					if not skin.has(b): skin[b] = row
					else: for k in 12: skin[b][k] += row[k]
				for name in ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "LeftEye", "RightEye", "LeftShoulder", "RightShoulder", "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "LeftFoot", "LeftHand"]:
					sum[name] = sum.get(name, Vector3.ZERO) + one.rig.get_bone_global_pose(one.rig.find_bone(name)).origin
			one._solver.modification_processed.connect(take)
			for i in int(one.player.get_animation(action).length * 60.0) + 20: await process_frame          # the whole clip: people sway
			one._solver.modification_processed.disconnect(take)
			var out := {}
			for name in sum: out[name] = [snappedf(sum[name].x / (n[0] - 19), 0.0001), snappedf(sum[name].y / (n[0] - 19), 0.0001), snappedf(sum[name].z / (n[0] - 19), 0.0001)]
			var moved := {}
			for b in skin: moved[one.rig.get_bone_name(b)] = skin[b].map(func(v): return snappedf(v / (n[0] - 19), 0.00001))
			print("STANCE ", JSON.stringify({"who": spec, "action": action, "own": one._bearing.size(), "at": out, "skin": moved}))
		one.queue_free()
	quit()
