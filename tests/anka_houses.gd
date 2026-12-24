extends SceneTree
# What tools/houses made of two surveys stands up in the engine: every record has its kind and its palette, cells come where the doors are, and the
# doors take lights. Needs what tests/houses.py wrote.
#   godot --headless --path . --script tests/anka_houses.gd -- WORK
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const EntryLights := preload("res://addons/anka_world/architecture/entry_lights.gd")
var failed := false


func check(condition: bool, message: String) -> void:
	if condition: return
	failed = true
	push_error(message)


func read(path: String): return JSON.parse_string(FileAccess.get_file_as_string(path))


func _initialize():
	var work: String = OS.get_cmdline_user_args()[0]
	var said := []
	for name in ["houses-a", "houses-b"]:
		var folder := work.path_join(name)
		var fronts := Fronts.new()
		root.add_child(fronts)
		check(fronts.setup(read(folder + "/styles.json"), folder), name + " does not open")
		fronts.boxes()
		var doors: Array = read(folder + "/doors.json")
		check(doors.size() > 0, name + " has no door at the street")
		for door in doors:
			fronts.fill(Vector3(door.at[0], 1.6, door.at[2]))
			check(fronts.shown.size() > 0, "nothing stands around a door")
			check(door.width > 0.5 and door.height > 1.7 and door.height < 3.2, "a door %s by %s" % [door.width, door.height])
		check(fronts.counted.near_triangles > 0 and fronts.counted.far_triangles > 0, name + " has no walls")
		var lights := EntryLights.new()
		root.add_child(lights)
		var fitting := ShaderMaterial.new()
		lights.setup(doors, {"away": 0.0}, fitting)
		check(lights.lights.size() == doors.size(), "a door stays dark")
		# A lamp hangs before its wall, on the street's side of the house: no part of any house holds it.
		for i in doors.size():
			var at: Vector3 = lights.lights[i].position
			for one in houses(work, name):
				for part in one.parts:
					var c := cos(float(one.yaw)); var s := sin(float(one.yaw))
					var dx: float = at.x - one.at[0]; var dz: float = at.z - one.at[1]
					var q := Vector2(dx * c - dz * s, dx * s + dz * c)
					check(not (q.x > part.box[0] and q.x < part.box[2] and q.y > part.box[1] and q.y < part.box[3]), "a lamp hangs inside a house")
		said.append("%d doors" % doors.size())
		fronts.queue_free()
		lights.queue_free()
	# Half a set of files is none, and says so. A place without houses is as good as any.
	var copy := work.path_join("houses-half")
	DirAccess.make_dir_recursive_absolute(copy)
	for short in ["records.bin", "roofs.bin", "boxes.bin", ""]:
		for file in ["index.json", "records.bin", "roofs.bin", "boxes.bin"]:
			var bytes := FileAccess.get_file_as_bytes(work.path_join("houses-a").path_join(file))
			var to := FileAccess.open(copy.path_join(file), FileAccess.WRITE)
			to.store_buffer(bytes.slice(0, bytes.size() - 4) if file == short else bytes)
			to.close()
		var half := Fronts.new()
		if short: print("The next error is meant to be there:")
		check(half.setup(read(work + "/houses-a/styles.json"), copy) == (short == "") and (short == "" or half.get_child_count() == 0), "a %s cut short is taken for a whole one" % short)
		half.free()
	var none := Fronts.new()
	check(none.setup(read(work + "/houses-none/styles.json"), work + "/houses-none"), "no house is not nothing")
	none.free()
	await process_frame
	if failed: quit(1); return
	print("ANKA HOUSES OK ", ", ".join(said))
	quit(0)


func houses(work: String, name: String) -> Array: return read(work.path_join(name + ".json")).houses
