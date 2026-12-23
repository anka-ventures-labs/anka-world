extends SceneTree
# Fronts without a graphics device, from what tests/fronts.py wrote: cells close, face the right way and agree with their strips,
# sections come and go, and nothing in the module names a place.
#   godot --headless --path . --script tests/anka_fronts.gd -- WORK
const DIR := "res://addons/anka_world/fronts/"
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Cells := preload("res://addons/anka_world/fronts/cells.gd")
var failed := false


func check(condition: bool, message: String) -> void:
	if condition: return
	failed = true
	push_error(message)


# Every triangle shows the side to which its normal points, at three sizes of the cell.
func faces(name: String, mesh: ArrayMesh) -> void:
	for size in [Vector3(3.0, 3.2, 1.0), Vector3(2.0, 2.9, 4.0), Vector3(5.5, 4.4, 9.0)]:
		for s in mesh.get_surface_count():
			var a := mesh.surface_get_arrays(s)
			var share: PackedFloat32Array = a[Mesh.ARRAY_CUSTOM0]
			var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var normal: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
			var index: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			var real := PackedVector3Array()
			for i in at.size(): real.append(at[i] + Vector3(share[i * 4], share[i * 4 + 1], share[i * 4 + 2]) * size)
			for i in range(0, index.size(), 3):
				var n := (real[index[i + 2]] - real[index[i]]).cross(real[index[i + 1]] - real[index[i]])
				if n.length() < 1e-6: continue
				check(n.normalized().dot(normal[index[i]]) > 0.1, "%s shows its back at %s" % [name, size])
				for k in 3:
					var p := real[index[i + k]]
					check(p.is_finite() and p.x > -0.5 and p.x < size.x + 0.5 and p.y > -0.4 and p.y < size.y + 0.9, "%s leaves its cell: %s" % [name, p])


func _initialize():
	var work: String = OS.get_cmdline_user_args()[0]
	var styles: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work.path_join("fronts-styles.json")))
	for name in styles.kinds: faces(name, Cells.mesh(styles.kinds[name]))
	check(Cells.numbers({}).size() == Cells.TABLE.size() * 4, "the table is not in fours")
	check(Fronts.palette_of(styles.palettes, "cold").glass == ["#ffffff", 0.7], "a palette does not take over")
	var houses := 0
	for part in ["a", "b"]:
		var fronts := Fronts.new()
		root.add_child(fronts)
		check(fronts.setup(styles, work.path_join("fronts-" + part)), "no records")
		fronts.near = 80.0
		var all := 0
		var cells := 0
		for row in fronts.index.sections:
			var made := fronts.cells(row)
			for i in range(int(row.strips[0]), int(row.strips[0] + row.strips[1])): all += int(fronts._records[i * 20 + 14])
			for kind in made:
				cells += made[kind].size() / 20
				for i in range(0, made[kind].size(), 20):
					check(int(made[kind][i + 12]) == kind and made[kind][i + 7] + made[kind][i + 17] < row.high[1], "a cell of another kind, or over the roof")
		check(all == cells and cells > 20, "%d cells of %d" % [cells, all])
		var there := Vector3(fronts.index.sections[0].low[0], 0, fronts.index.sections[0].low[2])
		fronts.fill(there)
		var due: Array = fronts.index.sections.filter(func(row): return fronts._away(row, there) < fronts.near)
		check(fronts.shown.size() == due.size() and fronts.counted.near_triangles > 0, "%d near sections of %d" % [fronts.shown.size(), due.size()])
		fronts.fill(there + Vector3(5000, 0, 0))
		check(fronts.shown.is_empty() and fronts.counted.near_triangles == 0 and fronts.counted.near_nodes == 0, "far sections stay")
		fronts.light(Vector3.ONE, Vector3.UP, 0.5)
		houses += int(fronts.index.made_from.buildings)
		# Other styles do not fit these records.
		fronts.queue_free()
	for file in DirAccess.get_files_at(DIR):
		if not file.get_extension() in ["gd", "gdshader", "gdshaderinc"]: continue
		var text := FileAccess.get_file_as_string(DIR + file).to_lower()
		for word in ["hanoi", "ocean park", "sapphire", "vinhomes", "malibu"]:
			check(not text.contains(word), "%s knows a place: %s" % [file, word])
		if file.ends_with("gdshader"): check(load(DIR + file) is Shader, file + " does not load")
	if not failed: print("ANKA FRONTS OK, %d houses, %d kinds" % [houses, styles.kinds.size()])
	quit(1 if failed else 0)
