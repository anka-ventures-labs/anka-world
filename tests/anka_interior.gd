extends SceneTree
# The two places that tests/interior.py made, used: doors, a seat, a cup, curtains, the way to every room. Headless.
# godot --headless --path . --script tests/anka_interior.gd -- WORK
const Furnished := preload("res://addons/anka_world/interior/furnished.gd")
const Handling := preload("res://addons/anka_world/handling/handling.gd")
const Ground := preload("res://addons/anka_world/walking/ground.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const DT := 0.025
var failed := false
var counted := 0


func check(ok: bool, label: String) -> void:
	counted += 1
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var folder: String = OS.get_cmdline_user_args()[0] + "/interior/"
	for title in ["flat", "cabin"]:
		var place := Furnished.new()
		root.add_child(place)
		# Anywhere and turned, as a room in a street stands.
		if title == "cabin": place.transform = Transform3D(Basis(Vector3.UP, 0.9), Vector3(30, 7, -12))
		check(place.open(folder + title + ".json"), title + " opens")
		if failed: break
		var eye := Camera3D.new()
		eye.near = 0.035
		place.add_child(eye)
		var h := Handling.new()
		place.add_child(h)
		h.setup(place.model, place.data, place.blocks, eye)
		check(h.items.size() == place.data.interactions.size() + place.data.curtains.size(), "All can be used")
		await process_frame
		solid(title, place)
		doors(title, h)
		seats(title, h)
		things(title, h)
		cloth(title, h, place)
		walk(title, h, place)
		await light(title, place)
		place.free()
	if not failed: print("ANKA INTERIOR OK, %d checks" % counted)
	quit(int(failed))


func stand(h, at: Vector3, look: Vector3) -> void:
	h.camera.transform = Transform3D(Basis.looking_at(look - at), at)


func ticks(h, seconds: float) -> void:
	for i in ceili(seconds / DT): h.tick(DT, true)


func all(h, kind: String) -> Array: return h.items.filter(func(a): return a.kind == kind)


# Every node that the data names is there, and what moves is drawn round its point.
func solid(title: String, place) -> void:
	for name in place.data.nodes: check(place.model.find_child(name, false, false) is MeshInstance3D, "%s: node %s" % [title, name])
	for a in place.data.interactions:
		if a.kind != "move": continue
		var box: AABB = place.model.find_child(a.node, false, false).mesh.get_aabb()
		check(box.grow(0.02).has_point(Vector3(a.at[0], a.at[1], a.at[2])) and absf(box.position.y - a.base) < 0.003, title + ": %s is held where it is" % a.node)


func doors(title: String, h) -> void:
	check(all(h, "door").size() == 3, title + " has three doors")
	for a in all(h, "door"):
		# Nobody stands in its way.
		stand(h, Vector3(90, 1.5, 90), Vector3(90, 1.5, 91))
		var was: Vector3 = h.blockers[a.block].at
		# Doors to the outside are drawn shut, the others open.
		check(h.label(a) == ("Open door" if a.owner in ["front_door", "deck_door"] else "Close door"), title + ": what the door offers")
		h.use(a)
		ticks(h, 1)
		check(a.progress == 1.0 and h.blockers[a.block].at.distance_to(was) > 0.3, title + ": the door moves with its block")
		var leaf: AABB = a.mesh.transform * a.mesh.get_aabb()
		var b: Dictionary = h.blockers[a.block]
		check(Vector2(leaf.get_center().x - b.at.x, leaf.get_center().z - b.at.z).length() < 0.08, title + ": leaf and block stay together")
		h.use(a)
		ticks(h, 1)
		check(a.progress == 0.0 and h.blockers[a.block].at.is_equal_approx(was), title + ": and back")
	for a in all(h, "slider") + all(h, "window"):
		var at: Vector3 = a.mesh.position
		h.use(a)
		ticks(h, 1)
		check((a.mesh.position - at).is_equal_approx(h.v(a.delta)), title + ": the panel slides")
		h.use(a)
		ticks(h, 1)


# Looking at a seat from before it finds it, and one sits at the height of a sitter.
func seats(title: String, h) -> void:
	var found := 0
	for a in all(h, "sit") + all(h, "lie"):
		var seen := false
		# From one side at least: a seat may face a wall.
		for side in [Vector3.RIGHT, Vector3.LEFT, Vector3.FORWARD, Vector3.BACK]:
			stand(h, a.point + side + Vector3.UP * 0.9, a.point)
			var got = h.pick(root.get_visible_rect().size / 2, true)
			seen = seen or (got != null and got.kind == a.kind)
		found += int(seen)
		h.use(a)
		ticks(h, 0.6)
		check(h.seated == a and h.camera.position.distance_to(h.v(a.eye)) < 0.01, title + ": sits down")
		h.use(null)
		ticks(h, 0.6)
		check(h.seated == null, title + ": gets up")
	check(found == all(h, "sit").size() + all(h, "lie").size() and found > 0, "%s: %d seats found by looking" % [title, found])


func things(title: String, h) -> void:
	for a in all(h, "move"):
		var rest: Transform3D = a.mesh.transform
		stand(h, a.point + Vector3(0.5, 0.6, 0.45), a.point)
		h.use(a)
		ticks(h, 0.5)
		check(h.held == a, title + ": picks it up")
		h.placement = null
		h.set_down()
		ticks(h, 0.6)
		check(h.held == null and a.mesh.transform == rest, title + ": and puts it back")
	for a in all(h, "tap") + all(h, "shower"):
		h.use(a)
		h.tick(DT, true)
		check(a.water.visible and a.end[1] < a.get("start", a.at)[1], title + ": water falls")
		h.use(a)


# The cloth hangs before its wall, on the side of the room.
func cloth(title: String, h, place) -> void:
	for c in place.data.curtains:
		var node: MeshInstance3D = place.model.find_child(c.name, false, false)
		var middle: Vector3 = node.mesh.get_aabb().get_center()
		check((middle.z if c.axis == "x" else middle.x) * c.front > 0.05, title + ": the cloth is in the room")
		var inside: Vector3 = node.position + (Vector3.BACK if c.axis == "x" else Vector3.RIGHT) * c.front * 0.3 - (Vector3.RIGHT if c.axis == "x" else Vector3.BACK) * c.side * 0.2
		check(place.floors.any(func(f): return inside.x > f.min_x and inside.x < f.max_x and inside.z > f.min_z and inside.z < f.max_z), title + ": and over a floor")
		check(place.data.finishes[c.finish].class in ["fabric", "canvas"], title + ": it is cloth")
	h.use(all(h, "curtain")[0])
	ticks(h, 2)
	check(h.closed and h.panels[0].get_shader_parameter("draw") == 1.0, title + ": the curtains draw")


func walk(title: String, h, place) -> void:
	var ground := Ground.new()
	ground.floors = place.floors
	ground.blocks = place.blocks
	var w := Walker.new()
	w.setup(ground, place.data.grid, {})
	var start := Vector3(place.data.start[0], 0, place.data.start[1])
	var results := []
	w.way.finished.connect(func(r): results.append(r))
	var rooms := {}
	for f in place.floors: rooms[f.id] = f
	for id in rooms:
		# Somewhere in the room that is free: the grid knows.
		var goal = roomiest(place.data.grid, rooms[id])
		check(goal != null, "%s: a free spot in %s" % [title, id])
		if goal == null: continue
		w.place(start)
		results.clear()
		check(w.go(goal), "%s: a way to %s" % [title, id])
		var yaw := 0.0
		for i in 4000:
			if results.size() > 0: break
			yaw = w.face(yaw, DT)
			w.step(DT, Vector2.ZERO, yaw, 1.25)
		check(results == ["arrived"] and Vector2(w.body.x - goal.x, w.body.z - goal.z).length() < 0.3, "%s: walks to %s, %s" % [title, id, results])


# The roomiest cell of the grid in a room.
func roomiest(grid: Dictionary, f: Dictionary):
	var best = null
	var most := 0
	var at := 0
	for i in range(0, grid.clearance.size(), 2):
		var room := int(grid.clearance[i])
		for k in int(grid.clearance[i + 1]) if room > most else 0:
			var x: float = grid.origin[0] + (at + k) % int(grid.dims[0]) * grid.cell
			var z: float = grid.origin[1] + (at + k) / int(grid.dims[0]) * grid.cell
			if x > f.min_x and x < f.max_x and z > f.min_z and z < f.max_z:
				best = Vector3(x, 0, z)
				most = room
				break
		at += int(grid.clearance[i + 1])
	return best


func light(title: String, place) -> void:
	if not place.data.has("light"):
		check(place.worn.is_empty(), title + " has no light of its own")
		return
	check(place.worn.size() > 10, title + ": finishes wear the baked light")
	place.light(Color(2, 2, 2), Color(1, 0.5, 0.25))
	check(place.worn[0].get_shader_parameter("lamp_light") == Vector3(1, 0.5, 0.25), title + ": and take its strength")
	var glass := 0
	for node: MeshInstance3D in place.model.find_children("Interior*", "MeshInstance3D", true, false):
		for i in node.mesh.get_surface_count():
			var name: String = node.mesh.surface_get_material(i).resource_name
			var worn := node.get_surface_override_material(i) != null
			check(worn == place.data.finishes[name].baked, title + ": " + name)
			if worn: check(node.mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_TEX_UV2 != 0, title + ": UV2 of " + name)
			else: glass += 1
	check(glass > 0, title + ": glass and lamps keep their own look")
	await process_frame
