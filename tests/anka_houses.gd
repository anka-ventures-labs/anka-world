extends SceneTree
# What tools/houses made of four surveys stands up in the engine: every record has its kind and its palette, cells come where the doors are, and the
# doors take lights. Needs what tests/houses.py and tests/lone_houses.py wrote.
#   godot --headless --path . --script tests/anka_houses.gd -- WORK
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const EntryLights := preload("res://addons/anka_world/architecture/entry_lights.gd")
var failed := false


## Two scans that need no pictures from the net, one twice as large as the other.
class Scans extends RefCounted:
	var asked := 0
	func _picture(name: String, _part: String) -> Texture2D:
		asked += 1
		var size := 32 if name == "large" else 16
		return ImageTexture.create_from_image(Image.create(size, size, true, Image.FORMAT_RGB8))


func check(condition: bool, message: String) -> void:
	if condition: return
	failed = true
	push_error(message)


func read(path: String): return JSON.parse_string(FileAccess.get_file_as_string(path))


func _initialize():
	var work: String = OS.get_cmdline_user_args()[0]
	var said := []
	for name in ["houses-a", "houses-b", "houses-hill", "houses-plain", "houses-round"]:
		var folder := work.path_join(name)
		var fronts := Fronts.new()
		root.add_child(fronts)
		check(fronts.setup(read(folder + "/styles.json"), folder), name + " does not open")
		fronts.boxes()
		var doors: Array = read(folder + "/doors.json")
		check(doors.size() > 0, name + " has no door at the street")
		for door in doors:
			fronts.fill(Vector3(door.at[0], float(door.at[1]) + 1.6, door.at[2]))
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
					if part.get("round", false): check(q.distance_to(Vector2(part.box[0] + part.box[2], part.box[1] + part.box[3]) / 2.0) > (part.box[2] - part.box[0]) / 2.0, "a lamp hangs inside a tower")
					else: check(not (q.x > part.box[0] and q.x < part.box[2] and q.y > part.box[1] and q.y < part.box[3]), "a lamp hangs inside a house")
		said.append("%d doors" % doors.size())
		fronts.queue_free()
		lights.queue_free()
	# Of two towns that share houses each shows its own side of the line between them, and none is missing or there twice.
	var sides := []
	for own in [Rect2(-1e6, -1e6, 1e6, 2e6), Rect2(0, -1e6, 1e6, 2e6), Rect2(-1e6, -1e6, 2e6, 2e6)]:
		var half := Fronts.new()
		half.own = own
		root.add_child(half)
		check(half.setup(read(work + "/houses-hill/styles.json"), work + "/houses-hill"), "a part of a town does not open")
		sides.append(half.index.sections.map(func(row): return row.id))
		# A long road moves the world, and what the shaders draw by dice stays where it was.
		half.position = Vector3(-2048, 0, 512)
		half.lie()
		for mat in half.materials(): check(mat.get_shader_parameter("anka_front_zero") == Vector2(-2048, 512), "a wall does not know where the world went")
		half.free()
	check(sides[0].size() > 0 and sides[1].size() > 0 and sides[0].size() + sides[1].size() == sides[2].size(), "a house stands on both sides, or on none: %s" % [sides])
	# Scans of two sizes lie in one stack, and the same stack serves the next town.
	var styles: Dictionary = read(work + "/houses-hill/styles.json")
	styles.skins.plain.scan = "large"
	styles.skins.clay.scan = "small"
	var scans := Scans.new()
	var stacks := []
	var towns := []
	for i in 2:
		var town := Fronts.new()
		root.add_child(town)
		check(town.setup(styles, work + "/houses-hill", scans), "scans of two sizes")
		stacks.append(town.materials()[0].get_shader_parameter("anka_front_skin"))
		towns.append(town)
	check(stacks[0] is Texture2DArray and stacks[0].get_width() == 16 and stacks[0].get_layers() == 2, "scans of two sizes make no stack")
	check(stacks[0] == stacks[1] and scans.asked == 12, "the second town reads its scans again: %d" % scans.asked)
	for town in towns: town.free()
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
