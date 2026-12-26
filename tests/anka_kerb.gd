extends SceneTree
# The edge of two streets: a Californian kerb with a gutter round a bend, lowered for cars and for people and painted; and a low granite kerb without a gutter along a straight lane.
const Kerb := preload("res://addons/anka_world/streets/kerb.gd")
const Look := preload("res://addons/anka_world/streets/kerb.gdshader")
var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	push_error(what)
	failed = true


func bend() -> Array:
	var line := []
	for i in 41: line.append([90.0 * sin(i * 0.05), -90.0 * (1.0 - cos(i * 0.05))])
	return line


# All of its faces look up or out, none is a sliver without a normal, and what one stands on is what one sees.
var ends := {"lane": [[Vector3(5, 0, 0), Vector3(0, 0, -1)], [Vector3(5, 0, 300), Vector3(0, 0, 1)]]}


func looks(kerb: Node3D, name_: String) -> Dictionary:
	var count := {}
	var steep := 0
	for node in kerb.get_children():
		var arrays: Array = node.mesh.surface_get_arrays(0)
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var out: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var what: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2]
		for i in range(0, at.size(), 3):
			var front := (at[i + 2] - at[i]).cross(at[i + 1] - at[i])
			if front.length() < 1e-9: continue
			check(front.normalized().dot((out[i] + out[i + 1] + out[i + 2]).normalized()) > 0.5, "%s: a face is seen from behind at %v" % [name_, at[i]])
			var kind := int(what[i].x)
			count[kind] = count.get(kind, 0.0) + front.length() * 0.5
			if kind in [Kerb.GUTTER, Kerb.STONE, Kerb.WALK, Kerb.BUMPS] and front.normalized().y > 0.5:
				var middle := (at[i] + at[i + 1] + at[i + 2]) / 3.0
				check(absf(kerb.height(middle.x, middle.z) - middle.y) < 0.004, "%s: one stands %.3f above what is drawn at %v" % [name_, kerb.height(middle.x, middle.z) - middle.y, middle])
			if front.normalized().y < -0.01: steep += 1
			# The first and the last thing of a run looks away from it.
			if absf(front.normalized().y) < 0.01 and kind == Kerb.WALK and ends.has(name_):
				for end in ends[name_]:
					if at[i].distance_to(end[0]) < 4.0 and absf((at[i] - end[0]).dot(end[1])) < 0.001 and absf(front.normalized().dot(end[1])) > 0.9: check(front.dot(end[1]) > 0.0, "%s: an end is seen from within" % name_)
	check(steep == 0, "%s: %d faces look down" % [name_, steep])
	return count


func highway() -> void:
	var kerb := Kerb.new()
	root.add_child(kerb)
	check(kerb.setup({"line": bend(), "first": 1000.0, "style": {"like": "caltrans A2-6"}, "sides": {
		"left": {"at": 7.0, "drops": [[1030.0, 1036.0], [1060.0, 1061.5, "domes"]], "paint": [{"from": 1040.0, "to": 1050.0, "colour": "red", "left": 0.7}]},
		"right": {"at": 7.0, "runs": [[1000.0, 1050.0], [1070.0, 1120.0]], "drops": [[1080.0, 1090.0]], "paint": [{"from": 1100.0, "to": 1110.0, "colour": "yellow"}]}}}), "it is not read")
	kerb.draw()
	var h := func(along: float, left: float) -> float:
		var p: Vector2 = kerb.at(along, left)
		return kerb.height(p.x, p.y)
	# The standard: six inches from the pan to the top, half an inch where one drives in, one in ten behind it.
	for side in [1.0, -1.0]:
		check(absf(h.call(1015.0, side * 7.1) - (0.1524 - 0.0508)) < 0.002, "the kerb is %.3f high" % h.call(1015.0, side * 7.1))
		check(is_nan(h.call(1015.0, side * 6.3)) and absf(h.call(1015.0, side * 6.99) + 0.05) < 0.002 and is_nan(h.call(1015.0, side * 9.8)), "there is a pavement on the road")
	check(absf(h.call(1033.0, 7.05) - (0.0127 - 0.0508 + 0.0012)) < 0.003, "the lowered kerb is %.3f high" % h.call(1033.0, 7.05))
	check(absf(h.call(1033.0, 7.54) - (0.0127 - 0.0508 + 0.05)) < 0.004, "the ramp is %.3f high half a metre in" % h.call(1033.0, 7.54))
	check(absf(h.call(1033.0, 9.2) - h.call(1015.0, 9.2)) < 0.003, "the ramp does not reach the pavement")
	check(h.call(1036.45, 7.1) > h.call(1035.0, 7.1) + 0.03 and h.call(1036.45, 7.1) < h.call(1037.2, 7.1) - 0.03, "no wing beside the ramp")
	check(is_nan(h.call(1060.0, -7.1)) and absf(h.call(1033.0, -7.1) - 0.1016) < 0.002, "the right side is not its own")
	# Nobody can fall between two pieces.
	for i in 1100:
		for off in [7.06, 7.4, 8.3, 9.3]: check(not is_nan(h.call(1000.3 + i * 0.09, off)), "a hole at %.1f, %.2f" % [1000.3 + i * 0.09, off])
	var area := looks(kerb, "highway")
	check(absf(area[Kerb.BUMPS] - 1.5 * 0.91 * 82.4 / 90.0) < 0.03, "%.2f square metres of bumps" % area[Kerb.BUMPS])
	check(absf(area[Kerb.GUTTER] / 0.61 - 180.0 * 83.3 / 90.0 - 100.0 * 96.7 / 90.0) < 4.0, "%.0f square metres of gutter" % area[Kerb.GUTTER])
	var dyed := {}
	for node in kerb.get_children():
		var arrays: Array = node.mesh.surface_get_arrays(0)
		var dye: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		for i in dye.size():
			if dye[i].a == 0.0: continue
			var along: float = arrays[Mesh.ARRAY_TEX_UV][i].x
			check(int(arrays[Mesh.ARRAY_TEX_UV2][i].x) in [Kerb.STONE, Kerb.SIDE], "paint beside the kerb")
			check(along > 1039.9 and along < 1050.1 if dye[i].g < 0.2 else along > 1099.9 and along < 1110.1, "paint at %.1f" % along)
			dyed["red" if dye[i].g < 0.2 else "yellow"] = dye[i].a
	check(dyed.size() == 2 and absf(dyed.red - 0.7) < 0.01 and dyed.yellow == 1.0, "paint: %s" % dyed)
	# Read again nothing is left of the first.
	var before := kerb.get_child_count()
	kerb.draw()
	check(kerb.get_child_count() == before and before > 0, "%d pieces, then %d" % [before, kerb.get_child_count()])
	kerb.free()


func lane() -> void:
	var kerb := Kerb.new()
	root.add_child(kerb)
	kerb.setup({"line": [[5, 0], [5, 300]], "style": {"like": "", "rise": 0.08, "batter": 0.0, "round": 0.008, "top": 0.12, "gutter": 0.0, "dip": 0.0, "lip": 0.02, "ramp": 0.08, "wing": 0.5, "walk": 1.3, "cross": 0.02}, "sides": {"right": {"at": 2.5, "drops": [[100, 103]]}}})
	kerb.draw()
	# Whoever goes towards +Z has -X at the right.
	check(absf(kerb.height(5 - 2.6, 50) - 0.082) < 0.001 and is_nan(kerb.height(5 + 2.6, 50)) and is_nan(kerb.height(5, 50)), "a lane's kerb: %s" % kerb.height(2.4, 50))
	check(absf(kerb.height(5 - 2.51, 101) - 0.021) < 0.002, "lowered: %s" % kerb.height(2.49, 101))
	var area := looks(kerb, "lane")
	check(not area.has(Kerb.GUTTER) and not area.has(Kerb.BUMPS), "a gutter where there is none")
	check(kerb.get_child_count() == 3, "%d pieces of 300 metres" % kerb.get_child_count())
	kerb.free()


func _initialize():
	highway()
	lane()
	if not failed: print("ANKA KERB OK")
	quit(1 if failed else 0)
