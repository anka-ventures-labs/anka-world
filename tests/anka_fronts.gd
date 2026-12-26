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
					check(p.is_finite() and p.x > -0.5 and p.x < size.x + 0.5 and p.y > -0.5 and p.y < size.y + 0.9, "%s leaves its cell: %s" % [name, p])


func _initialize():
	var work: String = OS.get_cmdline_user_args()[0]
	var styles: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work.path_join("fronts-styles.json")))
	for name in styles.kinds: faces(name, Cells.mesh(styles.kinds[name]))
	check(Cells.numbers({}).size() == Cells.TABLE.size() * 4, "the table is not in fours")
	check(Fronts.palette_of(styles.palettes, "cold").glass == ["#ffffff", 0.7], "a palette does not take over")
	# What differs in looks and habits wears one mesh, which has room for all of it. What has another shape does not.
	var shared := Cells.shared([{"out": 1.0, "rail": "bars"}, {"out": 1.0, "rail": "bars", "washing": 0.4, "signs": 0.2}, {"out": 0.8, "rail": "bars"}])
	check(Array(shared[0]) == [0, 0, 1] and shared[1].size() == 2 and shared[1][0].surface_get_array_len(0) > shared[1][1].surface_get_array_len(0), "Kinds share meshes wrongly: %s" % [shared[0]])
	# Sails of two tones, and a recess behind pillars that runs on: it has no walls at its sides.
	var sail := Cells.mesh({"back": "blind", "pleat": 1.75, "accent": 1})
	faces("sail", sail)
	var slots := {}
	var how: PackedFloat32Array = sail.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
	for i in range(3, how.size(), 4): slots[int(how[i])] = true
	check(slots.size() == 2, "a sail of one tone")
	var recess := {"deep": 2.0, "sill": 0.1, "head": 1.0}
	# Two lights across and three up are one bar and two, and each is seen from the front only.
	var bars := Cells.mesh(recess.merged({"lights": 2, "lights_up": 3}))
	check(bars.surface_get_array_index_len(0) - Cells.mesh(recess).surface_get_array_index_len(0) == 3 * 6, "a window has other bars than it was asked for")
	var open_ := Cells.mesh(recess.merged({"cheeks": 0}))
	faces("recess", open_)
	check(Cells.mesh(recess).surface_get_array_index_len(0) - open_.surface_get_array_index_len(0) == 12, "a recess keeps its cheeks")
	# What a mason cut is drawn by the shader and costs no mesh. Every word has its place in the table.
	check(Cells.shared([{}, {"courses": 0.5, "flutes": 0.3, "panel": 0.6, "panel_over": 0.7}])[1].size() == 1, "grooves want a mesh of their own")
	for key in Cells.DEFAULTS: check(Cells.TABLE.any(func(row): return key in row) or key == "body", "the table has no " + key)
	var houses := 0
	# A floodlight has the colour of the strips, or its own.
	var lamps := Fronts.new()
	root.add_child(lamps)
	var dyed: Dictionary = styles.duplicate(true)
	var first: String = dyed.palettes.keys()[0]
	dyed.palettes[first].flood_tone = "#0000ff"
	dyed.palettes[first].curtains = 0.25
	lamps._tables(dyed, null)
	var paint: Image = lamps._solid.get_shader_parameter("anka_front_paint").get_image()
	check(paint.get_pixel(22, 0).is_equal_approx(Color(0, 0, 1, 1)), "the floodlight has another colour: %s" % paint.get_pixel(22, 0))
	lamps._tables(styles, null)
	var silent: Image = lamps._solid.get_shader_parameter("anka_front_paint").get_image()
	check(is_equal_approx(paint.get_pixel(15, 0).a, 0.75) and silent.get_pixel(15, 0).a == 0.0, "windows without curtains: %s where a palette asks for three in four, %s where it says nothing" % [paint.get_pixel(15, 0).a, silent.get_pixel(15, 0).a])
	# In a town a sign and the room behind it agree, so every sign of a pack names a trade that has been drawn.
	var drawn := Array(DirAccess.get_files_at("res://assets/goods/shops")).filter(func(file): return file.ends_with(".shelves.bin")).map(func(file): return file.trim_suffix(".shelves.bin"))
	drawn += JSON.parse_string(FileAccess.get_file_as_string("res://assets/goods/shops/rooms/rooms.json")).kinds
	for file in DirAccess.get_files_at("res://addons/anka_world/finish/packs"):
		if not file.ends_with(".json"): continue
		var said: Array = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/finish/packs/" + file)).get("walls", {}).get("signs", [])
		for sign in said: check(sign is Dictionary and sign.get("trade", "") in drawn, "%s: nobody knows what this sign sells: %s" % [file, sign])
	# Trades with whole rooms, and who stands in for them where a plain look has none.
	for plain in [false, true]:
		var street := Fronts.new()
		root.add_child(street)
		street.plain = plain
		street._tables(styles, null)
		street.goods("res://assets/goods/shops")
		street.signs([{"say": "A", "trade": "restaurant"}, {"say": "B", "trade": "clinic"}, {"say": "C", "trade": "books"}, {"say": "D"}])
		var trades: PackedInt32Array = street._solid.get_shader_parameter("anka_front_trade")
		var told = street._solid.get_shader_parameter("anka_front_rooms_at")
		check((told == null) == plain and trades[2] == street._trades.find("books") and trades[3] == -1, "Rooms %s, trades %s" % [told, trades.slice(0, 4)])
		check(trades[0] == street._trades.find("cafe" if plain else "restaurant") and trades[1] == street._trades.find("pharmacy" if plain else "clinic") and trades[0] >= 0, "Nobody stands in for a trade: %s of %s" % [trades.slice(0, 2), street._trades])
		if not plain:
			var scenes: PackedInt32Array = street._solid.get_shader_parameter("anka_front_scene")
			check(scenes[trades[0]] == 1 and scenes[trades[2]] == -1 and scenes[street._trades.find("cafe")] == 0, "The wrong rooms: %s" % scenes)
			check((int(street._solid.get_shader_parameter("anka_front_eats")) >> 15) & 1 == 1 and scenes[15] == -1 and street._trades.size() < 16, "A sign that names no trade has goods behind it")
			# Where no sign has words, a lot is drawn among those that have shelves.
			check(int(street._solid.get_shader_parameter("anka_front_goods_kinds")) == street._trades.find("restaurant"), "Rooms among the shelves")
		street.free()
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
					check(fronts._worn[int(made[kind][i + 12])] == kind and made[kind][i + 7] + made[kind][i + 17] < row.high[1], "a cell of another kind, or over the roof")
		check(all == cells and cells > 20, "%d cells of %d" % [cells, all])
		var there := Vector3(fronts.index.sections[0].low[0], 0, fronts.index.sections[0].low[2])
		fronts.fill(there)
		var due: Array = fronts.index.sections.filter(func(row): return fronts._away(row, there) < fronts.near)
		# Only near sections throw shadows cell by cell.
		fronts.shade = 10.0
		fronts.follow(there + Vector3(4, 0, 0))
		for id in fronts.shown:
			var throws: bool = fronts.shown[id].node.get_child(0).cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			check(throws == (fronts._away(fronts.shown[id].row, there + Vector3(4, 0, 0)) < 14.0), "Shadows of a section in the wrong place")
		# The same cells in one draw for each shape and way of throwing shadows, through sections that come and go.
		var one := Fronts.new()
		root.add_child(one)
		one.together = true
		one.setup(styles, work.path_join("fronts-" + part))
		one.near = 60.0
		one.shade = 20.0
		for at in [there, there + Vector3(50, 0, 0), there + Vector3(400, 0, 0), there]:
			one.fill(at)
			var kept := 0
			for node: MultiMeshInstance3D in one._all.values(): kept += node.multimesh.visible_instance_count if node.visible and node.multimesh.visible_instance_count >= 0 else node.multimesh.instance_count if node.visible else 0
			var wanted := 0
			for row in one.shown.values():
				for mesh in row.parts: wanted += row.parts[mesh].size() / 20
			check(kept == wanted and (wanted > 0) == (one._away(one.index.sections[0], at) < 60.0 or not one.shown.is_empty()), "%d cells are drawn of %d" % [kept, wanted])
			check(one._all.size() <= one._kinds.size() * 2, "More draws than shapes")
		# With boxes, what is high up leaves its shadow to them: the rest of each wall begins where its cells end.
		one.tall = 6.0
		var row: Dictionary = one.index.sections.reduce(func(a, b): return b if b.high[1] - b.low[1] > a.high[1] - a.low[1] else a)
		there = Vector3(row.low[0], 0, row.low[2])
		var wall := PackedFloat32Array([row.low[0], row.low[2], row.high[0], row.low[2], row.high[1]])
		check(one._walls.size() % 6 == 0 and one._walls.size() > 0, "the records bring no boxes")
		one._walls = PackedFloat32Array()
		one.boxes(wall)
		one.fill(there + Vector3(5000, 0, 0))
		one.fill(there)
		var over := 0
		for id in one.shown:
			var parts: Dictionary = one.shown[id].parts
			for key in parts:
				for k in range(0, parts[key].size(), 20): check((parts[key][k + 7] > one.shown[id].row.low[1] + 6.0) == (key >= one.HIGH), "a cell on the wrong side of the line")
				if key >= one.HIGH: over += parts[key].size() / 20
		check(over > 0, "nothing is high up")
		# Whoever throws has none of them.
		var thrown := 0
		for key in one._all:
			if key.y == 1 and one._all[key].visible: thrown += one._all[key].multimesh.visible_instance_count if one._all[key].multimesh.visible_instance_count >= 0 else one._all[key].multimesh.instance_count
		var low := 0
		for one_ in one.shown.values():
			for key in one_.parts: low += one_.parts[key].size() / 20 if one_.throws and key < one.HIGH else 0
		check(thrown == low, "%d cells throw a shadow of their own in place of %d" % [thrown, low])
		var box: MeshInstance3D = one.get_children().filter(func(n): return n is MeshInstance3D and n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)[0]
		check(box.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV2][0].x <= row.low[1] + 6.01, "the box begins over the cells that leave it their shadow")
		one.free()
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
