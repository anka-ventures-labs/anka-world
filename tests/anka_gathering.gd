extends SceneTree
# Who comes to a place and what they bring, headless: godot --script tests/anka_gathering.gd. A sloping beach and a level square, with the engine's own people.
const Gathering := preload("res://addons/anka_world/people/gathering.gd")
const Standing := preload("res://addons/anka_world/people/standing.gd")
const Beach := preload("res://addons/anka_world/props/beach.gd")
const Shapes := preload("res://addons/anka_world/props/shapes.gd")
const SHELF := "res://assets/people"

class Slope:
	var blocks := {"wall": {"at": Vector3(90, 0, 0), "size": Vector3.ONE}}
	var fall: float
	var base: float
	func _init(f: float, b: float): fall = f; base = b
	# Beyond 60 m there is water.
	func floor_height_at(p: Vector3) -> float: return NAN if absf(p.z) > 60.0 else base + p.z * fall

var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	failed = true
	push_error(what)


func _initialize() -> void: run.call_deferred()


func run() -> void:
	things()
	# The seat of whoever sits fits the chair.
	for name in DirAccess.get_directories_at(SHELF + "/chairs"):
		var one := Standing.new()
		root.add_child(one)
		check(one.open(SHELF.path_join("chairs").path_join(name)), name + " does not open")
		check(absf(one.sheet.seat[0] - 0.46) < 0.02 and absf(one.sheet.seat[1]) < 0.02, "%s sits at %s" % [name, one.sheet.seat])
		var box: AABB = one.mesh.get_aabb()
		check(absf(box.position.y) < 0.03 and box.end.y > 1.2 and box.end.y < 1.45 and box.position.z < -0.4, "%s sits oddly: %s" % [name, box])
		check(one.custom_aabb.encloses(box), name + " leaves its room")
		one.free()
	stay("a beach", Slope.new(-0.08, 2.0), [
		{"at": [2, 3], "yaw": 0.4, "who": "chairs/f03", "from": 0.1}, {"at": [3, 3], "yaw": 0.0, "who": "lookout/m16", "from": 0.6}, {"at": [3, 300], "yaw": 0.0, "who": "lookout/m16"}],
		[{"what": "chair", "at": [2, 3], "yaw": 0.4, "from": 0.1}, {"what": "parasol", "at": [2, 2], "across": 2.4, "from": 0.1}, {"what": "towel", "at": [6, 4], "from": 0.6}, {"what": "board", "at": [6, 90]}])
	stay("a square", Slope.new(0.0, 12.0), [
		{"at": [-12, -8], "yaw": 2.0, "who": "lookout/f17", "from": 0.1}, {"at": [-10, -8], "yaw": -1.0, "who": "lookout/m06", "from": 0.6}],
		[{"what": "parasol", "at": [-11, -10], "across": 3.2, "colours": ["ffffff"], "from": 0.1}, {"what": "box", "at": [-13, -9], "from": 0.6}])
	if not failed: print("ANKA GATHERING OK")
	quit(1 if failed else 0)


# Each thing alone, on a slope: as large as it should be, on the ground and not under it.
func things() -> void:
	var ground := func(p: Vector2) -> float: return 5.0 + 0.1 * p.x
	var sizes := {
		"parasol": [{"across": 2.4}, Vector3(2.2, 2.2, 2.2), Vector3(2.6, 2.7, 2.6)], "chair": [{}, Vector3(0.5, 0.9, 0.5), Vector3(0.75, 1.02, 0.75)], "box": [{}, Vector3(0.5, 0.35, 0.3), Vector3(0.65, 0.5, 0.45)],
		"towel": [{"wide": 0.9, "long": 1.8}, Vector3(0.75, 0.05, 1.5), Vector3(1.05, 0.3, 1.95)], "board": [{"long": 2.8, "wide": 0.56}, Vector3(0.5, 0.15, 2.7), Vector3(0.6, 0.45, 2.9)]}
	for what in sizes:
		for at in [[0.0, 0.0], [40.0, -7.0]]:
			var mesh := Beach.build([{"what": what, "at": at}.merged(sizes[what][0])], ground)
			var box := mesh.get_aabb()
			var low: Vector3 = sizes[what][1]
			var high: Vector3 = sizes[what][2]
			check(box.size.x > low.x and box.size.y > low.y and box.size.z > low.z and box.size.x < high.x and box.size.y < high.y and box.size.z < high.z, "%s measures %s" % [what, box.size])
			var here: float = ground.call(Vector2(at[0], at[1]))
			check(box.position.y > here - 0.13 and box.position.y < here + 0.12, "%s lies at %.2f and the ground at %.2f" % [what, box.position.y, here])
			check(absf(box.get_center().x - at[0]) < 0.2 and absf(box.get_center().z - at[1]) < 0.2, "%s is elsewhere: %s" % [what, box])
			var count := 0
			for i in mesh.get_surface_count():
				count += mesh.surface_get_array_index_len(i) / 3
				for n in mesh.surface_get_arrays(i)[Mesh.ARRAY_NORMAL]:
					if not n.is_finite() or n.length() < 0.9:
						check(false, what + " has a corner without a direction")
						break
			check(count < 1600, "%s has %d triangles" % [what, count])
	# What is outside is outside. The last ring of a pole, the cloth one sits on and a towel show it: the engine draws a skin that faces inwards as well, lit from the wrong side.
	var pole := Shapes.new()
	pole.tube(PackedVector3Array([Vector3(3, 0, 3), Vector3(3, 1, 3), Vector3(3.4, 2, 3)]), PackedFloat32Array([0.05]), 8, Color.WHITE)
	for i in 9: check(pole.normals[i].dot((pole.points[i] - Vector3(3, 0, 3)).normalized()) > 0.9, "a tube is inside out")
	for what in ["towel", "chair", "parasol"]:
		var up := 0.0
		var arrays := Beach.build([{"what": what, "at": [0, 0]}], ground).surface_get_arrays(0)
		for i in arrays[Mesh.ARRAY_NORMAL].size():
			# Of a chair only the seat lies flat.
			if what != "chair" or arrays[Mesh.ARRAY_VERTEX][i].y < 5.52: up += arrays[Mesh.ARRAY_NORMAL][i].y
		check(up > 0.0, "the upper side of a %s is below" % what)
	# At the edge of the ground a towel stays away, and over a hole it is still a towel.
	var edge := func(p: Vector2) -> float: return NAN if p.x < -0.2 else 0.0
	var shore := Node3D.new()
	check(Beach.lay(shore, [{"what": "towel", "at": [0, 0]}, {"what": "chair", "at": [0, 0]}, {"what": "towel", "at": [1, 0]}], edge).size() == 2, "a towel hangs over the edge")
	shore.free()
	var hole := func(p: Vector2) -> float: return NAN if p.distance_to(Vector2(0.2, 0.3)) < 0.1 else 1.0
	for p in Beach.build([{"what": "towel", "at": [0, 0], "wide": 2.0, "long": 2.0}], hole).surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		if not p.is_finite():
			check(false, "a towel over a hole goes nowhere")
			break
	# A towel is on the ground everywhere, not only in its middle.
	var towel := Beach.build([{"what": "towel", "at": [3, 3], "wide": 2.0, "long": 2.4, "yaw": 0.7, "colours": ["ff0000", "ffffff", "ff0000"]}], ground)
	for p in towel.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
		var over: float = p.y - ground.call(Vector2(p.x, p.z))
		if over < 0.0 or over > 0.13:
			check(false, "a towel is %.3f m over the ground" % over)
			break


func stay(name: String, footing: Slope, people: Array, brought: Array) -> void:
	var some := Gathering.new()
	root.add_child(some)
	var eye := Camera3D.new()
	root.add_child(eye)
	var first := Vector3(people[0].at[0], footing.base, people[0].at[1])
	var before := footing.blocks.size()
	for turn in 2: some.set_down({"people": people, "things": brought}, SHELF, footing)
	check(some.count() == 0 and footing.blocks.size() == before, name + ": somebody is there before the day has begun")
	check(some.things.size() == brought.filter(func(row): return absf(row.at[1]) < 60).size(), name + ": things in the water")
	# They come behind one's back, and not before one's eyes.
	eye.look_at_from_position(first + Vector3(0, 2, 30), first)
	some.step(0.1, eye, 1.0)
	check(some.count() == 2, name + ": a game that begins at noon begins empty")
	some.step(0.1, eye, 0.0, true)
	some.step(0.1, eye, 0.5)
	check(some.count() == 0, name + ": somebody appears out of nothing")
	eye.look_at_from_position(first + Vector3(0, 2, 30), first + Vector3(0, 2, 90))
	some.step(0.1, eye, 0.5)
	check(some.count() == 1 and footing.blocks.size() > before + 1, "%s: half full there are %d, and %d blocks" % [name, some.count(), footing.blocks.size() - before])
	var half := footing.blocks.size()
	eye.look_at_from_position(first + Vector3(0, 2, 30), first)
	some.step(0.1, eye, 1.0)
	check(some.count() == 1, name + ": somebody appears out of nothing")
	some.step(0.1, eye, 1.0, true)
	check(some.count() == 2 and footing.blocks.size() > half, name + ": not everybody has come")
	var drawn := some.parties.filter(func(party): return party.things.visible and party.visitors.visible).size()
	check(drawn == some.parties.size(), name + ": things of people who are there are not")
	for party in some.parties:
		for one in party.visitors.people: check(absf(one.position.y - footing.floor_height_at(one.position)) < 0.001, name + ": somebody floats")
	# In the evening they go as they came. From far off nobody sees who does.
	some.step(0.1, eye, 0.0)
	check(some.count() == 2, name + ": somebody vanishes before one's eyes")
	eye.look_at_from_position(first + Vector3(0, 2, 900), first)
	some.step(0.1, eye, 0.0)
	check(some.count() == 0 and footing.blocks.size() == before, "%s: at night there are %d and %d blocks" % [name, some.count(), footing.blocks.size() - before])
	some.step(0.1, eye, 1.0, true)
	# Somebody whom another script frees is gone at once, however far off, and so is everybody when others are set down.
	some.parties.filter(func(party): return party.visitors.people)[0].visitors.people[0].free()
	var with := footing.blocks.size()
	some.step(0.1, eye, 1.0)
	check(some.count() == 1 and footing.blocks.size() == with - 1, "%s: %d are left of two, and %d blocks fewer" % [name, some.count(), with - footing.blocks.size()])
	some.set_down({}, SHELF, footing)
	check(some.count() == 0 and footing.blocks.size() == before, name + ": blocks of whom somebody else has followed")
	# Whoever sits where the player sits makes room, and comes back behind their back.
	some.set_down({"people": people, "things": brought}, SHELF, footing)
	eye.look_at_from_position(first + Vector3(0, 2, 30), first)
	some.step(0.1, eye, 1.0)
	var all := footing.blocks.size()
	var seat := Vector3(first.x, footing.floor_height_at(first), first.z)
	check(some.taken(seat) and not some.taken(seat - Vector3(0.7, 0, 0)), name + ": nobody is said to sit there, or beside it")
	some.kept_free = seat
	some.step(0.1, eye, 1.0)
	check(some.count() == 1 and footing.blocks.size() == all - 1 and not some.taken(seat), name + ": somebody stays on the player's lap")
	some.kept_free = Vector3.INF
	some.step(0.1, eye, 1.0)
	check(some.count() == 1, name + ": somebody sits down out of nothing")
	eye.look_at_from_position(first + Vector3(0, 2, 30), first + Vector3(0, 2, 90))
	some.step(0.1, eye, 1.0)
	check(some.count() == 2 and footing.blocks.size() == all, name + ": nobody comes back to a free seat")
	# A party stays one where a square ends.
	some.set_down({"people": [{"at": [39.7, 0], "yaw": 0.0, "who": people[0].who, "party": 7}], "things": [{"what": "parasol", "at": [40.4, 0], "party": 7}, {"what": "box", "at": [41, 0], "party": 8}]}, SHELF, footing)
	check(some.parties.size() == 2 and some.parties.any(func(party): return party.visitors.people.size() == 1 and party.things.get_child_count() == 1), name + ": a parasol without who sits under it")
	some.free()
	check(footing.blocks.size() == before, name + ": blocks of nobody")
	eye.free()
