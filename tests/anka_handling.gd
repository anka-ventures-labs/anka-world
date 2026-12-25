extends SceneTree
# Doors, panels, curtains, seats and things to lift, in two invented rooms: one in line with the
# world and small, one turned, raised and large. Headless.
const Handling := preload("res://addons/anka_world/handling/handling.gd")
const DT := 0.025
var failed := false


# A kind of the host's own.
class Bells extends "res://addons/anka_world/handling/handling.gd":
	var rung := 0
	var poured := []
	func flow(a, t) -> void:
		poured.append(t)
		super(a, t)
	func describe(a) -> String: return "Ring" if a.kind == "bell" else ""
	func act(_a) -> void: rung += 1


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	for room in [[Transform3D.IDENTITY, 1.0], [Transform3D(Basis(Vector3.UP, 0.7), Vector3(40, 12, -9)), 1.6]]:
		var h := furnish(room[0], room[1])
		leaves(h, room[1])
		sight(h, room[1])
		lifting(h, room[1])
		seat(h, room[1])
		cloth(h)
		var room_node: Node3D = h.get_parent()
		freed(h)
		room_node.free()
	drapery()
	askew()
	bare()
	if not failed: print("ANKA HANDLING OK")
	quit(int(failed))


func box(size: Vector3, at: Vector3, title: String) -> MeshInstance3D:
	# As a compiler leaves them: the place is in the vertices and the node stands at zero.
	var tool := SurfaceTool.new()
	var shape := BoxMesh.new()
	shape.size = size
	tool.append_from(shape, 0, Transform3D(Basis.IDENTITY, at))
	var out := MeshInstance3D.new()
	out.mesh = tool.commit()
	out.name = title
	return out


func furnish(place: Transform3D, k: float) -> Node3D:
	var root_node := Node3D.new()
	root.add_child(root_node)
	root_node.transform = place
	var model := Node3D.new()
	root_node.add_child(model)
	model.add_child(box(Vector3(0.8, 2, 0.04), Vector3(0, 1, -2 * k), "leaf"))
	model.add_child(box(Vector3(0.9, 2, 0.04), Vector3(2 * k, 1, 1), "panel"))
	model.add_child(box(Vector3(0.6, 1, 0.04), Vector3(-1.5 * k, 1.5, -2 * k), "sash"))
	model.add_child(box(Vector3(0.08, 0.1, 0.08), Vector3(1, 0.85, 0.2), "mug"))
	model.add_child(box(Vector3(0.08, 0.1, 0.08), Vector3(1, 0.85, -0.6), "jar"))
	for hang in [["cloth", "x", Vector3(0, 0, 2 * k)], ["veil", "z", Vector3(-2 * k, 0, 0)]]:
		var gathered := MeshInstance3D.new()
		gathered.name = hang[0]
		gathered.mesh = Handling.curtain_mesh(hang[1], 1, 2.4)
		gathered.position = hang[2]
		model.add_child(gathered)
	var eye := Camera3D.new()
	eye.near = 0.035
	root_node.add_child(eye)
	var blocks := {
		"leaf": {"at": Vector3(0, 1, -2 * k), "size": Vector3(0.8, 2, 0.04), "kind": "door"},
		"wall": {"at": Vector3(-1.4 * k, 1.3, -2 * k), "size": Vector3(2 * k, 2.6, 0.1), "kind": "wall"},
		"table": {"at": Vector3(1, 0.4, 0), "size": Vector3(0.6, 0.8, 1.6), "kind": "furniture"},
	}
	var h := Bells.new()
	root_node.add_child(h)
	h.setup(model, {
		"surfaces": [[1, 0.8, 0.6]],
		"curtains": [
			{"name": "cloth", "axis": "x", "front": -1, "span": 0.7, "side": 1, "height": 2.4},
			{"name": "veil", "axis": "z", "front": 1, "span": 0.7, "side": 1, "height": 2.4},
		],
		"interactions": [
			{"kind": "door", "node": "leaf", "block": "leaf", "at": [0, 1, -2 * k], "handle": [0.35, 1, -2 * k], "pivot": [-0.4, 0, -2 * k], "angle": 1.4},
			{"kind": "slider", "node": "panel", "at": [2 * k, 1, 1], "delta": [-0.9, 0, 0]},
			{"kind": "window", "node": "sash", "at": [-1.5 * k, 1.5, -2 * k], "delta": [0.4, 0, 0]},
			{"kind": "move", "node": "mug", "at": [1, 0.85, 0.2], "base": 0.8},
			{"kind": "move", "node": "jar", "at": [1, 0.85, -0.6], "base": 0.8},
			{"kind": "sit", "node": "mug", "at": [-1, 0.5, 1], "eye": [-1, 1.1, 1], "target": [0, 1, 0]},
			{"kind": "tap", "node": "mug", "at": [0.8, 1.1, -1.2], "end": [0.8, 0.8, -1.2]},
			{"kind": "bell", "node": "mug", "at": [-0.6, 1.2, -0.9]},
		],
	}, blocks, eye)
	return h


func find(h, kind: String, title := "") -> Dictionary:
	for a in h.items:
		if a.kind == kind and (title == "" or a.node == title): return a
	return {}


func stand(h, at: Vector3, look: Vector3) -> void:
	h.camera.transform = Transform3D(Basis.looking_at(look - at), at)


func ticks(h, seconds: float) -> void:
	for i in ceili(seconds / DT): h.tick(DT, true)


func leaves(h, k: float) -> void:
	stand(h, Vector3(0.3, 1.5, 0), Vector3(0.35, 1, -2 * k))
	var door := find(h, "door")
	check(h.label(door) == "Open door", "A door drawn shut offers to open")
	h.use(door)
	ticks(h, 1)
	check(door.progress == 1.0 and h.label(door) == "Close door", "The door opens")
	var hinge := Vector3(-0.4, 0, -2 * k)
	check((door.mesh.transform * hinge).is_equal_approx(hinge), "The hinge stays")
	var far := Vector3(0.4, 1, -2 * k)
	check((door.mesh.transform * far).distance_to(hinge + Vector3(0.8 * cos(1.4), 1, -0.8 * sin(1.4))) < 1e-4, "By its angle")
	var solid: Dictionary = h.blockers.leaf
	check((solid.at + Basis(Vector3.UP, solid.rotation) * Vector3(0.4, 0, 0)).distance_to(door.mesh.transform * far) < 1e-4, "The collider swings along")
	# Someone in the way stops the leaf, and it goes back.
	stand(h, Vector3(0, 1.5, -2 * k), Vector3(0, 1.5, 0))
	h.use(door)
	ticks(h, 1.5)
	check(door.progress == 1.0 and door.on, "A door does not sweep through the walker")
	stand(h, Vector3(0.3, 1.5, 0.5), Vector3(0.35, 1, -2 * k))
	h.use(door)
	ticks(h, 1)
	check(door.progress == 0.0 and h.blockers.leaf.at.is_equal_approx(door.original), "The door closes where it was")
	# Nor through someone who sat down beside it while it moved.
	h.use(door)
	ticks(h, 1)
	var from: Transform3D = h.camera.transform
	h.use(door)
	h.body = from.origin # as a host does whose camera bobs: only the camera sits
	h.use({"kind": "sit", "eye": [0.25, 1.1, -2 * k - 0.3], "target": [0, 1, 0]})
	for i in 40:
		h.tick(DT, true)
		var b: Dictionary = h.blockers.leaf
		var q: Vector3 = Basis(Vector3.UP, -b.rotation) * (h.camera.position - b.at)
		if absf(q.x) < 0.4 and absf(q.z) < 0.02:
			check(false, "A door does not sweep through the seated")
			break
	h.leave()
	h.body = null
	check(h.camera.transform.is_equal_approx(from), "Up where they sat down")
	if door.on: h.use(door)
	ticks(h, 1.5)
	check(door.progress == 0.0, "And closes behind them")
	# Nobody sits down where a leaf is, moving or not, however early in its swing.
	var seat_there := {"kind": "sit", "eye": [0.25, 1.1, -2 * k - 0.3], "target": [0, 1, 0]}
	var hidden := 0
	for wait in range(0, 26, 3):
		h.use(door)
		ticks(h, 1)
		h.use(door)
		for i in wait: h.tick(DT, true)
		if h.taken(seat_there):
			hidden += 1
			# Not offered either, though one looks straight at it.
			h.items.append(seat_there.merged({"point": h.v(seat_there.eye)}))
			var was: Transform3D = h.camera.transform
			stand(h, h.v(seat_there.eye) + Vector3(1, 0.3, -0.6), h.v(seat_there.eye))
			var offered = h.pick(h.camera.get_viewport().get_visible_rect().size / 2)
			check(offered == null or offered.kind != "sit", "A seat in a door's way is not offered")
			h.camera.transform = was
			h.items.pop_back()
		h.use(seat_there)
		var turns := 0
		for i in 60:
			var way: bool = door.on
			h.tick(DT, true)
			turns += int(way != door.on)
			var b: Dictionary = h.blockers.leaf
			var q: Vector3 = Basis(Vector3.UP, -b.rotation) * (h.camera.position - b.at)
			if absf(q.x) < 0.4 and absf(q.z) < 0.02: turns = 99
		check(turns < 2 and door.progress in [0.0, 1.0], "Never sitting in a leaf, %d ticks into its swing" % wait)
		h.leave()
		if door.on: h.use(door)
		ticks(h, 1.5)
	check(hidden > 0, "The swing passes the seat")
	# The place to get up to and the body count as much as the eye.
	h.use(door)
	ticks(h, 1)
	for who in ["return", "body"]:
		stand(h, Vector3(0, 1.5, -2 * k), Vector3(0, 1.5, 0))
		var clear := Transform3D(Basis.IDENTITY, Vector3(1, 1.5, 1))
		if who == "return":
			h.seated = {"eye": [1, 1.5, 1]}
			h.return_pose = h.camera.transform
		else: h.body = h.camera.position
		h.camera.transform = clear
		door.on = false
		ticks(h, 1.5)
		check(door.progress == 1.0 and door.on, "The door keeps off the %s position" % who)
		h.seated = null
		h.body = null
	h.camera.transform = from
	h.use(door)
	ticks(h, 1)
	var panel := find(h, "slider")
	check(h.label(panel) == "Close sliding door" and not h.blockers.has("panel"), "A parked panel is open and stops nobody")
	h.use(panel)
	ticks(h, 1)
	check(h.label(panel) == "Open sliding door" and panel.mesh.position.is_equal_approx(Vector3(-0.9, 0, 0)), "The panel slides")
	var drawn: AABB = panel.mesh.transform * panel.mesh.get_aabb()
	var stop := AABB(h.blockers.panel.at - h.blockers.panel.size / 2, h.blockers.panel.size)
	check(stop.grow(1e-4).encloses(drawn) and stop.size.x < 0.91 and stop.size.z >= Handling.PANEL, "Its collider is where it is seen")
	h.use(panel)
	ticks(h, 1)
	check(not h.blockers.has("panel"), "And no longer when parked")
	for x in [0.2, 0.0, -0.2]:
		stand(h, Vector3(2 * k - 0.9 + x, 1.5, 1), Vector3(0, 1.5, 5))
		h.use(panel)
		ticks(h, 1.5)
		check(not (panel.mesh.transform * panel.mesh.get_aabb()).grow(0.1).has_point(h.camera.position), "A panel does not close through the walker")
		if panel.on: h.use(panel)
		ticks(h, 1.5)
	var sash := find(h, "window")
	check(h.label(sash) == "Open window", "A sash drawn shut offers to open")
	h.use(sash)
	ticks(h, 1)
	check(is_equal_approx(sash.mesh.position.x, 0.4) and h.label(sash) == "Close window", "The sash slides")
	h.use(sash)
	ticks(h, 1)
	var tap := find(h, "tap")
	h.use(tap)
	h.tick(DT, true)
	check(tap.water.visible and h.label(tap) == "Stop tap", "Water runs")
	var low := 9.0
	var high := 0.0
	for i in tap.water.multimesh.instance_count:
		low = minf(low, h.drop(tap, i, 0.0).origin.y)
		high = maxf(high, h.drop(tap, i, 0.0).origin.y)
	check(high < 1.101 and high > 1.05 and low >= 0.8 and low < 0.85 and h.drop(tap, 3, 0.0) != h.drop(tap, 3, 0.1), "Falling from the spout to the basin")
	var before: int = h.poured.size()
	ticks(h, 0.1)
	check(h.poured.size() == before + 4, "It keeps running")
	h.use(tap)
	ticks(h, 0.1)
	check(not tap.water.visible and h.poured.size() == before + 4, "Water stops")
	var bell := find(h, "bell")
	h.use(bell)
	check(h.rung == 1 and h.label(bell) == "Ring", "A host adds a kind of its own")


func sight(h, k: float) -> void:
	var middle: Vector2 = h.camera.get_viewport().get_visible_rect().size / 2
	stand(h, Vector3(1, 1.5, 1.2), Vector3(1, 0.85, 0.2))
	h.tick(DT, true)
	check(h.selected == find(h, "move", "mug") and h.prompt == "Pick up", "What one looks at is offered")
	stand(h, Vector3(1, 1.5, 1.2), Vector3(1, 1.5, 9))
	check(h.pick(middle) == null, "Nothing behind the back")
	stand(h, Vector3(1, 1.5, 5), Vector3(1, 0.85, 0.2))
	check(h.pick(middle) == null, "Nothing out of reach")
	# From behind the wall the sash is hidden, although it is near.
	h.blockers.screen = {"at": Vector3(1, 1.2, 0.7), "size": Vector3(1, 2.4, 0.05), "kind": "wall"}
	stand(h, Vector3(1, 1.5, 1.2), Vector3(1, 0.85, 0.2))
	check(h.pick(middle) == null, "Nothing through a wall")
	h.blockers.erase("screen")
	h.quiet = true
	h.tick(DT, true)
	check(h.selected == null and h.prompt == "", "A quiet host is offered nothing")
	h.quiet = false


func lifting(h, _k: float) -> void:
	var mug := find(h, "move", "mug")
	var rest: Transform3D = mug.mesh.transform
	stand(h, Vector3(1, 1.5, 1.2), Vector3(1, 0.85, 0.2))
	h.use(mug)
	stand(h, Vector3(1, 1.5, 1.2), Vector3(-3, 1.5, 1.2))
	ticks(h, 1)
	var grip: Vector3 = mug.mesh.transform * mug.point
	check(h.held == mug and grip.distance_to(h.camera.position) < 0.65 and h.label(null) == "Put back", "It is in the hand")
	# Up against a wall, thick or thin, it comes nearer instead of going in or through.
	for wall in [[0.45, 0.1], [0.67, 0.05], [0.79, 0.02]]:
		h.blockers.screen = {"at": Vector3(wall[0], 1.2, 1.2), "size": Vector3(wall[1], 2.4, 3), "kind": "wall"}
		ticks(h, 1)
		var solid: AABB = mug.mesh.transform * mug.mesh.get_aabb()
		check(solid.position.x > wall[0] + wall[1] / 2, "It stays on this side of the wall")
	h.blockers.erase("screen")
	ticks(h, 1)
	# A paused host moves nothing and offers nothing.
	var held_at: Transform3D = mug.mesh.transform
	h.camera.position.x += 0.2
	h.tick(DT, false)
	check(mug.mesh.transform == held_at and h.prompt == "" and h.selected == null, "Paused")
	h.camera.position.x -= 0.2
	# A drag from the lower third tips it, and letting go rights it.
	var view: Vector2 = h.get_viewport().get_visible_rect().size
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.pressed = true
	press.position = view * Vector2(0.5, 0.9)
	h._input(press)
	var drag := InputEventMouseMotion.new()
	drag.relative = Vector2(0, view.y)
	h._input(drag)
	ticks(h, 1)
	check(absf(h.tilt - Handling.TILT) < 0.001 and mug.mesh.transform.basis.y.angle_to(Vector3.UP) > 1.0, "It tips")
	press.pressed = false
	h._input(press)
	ticks(h, 1)
	check(mug.mesh.transform.basis.is_equal_approx(rest.basis), "And stands straight again")
	h.use(null)
	ticks(h, 1)
	check(mug.mesh.transform == rest and h.held == null, "Put back exactly")
	# From behind a wall it is simply back.
	h.use(mug)
	ticks(h, 1)
	h.blockers.screen = {"at": Vector3(1, 1.2, 0.7), "size": Vector3(9, 2.4, 0.05), "kind": "wall"}
	h.use(null)
	h.tick(DT, true)
	check(mug.mesh.transform == rest and h.settling.is_empty(), "Nothing flies through a wall")
	# Nor through one into the hand.
	stand(h, Vector3(1, 1.5, 1.2), Vector3(1, 0.85, 0.2))
	h.use(mug)
	h.tick(DT, true)
	check(h.lift == 1.0 and (mug.mesh.transform * mug.point).z > 0.75, "It is at once on this side")
	h.blockers.erase("screen")
	h.leave()
	# A pane right in front of a surface: not reached through, at any distance from it.
	for z in [0.67, 0.7, 0.8, 1.0]:
		h.use(mug)
		stand(h, Vector3(1, 1.5, 1.5), Vector3(1, 0.8, 0.6))
		h.blockers.pane = {"at": Vector3(1, 1.2, z), "size": Vector3(9, 2.4, 0.02), "kind": "fixed glass"}
		for i in 60:
			h.tick(DT, true)
			check(h.placement == null, "Glass covers what is behind it")
			if i == 40: h.use(null)
			var solid: AABB = mug.mesh.transform * mug.mesh.get_aabb()
			if solid.position.z < z + 0.01 and solid.end.z > z - 0.01: check(false, "Glass at %s stays whole" % z)
		check(mug.mesh.transform == rest, "And the thing goes back")
		h.blockers.erase("pane")
	posts(h, mug)
	# A post between hand and surface stops it on the way.
	h.use(mug)
	stand(h, Vector3(1, 1.5, 1.5), Vector3(1, 0.8, 0.6))
	h.blockers.post = {"at": Vector3(1.09, 1, 0.9), "size": Vector3(0.05, 2, 0.05), "kind": "wall"}
	for i in 60:
		h.tick(DT, true)
		if i == 40: h.use(null)
		if h.held != null or h.settling: check(not (mug.mesh.transform * mug.mesh.get_aabb()).intersects(AABB(Vector3(1.075, 0, 0.885), Vector3(0.03, 2, 0.03))), "Round the post or not at all")
	h.blockers.erase("post")
	if mug.mesh.transform != rest: mug.mesh.transform = rest
	# A surface too near a wall is not offered.
	h.use(mug)
	stand(h, Vector3(1, 1.5, 1.5), Vector3(1, 0.8, 0.6))
	h.blockers.skirt = {"at": Vector3(1, 0.9, 0.53), "size": Vector3(1, 0.3, 0.1), "kind": "wall"}
	ticks(h, 1)
	check(h.placement == null, "Not half into a wall")
	h.blockers.erase("skirt")
	# Nor is one that was taken since the last frame.
	ticks(h, 1)
	check(h.placement != null, "Free again")
	var jar := find(h, "move", "jar")
	var stood: Transform3D = jar.mesh.transform
	jar.mesh.position.z += 1.2
	h.use(null)
	ticks(h, 1)
	check(mug.mesh.transform == rest, "Looks again before it lets go")
	jar.mesh.transform = stood
	# Set down on the free surface, and not on one that is taken.
	h.use(mug)
	stand(h, Vector3(1, 1.5, 1.5), Vector3(1, 0.8, 0.6))
	ticks(h, 1)
	check(h.placement != null and h.label(null) == "Place here", "A free surface takes it")
	h.use(null)
	ticks(h, 1)
	check((mug.mesh.transform * mug.point).is_equal_approx(Vector3(1, 0.85, 0.6)), "It stands on the surface")
	h.use(jar)
	ticks(h, 1)
	check(h.placement == null, "A taken surface does not")
	h.leave()
	check(jar.mesh.transform == Transform3D.IDENTITY and h.held == null, "A jump puts it back at once")
	h.use(mug)
	h.leave()
	check(h.prompt == "" and h.selected == null, "And offers nothing from the old view")


# A post beside the way: the middle of the thing would pass it, its side would not.
func posts(h, mug: Dictionary) -> void:
	var rest: Transform3D = mug.mesh.transform
	var spots: Array = h.surfaces
	h.surfaces = []
	stand(h, Vector3(1, 1.5, 1.2), Vector3(1, 0.85, 0.2))
	h.use(mug)
	ticks(h, 1)
	var palm: Vector3 = mug.mesh.transform * mug.point
	h.leave()
	var way: Vector3 = palm - rest * mug.point
	for side in [-0.035, 0.035]:
		var at: Vector3 = rest * mug.point + way * 0.4 + Vector3(way.z, 0, -way.x).normalized() * side
		var post := AABB(at - Vector3(0.01, 1, 0.01), Vector3(0.02, 2, 0.02))
		h.blockers.post = {"at": at, "size": post.size, "kind": "wall"}
		h.use(mug)
		var met := false
		for i in 40:
			h.tick(DT, true)
			met = met or (mug.mesh.transform * mug.mesh.get_aabb()).intersects(post.grow(-0.008))
			if i == 20: h.use(null)
		check(not met and mug.mesh.transform == rest, "Its side stays out of a post, up and down")
	h.blockers.erase("post")
	# Thin glass is no way through, however fast it goes.
	h.use(mug)
	ticks(h, 1)
	h.held.from_grip = palm + way
	h.held.from_basis = Basis.IDENTITY
	h.blockers.beside = {"at": Vector3(0.92, 0.9, 0.2), "size": Vector3(0.1, 0.3, 0.3), "kind": "wall"}
	check(h.glides(rest), "What stood against a wall may go back to it")
	for i in range(1, 20):
		h.blockers.pane = {"at": Vector3(1, 1.2, lerpf(0.3, palm.z, i / 20.0)), "size": Vector3(9, 2.4, 0.002), "kind": "fixed glass"}
		check(not h.glides(rest), "No gliding through thin glass")
	h.blockers.erase("pane")
	h.blockers.erase("beside")
	h.leave()
	h.surfaces = spots
	# Glass before the hand but not before the eye: it does not go out to the surface through it.
	stand(h, Vector3(1, 1.5, 1.5), Vector3(1, 0.8, 0.6))
	h.use(mug)
	ticks(h, 1)
	check(h.placement != null and h.snap == 1.0, "Out to the surface")
	# Whoever tips it to look inside has it in the hand, all the way and at any frame rate.
	h.tilt_pointer = 0
	h.tilt_goal = 0.4
	ticks(h, 1)
	check(h.placement == null and h.snap == 0.0 and (mug.mesh.transform * mug.point).distance_to(h.hand(h.reach)) < 0.0001, "Back in the hand while it is tipped")
	h.leave()
	for part in [[0.045, 0.002], [0.06, 0.02], [0.08, 0.02]]:
		for i in range(1, 12):
			var z := lerpf(0.68, 0.98, i / 12.0)
			h.blockers.pane = {"at": Vector3(1 + part[0] + 0.5, 1.2, z), "size": Vector3(1, 2.4, part[1]), "kind": "fixed glass"}
			var pane := AABB(h.blockers.pane.at - h.blockers.pane.size / 2, h.blockers.pane.size)
			h.use(mug)
			h.lift = 1.0
			for n in 30:
				h.tick(DT, true)
				var solid: AABB = mug.mesh.transform * mug.mesh.get_aabb()
				if solid.intersects(pane) or solid.end.x > pane.position.x + 0.01 and solid.position.z < z and h.snap > 0.0 and h.snap < 1.0 and mug.mesh.transform * mug.point != h.preview and solid.get_center().x > pane.position.x:
					check(false, "Not through the glass before the hand, at %s" % z)
			h.leave()
	h.blockers.erase("pane")


func seat(h, _k: float) -> void:
	var chair := find(h, "sit")
	var from := Vector3(-1, 1.6, 0)
	stand(h, from, Vector3(-1, 1, 1))
	var arrived := [0]
	h.pose_changed.connect(func(): arrived[0] += 1)
	h.use(chair)
	h.tick(0.1, true)
	h.tick(0.1, true)
	check(absf(h.camera.position.distance_to(from) / from.distance_to(Vector3(-1, 1.1, 1)) - 0.5) < 0.01, "Half way at half time")
	for i in 5: h.tick(0.0, true)
	check(h.easing != null and h.label(null) == "" and arrived[0] == 0, "Nothing moves while no time passes")
	ticks(h, 0.5)
	check(h.camera.position.is_equal_approx(Vector3(-1, 1.1, 1)) and arrived[0] == 1 and h.label(null) == "Stand up", "Seated")
	h.use(null)
	ticks(h, 0.6)
	check(h.camera.position.is_equal_approx(from) and h.seated == null and arrived[0] == 2, "Up again in the same place")
	h.use(chair)
	h.tick(0.1, true)
	h.leave()
	check(h.camera.position.is_equal_approx(from) and h.easing == null, "A jump ends it")
	h.pose_time = 0.0
	h.use(chair)
	check(h.camera.position.is_equal_approx(Vector3(-1, 1.1, 1)), "Reduced motion cuts")
	h.leave()
	# With a wall between, the eye cuts too and never passes through it.
	h.pose_time = Handling.POSE_TIME
	h.blockers.screen = {"at": Vector3(-1, 1.2, 0.5), "size": Vector3(1, 2.4, 0.05), "kind": "wall"}
	h.use(chair)
	check(h.easing == null and h.camera.position.is_equal_approx(Vector3(-1, 1.1, 1)), "No way through a wall")
	h.leave()
	h.blockers.erase("screen")


func cloth(h) -> void:
	for hang in [["cloth", 1, -1], ["veil", -1, 1]]:
		# Seen from both sides: every corner of the grid has a face each way.
		var mesh: Mesh = h.get_parent().get_child(0).find_child(hang[0], false, false).mesh
		var faces := mesh.get_faces()
		var toward := [0, 0]
		for i in range(0, faces.size(), 3):
			var n := (faces[i + 2] - faces[i]).cross(faces[i + 1] - faces[i])
			toward[int((n.x if hang[0] == "veil" else n.z) > 0)] += 1
		check(toward == [4608, 4608], "Cloth has two sides")
	var rail := find_curtain(h)
	check(h.label(rail) == "Draw curtains" and h.panels.size() == 2, "Curtains hang open")
	for i in 2:
		var item: Dictionary = h.items.filter(func(a): return a.kind == "curtain")[i]
		var out: Vector3 = item.point - Vector3(0, 1.3, 0) - h.get_parent().get_child(0).find_child(["cloth", "veil"][i], false, false).position
		check(out.is_equal_approx([Vector3(0, 0, -0.17), Vector3(0.17, 0, 0)][i]), "The cloth hangs on the room's side")
		check(h.panels[i].get_shader_parameter("vertical") == (i == 1) and h.panels[i].get_shader_parameter("depth") == [-1.0, 1.0][i], "Along its own rail")
	h.use(rail)
	ticks(h, 0.5)
	check(h.panels[0].get_shader_parameter("hem") < h.panels[0].get_shader_parameter("draw"), "The hem trails")
	ticks(h, 3)
	check(absf(h.hem - 1.0) < 0.01 and h.travel == 1.0 and h.label(rail) == "Open curtains", "And settles")
	h.use(rail)
	ticks(h, 4)
	check(absf(h.hem) < 0.01, "Open again")


# Drape and sheer on one rail: tied back, left hanging while the sheer draws, on a rail that is longer than the window.
func drapery() -> void:
	const STEPS := [0., .1, .3, .42, .5, .8, 1.]
	for y in STEPS:
		var free: float = .42 * (1. - .14 * exp(-pow((y - .45) / .27, 2.)) + .18 * pow(1. - y, 3.))
		check(is_equal_approx(Handling.outline(y), free), "The outline of a loose drape at %s" % y)
	check(absf(Handling.outline(.42, true) / Handling.outline(.42) - .46) < 1e-5 and absf(Handling.outline(0., true) / Handling.outline(0.) - .75) < 1e-5, "Held in the middle, wider below")
	check(is_equal_approx(Handling.outline(1., true), Handling.outline(1.)), "And as wide as ever on the rail")
	# The shader has the same words. tests/anka_curtains_views.gd looks at what it draws.
	var code := FileAccess.get_file_as_string("res://addons/anka_world/handling/cloth.gdshaderinc")
	for line in ["if (y>.42) return .46+.54*pow((y-.42)/.58,.65);", "return .46+.29*smoothstep(0.,1.,(.42-y)/.26);", "(1.-.14*tuck+.18*pow(1.-y,3.))"]:
		check(line in code, "The shader's outline: " + line)
	for axis in ["x", "z"]:
		for side in [-1, 1]:
			for tied in [false, true]:
				var points: PackedVector3Array = Handling.curtain_mesh(axis, side, 2., null, tied).surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				var wide := {}
				for p in points:
					var along: float = (p.x if axis == "x" else p.z) * -side
					check(along >= 0. and (p.z if axis == "x" else p.x) == 0., "Flat, and to its own side")
					wide[p.y] = maxf(wide.get(p.y, 0.), along)
				check(wide.size() == 25 and points.size() == 97 * 25, "Rows and corners")
				for y in wide:
					var want := Handling.outline(y / 2., tied)
					check(absf(wide[y] - want) < 1e-5 if tied else wide[y] > want / .42 * .56 - 1e-5, "The mesh reaches the outline of drape and sheer at %s" % y)
				if tied: check(wide.keys().any(func(y): return absf(y - .84) < 1e-5), "A row of corners under the band")
	check(Handling.rail(1.8, .5, 3., 1.2).is_equal_approx(Vector2(1.4, 1.18)) and Handling.rail(1.8, .5, 1.2, 3.).is_equal_approx(Vector2(1.18, 1.4)), "A rail ends before the wall")
	check(Handling.rail(1.8, 0., 3., 3.).is_equal_approx(Vector2(.9, .9)) and Handling.rail(1.8, .3, .9, .85).is_equal_approx(Vector2(.9, .9)), "And is never shorter than its opening")

	var room := Node3D.new()
	root.add_child(room)
	room.transform = Transform3D(Basis(Vector3.UP, 2.1), Vector3(-6, 3, 8))
	var model := Node3D.new()
	var eye := Camera3D.new()
	var h := Handling.new()
	for n in [model, eye, h]: room.add_child(n)
	h.sheer = ["voile"]
	var entries := []
	for add in [{}, {"tied": true}, {"daylight": true, "parted": .25, "drapes": false}, {"drapes": false, "bare": true}]:
		var cloth := StandardMaterial3D.new()
		var voile := StandardMaterial3D.new()
		voile.resource_name = "voile"
		var node := MeshInstance3D.new()
		node.name = "hung%d" % entries.size()
		node.mesh = Handling.curtain_mesh("z", -1, 2.7, cloth)
		if not add.has("bare"):
			node.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, Handling.curtain_mesh("z", -1, 2.7).surface_get_arrays(0))
			node.mesh.surface_set_material(1, voile)
		model.add_child(node)
		entries.append({"name": node.name, "axis": "z", "front": -1, "side": -1, "span": 1.6, "height": 2.7}.merged(add))
	h.setup(model, {"curtains": entries}, {}, eye)
	check(h.panels.size() == 7 and h.items.size() == 3, "A curtain that cannot move is not offered")
	h.use(h.items[0])
	ticks(h, 4)
	var read := func(k: int, what: String): return h.panels[k].get_shader_parameter(what)
	var file := func(k: int): return h.panels[k].shader.resource_path.get_file()
	for k in 7: check(file.call(k) == ("sheer.gdshader" if k in [1, 3, 5] else "drape.gdshader"), "The shader of cloth %d" % k)
	check([1, 3, 5].map(func(k): return read.call(k, "daylight")) == [false, false, true], "Light comes through one sheer")
	check([0, 1, 2, 3, 4, 5, 6].map(func(k): return read.call(k, "tied") == true) == [false, false, true, false, false, false, false], "Drapes are tied, sheers never")
	check([0, 1, 2, 3, 4].all(func(k): return is_equal_approx(read.call(k, "extent"), 1.6)) and is_equal_approx(read.call(5, "extent"), 1.2), "Parted sheers stop short")
	check([0, 1, 2, 3, 5].all(func(k): return read.call(k, "draw") == 1. and absf(read.call(k, "hem") - 1.) < .01), "All that moves is drawn")
	check([4, 6].all(func(k): return not read.call(k, "draw") and not read.call(k, "hem")), "The rest hangs where it was")
	# A shader that writes ALPHA leaves no depth in the Compatibility renderer of most phones, and the sheer behind would cover the drape.
	var words := RegEx.create_from_string("//[^\n]*").sub(FileAccess.get_file_as_string("res://addons/anka_world/handling/drape.gdshader"), "", true)
	check(not "ALPHA" in words and not "alpha" in words, "A drape is opaque")
	room.free()


func find_curtain(h) -> Dictionary:
	for a in h.items:
		if a.kind == "curtain": return a
	return {}


func freed(h) -> void:
	var mug := find(h, "move", "mug")
	stand(h, Vector3(1, 1.5, 1.2), Vector3(1, 0.85, 0.2))
	var jar := find(h, "move", "jar")
	var rest: Transform3D = mug.mesh.transform
	var stood: Transform3D = jar.mesh.transform
	h.use(jar)
	ticks(h, 0.4)
	h.use(null)
	ticks(h, 0.05)
	h.use(mug)
	ticks(h, 0.1)
	check(h.settling == [jar] and h.held == mug and jar.mesh.transform != stood, "One on its way back, one in the hand")
	h.get_parent().remove_child(h)
	check(mug.mesh.transform == rest and jar.mesh.transform == stood, "Taken away in the middle, it leaves things in place")
	h.free()


# A collider that was given turned, for a leaf that hangs askew in the room.
func askew() -> void:
	var room := Node3D.new()
	root.add_child(room)
	var model := Node3D.new()
	model.add_child(box(Vector3(0.8, 2, 0.04), Vector3(0, 1, 0), "leaf"))
	var eye := Camera3D.new()
	eye.position = Vector3(0, 1.5, 9)
	var h := Handling.new()
	for n in [model, eye, h]: room.add_child(n)
	var blocks := {"leaf": {"at": Vector3(0, 1, 0), "size": Vector3(0.8, 2, 0.04), "kind": "door", "rotation": 0.5}}
	h.setup(model, {"interactions": [{"kind": "door", "node": "leaf", "block": "leaf", "at": [0, 1, 0], "handle": [0, 1, 0], "pivot": [-0.4, 0, 0], "angle": 1.0}]}, blocks, eye)
	h.use(h.items[0])
	ticks(h, 1)
	check(is_equal_approx(blocks.leaf.rotation, 1.5), "It turns on from there")
	h.use(h.items[0])
	ticks(h, 1)
	check(is_equal_approx(blocks.leaf.rotation, 0.5), "And back to it")
	room.free()


func bare() -> void:
	var room := Node3D.new()
	root.add_child(room)
	var model := Node3D.new()
	var eye := Camera3D.new()
	var h := Handling.new()
	for n in [model, eye, h]: room.add_child(n)
	h.setup(model, {}, {}, eye)
	ticks(h, 0.2)
	h.use(h.selected)
	h.leave()
	check(h.prompt == "" and h.items.is_empty(), "A room with nothing to use")
	room.free()
