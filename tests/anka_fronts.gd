extends SceneTree
# Fronts without a graphics device, from what tests/fronts.py wrote: cells close, face the right way and agree with their strips,
# sections come and go, and nothing in the module names a place.
#   godot --headless --path . --script tests/anka_fronts.gd -- WORK
const DIR := "res://addons/anka_world/fronts/"
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Cells := preload("res://addons/anka_world/fronts/cells.gd")
const Glow := preload("res://addons/anka_world/fronts/glow.gd")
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


# Lamps behind the lit panes: which rooms, where, how strong, and that they come and go.
func glows(part: String, fronts) -> void:
	var glow := Glow.new()
	root.add_child(glow)
	glow.setup(fronts)
	var row: Dictionary = {}
	var most := 0
	for one in fronts.index.sections:
		var panes := glow.panes(one)
		if panes.size() > most:
			most = panes.size()
			row = one
		for pane in panes:
			check(absf(pane.out.length() - 1.0) < 1e-3 and pane.out.y == 0.0 and pane.area >= glow.least and pane.dice >= 0.0 and pane.dice < 1.0, "%s: a strange pane %s" % [part, pane])
			check(pane.at.y > row.low[1] and pane.at.y < row.low[1] + 2.0 + 3.0 + glow.high + 3.0, "%s: a pane up at %.1f over %.1f" % [part, pane.at.y, row.low[1]])
	check(most > 3, "%s has %d panes near the ground" % [part, most])
	var there := Vector3((row.low[0] + row.high[0]) / 2.0, row.low[1], (row.low[2] + row.high[2]) / 2.0)
	fronts.light(Vector3.ZERO, Vector3.UP, 0.0)
	glow.follow(there, true)
	check(glow.burning == 0 and glow.get_child_count() == 0, "lamps by day")
	var before := 0
	for lit in [0.3, 0.6, 2.0]:
		fronts.light(Vector3.ZERO, Vector3.UP, lit)
		glow.follow(there, true)
		check(glow.burning >= before, "%s: fewer lamps when more rooms are lit" % part)
		before = glow.burning
	var lamps := 0
	for one in glow._shown.values():
		lamps += one.lamps.size()
		for lamp in one.lamps:
			var light: SpotLight3D = lamp[1]
			var ahead: Vector3 = -light.transform.basis.z
			check(ahead.dot(lamp[0].out) > 0.999 and (light.position - lamp[0].at).dot(lamp[0].out) < 0.0 and not light.shadow_enabled, "a lamp that looks into its room")
			var tone := glow.shine(lamp[0])
			check(absf(light.light_energy * PI / lamp[0].area - maxf(tone.x, maxf(tone.y, tone.z))) < 1e-3, "a lamp of another strength than its pane")
	check(before == lamps and lamps >= most, "%d lamps of %d burn when every room is lit" % [before, lamps])
	# One section each frame, unless it was a cut.
	var step := Glow.new()
	root.add_child(step)
	step.setup(fronts)
	var turns := 0
	while step._shown.size() < glow._shown.size() and turns < 200:
		step.follow(there)
		turns += 1
		check(step._shown.size() == turns, "more than a section in one frame")
	step.follow(there)
	check(step.burning == glow.burning, "%d lamps one by one, %d at once" % [step.burning, glow.burning])
	glow.follow(there + Vector3(5000, 0, 0), true)
	check(glow._shown.is_empty() and glow.burning == 0, "lamps stay")
	# After a night comes a day, in which one drives on, and another night.
	glow.follow(there, true)
	fronts.light(Vector3.ONE, Vector3.UP, 0.0)
	for turn in 3: glow.follow(there + Vector3(turn * 5.0, 0, 0))
	check(glow._shown.is_empty() and glow.get_child_count() == 0 and glow.burning == 0, "lamps are made by day")
	fronts.light(Vector3.ZERO, Vector3.UP, 2.0)
	for turn in turns + 1: glow.follow(there)
	check(glow.burning == before, "%d lamps in the second night, %d in the first" % [glow.burning, before])
	# Whoever changes the rooms while they are lit changes the lamps.
	fronts.rooms(1.0, Vector3(0.5, 0.36, 0.14), 0.0, 0.5)
	glow.follow(there)
	for one in glow._shown.values():
		for lamp in one.lamps:
			var tone := glow.shine(lamp[0])
			check(absf(lamp[1].light_energy * PI / lamp[0].area - maxf(tone.x, maxf(tone.y, tone.z))) < 1e-3, "a lamp keeps the strength it had")
	fronts.rooms(1.0, Vector3(0.5, 0.36, 0.14), 0.0, 1.0)
	# None is forgotten: every cell with glass in it, however high.
	glow.high = 1000.0
	var glass := 0
	for one in fronts.index.sections:
		for i in range(int(one.strips[0]), int(one.strips[0] + one.strips[1])):
			var kind: Dictionary = fronts._styles.kinds[fronts.index.kinds[int(fronts._records[i * 20 + 12])]]
			if kind.get("back", "glass") == "glass" and not kind.has("body") and fronts._records[i * 20 + 16] > 1.7 and fronts._records[i * 20 + 17] > 2.5: glass += int(fronts._records[i * 20 + 14])
	var got: int = fronts.index.sections.reduce(func(sum, one): return sum + glow.panes(one).size(), 0)
	check(glass > 20 and got >= glass, "%s: %d panes of %d" % [part, got, glass])
	fronts.light(Vector3.ONE, Vector3.UP, 0.0)
	step.free()
	glow.free()


# Three shops in one wall that climbs, each with a room above its own: the higher ones have their ground floor as well. And glass that does not fill its opening.
func climbs() -> void:
	var fronts := Fronts.new()
	fronts._styles = {"palettes": {"red": {"glass": ["#ffffff", 0.1]}}, "kinds": {"shop": {"left": 0.1, "right": 0.3, "sill": 0.4, "head": 0.6, "deep": 0.5, "door_left": 0.2, "door_right": 0.4, "door_sill": 0.1, "door_head": 0.2, "spandrel": 0.5, "proud": 0.2, "room": 9.0}, "blank": {"back": "blind"}}}
	var records := PackedFloat32Array()
	for k in 3:
		records.append_array([1, 0, 0, k * 5.0, 0, 1, 0, k * 3.0, 0, 0, 1, 7.0, 0, 0, 2, 0, 5.0, 3.5, 0, 0.3 + k * 0.1])
		records.append_array([1, 0, 0, k * 5.0, 0, 1, 0, k * 3.0 - 4.0, 0, 0, 1, 7.0, 1, 0, 1, 0, 5.0, 4.0, 0, 0.5])
	fronts._records = records
	fronts.index = {"kinds": ["shop", "blank"], "palettes": ["red"], "sections": []}
	var glow := Glow.new()
	glow.setup(fronts)
	var panes := glow.panes({"strips": [0, 6]})
	check(panes.size() == 3, "%d ground floors of 3 on a slope" % panes.size())
	for k in panes.size():
		check(panes[k].at.distance_to(Vector3(k * 5.0 + 0.3 + 2.0, k * 3.0 + 0.9 + 0.9, 7.0 + 0.2 - 0.54)) < 1e-4 and absf(panes[k].area - 4.0 * 1.8) < 1e-4, "glass at %s, of %.2f square metres" % [panes[k].at, panes[k].area])
	glow.free()
	fronts.free()


func _initialize():
	climbs()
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
	lamps._tables(dyed, null)
	var paint: Image = lamps._solid.get_shader_parameter("anka_front_paint").get_image()
	check(paint.get_pixel(22, 0).is_equal_approx(Color(0, 0, 1, 1)), "the floodlight has another colour: %s" % paint.get_pixel(22, 0))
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
		glows(part, fronts)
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
