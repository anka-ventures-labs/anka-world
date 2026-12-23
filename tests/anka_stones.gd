extends SceneTree
# Measured stones laid on a flat beach and on a bank, from the shared pack: each where it was measured, as large, resting on the ground.
const Stones := preload("res://addons/anka_world/stones/stones.gd")
const PACK := "res://assets/stones/boulders"
var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	push_error(what)
	failed = true


func _initialize():
	var luck := RandomNumberGenerator.new()
	luck.seed = 6
	var rows := []
	for i in 300:
		var length := luck.randf_range(0.8, 3.5)
		rows.append([luck.randf_range(-40, 40), luck.randf_range(-8, 8), length, length * luck.randf_range(0.55, 1.0), length * luck.randf_range(0.2, 0.55), luck.randf() * PI])
	var flat := func(_x: float, _z: float) -> float: return 1.5
	var bank := func(_x: float, z: float) -> float: return 10.0 - 0.6 * z
	place(rows, flat, 0.0, {})
	place(rows, bank, atan(0.6), {"buried": 0.5, "tones": [Color("404040")], "tide": 9.0, "cell": 200.0})
	if not failed: print("ANKA STONES OK")
	quit(1 if failed else 0)


func place(rows: Array, ground: Callable, slope: float, with: Dictionary) -> void:
	var stones := Stones.new()
	root.add_child(stones)
	stones.open(PACK)
	var began := Time.get_ticks_usec()
	stones.lay(rows, ground, with)
	var took := (Time.get_ticks_usec() - began) / 1000.0
	check(took < 200.0, "laying took %.0f ms" % took)
	check(stones.laid.size() == rows.size() and stones.solids.size() == rows.size(), "every stone is laid")
	var used := {}
	for i in rows.size():
		var row: Array = rows[i]
		var at: Transform3D = stones.laid[i][0]
		var kind: String = stones.laid[i][1]
		used[kind] = used.get(kind, 0) + 1
		var box := stones.mesh(kind).get_aabb()
		check(at.basis.determinant() > 0.0, "stone %d is not turned inside out" % i)
		var size := at.basis.get_scale() * box.size
		check(size.x / row[2] < 1.3 and row[2] / size.x < 1.3 and size.z / row[3] < 1.3 and row[3] / size.z < 1.3, "stone %d measures %s, not %s" % [i, size, row])
		check(absf(at.basis.y.normalized().angle_to(Vector3.UP) - slope) < 0.02, "stone %d leans with the ground" % i)
		var way := at.basis.x.normalized()
		var off := absf(angle_difference(atan2(way.z, way.x) * 2.0, row[5] * 2.0)) / 2.0
		check(off < 0.02 + slope * 0.35, "stone %d points %.2f off" % [i, off])
		# Its foot is in the ground and its head is not.
		var up := at.basis.y.normalized()
		var here := Vector3(row[0], ground.call(row[0], row[1]), row[1])
		check((at.origin - here).dot(up) < 0.0, "stone %d lies in the ground" % i)
		var shown := (at * Vector3(0, box.size.y, 0) - here).dot(up)
		check(shown > 0.0 and shown < row[4] * 1.05 + 0.01, "stone %d shows %.2f of %.2f m" % [i, shown, row[4]])
	check(used.size() == 5, "every scan is used: %s" % used)
	var drawn := 0
	for node: MultiMeshInstance3D in stones.get_children(): drawn += node.multimesh.instance_count
	check(drawn == rows.size(), "every stone is drawn")
	check(stones.get_child_count() <= (5 * 4 if with.has("cell") else 5 * 14), "%d heaps" % stones.get_child_count())
	var again := Stones.new()
	root.add_child(again)
	again.open(PACK)
	again.lay(rows, ground, with)
	check(again.laid == stones.laid, "the same rows give the same place")
	stones.weather(0.5)
	for mat in stones.materials: check(mat.get_shader_parameter("rain") == 0.5, "rain reaches every scan")
	stones.free()
	again.free()
