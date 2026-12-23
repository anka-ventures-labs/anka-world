extends SceneTree
# A body that walks by keys and to points, in the two places that tests/walking.py describes.
# godot --headless --path . --script tests/anka_walking.gd -- WORK
const Ground := preload("res://addons/anka_world/walking/ground.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const Plant := preload("res://addons/anka_world/walking/plant.gd")
const Vault := preload("res://addons/anka_world/walking/vault.gd")
const Wayfinder := preload("res://addons/anka_world/walking/wayfinder.gd")
var failed := false
var results := []
var gate_shut := false
# A leaf that is no door to open, whatever its state.
var mute := ""


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void:
	var folder: String = OS.get_cmdline_user_args()[0]
	var places: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "/walking.json"))
	for title in ["flat", "yard", "cracks"]:
		the_grid(title, places[title])
	rooms(places.flat)
	yard(places.yard)
	cracks(places.cracks, false)
	cracks(places["cracks turned"], true)
	small(places)
	caught()
	chance(places.worlds)
	feet()
	last.call_deferred()


# Bones have a place in the world only inside the tree.
func last() -> void:
	leaps()
	if not failed: print("ANKA WALKING OK")
	quit(int(failed))


func build(place: Dictionary, walks := true) -> Walker:
	var ground := Ground.new()
	for f in place.floors:
		ground.floors.append({"min_x": f.min[0], "max_x": f.max[0], "min_z": f.min[1], "max_z": f.max[1], "y": f.get("y", 0.0)})
	for b in place.blocks:
		ground.blocks[b.id] = {"at": Vector3(b.at[0], b.at[1], b.at[2]), "size": Vector3(b.size[0], b.size[1], b.size[2]), "kind": b.kind}
		if b.has("rotation"): ground.blocks[b.id].rotation = b.rotation
	var w := Walker.new()
	var leaves := {}
	for id in place.moving: leaves[id] = func() -> bool: return gate_shut and id != mute
	w.setup(ground, place.grid if walks else {}, leaves)
	w.way.finished.connect(func(r): results.append(r))
	w.place(Vector3(place.start[0], 0, place.start[1]))
	return w


func inside(w: Walker) -> String:
	for id in w.ground.blocks:
		if Ground.inside(w.ground.blocks[id], w.body, w.radius) > 1e-4: return id
	return ""


# Walk to the end, at a frame rate that jumps about. Returns the metres, or -1 if it never ended.
func follow(w: Walker, label: String, each := Callable(), pace := 1.25, rates := [1 / 144.0, 1 / 60.0, 1 / 20.0, 1 / 60.0]) -> float:
	var far := 0.0
	results.clear()
	for i in 6000:
		if each.is_valid(): each.call(i)
		var before := w.way.expansions
		far += w.step(rates[i % rates.size()], Vector2.ZERO, 0.0, pace)
		check(w.way.expansions - before <= w.way.per_frame, label + ": a frame searches no more than it may")
		var hit := inside(w)
		if hit:
			check(false, "%s: the body is in %s at %s" % [label, hit, w.body])
			return -1.0
		if results.size():
			check(results.size() == 1 and not w.way.active(), label + ": one end, told once")
			return far
	check(false, label + ": the walk never ended")
	return -1.0


# The same for someone who starts inside a block.
func end(w: Walker) -> void:
	results.clear()
	for i in 1200:
		if w.way.active(): w.step(1 / 60.0, Vector2.ZERO, 0.0, 1.25)


# Every step from cell to cell must be one that a body can take.
func whole(w: Walker, label: String) -> void:
	var cells := w.way.trail()
	check(cells.size() > 10, label + ": there is a way")
	for i in range(1, cells.size()):
		if not w.way.clear(cells[i - 1], cells[i]):
			check(false, "%s: no step from %s to %s" % [label, cells[i - 1], cells[i]])
			return


# Every step beside a turned block that the search would take.
func tips(w: Walker, block: Dictionary, label: String) -> void:
	var way := w.way
	var tried := 0
	for i in way.mask.size():
		var p := way.point_of(i)
		if not way.open[i] or absf(p.x - block.at.x) > 3 or absf(p.z - block.at.z) > 3: continue
		for j in [i + 1, i + way.width, i + way.width + 1, i + way.width - 1]:
			if not way.open[j] or (way.care[i] and not way.onto(i, j)): continue
			tried += 1
			if Ground.crosses(block, p, way.point_of(j), w.radius):
				check(false, "%s: a step through its tip from %s to %s" % [label, p, way.point_of(j)])
				return
	check(tried > 1000, label + ": steps to try")


func near(p: Vector3, x: float, z: float, by: float) -> bool:
	return Vector2(p.x - x, p.z - z).length() <= by


func the_grid(title: String, place: Dictionary) -> void:
	var w := build(place)
	check(w.way.ready and w.radius == place.radius and w.step_height == place.step, title + ": the grid is read")
	var count := 0
	for i in w.way.mask.size():
		if not w.way.mask[i]: continue
		count += 1
		var p := w.way.point_of(i)
		check(w.way.cell_at(p) == i, title + ": a cell and its middle")
		var y: float = w.ground.floor_height_at(p)
		check(absf(y - w.way.floor_y[i]) < 1e-5, title + ": the floor of a cell")
		for id in w.ground.blocks:
			if id not in place.moving and Ground.inside(w.ground.blocks[id], p, w.radius) > 0.0:
				check(false, "%s: cell %s stands in %s" % [title, p, id])
				return
	check(count > 1000, title + ": there is room to walk")


func rooms(place: Dictionary) -> void:
	# The door stands open against the wall of the study, then shut in its frame.
	var w := build(place)
	var leaf: Dictionary = w.ground.blocks.leaf
	var shut: Vector3 = leaf.at
	gate_shut = false
	leaf.at = Vector3(4.45, 1, 1.0)
	leaf.rotation = PI / 2
	check(w.go(Vector3(6.2, 0, 1.0)), "A free spot in the next room")
	var far := follow(w, "Through the door")
	check(results == ["arrived"] and near(w.body, 6.2, 1.0, 0.09), "It arrives: %s at %s" % [results, w.body])
	check(far > 5.7 and far < 7.2, "Without a detour: %.2f m" % far)
	whole(w, "Through the door")
	# In a hurry and at few frames a second it does not run past the corners.
	w.place(Vector3(0.5, 0, 0.5))
	w.go(Vector3(6.2, 0, 1.0))
	var fast := follow(w, "In a hurry", Callable(), 4.0, [w.FRAME])
	check(results == ["arrived"] and fast < far + 0.05, "In a hurry: %.2f m, not %.2f m" % [fast, far])
	w.place(Vector3(0.5, 0, 0.5))
	w.go(Vector3(6.2, 0, 1.0))
	for i in 30: w.step(1 / 60.0, Vector2.ZERO, 0.0, 1.25)
	w.step(1 / 60.0, Vector2(0, 0.1), 0.0, 1.25)
	check(not w.way.active(), "A key ends the walk")
	check(w.go(Vector3(1.8, 0, 1.7)), "A tap under the edge of the table")
	check(near(w.way.goal, 1.8, 2.0, 0.05) and w.way.mask[w.way.cell_at(w.way.goal)] == 1, "means the floor beside it")
	w.stop()
	check(not w.way.active() and w.way.path.is_empty(), "Stopping stops")
	check(not w.go(Vector3(1.8, 0, 1.4)), "Its middle is out of reach")
	check(not w.go(Vector3(6.75, 0, 2.85)), "Nobody can stand in the closed cupboard")
	check(not w.go(Vector3(6.75, 0, 2.7)), "nor means a tap into it the floor before it")
	check(not w.go(Vector3(30, 0, 1)), "Nor beside the world")
	# Beside a wall the point on this side counts, not one behind it.
	w.place(Vector3(3, 0, 0.5))
	check(w.go(Vector3(3.97, 0, 0.5)) == false or w.way.goal.x < 4.0, "Not behind the wall")
	w.stop()

	# Shut.
	gate_shut = true
	leaf.at = shut
	leaf.erase("rotation")
	w.place(Vector3(0.5, 0, 0.5))
	check(w.go(Vector3(6.2, 0, 1.0)), "The spot itself is free")
	follow(w, "A shut door")
	check(results == ["door"] and w.way.closed_door == "leaf", "It names the door: %s" % [results])
	check(near(w.body, 0.5, 0.5, 0.01), "and nobody has walked")
	# The leaf stands in the frame, but the host says that is no door to open.
	gate_shut = false
	check(w.go(Vector3(6.2, 0, 1.0)), "Again")
	follow(w, "Something in the frame")
	check(results == ["blocked"] and w.way.closed_door == null, "Else it is just blocked")

	# It shuts while someone is on the way, then opens again.
	leaf.at = Vector3(4.45, 1, 1.0)
	leaf.rotation = PI / 2
	w.go(Vector3(6.2, 0, 1.0))
	follow(w, "A door that shuts", func(i):
		if i == 60:
			gate_shut = true
			leaf.at = shut
			leaf.erase("rotation"))
	check(results == ["door"] and w.body.x > 0.6 and w.body.x < 3.0, "They stop at once: %s" % w.body)
	# While the search is on.
	gate_shut = false
	leaf.at = Vector3(4.45, 1, 1.0)
	leaf.rotation = PI / 2
	w.way.per_frame = 200
	w.place(Vector3(0.5, 0, 0.5))
	w.go(Vector3(6.2, 0, 1.0))
	follow(w, "A door that moves during the search", func(i):
		if i < 10: leaf.rotation = PI / 2 - 0.02 * i)
	check(results == ["arrived"], "A moved leaf starts the search again")
	leaf.rotation = PI / 2
	w.place(Vector3(0.5, 0, 0.5))
	w.go(Vector3(6.2, 0, 1.0))
	follow(w, "A door that shuts behind the search", func(_i):
		if not gate_shut and w.way.came[w.way.cell_at(Vector3(4.6, 0, 1.5))] >= 0:
			gate_shut = true
			leaf.at = shut
			leaf.erase("rotation"))
	check(results == ["door"] and near(w.body, 0.5, 0.5, 0.01), "Nobody sets out for a door that is shut: %s" % w.body)
	gate_shut = false
	leaf.at = Vector3(4.45, 1, 1.0)
	leaf.rotation = PI / 2
	# A thing nobody told the grid about: held up, plan again, give up.
	w.ground.blocks.box = {"at": Vector3(1.8, 1, 0.5), "size": Vector3(0.2, 2, 1.1), "kind": "furniture"}
	w.ground.blocks.box2 = {"at": Vector3(1.8, 1, 2.5), "size": Vector3(0.2, 2, 1.6), "kind": "furniture"}
	w.place(Vector3(0.5, 0, 0.5))
	w.go(Vector3(3, 0, 1.4))
	follow(w, "A new box")
	check(results == ["blocked"], "Held up means the end after a second try")
	w.ground.blocks.erase("box")
	w.ground.blocks.erase("box2")
	# To the next corner and not past it, also when a step is longer than that.
	w.place(Vector3(3, 0, 2.6))
	w.go(Vector3(6.2, 0, 1.0))
	while w.way.state != Wayfinder.WALK: w.way.think(w.body)
	w.way.path = [Vector3(3.1, 0, 2.6), Vector3(6.2, 0, 2.6)]
	w.stride.velocity = Vector3(4, 0, 0)
	check(w.step(w.FRAME, Vector2.ZERO, 0.0, 4.0) < 0.1001, "To the corner and no farther")
	# Where hugging a corner costs nothing, the way still goes round it.
	w.way.clearance.fill(15)
	w.place(Vector3(0.7, 0, 1.4))
	w.go(Vector3(2.9, 0, 1.0))
	follow(w, "Close round the table")
	whole(w, "Close round the table")
	w.place(Vector3(3, 0, 0.5))
	w.go(Vector3(4.6, 0, 2.4))
	follow(w, "Close round the jamb")
	whole(w, "Close round the jamb")
	w.way.limit = 20
	w.place(Vector3(0.5, 0, 2.5))
	w.go(Vector3(0.5, 0, 0.5))
	follow(w, "Too far to search")
	check(results == ["blocked"], "The limit holds")

	# Without a grid, keys still work.
	gate_shut = true
	leaf.at = shut
	leaf.erase("rotation")
	var plain := build(place, false)
	check(not plain.go(Vector3(1, 0, 2)), "No walking to a point without a grid")
	keys(plain)


func press(w: Walker, wish: Vector2, yaw: float, seconds: float, dt: float) -> float:
	var far := 0.0
	for i in roundi(seconds / dt):
		far += w.step(dt, wish, yaw, 1.25)
		var hit := inside(w)
		if hit:
			check(false, "By keys into %s at %s" % [hit, w.body])
			return far
	return far


func keys(w: Walker) -> void:
	for dt in [1 / 120.0, 1 / 30.0, 0.5]:
		w.place(Vector3(0.6, 0, 0.6))
		# Yaw 0 looks along -Z, so -90 degrees along +X.
		var far := press(w, Vector2(0, 1), -PI / 2, 2.0, minf(dt, w.FRAME))
		check(absf(far - 2.5) < 0.2 and absf(w.body.z - 0.6) < 1e-4, "Two seconds forward: %.2f m" % far)
		press(w, Vector2(0, 1), -PI / 2 + 0.5, 6.0, minf(dt, w.FRAME))
		check(w.body.x > 3.7 and w.body.x < 3.95 - w.radius + 0.01 and w.body.z < 0.3, "Along a wall into its corner: %s" % w.body)
	# One long frame does not jump through a wall.
	w.place(Vector3(3.6, 0, 0.5))
	for i in 20: w.step(3.0, Vector2(0, 1), -PI / 2, 4.0)
	check(w.body.x < 4.0, "A long frame stays inside")
	# To the side and back.
	w.place(Vector3(2, 0, 2.5))
	press(w, Vector2(1, 0), 0.0, 0.8, 1 / 60.0)
	check(w.body.x > 2.6 and absf(w.body.z - 2.5) < 1e-4, "Right is +X when looking along -Z")
	press(w, Vector2.ZERO, 0.0, 0.5, 1 / 60.0)
	check(w.stride.velocity == Vector3.ZERO, "Released, it stands")
	# Caught in a block, the short way out is open and the deep one is not.
	w.body = Vector3(1.35, 0, 1.4)
	for i in 60: w.step(1 / 60.0, Vector2(0, 1), -PI / 2, 1.25)
	check(w.body.x < 1.36, "Not deeper into the table: %s" % w.body)
	for i in 60: w.step(1 / 60.0, Vector2(0, 1), PI / 2, 1.25)
	check(w.body.x < 1.1 and inside(w) == "", "But out of it: %s" % w.body)


func yard(place: Dictionary) -> void:
	var w := build(place)
	# Open, the gate has slid behind the hedge.
	var gate: Dictionary = w.ground.blocks.gate
	gate_shut = false
	gate.at = Vector3(-14.4, 1, -6)
	check(w.go(Vector3(-18, 0, 1)), "A spot on the terrace")
	check(absf(w.way.goal.y - 0.22) < 1e-5, "The goal lies on its own floor")
	var eye := [w.eye(0.0).y, 0.0]
	w.reduced_motion = true
	follow(w, "Up the step", func(_i):
		var y := w.eye(0.0).y
		eye[1] = maxf(eye[1], absf(y - eye[0]))
		eye[0] = y)
	check(results == ["arrived"] and absf(w.body.y - 0.22) < 1e-5, "Up the step: %s %s" % [results, w.body])
	check(eye[1] > 0.005 and eye[1] < 0.13, "The eye follows in several frames: %.3f" % eye[1])
	for i in 60: w.step(1 / 60.0, Vector2.ZERO, 0.0, 1.0)
	check(absf(w.eye(0.0).y - 1.79) < 1e-3, "and ends at its height")
	check(not w.go(Vector3(-12, 0, -3)), "The platform is too high to be walked to")
	check(not w.go(Vector3(-12, 0, -2.1)), "and its edge does not mean the grass below")
	# Two steps high from the grass, one from the terrace: so round over the terrace.
	w.place(Vector3(-13.4, 0, -2))
	check(w.go(Vector3(-14.5, 0, -2)), "The ledge")
	var round_ := follow(w, "Up to the ledge")
	check(results == ["arrived"] and absf(w.body.y - 0.44) < 1e-5 and round_ > 1.7, "By the terrace: %.2f m to %s" % [round_, w.body])
	whole(w, "Up to the ledge")
	# By keys neither.
	w.place(Vector3(-12, 0, 0))
	for i in 240: w.step(1 / 60.0, Vector2(0, 1), 0.0, 1.25)
	check(w.body.z > -2.1 and w.body.y == 0.0, "nor climbed: %s" % w.body)
	# Shut, it is the way that is asked for.
	gate.at = Vector3(-14, 1, 1)
	gate_shut = true
	w.place(Vector3(-12, 0, 0))
	check(w.go(Vector3(-15, 0, 0)), "Behind the gate")
	follow(w, "The shut gate")
	check(results == ["door"] and w.way.closed_door == "gate", "The gate: %s" % [results])
	# Round the turned crate, and along it.
	w.place(Vector3(-9, 0, -5.5))
	check(w.go(Vector3(-9, 0, -0.5)), "Behind the crate")
	var far := follow(w, "Round the crate")
	check(results == ["arrived"] and far > 5.2 and far < 8.0, "Round the crate: %.2f m" % far)
	whole(w, "Round the crate")
	w.way.clearance.fill(15)
	for goal in [Vector3(-9, 0, -5.5), Vector3(-7.4, 0, -3), Vector3(-10.6, 0, -2.4)]:
		check(w.go(goal), "Close round the crate")
		follow(w, "Close round the crate")
		whole(w, "Close round the crate")
	# A leaf that stands ajar is a turned block too. No step may pass through its tip.
	gate.at = Vector3(-9, 1, 0.5)
	gate_shut = false
	for turn in [0.3, 0.8, 1.9]:
		gate.rotation = turn
		w.way.refresh()
		for block in [gate, w.ground.blocks.crate]: tips(w, block, "Turned by %.1f" % turn)
	gate.erase("rotation")
	gate.at = Vector3(-14, 1, 1)
	w.place(Vector3(-9.3, 0, -1.2))
	far = press(w, Vector2(0, 1), 0.0, 3.0, 1 / 60.0)
	check(far > 0.9 and inside(w) == "", "It slides along the crate: %.2f m to %s" % [far, w.body])


func cracks(place: Dictionary, turned: bool) -> void:
	# Both ways round, by a tap and by keys, however short a frame is.
	var from := Vector3(700, 0, -900)
	var spot := func(x: float, z: float) -> Vector3: return from + (Vector3(z, 0, x) if turned else Vector3(x, 0, z))
	var along := func(w: Walker) -> float: return w.body.z - from.z if turned else w.body.x - from.x
	var on := PI if turned else -PI / 2
	for rates in [[1 / 20.0], [1 / 60.0], [1 / 144.0]]:
		var w := build(place)
		var goal: Vector3 = spot.call(2.5, 1)
		check(w.go(goal), "Behind the crack")
		var far := follow(w, "Over the bridge", Callable(), 1.25, rates)
		check(results == ["arrived"] and far > 2.2 and near(w.body, goal.x, goal.z, 0.06), "Over the bridge: %s at %s" % [results, w.body])
		whole(w, "Over the bridge")
		goal = spot.call(3.6, 1.6)
		check(w.go(goal), "Behind the kerb")
		follow(w, "Round the kerb", Callable(), 1.25, rates)
		check(results == ["arrived"] and near(w.body, goal.x, goal.z, 0.06), "Round the kerb: %s at %s" % [results, w.body])
		check(not w.go(spot.call(5, 1)), "Nor over the moat")
		press(w, Vector2(0, 1), on + PI, 2.0, rates[0])
		check(along.call(w) > 3.017, "Not over the kerb: %.3f" % along.call(w))
		w.place(spot.call(0.5, 1))
		press(w, Vector2(0, 1), on, 2.0, rates[0])
		check(along.call(w) > 0.9 and along.call(w) < 1.001, "Nor over the crack: %.3f" % along.call(w))


# Out of a turned box by the side where one stands, never through it.
func caught() -> void:
	for turn in [0.0, 0.6, 2.2]:
		for size in [Vector3(0.1, 2, 3), Vector3(3, 2, 0.1)]:
			var w := Walker.new()
			var ground := Ground.new()
			ground.floors = [{"min_x": -5.0, "max_x": 5.0, "min_z": -5.0, "max_z": 5.0, "y": 0.0}]
			ground.blocks.board = {"at": Vector3(0.5, 1, 0.3), "size": size, "rotation": turn}
			w.setup(ground)
			var out := (Vector3.RIGHT if size.x < 1 else Vector3.BACK).rotated(Vector3.UP, turn)
			for side in [-1.0, 1.0]:
				var start: Vector3 = Vector3(0.5, 0, 0.3) + out * side * 0.02
				check(not w.opens(start, start - out * side * 0.06), "Not through a board turned by %.1f" % turn)
				check(w.opens(start, start + out * side * 0.06), "But away from it")
				for along in [-0.06, 0.06]:
					check(w.opens(start, start + out * side * 0.01 + out.cross(Vector3.UP) * along), "also at a slant")


func footing(w: Walker, a: Vector3, b: Vector3) -> bool:
	# Straight on, or one axis after the other.
	return [Vector3(b.x, 0, a.z), Vector3(a.x, 0, b.z), a].any(func(c): return w.ground.level(a, c, w.step_height) and w.ground.level(c, b, w.step_height))


# Worlds that nobody thought of, off the grid: whatever go() accepts must end in the right place.
func chance(worlds: Array) -> void:
	var walked := 0
	var asked := 0
	for place in worlds:
		seed(int(place.seed))
		gate_shut = false
		var w := build(place)
		var label := "World %d" % place.seed
		for n in 6:
			var tap := Vector3(randf_range(0, 5), 0, randf_range(0, 4))
			asked += 1
			if not w.go(tap): continue
			walked += 1
			var was := [w.body]
			var rate: float = [1 / 144.0, 1 / 60.0, 1 / 30.0, 1 / 20.0][randi() % 4]
			follow(w, label, func(_i):
				# Never up or down more than a step, never where somebody could not go.
				if absf(w.body.y - was[0].y) > w.step_height + 1e-3 or not footing(w, was[0], w.body): check(false, "%s: from %s to %s" % [label, was[0], w.body])
				was[0] = w.body, 1.25, [rate])
			check(results == ["arrived"] and near(w.body, tap.x, tap.z, 0.46) and absf(w.body.y - w.ground.floor_height_at(tap)) < 0.006,
				"%s: %s at %s for %s, %.0f a second" % [label, results, w.body, tap, 1 / rate])
			# On by keys to somewhere off the grid.
			press(w, Vector2(randf_range(-1, 1), randf_range(-1, 1)), 0.0, 0.7, rate)
		# A door shuts on the walker, turned by any angle. They stay on their side and get out.
		for n in 8:
			w.place(Vector3(place.start[0], 0, place.start[1]))
			press(w, Vector2.from_angle(randf_range(0, TAU)), 0.0, randf_range(0.2, 1.5), 1 / 60.0)
			var door: Dictionary = w.ground.blocks.door
			var turn := randf_range(0, PI)
			var aside := randf_range(-0.03, 0.03)
			door.rotation = turn
			door.at = w.body + Vector3(aside, 0, randf_range(-0.6, 0.6)).rotated(Vector3.UP, turn)
			var side := func() -> float: return (w.body - door.at).rotated(Vector3.UP, -turn).x
			var began: float = side.call()
			var on := Vector2(-signf(began), 0).rotated(-turn)
			var rate: float = [1 / 144.0, 1 / 60.0, 1 / 20.0][randi() % 3]
			for i in roundi(1.0 / rate): w.step(rate, Vector2(on.x, -on.y), 0.0, 1.25)
			var now: float = side.call()
			if now * began < 0.0 and Ground.inside(door, w.body, w.radius) == 0.0 and absf((w.body - door.at).rotated(Vector3.UP, -turn).z) < 0.5:
				check(false, "%s: through a door turned by %.2f, from %.3f to %.3f" % [label, turn, began, now])
			# Somewhere else by a tap, while the door stands and later swings on. It ends, and not through it.
			w.go(Vector3(randf_range(0, 5), 0, randf_range(0, 4)))
			var i := 0
			var late := randi() % 60
			while w.way.active() and i < 4000:
				i += 1
				if i > late and i < late + 20:
					turn += 0.03
					door.rotation = turn
				var before: Vector3 = (w.body - door.at).rotated(Vector3.UP, -turn)
				w.step(rate, Vector2.ZERO, 0.0, 1.25)
				var after: Vector3 = (w.body - door.at).rotated(Vector3.UP, -turn)
				if before.x * after.x < 0.0 and maxf(absf(before.z), absf(after.z)) < 0.5: check(false, "%s: a tap through a door, %s to %s" % [label, before, after])
			check(i < 4000, label + ": a walk without an end")
			door.erase("rotation")
			door.at = Vector3(0, 1, -9)
	print("worlds %d, walks %d of %d taps" % [worlds.size(), walked, asked])
	check(walked > asked / 3, "Enough walks: %d of %d" % [walked, asked])


func small(places: Dictionary) -> void:
	# A thing that slides over the goal does not carry it along.
	gate_shut = false
	var w := build(places.panel)
	var panel: Dictionary = w.ground.blocks.panel
	panel.kind = "furniture"
	check(w.go(Vector3(2.5, 0, 1)), "In the way of the panel")
	follow(w, "A panel over the goal", func(i): panel.at.z = 0.1 + 1.2 * minf(1.0, i / 60.0))
	check(results == ["arrived"] and near(w.body, 2.5, 1, 0.45), "No farther from the tap than it may be: %s" % w.body)
	# While one moves, nothing is judged: a search that takes one frame, and one that takes many.
	for cells in [2500, 100]:
		w = build(places.panel)
		panel = w.ground.blocks.panel
		panel.size.z = 6.0
		panel.at.x = 1.5
		w.way.per_frame = cells
		check(w.go(Vector3(2.6, 0, 1)), "Behind a panel on its way")
		follow(w, "A panel on its way", func(i): panel.at.z = 1.5 + 0.03 * mini(i, 160))
		check(results == ["arrived"], "It is waited for: %s" % [results])
	# Nor when it passes over the very point.
	w = build(places.panel)
	panel = w.ground.blocks.panel
	check(w.go(Vector3(2.5, 0, 1)), "Where the panel will pass")
	follow(w, "A panel over the tap", func(i): panel.at.z = 0.1 + 0.05 * mini(i, 100))
	check(results == ["arrived"] and near(w.body, 2.5, 1, 0.06), "It lets it pass: %s at %s" % [results, w.body])
	# One that moves elsewhere stops nobody.
	w = build(places.panel)
	panel = w.ground.blocks.panel
	panel.at.x = 1.5
	w.go(Vector3(2.5, 0, 2.5))
	var stops := [0]
	follow(w, "A panel elsewhere", func(i):
		if i == 5: panel.at.z = -5.0
		if i > 5:
			panel.at.z -= 0.01
			stops[0] += int(w.way.state != Wayfinder.WALK))
	check(results == ["arrived"] and stops[0] == 0, "Nobody stops for it: %d" % stops[0])
	# Also one that sets out when the walker has.
	w = build(places.panel)
	panel = w.ground.blocks.panel
	panel.size.z = 6.0
	panel.at = Vector3(1.5, 1, 6.5)
	w.go(Vector3(2.6, 0, 1))
	follow(w, "There and back", func(i): panel.at.z = 1.5 + absf(5.0 - 0.1 * mini(i, 100)))
	check(results == ["arrived"], "There and back: %s" % [results])

	# A body on the threshold does not go through the door that shuts on it.
	for rate in [1 / 20.0, 1 / 60.0, 1 / 144.0]:
		for z in [0.5, 1.0]:
			w = build(places.panel)
			panel = w.ground.blocks.panel
			panel.at = Vector3(1.5, 1, 9)
			w.place(Vector3(0.5, 0, z))
			while w.body.x < 1.46: w.step(rate, Vector2(0, 1), -PI / 2, 1.25)
			check(w.body.x < 1.53, "On the threshold: %s" % w.body)
			var side := signf(w.body.x - 1.5)
			panel.at.z = z
			panel.size.z = 2.9
			for i in 100: w.step(rate, Vector2(0, 1), -PI / 2 if side < 0 else PI / 2, 1.25)
			check((w.body.x - 1.5) * side > 0, "Not through the door: %s" % w.body)
			for i in roundi(1.0 / rate): w.step(rate, Vector2(0, 1), PI / 2 if side < 0 else -PI / 2, 1.25)
			check((w.body.x - 1.5) * side > 0.2, "But back out of it: %s" % w.body)

	# Three ways: a panel nobody can open, a wall, and a shut door. The door is the one to name.
	gate_shut = true
	mute = "stuck"
	w = build(places.three)
	check(w.go(Vector3(2.5, 0, 0.5)), "Behind the panel")
	follow(w, "Three ways")
	check(results == ["door"] and w.way.closed_door == "door", "The door that helps: %s %s" % [results, w.way.closed_door])
	# It opens while the walker still asks what is in the way.
	var door: Dictionary = w.ground.blocks.door
	w.way.per_frame = 100
	w.go(Vector3(2.5, 0, 0.5))
	var asked := [0]
	follow(w, "It opens just then", func(_i):
		if w.way.state == Wayfinder.ASK and not asked[0]:
			asked[0] = 1
			gate_shut = false
			door.at.z = 9.0)
	check(asked[0] and results == ["arrived"], "So the way is free: %s" % [results])
	# The clock ends a frame's share too.
	w.way.per_frame = 2500
	w.way.frame_usec = 0
	w.go(Vector3(0.5, 0, 2.5))
	var before := w.way.expansions
	w.way.think(w.body)
	check(w.way.expansions - before == 8 and w.way.state == Wayfinder.SEARCH, "A slow computer searches less in a frame: %d" % w.way.expansions)
	mute = ""

	# To the edge of a step is up the step.
	for rate in [1 / 20.0, 1 / 60.0, 1 / 144.0]:
		w = build(places.step)
		check(w.go(Vector3(1.01, 0, 1)), "The edge")
		follow(w, "Up to the edge", Callable(), 1.25, [rate])
		check(results == ["arrived"] and absf(w.body.y - 0.2) < 1e-5, "On the upper floor: %s at %s" % [results, w.body])
		w.place(Vector3(0.45, 0, 1))
		w.go(Vector3(1.01, 0, 1))
		follow(w, "Up to the edge from elsewhere", Callable(), 1.25, [1 / 30.0])
		check(results == ["arrived"] and absf(w.body.y - 0.2) < 1e-5, "On the upper floor too: %s at %s" % [results, w.body])
	# A crack right beside the feet: the first cell is one on this side.
	w = build(places.hair)
	w.place(Vector3(1.02, 0, 1))
	check(w.go(Vector3(0.5, 0, 1)), "Beside a crack")
	follow(w, "Beside a crack")
	check(results == ["arrived"] and near(w.body, 0.5, 1, 0.06), "By the bridge: %s at %s" % [results, w.body])
	# And right beside a ledge.
	w = build(places.ledge)
	check(absf(w.body.y - 0.4) < 1e-5 and w.go(Vector3(1.8, 0, 1)), "The upper floor, where the start is")
	# The door shuts over the very point.
	gate_shut = false
	w = build(places.gate)
	var gate: Dictionary = w.ground.blocks.gate
	check(w.go(Vector3(1.5, 0, 1)), "The threshold")
	follow(w, "The door shuts over the tap", func(i):
		if i == 10:
			gate_shut = true
			gate.at.z = 1.0)
	check(results == ["door"] and w.way.closed_door == "gate", "It is the door: %s" % [results])
	# It shuts on someone, who taps back.
	w.place(Vector3(1.49, 0, 1))
	check(w.go(Vector3(0.5, 0, 1)), "Back out of the door")
	while w.way.active(): w.step(1 / 60.0, Vector2.ZERO, 0.0, 1.25)
	check(near(w.body, 0.5, 1, 0.06), "Back out of the door: %s" % w.body)
	# It opens onto someone in a corner, who can go nowhere: the door is still the reason.
	gate_shut = false
	w = build(places.gate)
	gate = w.ground.blocks.gate
	w.place(Vector3(3, 0, 1))
	check(w.go(Vector3(0.5, 0, 1)), "Out of the corner")
	gate_shut = true
	gate.at = Vector3(2.85, 1, 1)
	end(w)
	check(results == ["door"] and w.way.closed_door == "gate", "Behind the door: %s" % [results])
	# Something wide stands over someone. The nearest free cell lies along its side, but the way there starts inwards.
	w = build(places.panel)
	var chest: Dictionary = w.ground.blocks.panel
	chest.at = Vector3(2.35, 1, 1)
	chest.size = Vector3(1, 2, 1)
	w.place(Vector3(2.95, 0, 1.5))
	check(w.go(Vector3(2.9, 0, 2.5)), "Beside the chest")
	end(w)
	check(results == ["arrived"], "Out from under the chest: %s at %s" % [results, w.body])
	# And a door that moves elsewhere stops nobody on the way out.
	w = build(places.three)
	chest = w.ground.blocks.stuck
	chest.at = Vector3(0.6, 1, 0.8)
	chest.size = Vector3(1, 2, 1)
	w.place(Vector3(0.6, 0, 1.1))
	check(w.go(Vector3(0.6, 0, 2.5)), "Out of the chest")
	var halts := 0
	for i in 20:
		if i > 4: w.ground.blocks.door.at.z += 0.01
		w.step(1 / 60.0, Vector2.ZERO, 0.0, 1.25)
		halts += int(i > 4 and w.way.state != Wayfinder.WALK)
	check(halts == 0 and Ground.inside(chest, w.body, w.radius) > 0.0, "Nobody stops for a door elsewhere: %d at %s" % [halts, w.body])
	# Set up again without a grid, it forgets the old one.
	w.go(Vector3(2.5, 0, 1))
	w.step_height = 0.35
	w.setup(w.ground)
	check(w.step_height == 0.2 and w.radius == 0.184, "nor the old step")
	check(not w.way.active() and not w.go(Vector3(2.5, 0, 1)), "No way without a grid")


func feet() -> void:
	var w := Walker.new()
	w.setup(Ground.new())
	w.ground.floors = [{"min_x": -50.0, "max_x": 50.0, "min_z": -50.0, "max_z": 50.0, "y": 3.0}]
	w.place(Vector3.ZERO)
	check(w.body == Vector3(0, 3, 0), "Placed on the floor")
	check(w.step(3.0, Vector2(0, 1), 0.0, 4.0) < 4.0 * w.FRAME, "A long frame is a short step")
	w.place(Vector3.ZERO)
	check(w.step(1 / 60.0, Vector2.ZERO, 0.0, 4.0) == 0.0, "After a jump it stands")
	w.place(Vector3(49.5, 0, 0))
	for i in 90: w.step(1 / 60.0, Vector2(1, 0), 0.0, 1.25)
	check(w.body.x > 49.9 and w.body.x <= 50.001, "The floor ends and so does the walk: %s" % w.body)
	var post := {"at": Vector3.ZERO, "size": Vector3(1, 2, 1)}
	for x in [0.69, 0.71]:
		check(Ground.crosses(post, Vector3(x, 0, -3), Vector3(x, 0, 3), 0.2) == (x < 0.7), "Past a post at %.2f m" % x)
	# In at one end of a block is not out at the other.
	var block := {"at": Vector3.ZERO, "size": Vector3(0.9, 2, 1)}
	check(not Ground.leaves(block, Vector3(0.05, 0, -0.3), Vector3(0.05, 0, 0.5), 0.184), "Not through the length of a block")
	check(Ground.leaves(block, Vector3(0.05, 0, -0.3), Vector3(0.05, 0, -0.5), 0.184), "but back")
	# A way that ends right on the edge of something too high.
	var brink := Ground.new()
	brink.floors = [{"min_x": 1.0 + Ground.HAIR, "max_x": 2.0, "min_z": 0.0, "max_z": 1.0, "y": 0.4}, {"min_x": 0.0, "max_x": 1.5, "min_z": 0.0, "max_z": 1.0, "y": 0.0}]
	check(brink.floor_height_at(Vector3(1, 0, 0.5)) == 0.4, "The edge belongs to the upper floor")
	check(not brink.level(Vector3(0.5, 0, 0.5), Vector3(1, 0, 0.5), 0.2), "so nobody walks onto it")
	check(brink.level(Vector3(0.5, 0, 0.5), Vector3(0.999, 0, 0.5), 0.2), "but up to it")
	var split := Ground.new()
	split.floors = [{"min_x": 0.0, "max_x": 1.0, "min_z": 0.0, "max_z": 1.0, "y": 0.0}, {"min_x": 1.1, "max_x": 2.0, "min_z": 0.0, "max_z": 1.0, "y": 0.0}]
	check(not split.level(Vector3(0.5, 0, 0.5), Vector3(1.5, 0, 0.5), 0.2), "A gap in the floor")
	w.place(Vector3.ZERO)
	var steps := 0
	var before := w.phase
	var low := INF
	var high := -INF
	var far := 0.0
	for i in 600:
		far += w.step(1 / 60.0, Vector2(0, 1), 0.0, 1.25)
		if fmod(w.phase, 1.0) < fmod(before, 1.0): steps += 1
		before = w.phase
		if i > 60:
			low = minf(low, w.eye(0.0).y)
			high = maxf(high, w.eye(0.0).y)
	check(absi(steps - int(far / w.step_length)) <= 1, "A step every %.2f m: %d in %.1f m" % [w.step_length, steps, far])
	check(absf(high - low - 0.02) < 0.002, "The eye bobs by 2 cm: %.4f" % (high - low))
	w.reduced_motion = true
	check(w.eye(0.0) == w.body + Vector3.UP * w.eye_height, "and not with reduced motion")
	# A step higher than most: the eye still follows in several frames.
	w.ground.floors.push_front({"min_x": 0.0, "max_x": 50.0, "min_z": -50.0, "max_z": 50.0, "y": 3.35})
	w.step_height = 0.35
	w.place(Vector3(-0.3, 0, 0))
	var from := w.eye(0.0).y
	var most := 0.0
	for i in 60:
		w.step(1 / 60.0, Vector2(1, 0), 0.0, 1.25)
		most = maxf(most, absf(w.eye(0.0).y - from))
		from = w.eye(0.0).y
	check(w.body.y > 3.3 and most < 0.1 and absf(from - 3.35 - w.eye_height) < 0.001, "Up 35 cm: %.3f in a frame" % most)
	w.place(Vector3(-0.1, 0, 0))
	while w.body.y < 3.3: w.step(1 / 60.0, Vector2(1, 0), 0.0, 1.25)
	w.place(Vector3(-3, 0, 0))
	check(w.eye(0.0) == w.body + Vector3.UP * w.eye_height, "A jump leaves nothing to rise")
	# Looking the way it goes, at a pace nobody gets dizzy from.
	var yaw := 0.0
	var fastest := 0.0
	for i in 300:
		var next := Wayfinder.yaw_step(yaw, Vector3(1, 0, 0), 1 / 60.0)
		fastest = maxf(fastest, absf(next - yaw) * 60)
		yaw = next
	check(absf(yaw + PI / 2) < 0.01 and fastest < 1.2001, "It turns to the way: %.2f at %.2f a second" % [yaw, fastest])
	# A jump comes down again.
	w.stride.reset()
	w.stride.press()
	var air := Vector2.ZERO
	var top := 0.0
	for i in 120:
		air = w.stride.leap(air.x, air.y, 1 / 60.0)
		top = maxf(top, air.x)
	check(top > 0.3 and top < 0.5 and air == Vector2.ZERO and not w.stride.air, "A jump of %.2f m" % top)


# A jump, a throw over a rail, and shoes on a kerb.
func leaps() -> void:
	for rate in [30, 60, 144]:
		var w := Walker.new()
		w.setup(Ground.new())
		w.ground.floors = [{"min_x": -5.0, "max_x": 5.0, "min_z": -2.0, "max_z": 5.0, "y": 0.0}, {"min_x": -5.0, "max_x": 5.0, "min_z": -9.0, "max_z": -2.0, "y": 0.34}]
		w.place(Vector3.ZERO)
		check(w.jump() and not w.jump(), "One jump at a time")
		var top := 0.0
		var t := 0.0
		while w.lift > 0.0 or t < 0.3:
			w.step(1.0 / rate, Vector2.ZERO, 0.0, 1.3)
			top = maxf(top, w.body.y)
			t += 1.0 / rate
		check(absf(top - 0.41) < 0.03 and w.body.y == 0.0 and t < 0.85, "%d Hz: up %.2f m for %.2f s" % [rate, top, t])
		for i in rate * 3: w.step(1.0 / rate, Vector2(0, 1), 0.0, 1.3)
		check(w.body.z > -2.01 and w.body.y == 0.0, "A wall of 34 cm is no step")
		w.place(Vector3(0, 0, 40))
		check(not w.jump(), "Nobody jumps off nothing")
		w.place(Vector3(0, 0, -0.9))
		w.jump()
		var worst := 0.0
		for i in rate * 2:
			var was := w.eye(0.0).y
			w.step(1.0 / rate, Vector2(0, 1), 0.0, 3.0)
			worst = maxf(worst, absf(w.eye(0.0).y - was) * rate)
		check(w.body.z < -2.5 and absf(w.body.y - 0.34) < 1e-5, "but a jump gets up there, %s" % w.body)
		check(worst < 4.0, "without a jerk of the eye, %.1f m/s" % worst)
		var vault := Vault.new()
		check(not vault.start(Vector3.ZERO, Vector3(0, 0, -2), 3.0), "Nobody jumps over three metres")
		vault.start(Vector3.ZERO, Vector3(0, 0, -2), 1.2)
		check(not vault.start(Vector3.ZERO, Vector3(5, 100, 1)) and vault.active and vault.crest == 1.2, "Who is in the air already stays on the way")
		var at := Vector3.ZERO
		top = 0.0
		while vault.active:
			at = vault.step(1.0 / rate, w.stride)
			top = maxf(top, at.y)
		check(at == Vector3(0, 0, -2) and absf(top - 1.2) < 0.02, "Over the rail and down behind it")
	var figure := Node3D.new()
	root.add_child(figure)
	var rig := Skeleton3D.new()
	figure.add_child(rig)
	var names := []
	for side in [["L", 0.1], ["R", -0.1]]:
		var parent := -1
		var leg := []
		for bone in [["Thigh", Vector3(side[1], 0.92, 0)], ["Calf", Vector3(0, -0.44, 0.02)], ["Foot", Vector3(0, -0.4, -0.02)], ["Toe", Vector3(0, -0.07, 0.15)]]:
			var id := rig.add_bone(side[0] + bone[0])
			rig.set_bone_parent(id, parent)
			rig.set_bone_rest(id, Transform3D(Basis(), bone[1]))
			rig.reset_bone_pose(id)
			parent = id
			leg.append(side[0] + bone[0])
		names.append(leg)
	var plant := Plant.new()
	plant.setup(rig, names)
	# The left foot over the kerb, the right one over the road.
	var kerb := func(p: Vector3) -> float: return 0.13 if p.x > 0.0 else 0.0
	figure.position = Vector3(0, 0.13, 0)
	for i in 60:
		for b in rig.get_bone_count(): rig.reset_bone_pose(b)
		plant.apply(figure, Vector3(0, 0.13, 0), kerb, 1 / 60.0)
	for leg in [[names[0], 0.13], [names[1], 0.0]]:
		var ankle := rig.to_global(rig.get_bone_global_pose(rig.find_bone(leg[0][2])).origin)
		check(absf(ankle.y - leg[1] - 0.08) < 0.005, "An ankle at %.3f m over a floor at %.2f" % [ankle.y, leg[1]])
		check(rig.get_bone_global_pose(rig.find_bone(leg[0][2])).basis.is_equal_approx(Basis()), "and the shoe stays level")
	check(rig.to_global(rig.get_bone_global_pose(rig.find_bone("LCalf")).origin).z > 0.1, "Knees bend forwards")
	figure.free()
