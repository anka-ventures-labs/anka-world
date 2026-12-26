extends SceneTree
# People who stand about, headless: godot --script tests/anka_visitors.gd. The shelf is the engine's own.
const Visitors := preload("res://addons/anka_world/people/visitors.gd")
const Standing := preload("res://addons/anka_world/people/standing.gd")
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")
const Ground := preload("res://addons/anka_world/walking/ground.gd")
const SHELF := "res://assets/people/lookout"

var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	failed = true
	push_error(what)


func _initialize() -> void:
	var names := DirAccess.get_directories_at(SHELF)
	check(names.size() >= 8, "%d people" % names.size())
	for name in names:
		var one := Standing.new()
		root.add_child(one)
		one.open(SHELF.path_join(name))
		var mesh: Mesh = one.mesh
		check(mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_CUSTOM0 != 0, name + " has no bones")
		var rows: PackedFloat32Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
		var corners: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var bones: int = one.sheet.bones.size()
		check(rows.size() == corners.size() * 4, name + ": four numbers a corner")
		var good := true
		for i in corners.size():
			var whole := 0.0
			for k in 4:
				whole += fposmod(rows[i * 4 + k], 1.0)
				good = good and int(rows[i * 4 + k]) < bones
			good = good and absf(whole - 1.0) < 0.01
		check(good, name + ": shares do not add up, or a bone that is not there")
		var box := mesh.get_aabb()
		check(absf(box.position.y) < 0.03 and absf(box.end.y - one.sheet.tall) < 0.03 and box.end.y > 1.5 and box.end.y < 2.0, "%s stands from %.2f to %.2f" % [name, box.position.y, box.end.y])
		check(one.custom_aabb.encloses(box), name + " leaves its room")
		var motion: Texture2D = one.material_override.get_shader_parameter("motion")
		var last := 0
		var all: Dictionary = one.sheet.motions.merged(one.sheet.get("walk", {}))
		for key in all: last = maxi(last, int(all[key].first + all[key].frames))
		check(motion.get_size() == Vector2(bones * 2, last), name + ": motions and sheet disagree")
		one.free()

	# Nobody who stands about is taken for a driver.
	check(Fleet.people("res://assets/people").all(func(folder): return not folder.begins_with(SHELF)), "somebody drives standing up")

	var ground := Ground.new()
	ground.floors = [{"min_x": -20.0, "max_x": 20.0, "min_z": -20.0, "max_z": 20.0, "y": 3.0}]
	ground.blocks.shed = {"at": Vector3(90, 0, 0), "size": Vector3.ONE}
	var rows := [{"at": [2, 5], "yaw": 0.4, "who": names[0]}, {"at": [4, 5], "yaw": 0.0, "who": "nobody"}, {"at": [500, 5], "yaw": 0.0, "who": names[1]},
		{"at": [6, 5], "yaw": -PI * 0.5, "who": names[1], "habits": {"look": 1}}]
	var some := Visitors.new()
	root.add_child(some)
	for turn in 2: some.set_down(rows, SHELF, ground)
	check(some.people.size() == 2 and ground.blocks.size() == 3, "%d people and %d blocks" % [some.people.size(), ground.blocks.size()])
	check(some.people[0].position.is_equal_approx(Vector3(2, 3, 5)) and is_equal_approx(some.people[0].rotation.y, 0.4), "elsewhere")
	check(not ground.passes(ground.blocks, Vector3(2, 3, 7), Vector3(2, 3, 3), 0.2) and ground.passes(ground.blocks, Vector3(3.2, 3, 7), Vector3(3.2, 3, 3), 0.2), "one walks through them, or not beside them")
	# Everybody has their own time, does only what they are given to, and near or far no time is lost.
	check(some.people[1].doing == "look", "a habit nobody gave")
	var again := Visitors.new()
	root.add_child(again)
	again.set_down(rows, SHELF, ground)
	var seen := {}
	for i in 30 * 300:
		some.step(1 / 30.0, Vector3(0, 4, 5))
		again.step(1 / 30.0, Vector3(150, 4, 5))
		seen[some.people[0].doing] = true
		var row: Dictionary = some.people[0].sheet.motions[some.people[0].doing]
		var at: float = some.people[0].get_instance_shader_parameter("row")
		if at < row.first or at >= row.first + row.frames - 1:
			check(false, "between two motions: %f" % at)
			break
	check(seen.size() == some.people[0].sheet.motions.size(), "in five minutes it did only %s" % [seen.keys()])
	check(some.people[1].doing == "look", "it does something else")
	check(some.people[0].doing == again.people[0].doing and absf(some.people[0].since - again.people[0].since) < 0.11, "far off, time goes at another pace")
	# Somebody whom another script frees stops nobody any more, and the others go on.
	var third := Visitors.new()
	root.add_child(third)
	var before := ground.blocks.size()
	third.set_down(rows, SHELF, ground)
	third.people[0].free()
	third.step(0.1, Vector3(0, 4, 5))
	check(third.people.size() == 1 and ground.blocks.size() == before + 1 and third.people[0].position.x == 6.0, "%d people and %d blocks once one was freed" % [third.people.size(), ground.blocks.size() - before])
	third.set_down(rows, SHELF, ground)
	third.people[1].free()
	third.set_down([], SHELF, ground)
	check(ground.blocks.size() == before, "blocks of nobody")
	third.free()
	# A folder that lacks something, or holds other motions than it says, makes nobody, and no block.
	var part := OS.get_cache_dir().path_join("anka_visitors_%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(part.path_join("part"))
	var whole := SHELF.path_join(names[0])
	for lacks in ["standing.motion.bin", "standing.json", "short"]:
		for name in ["standing.json", "standing.glb.bin", "standing.webp.bin", "standing.motion.bin"]:
			var bytes := FileAccess.get_file_as_bytes(whole.path_join(name))
			if name == "standing.motion.bin" and lacks == "short": bytes = bytes.slice(0, bytes.size() - 8)
			DirAccess.remove_absolute(part.path_join("part").path_join(name))
			if name != lacks: FileAccess.open(part.path_join("part").path_join(name), FileAccess.WRITE).store_buffer(bytes)
		var none := Visitors.new()
		root.add_child(none)
		none.set_down([{"at": [2, 5], "yaw": 0.0, "who": "part"}], part, ground)
		check(none.people.is_empty() and ground.blocks.size() == before, "somebody without " + lacks)
		none.free()
	for name in DirAccess.get_files_at(part.path_join("part")): DirAccess.remove_absolute(part.path_join("part").path_join(name))
	DirAccess.remove_absolute(part.path_join("part"))
	DirAccess.remove_absolute(part)
	some.free()
	check(ground.blocks.size() == 3, "blocks of people who are gone")
	again.free()
	check(ground.blocks.size() == 1, "blocks of people who are gone")
	if not failed: print("ANKA VISITORS OK")
	quit(1 if failed else 0)
