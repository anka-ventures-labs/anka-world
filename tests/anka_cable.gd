extends SceneTree
# A cable that is laid between two ends hangs, comes to rest, keeps its length and lies on what is under it: a slack one over a kerb, frame by
# frame and at once, and a line high above the ground.
const Cable := preload("res://addons/anka_world/props/cable.gd")
var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	push_error(what)
	failed = true


func _initialize():
	var kerb := func(p: Vector3) -> float: return 0.15 if p.x < 0.5 else 0.0
	var way := [Vector3(0, 1.2, 0), Vector3(0, 1.0, -0.05), Vector3(0.3, 0.3, -0.3), Vector3(1.5, 0.2, -0.3), Vector3(3.0, 0.2, 0.5), Vector3(3.2, 0.9, 1.5), Vector3(3.0, 0.95, 1.5)]
	var lead := Cable.new()
	root.add_child(lead)
	lead.lay(way, 0.0125, kerb)
	var began := Time.get_ticks_usec()
	var frames := 0
	while lead.advance(1 / 60.0): frames += 1
	var each := (Time.get_ticks_usec() - began) / 1000.0 / frames
	check(frames < 270, "it comes to rest")
	var beads := lead.beads()
	check(beads[0].is_equal_approx(way[0]) and beads[-1].is_equal_approx(way[-1]), "both ends stay")
	var most := 0.0
	var lying := 0
	for i in beads.size():
		if i: most = maxf(most, absf(beads[i].distance_to(beads[i - 1]) / lead._link - 1.0))
		if i < 2 or i > beads.size() - 3: continue
		check(beads[i].y > kerb.call(beads[i]) + 0.012, "bead %d is in the ground" % i)
		if beads[i].y < kerb.call(beads[i]) + 0.03: lying += 1
	check(most < 0.03, "stretched by %.3f" % most)
	# Without kinks: no two stretches further apart in direction than the tightest bend allows.
	var kink := 0.0
	for i in range(3, beads.size() - 2): kink = maxf(kink, (beads[i] - beads[i - 1]).angle_to(beads[i - 1] - beads[i - 2]))
	check(kink < 2.0 * lead._link / (2.0 * lead.bend) + 0.05, "a kink of %.2f" % kink)
	check(lying > beads.size() / 3, "only %d of %d beads lie on the ground" % [lying, beads.size()])
	check(not lead.advance(1.0), "at rest it costs nothing")
	var twin := Cable.new()
	root.add_child(twin)
	twin.lay(way, 0.0125, kerb)
	twin.settle()
	var off := 0.0
	for i in beads.size(): off = maxf(off, beads[i].distance_to(twin.beads()[i]))
	check(off < 0.01, "at once it ends %.3f m elsewhere" % off)
	# Between two poles it is a catenary: with a hundredth of slack the middle hangs by about sqrt(3/8 * 0.01) of the span.
	var line := Cable.new()
	root.add_child(line)
	line.slack = 1.01
	line.stiff = 0.0
	line.spacing = 0.2
	line.lay([Vector3(5, 3, 0), Vector3(5, 3, 6)], 0.004, func(_p): return 0.0)
	line.settle()
	var sag := 3.0 - line.beads()[line.beads().size() / 2].y
	check(absf(sag - 6.0 * sqrt(0.375 * 0.01)) < 0.08 and line.length() < 6.06 * 1.006, "it hangs by %.3f m and is %.3f m long" % [sag, line.length()])
	# Round a car: straight where nothing is in the way, else the shorter way round, from anywhere to anywhere.
	var car := Rect2(-1.2, -2.7, 2.4, 5.4)
	check(Cable.around(Vector2(3, 0), Vector2(3, 5), car).size() == 2, "straight past it")
	check(Cable.around(Vector2(3, 2), Vector2(-1.5, 2), car) == PackedVector2Array([Vector2(3, 2), Vector2(1.2, 2.7), Vector2(-1.2, 2.7), Vector2(-1.5, 2)]), "round its back")
	check(Cable.around(Vector2(0.1, -5), Vector2(-1.5, 2), car) == PackedVector2Array([Vector2(0.1, -5), Vector2(-1.2, -2.7), Vector2(-1.5, 2)]), "past one front corner")
	check(Cable.around(Vector2(1.0, 0), Vector2(3, 0), car)[1] == Vector2(1.2, 0), "out by the nearest side")
	var draw := RandomNumberGenerator.new()
	draw.seed = 3
	for i in 400:
		var a := Vector2(draw.randf_range(-6, 6), draw.randf_range(-6, 6))
		var b := Vector2(draw.randf_range(-6, 6), draw.randf_range(-6, 6))
		if car.has_point(a) or car.has_point(b): continue
		var path := Cable.around(a, b, car)
		var back := Cable.around(b, a, car)
		var long := 0.0
		var again := 0.0
		for k in range(1, path.size()):
			long += path[k].distance_to(path[k - 1])
			for s in 21: check(not car.grow(-0.01).has_point(path[k - 1].lerp(path[k], s / 20.0)), "through the car from %s to %s" % [a, b])
		for k in range(1, back.size()): again += back[k].distance_to(back[k - 1])
		check(path[0] == a and path[-1] == b and absf(long - again) < 1e-3, "the same way there and back")
	var arrays: Array = lead.mesh.surface_get_arrays(0)
	for t in range(0, arrays[Mesh.ARRAY_INDEX].size(), 3):
		var a: Vector3 = arrays[Mesh.ARRAY_VERTEX][arrays[Mesh.ARRAY_INDEX][t]]
		var b: Vector3 = arrays[Mesh.ARRAY_VERTEX][arrays[Mesh.ARRAY_INDEX][t + 1]]
		var c: Vector3 = arrays[Mesh.ARRAY_VERTEX][arrays[Mesh.ARRAY_INDEX][t + 2]]
		if (c - a).cross(b - a).dot(arrays[Mesh.ARRAY_NORMAL][arrays[Mesh.ARRAY_INDEX][t]]) < 0.0:
			check(false, "inside out")
			break
	if not failed: print("ANKA CABLE OK: %d beads, rest after %.1f s, %.2f ms a frame until then, stretched by %.1f%%, sharpest turn %.2f, a line hangs by %.2f m" % [beads.size(), frames / 60.0, each, most * 100, kink, sag])
	quit(1 if failed else 0)
