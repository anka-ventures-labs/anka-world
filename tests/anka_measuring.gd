extends SceneTree
# Pointing, the tape and furniture that fits, against the answers of tests/measuring.py.
# godot --headless --path . --script tests/anka_measuring.gd -- WORK
const Surfaces := preload("res://addons/anka_world/measuring/surfaces.gd")
const Tape := preload("res://addons/anka_world/measuring/tape.gd")
const Fit := preload("res://addons/anka_world/measuring/fit.gd")
const Marks := preload("res://addons/anka_world/measuring/marks.gd")
var failed := false
var folder := ""


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func v(a) -> Vector3: return Vector3(a[0], a[1], a[2])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	folder = OS.get_cmdline_user_args()[0]
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "/measuring.json"))
	var room := model("room", all.room, Transform3D.IDENTITY)
	pointing("room", room, all.room.rays)
	taping(room)
	hiding(room)
	# The yard hangs in a node that is turned, moved and has another node between.
	var yard := model("yard", all.yard, Transform3D(Basis(Vector3.UP, 1.1), Vector3(40, 3, -7)))
	pointing("yard", yard, all.yard.rays)
	aiming(yard)
	slanted(yard)
	furniture(all.furniture)
	settling()
	standing()
	limits()
	nested()
	corners()
	example(all.room.index)
	drawing()
	if not failed: print("ANKA MEASURING OK")
	quit(int(failed))


func model(title: String, data: Dictionary, at: Transform3D) -> Surfaces:
	var top := Node3D.new()
	top.transform = at
	root.add_child(top)
	var between := Node3D.new()
	between.name = "between"
	between.position = Vector3(1, 2, 3)
	top.add_child(between)
	for id in data.nodes:
		var n := Node3D.new()
		n.name = id
		var d: Dictionary = data.nodes[id]
		n.transform = Transform3D(Basis(Vector3.UP, d.turn).scaled(Vector3.ONE * d.scale), v(d.at) - between.position)
		between.add_child(n)
	var s := Surfaces.new()
	s.setup(top, data.index, "%s/measuring_%s.bin" % [folder, title])
	check(s.ready() and s.read_ms == 0.0, title + ": nothing is read before the first ray")
	return s


func pointing(title: String, s: Surfaces, rays: Array) -> void:
	for r in rays:
		var hit := s.ray(v(r.o), v(r.d) * 3.0)
		if hit.is_empty() or absf(hit.distance - r.distance) > r.slack + 1e-4 or hit.owner != r.owner or hit.node != r.node or hit.glass != r.glass:
			check(false, "%s: %s instead of %s" % [title, hit, r])
			return
		check(hit.position.distance_to(v(r.o) + v(r.d) * r.distance) < r.slack + 2e-4 and (hit.normal.dot(v(r.d)) < 0.0 if r.normal == null else hit.normal.distance_to(v(r.normal)) < 0.002) and absf(hit.normal.length() - 1.0) < 1e-4, title + ": where it hits, facing the eye")
		check(s.ray(v(r.o), v(r.d), r.distance - r.slack - 0.001).is_empty(), title + ": nothing nearer")
	check(rays.size() == 150 and s.read_ms > 0.0, title + ": enough rays")


func aiming(s: Surfaces) -> void:
	# From a pixel of a camera in the world to a point in the turned model.
	var view := SubViewport.new()
	view.size = Vector2i(640, 360)
	root.add_child(view)
	var camera := Camera3D.new()
	view.add_child(camera)
	var into := s.root.global_transform
	camera.global_transform = into * Transform3D(Basis.looking_at(Vector3(0.5, -1, 0.7)), Vector3(-6, 1.6, -3))
	var hit := s.at_pixel(camera, Vector2(320, 180))
	var want := Vector3(-6, 1.6, -3) + Vector3(0.5, -1, 0.7) * 1.6
	check(s.at_pixel(camera, Vector2(320, 180), 2.0).is_empty(), "Not that far")
	check(hit.get("position", Vector3.ZERO).distance_to(want) < 0.001, "The middle of the picture: %s, not %s" % [hit, want])
	check(not hit.floor, "Nobody said where the floor is")
	s.floor_height = func(p: Vector3) -> float: return 0.0 if p.x < -1 else 0.3
	check(s.at_pixel(camera, Vector2(320, 180)).floor, "It is the floor")
	check(s.ray(Vector3(2, 2, -4), Vector3.DOWN).floor and not s.ray(Vector3(-1.1, 0.1, -4), Vector3.RIGHT).floor, "So is the upper one, but not its edge")
	s.floor_height = func(_p) -> float: return NAN
	check(not s.ray(Vector3(2, 2, -4), Vector3.DOWN).floor, "No floor there")
	view.free()


func hiding(s: Surfaces) -> void:
	var from := Vector3(3.2, 2.5, 0.7)
	var cabinet: Node3D = s.root.find_child("cabinet", true, false)
	check(s.ray(from, Vector3.DOWN).owner == "cabinet", "On the cabinet")
	s.unseen = [cabinet]
	check(s.ray(from, Vector3.DOWN).owner == "", "Through the thing in the hand")
	s.unseen = []
	cabinet.visible = false
	check(s.ray(from, Vector3.DOWN).owner == "", "and through a hidden one")
	cabinet.visible = true
	cabinet.get_parent().visible = false
	check(s.ray(from, Vector3.DOWN).is_empty(), "or one in something hidden")
	cabinet.get_parent().visible = true
	# It moves, and so does what one can point at.
	cabinet.position.x -= 1.0
	check(s.ray(from, Vector3.DOWN).owner == "" and s.ray(from + Vector3.LEFT, Vector3.DOWN).owner == "cabinet", "It is where it stands now")
	cabinet.position.x += 1.0
	s.soft = func() -> Array: return [{"name": "curtain", "box": AABB(Vector3(3, 0, 2), Vector3(0.2, 2.5, 0.5))}]
	var hit := s.ray(Vector3(2, 1, 2.2), Vector3.RIGHT * 3.0)
	check(hit.soft and hit.node == "curtain" and absf(hit.distance - 1.0) < 1e-4 and hit.normal == Vector3.LEFT, "Cloth stops a ray: %s" % hit)
	check(not s.ray(Vector3(3.5, 1, 2.2), Vector3.RIGHT).soft, "but not behind the eye")
	check(s.ray(Vector3(3.5, 1, 2.2), Vector3.LEFT, 0.2).is_empty(), "nor beyond the reach")
	s.soft = func() -> Array: return [{"name": "curtain", "box": AABB(Vector3(1.2, 0, 1.2), Vector3(0.2, 0.7, 0.2))}]
	check(s.ray(Vector3(1.3, 2, 1.3), Vector3.DOWN).owner == "table", "nor one that hangs behind something")
	var tape := Tape.new()
	tape.surfaces = s
	s.soft = func() -> Array: return [{"name": "curtain", "box": AABB(Vector3(3, 0, 2), Vector3(0.2, 2.5, 0.5))}]
	check(tape.corner(s.ray(Vector3(2.98, 1, 2.2), Vector3.DOWN)).is_equal_approx(Vector3(2.98, 0, 2.2)), "Cloth has no corner")
	s.floor_height = func(_p) -> float: return 0.0
	check(not s.ray(Vector3(2, 0.01, 2.5), Vector3.LEFT).floor and s.ray(Vector3(2, 1, 2.5), Vector3.DOWN).floor, "The foot of a wall is not the floor")
	s.floor_height = Callable()
	s.soft = Callable()


func taping(s: Surfaces) -> void:
	var tape := Tape.new()
	tape.surfaces = s
	# From one wall to the other, neither point quite on the line.
	check(tape.add(s.ray(Vector3(2, 1.8, 2.5), Vector3.LEFT)).is_empty() and tape.pending != null, "One point is no line")
	var line := tape.add(s.ray(Vector3(2, 1.81, 2.51), Vector3.RIGHT))
	check(tape.pending == null and absf(tape.length(line) - 4.0) < 0.0003, "Wall to wall: %.4f m" % tape.length(line))
	check(line.sb.is_equal_approx(Vector3(4, 1.8, 2.5)), "straight across: %s" % line.sb)
	tape.snap = false
	check(absf(tape.length(line) - Vector3(4, 0.01, 0.01).length()) < 0.0003 and tape.ends(line)[1].is_equal_approx(line.b), "Or just as it was pointed at")
	tape.snap = true
	# 2 cm from a corner means the corner, 4 cm does not. The third face counts too.
	var up := func(x, z) -> Dictionary: return s.ray(Vector3(x, 1, z), Vector3.DOWN)
	check(tape.corner(up.call(0.02, 2.98)).is_equal_approx(Vector3(0, 0, 3)), "Into the corner: %s" % tape.corner(up.call(0.02, 2.98)))
	check(tape.corner(up.call(0.02, 2.5)).is_equal_approx(Vector3(0, 0, 2.5)), "To the wall")
	check(tape.corner(up.call(0.04, 2.5)).is_equal_approx(Vector3(0.04, 0, 2.5)), "Too far from it")
	# A line that is meant to be slanted stays so, and none is bent off the face it ends on.
	tape.add(up.call(0.5, 2.5))
	line = tape.add(up.call(1.5, 2.44))
	check(line.sb.is_equal_approx(line.b), "6 cm off is meant")
	tape.add(up.call(0.5, 2.5))
	line = tape.add(up.call(0.7, 2.48))
	check(line.sb.is_equal_approx(line.b), "So are 6 degrees")
	tape.add(up.call(1.2, 1.59))
	var top := up.call(1.9, 1.59) as Dictionary
	line = tape.add(top)
	check(top.owner == "table" and line.owners == ["table", "table"] and absf(line.sa.y - 0.75) < 2e-4, "On the table")
	tape.add(up.call(1.5, 1.61))
	line = tape.add(up.call(1.51, 0.5))
	check(absf(line.sb.x - 1.5) < 2e-4, "Past the table on the floor: %s" % line.sb)
	# The pane is seen but not used as a corner.
	var pane := s.ray(Vector3(1, 1.5, 1.5), Vector3.LEFT)
	check(pane.glass and absf(pane.distance - 0.98) < 2e-4, "Glass says so")


func slanted(s: Surfaces) -> void:
	# A wall that follows no axis keeps its place, and a corner with it is found.
	s.floor_height = Callable()
	var along := Vector3(cos(0.7), 0, sin(0.7))
	var out := Vector3(-sin(0.7), 0, cos(0.7))
	var foot := Vector3(-7, 0, -7) + along * 2.0
	var tape := Tape.new()
	tape.surfaces = s
	var got := tape.corner(s.ray(foot + out * 0.02 + Vector3.UP, Vector3.DOWN))
	check(got.distance_to(foot) < 0.0005, "At the foot of the slanted wall: %s, not %s" % [got, foot])
	# Where a ramp begins is no corner that can be told this way, and at a pane there is none.
	for p in [Vector3(1.98, 0.3, -2), Vector3(3.98, 0.3, -7)]:
		check(tape.corner(s.ray(p + Vector3.UP * 0.2, Vector3.DOWN)).distance_to(p) < 2e-4, "No corner at %s" % p)
	# Straight at the wall it is 2.9 cm, along the axes more than 3.
	got = tape.corner(s.ray(foot + out * 0.029 + Vector3.UP, Vector3.DOWN))
	check(got.distance_to(foot) < 0.0005, "2.9 cm from the slanted wall: %s" % got)
	# Two walls that meet at 40 degrees.
	got = tape.corner(s.ray(Vector3(-7, 1, -7) + Vector3(cos(0.35), 0, sin(0.35)) * 0.03, Vector3.DOWN))
	check(got.distance_to(Vector3(-7, 0, -7)) < 0.0005, "In the narrow corner: %s" % got)
	# Straight up from the ground would end beside the shelf.
	tape.add(s.ray(Vector3(3, 0.6, -4.985), Vector3.DOWN))
	var line := tape.add(s.ray(Vector3(3, 1.5, -5.01), Vector3.DOWN))
	check(line.owners == ["", "shelf"] and line.sb.is_equal_approx(line.b), "It stays on the shelf: %s" % line)


func world(w: Dictionary) -> Fit:
	var fit := Fit.new()
	fit.floors = w.floors
	fit.ceiling = w.ceiling
	fit.entrance = v(w.entrance)
	for t in w.things: fit.things.append({"at": v(t.at), "size": v(t.size), "rotation": t.rotation})
	for d in w.doors: fit.doors.append({"pivot": v(d.pivot), "at": v(d.at), "size": v(d.size), "angle": d.angle})
	for p in w.panels: fit.panels.append({"at": v(p.at), "size": v(p.size), "along": v(p.along)})
	return fit


func furniture(worlds: Array) -> void:
	var seen := {}
	for w in worlds:
		var fit := world(w)
		for t in w.tries:
			var got := fit.judge(t.piece, Vector3(t.at[0], 0, t.at[1]), int(t.quarter))
			seen[t.reason] = seen.get(t.reason, 0) + 1
			check(got.state == t.state and got.reason == t.reason, "%s %s instead of %s %s for %s" % [got.state, got.reason, t.state, t.reason, t])
			check((got.reason == "taken" or got.reason == "headroom" and t.piece.height + 0.02 <= w.ceiling) == got.has("by"), "It names the thing in the way")
	check(seen.size() == 6 and seen.values().all(func(n): return n >= 12), "Every verdict: %s" % seen)


func settling() -> void:
	var fit := Fit.new()
	fit.floors = [{"min_x": 0.0, "max_x": 4.0, "min_z": 0.0, "max_z": 4.0, "y": 0.5}]
	fit.entrance = Vector3(0.25, 0, 3.7)
	var turn := 0.4
	fit.things = [{"at": Vector3(-0.05, 1.5, 2), "size": Vector3(0.1, 2, 4), "flush": true}, {"at": Vector3(2, 1.5, -0.05), "size": Vector3(4, 2, 0.1), "flush": true},
		{"at": Vector3(3, 1, 1), "size": Vector3(1, 1, 0.4), "rotation": turn}]
	var bed := {"size": [1.6, 2.0], "height": 0.5, "clearance": 0.6, "access": ["left", "right"]}
	# 10 cm into a wall is against it, also into two of them. 20 cm is a mistake to show.
	var at := fit.settle(bed, Vector3(0.7, 0, 0.95))
	check(absf(at.x - 0.809) < 0.0015 and absf(at.z - 1.009) < 0.0015 and at.y == 0.5, "Into the corner: %s" % at)
	check(fit.judge(bed, at).state == "fits", "There it fits")
	at = fit.settle(bed, Vector3(0.6, 0, 1.5))
	check(at == Vector3(0.6, 0.5, 1.5) and fit.judge(bed, at).reason == "taken", "Too far into the wall: %s" % at)
	at = fit.settle(bed, Vector3(1.5, 0, 2.5))
	check(at == Vector3(1.5, 0.5, 2.5), "Free already")
	# Against a turned box: out by the shortest way.
	var stool := {"size": [0.4, 0.4], "height": 0.5, "clearance": 0.3, "access": ["front"]}
	at = fit.settle(stool, Vector3(3.1, 0, 1.42))
	var moved := Vector2(at.x - 3.1, at.z - 1.42)
	check(moved.length() > 0.01 and moved.length() < 0.15 and moved.normalized().dot(Vector2(sin(turn), cos(turn))) > 0.999 and fit.hits(Rect2(at.x - 0.2, at.z - 0.2, 0.4, 0.4), 0.5, 1.0).is_empty(), "Beside the turned box: %s" % moved)
	at = fit.settle(stool, Vector3(2.9, 0, 0.58))
	check(Vector2(at.x - 2.9, at.z - 0.58).normalized().dot(Vector2(sin(turn), cos(turn))) < -0.999, "And on the other side: %s" % at)
	# A wall of six boards, each 2 cm proud of the next: out of the thickest first.
	var wall := Fit.new()
	wall.floors = fit.floors
	for i in 6: wall.things.append({"at": Vector3(0.06 - 0.01 * i, 1, 0.1 + 0.2 * i), "size": Vector3(0.12 - 0.02 * i, 1, 0.2)})
	at = wall.settle({"size": [0.4, 1.2], "height": 0.5}, Vector3(0.2, 0, 0.6))
	check(absf(at.x - 0.321) < 0.0015 and absf(at.z - 0.6) < 1e-5, "Before the thickest: %s" % at)
	# What hangs over a piece is told apart from what stands there, on any floor.
	for foot in [0.0, 0.29, 0.31, 0.5]:
		wall.things = [{"at": Vector3(2, 0.5 + foot + 0.5, 2), "size": Vector3(0.5, 1, 0.5)}]
		var says := wall.judge({"size": [1, 1], "height": 0.6}, Vector3(2, 0, 2))
		check(says.reason == ("headroom" if foot > 0.3 else "taken") and says.by == wall.things[0], "%.2f m up: %s" % [foot, says])
	# A panel sweeps its whole way and nothing behind it.
	wall.things = []
	wall.panels = [{"at": Vector3(1, 1.5, 2), "size": Vector3(0.8, 2, 0.06), "along": Vector3(0.8, 0, 0)}]
	for x in [0.45, 0.75, 2.05, 2.35]:
		check((wall.judge({"size": [0.2, 0.2], "height": 0.5}, Vector3(x, 0, 2)).reason == "door") == (x > 0.5 and x < 2.3), "A panel and a box at %.2f m" % x)
	# A quarter turn swaps the sides, and the front goes from +Z to +X.
	check(Fit.half(bed, 1) == Vector2(1.0, 0.8) and Fit.toward("front", 1).is_equal_approx(Vector2(1, 0)) and Fit.toward("left", 3).is_equal_approx(Vector2(0, -1)), "Turned by quarters")
	# Something new stands in the way to the bed.
	bed.access = ["left"]
	at = Vector3(2.9, 0, 2.6)
	check(fit.judge(bed, at).state == "fits", "Free on the left")
	fit.things.append({"at": Vector3(1.7, 1, 3), "size": Vector3(0.2, 1, 0.2)})
	fit.changed()
	check(fit.judge(bed, at).state == "tight", "Not any more")
	# A narrow open side in an empty yard: the verdict does not depend on the centimetre.
	for i in 25:
		var spot := Vector3(1.5 + 0.004 * i, 0, 1.5 + 0.003 * i)
		var clear := Fit.new()
		clear.floors = fit.floors
		clear.entrance = fit.entrance
		check(clear.judge({"size": [0.8, 0.5], "height": 0.5, "clearance": 0.3 + 0.01 * i, "access": ["front"]}, spot).state == "fits", "A narrow open side at %s" % spot)
	# Too narrow for a body, also right beside the entrance.
	for i in 10:
		var tight := Fit.new()
		tight.floors = fit.floors
		tight.entrance = Vector3(2, 0, 2.15 + 0.01 * i)
		tight.things = [{"at": Vector3(2, 1, 2.4 + 0.01 * i), "size": Vector3(3, 1, 0.1)}]
		check(tight.judge({"size": [0.8, 0.5], "height": 0.5, "clearance": 0.33, "access": ["front"]}, Vector3(2, 0, 1.75 + 0.01 * i)).state == "tight", "35 cm are no way in: %d" % i)
	# As much floor in front as the piece asks for.
	var hall := Fit.new()
	hall.floors = [{"min_x": 0.0, "max_x": 2.0, "min_z": 0.0, "max_z": 5.0, "y": 0.0}]
	hall.entrance = Vector3(0.3, 0, 0.3)
	hall.things = [{"at": Vector3(1.4, 0.5, 2.8), "size": Vector3(1.2, 1, 0.1)}]
	for want in [0.4, 0.6]:
		check(hall.judge({"size": [1, 0.5], "height": 0.5, "clearance": want, "access": ["front"]}, Vector3(1.4, 0, 2)).state == ("fits" if want < 0.5 else "tight"), "50 cm in front, %.1f wanted" % want)
	# Nobody squeezes past the piece itself to get behind it.
	hall.things = []
	hall.changed()
	for wide in [1.9, 1.2]:
		check(hall.judge({"size": [wide, 0.5], "height": 0.5, "access": ["front"]}, Vector3(wide * 0.5, 0, 2.5)).state == ("tight" if wide > 1.5 else "fits"), "Past %.1f m of furniture" % wide)
	# The strip is free, but the only way to it is shut now.
	fit.things.pop_back()
	fit.changed()
	check(fit.judge(bed, at).state == "fits" and is_same(fit.ground(), fit.ground()), "Free again, looked at once")
	fit.things.append({"at": Vector3(1.2, 1, 2), "size": Vector3(0.05, 1, 4)})
	fit.changed()
	check(fit.judge(bed, at).state == "tight", "Behind a wall: %s" % fit.judge(bed, at))


func standing() -> void:
	# Where a body can stand, against boxes turned by the engine itself.
	var fit := Fit.new()
	fit.floors = [{"min_x": 0.0, "max_x": 4.0, "min_z": 0.0, "max_z": 4.0, "y": 0.2}]
	# In the way: a turned one, a straight one and a lamp at 1.8 m. Not in the way: a rug and a lamp at 2 m.
	var solid := [[Vector3(1, 0.7, 1), Vector3(1.2, 1, 0.1), 0.5], [Vector3(3, 0.7, 1), Vector3(0.3, 1, 1.1), 0.0], [Vector3(1, 2.2, 3), Vector3(0.4, 0.4, 0.4), -1.0]]
	for b in solid + [[Vector3(3, 0.21, 3), Vector3(1, 0.02, 1), 0.0], [Vector3(3, 2.4, 3), Vector3(0.4, 0.4, 0.4), 0.0]]:
		fit.things.append({"at": b[0], "size": b[1], "rotation": b[2]})
	var g := fit.ground()
	var wrong := 0
	var free := 0
	for z in 81:
		for x in 81:
			var p := Vector3(x * 0.05, 0, z * 0.05)
			var beside := INF
			for b in solid:
				var q: Vector3 = Basis(Vector3.UP, b[2]).inverse() * (p - b[0])
				beside = minf(beside, maxf(absf(q.x) - b[1].x * 0.5, absf(q.z) - b[1].z * 0.5) - fit.radius)
			if absf(beside) < 0.001: continue
			var got: float = g.y[roundi((p.z - g.z) / Fit.CELL) * g.w + roundi((p.x - g.x) / Fit.CELL)]
			wrong += int(is_nan(got) == (beside > 0.0))
			free += int(beside > 0.0)
	check(wrong == 0 and free > 4000 and free < 6400, "Where a body can stand: %d of 6561 wrong, %d free" % [wrong, free])


func limits() -> void:
	# Nobody comes in through a wall or up a high step, however near the entrance is.
	var stool := {"size": [0.4, 0.4], "height": 0.5, "clearance": 0.4, "access": ["front"]}
	var make := func(wide: float, deep: float) -> Fit:
		var f := Fit.new()
		f.floors = [{"min_x": 0.0, "max_x": wide, "min_z": 0.0, "max_z": deep, "y": 0.0}]
		f.entrance = Vector3(0.3, 0, deep * 0.5)
		return f
	var fit: Fit = make.call(4.0, 4.0)
	check(fit.judge(stool, Vector3(3, 0, 2)).state == "fits", "Nothing in the way")
	fit.things = [{"at": Vector3(0.7, 1, 2), "size": Vector3(0.1, 2, 4)}]
	fit.changed()
	check(fit.judge(stool, Vector3(3, 0, 2)).state == "tight", "A wall just behind the entrance")
	# With something on the entrance itself people come in beside it, but not from metres away.
	fit.things = [{"at": Vector3(0.3, 1, 2), "size": Vector3(0.1, 2, 0.1)}]
	for x in [0.3, -3.0]:
		fit.entrance.x = x
		fit.changed()
		check(fit.judge(stool, Vector3(3, 0, 2)).state == ("fits" if x > 0 else "tight"), "An entrance at %.1f m" % x)
	fit.entrance.x = 0.3
	fit.things = []
	for y in [0.2, 0.4]:
		fit.floors = [{"min_x": 0.0, "max_x": 0.7, "min_z": 0.0, "max_z": 4.0, "y": 0.0}, {"min_x": 0.7, "max_x": 4.0, "min_z": 0.0, "max_z": 4.0, "y": y}]
		fit.changed()
		check(fit.judge(stool, Vector3(3, 0, 2)).state == ("fits" if y < 0.3 else "tight"), "A step of %.1f m just behind it" % y)
	# An entrance right at the foot of the step is not on it.
	for i in 12:
		fit.entrance.x = 0.58 + 0.01 * i
		check(fit.judge(stool, Vector3(3, 0, 2)).state == "tight", "An entrance at the foot of a step: %.2f" % fit.entrance.x)
	# It may move without another word.
	fit.entrance.x = 1.5
	check(fit.judge(stool, Vector3(3, 0, 2)).state == "fits", "Upstairs already")
	fit.entrance.x = 0.3
	fit.ceiling = 1.2
	fit.floors[1].y = 0.0
	fit.changed()
	check(fit.judge(stool, Vector3(3, 0, 2)).state == "tight", "No room for a head")
	# A door asks for 1 cm, also beside its tip.
	fit = make.call(4.0, 4.0)
	fit.doors = [{"pivot": Vector3(1, 0, 2), "at": Vector3(1.5, 1, 2), "size": Vector3(1, 2, 0.04), "angle": PI / 2}]
	for gap in [0.005, 0.015]:
		check(fit.judge(stool, Vector3(2.2 + gap, 0, 2)).reason == ("door" if gap < 0.01 else ""), "%.3f m from the tip of a door" % gap)
	# The leaf may be turned on its hinge: this one lies along Z and swings to X.
	fit.doors = [{"pivot": Vector3(1, 0, 2), "at": Vector3(1, 1, 1.5), "size": Vector3(1, 2, 0.04), "rotation": PI / 2, "angle": -PI / 2}]
	for x in [0.775, 0.765]: check(fit.judge(stool, Vector3(x, 0, 1.2)).reason == ("door" if x > 0.77 else ""), "%.3f m, beside a door along Z" % x)
	for gap in [0.005, 0.015]:
		check(fit.judge(stool, Vector3(2.2 + gap, 0, 2)).reason == ("door" if gap < 0.01 else ""), "%.3f m from where its tip ends" % gap)
	# A lamp at 1.5 m over the edge of the open side.
	fit.doors = []
	fit.things = [{"at": Vector3(1.66, 1.6, 2.4), "size": Vector3(0.3, 0.2, 0.3)}]
	for y in [1.6, 2.1]:
		fit.things[0].at.y = y
		fit.changed()
		check(fit.judge(stool, Vector3(2, 0, 2)).state == ("tight" if y < 2 else "fits"), "A lamp at %.1f m" % y)
	# Every place on the floor has an answer, and in the open the same one.
	fit = make.call(4.0, 4.0)
	stool = {"size": [0.5, 0.5], "height": 0.5, "clearance": 0.3, "access": ["front"]}
	for i in 1000: check(fit.judge(stool, Vector3(2, 0, 1 + 0.001 * i)).state == "fits", "In the open at %.3f m" % (1 + 0.001 * i))
	stool.access = ["right"]
	for i in 300: check(fit.judge(stool, Vector3(1 + 0.001 * i, 0, 2)).state == "fits", "In the open to the right at %.3f m" % (1 + 0.001 * i))
	stool.access = ["front"]
	stool.clearance = 0.05
	for i in 60:
		stool.clearance = 0.05 + 0.002 * i
		for side in ["front", "right", "back", "left"]:
			stool.access = [side]
			var end: Vector3 = Vector3(2, 0, 2) + Vector3(Fit.toward(side, 0).x, 0, Fit.toward(side, 0).y) * (1.75 - stool.clearance - 0.0001)
			check(fit.judge(stool, end).state == "tight", "At the end of the floor: %s" % end)
	stool.access = ["front"]
	stool.clearance = 0.05
	# Quarters may count down.
	fit.things = [{"at": Vector3(2, 0.5, 2.5), "size": Vector3(4, 1, 0.1)}]
	fit.changed()
	for q in 4: check(fit.judge(stool, Vector3(2, 0, 2.18), q) == fit.judge(stool, Vector3(2, 0, 2.18), q - 4), "%d quarters back" % (4 - q))
	check(Fit.toward("front", -1).is_equal_approx(Fit.toward("front", 3)), "A quarter back")
	# Pushed up a step it stands on the step, and a tap beside the floor stays where it is.
	fit.floors = [{"min_x": 0.0, "max_x": 2.0, "min_z": 0.0, "max_z": 4.0, "y": 0.0}, {"min_x": 2.0, "max_x": 4.0, "min_z": 0.0, "max_z": 4.0, "y": 0.5}]
	fit.things = [{"at": Vector3(1.95, 1, 2), "size": Vector3(0.1, 2, 4)}]
	var box := {"size": [0.12, 0.5], "height": 0.3}
	check(fit.settle(box, Vector3(1.99, 0, 2)).distance_to(Vector3(2.061, 0.5, 2)) < 1e-3, "On the step: %s" % fit.settle(box, Vector3(1.99, 0, 2)))
	check(fit.settle(box, Vector3(9, 0.1, 2)) == Vector3(9, 0.1, 2) and fit.judge(box, Vector3(9, 0.1, 2)).reason == "floor", "Beside the floor")


# Walls as a list of [normal towards the finger, distance, glass], for corners that are hard to build.
class Walls:
	var walls := []
	# How far the floor is under a point.
	var floor_at := func(_p: Vector3) -> float: return 0.0
	func ray(from: Vector3, along: Vector3, reach: float) -> Dictionary:
		if along.y < -0.9: return {"distance": from.y + floor_at.call(from), "normal": Vector3.UP, "glass": false, "soft": false, "owner": ""}
		var best := {}
		for w in walls:
			var towards: float = -along.dot(w[0])
			if towards < 0.01 or w[1] / towards > minf(reach, best.get("distance", INF)): continue
			if w[2] and towards < 0.99: continue
			best = {"distance": w[1] / towards, "normal": w[0], "glass": w[2], "soft": false, "owner": ""}
		return best


func corners() -> void:
	var at := func(turn: float, far: float, glass := false) -> Array: return [Vector3(-cos(turn), 0, -sin(turn)), far, glass]
	var one := Vector3(0.01, 0, 0)
	for c in [
			["just within 3 cm, between two looks", [at.call(PI / 8, 0.0299)], Vector3(cos(PI / 8), 0, sin(PI / 8)) * 0.0299],
			["a pane before the wall", [at.call(0.3, 0.02), at.call(0.3, 0.01, true)], Vector3.ZERO],
			["the nearer side of a slot", [at.call(0.0, 0.029), at.call(PI, 0.01)], -one],
			["one wall that is not quite flat", [at.call(0.0, 0.01), at.call(1e-4, 0.010001)], one],
			["the other side of a slot", [at.call(0.0, 0.01), at.call(PI, 0.029)], one],
			["walls that meet too far away", [at.call(0.0, 0.01), at.call(2.44, 0.029)], one],
			["walls that meet close by", [at.call(0.0, 0.01), at.call(PI / 2, 0.02)], Vector3(0.01, 0, 0.02)],
			["a floor without its corner", [at.call(0.0, 0.01), at.call(PI / 2, 0.02)], one, func(p: Vector3) -> float: return 1.0 if p.x + p.z > 0.02 else 0.0],
			["a floor 3 mm lower before the wall", [at.call(0.0, 0.02)], Vector3.ZERO, func(p: Vector3) -> float: return 0.003 if p.x > 0.01 else 0.0]]:
		var tape := Tape.new()
		tape.surfaces = Walls.new()
		tape.surfaces.walls = c[1]
		if c.size() > 3: tape.surfaces.floor_at = c[3]
		var got := tape.corner({"position": Vector3.ZERO, "normal": Vector3.UP})
		check(got.distance_to(c[2]) < 1e-5, "At %s: %s, not %s" % [c[0], got, c[2]])


# A square metre of triangles at z = 0 under a node, and what a ray along -Z tells of it.
func nested() -> void:
	var file := folder + "/measuring_sheet.bin"
	var write := FileAccess.open(file, FileAccess.WRITE)
	for p in [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]]: for n in [p[0], p[1], 0.5 * p[0]]: write.store_float(n)
	write.close()
	var part := func(id: String, owner: String, glass := false) -> Dictionary: return {"node": id, "owner": owner, "glass": glass, "first": 0, "count": 6, "min": [-1, -1, -0.5], "max": [1, 1, 0.5]}
	var top := Node3D.new()
	root.add_child(top)
	top.position = Vector3(5, 0, 0)
	var plain := Node.new()
	top.add_child(plain)
	var leaf := Node3D.new()
	leaf.name = "leaf"
	plain.add_child(leaf)
	var s := Surfaces.new()
	s.setup(top, {"chunks": [part.call("leaf", "a")]}, file)
	# Below a plain node, as below top_level, a node stands in the world.
	leaf.position = Vector3(5, 0, 1)
	var look := func() -> Dictionary: return s.ray(Vector3(0.2, 0.1, 9), Vector3.FORWARD)
	check(absf(look.call().get("distance", 0.0) - 7.9) < 1e-4, "Below a plain node: %s" % look.call())
	leaf.reparent(top)
	leaf.top_level = true
	leaf.global_position = Vector3(5, 0, 2)
	check(absf(look.call().get("distance", 0.0) - 6.9) < 1e-4, "On its own: %s" % look.call())
	# The normal of what is stretched unevenly and mirrored.
	leaf.scale = Vector3(-2, 1, 1)
	check(look.call().normal.distance_to(Vector3(0.25, 0, 1).normalized()) < 1e-4, "Stretched: %s" % look.call())
	var between := Node3D.new()
	top.add_child(between)
	leaf.reparent(between)
	for hidden in [top, between, leaf]:
		s.unseen = [hidden]
		check(look.call().is_empty(), "Unseen: %s" % hidden.name)
	s.unseen = []
	# Cloth goes with the model.
	s.soft = func() -> Array: return [{"name": "cloth", "box": AABB(Vector3(-1, -1, 7), Vector3(2, 2, 0.1))}]
	check(look.call().soft, "Cloth before it")
	s.unseen = [top]
	check(look.call().is_empty(), "Unseen with its cloth")
	s.unseen = []
	top.visible = false
	check(look.call().is_empty(), "Hidden with its cloth")
	top.visible = true
	s.soft = Callable()
	leaf.top_level = false
	top.visible = false
	check(look.call().is_empty(), "Hidden with its model")
	top.visible = true
	check(s.ray(Vector3(0, 0, 50), Vector3.FORWARD).is_empty() and s.ray(Vector3(0, 0, 50), Vector3.FORWARD, 60.0).has("owner"), "As far as one asks")
	# What has been removed is not there any more, also if it was in the hand.
	s.unseen = [leaf]
	leaf.free()
	check(s.ray(Vector3(0, 0, 9), Vector3.FORWARD).is_empty(), "Removed")
	s.unseen = []
	# Straightening ends neither on glass nor on another thing nor on a face that leans.
	var tape := Tape.new()
	tape.surfaces = s
	for kind in ["same", "glass", "other", "lower", "leans"]:
		for i in 2:
			var n := Node3D.new()
			n.name = "%s%d" % [kind, i]
			n.basis = Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 1, 0)) * Basis(Vector3(1, 0, -0.5), Vector3(0, 1, 0), Vector3(0, 0, 1))
			n.position = Vector3(0, 0, 1.0 if i else -1.0)
			if i and kind == "lower": n.position.y = -0.005
			if i and kind == "leans": n.transform = Transform3D(Basis(Vector3.RIGHT, 0.07), Vector3.ZERO) * n.transform
			top.add_child(n)
		s.setup(top, {"chunks": [part.call(kind + "0", "a"), part.call(kind + "1", "b" if kind == "other" else "a", kind == "glass")]}, file)
		var down := func(x: float, z: float) -> Dictionary: return {"position": Vector3(x, 0, z), "normal": Vector3.UP, "owner": "a", "glass": false, "soft": false}
		check(absf(s.ray(Vector3(0.3, 1, 0.01), Vector3.DOWN).distance - 1.0) < 0.006, "Flat on the floor")
		tape.add(down.call(-0.7, 0.01))
		var line := tape.add(down.call(0.3, -0.01))
		check(absf(line.sb.z - (0.01 if kind == "same" else -0.01)) < 1e-4, "Straight on the %s: %s" % [kind, line.sb])
	# A desk that stands 2 cm before a wall ends before it, at any angle. Pushed against it, it ends at the wall.
	for i in 16:
		for gap in [0.02, 0.0]:
			var turn := Basis(Vector3.UP, i * 0.41)
			for id in ["desk", "wall"]:
				var n := Node3D.new()
				n.name = "%s%d%d" % [id, i, int(gap * 100)]
				# The sheet leans by 0.5 in x: undo that, then lay it down or set it up.
				var flat := Basis(Vector3(1, 0, -0.5), Vector3(0, 1, 0), Vector3(0, 0, 1))
				if id == "desk": n.transform = Transform3D(turn * Basis(Vector3.RIGHT, -PI / 2) * flat, Vector3.ZERO)
				else: n.transform = Transform3D(turn * Basis(Vector3.UP, PI / 2) * flat, turn * Vector3(1.0 + gap, 0, 0))
				top.add_child(n)
			s.setup(top, {"chunks": [part.call("desk%d%d" % [i, int(gap * 100)], "desk"), part.call("wall%d%d" % [i, int(gap * 100)], "")]}, file)
			var p := turn * Vector3(0.995, 0, 0.1)
			var got := tape.corner(s.ray(p + Vector3.UP * 0.5, Vector3.DOWN))
			check(got.distance_to(p if gap > 0 else turn * Vector3(1, 0, 0.1)) < 1e-4, "A desk and a wall, %.2f m between: %s from %s" % [gap, got, p])
	top.free()


# The README's example, word for word.
func example(index: Dictionary) -> void:
	var words := FileAccess.get_file_as_string("res://addons/anka_world/measuring/README.md")
	var code := GDScript.new()
	code.source_code = words.get_slice("```gdscript\n", 1).get_slice("```", 0)
	if code.reload() != OK:
		check(false, "The example in the README")
		return
	var host = code.new()
	root.add_child(host)
	var room := Node3D.new()
	root.add_child(room)
	for id in ["shell", "pane"]:
		var n := Node3D.new()
		n.name = id
		room.add_child(n)
	host.start(room, index, folder + "/measuring_room.bin")
	var view := SubViewport.new()
	view.size = Vector2i(640, 360)
	root.add_child(view)
	var camera := Camera3D.new()
	view.add_child(camera)
	camera.look_at_from_position(Vector3(2.5, 1.6, 0.6), Vector3(2.5, 0, 2.5))
	for x in [300, 340]: host.tap(camera, Vector2(x, 200))
	check(host.marks.get_child_count() == 1 and host.tape.pending == null, "A tape in the example")
	check(host.choose(Vector3(1.8, 0, 1.02)).state == "fits" and host.choose(Vector3(9, 0, 9)).reason == "floor", "Furniture in the example")
	view.free()
	host.free()


func drawing() -> void:
	var marks := Marks.new()
	marks.layer = 16
	root.add_child(marks)
	var line := marks.tape(Vector3(1, 0, 0), Vector3(1, 0, 3), "3.00 m")
	var bar: MeshInstance3D = line.get_child(0)
	check(line.get_child_count() == 4 and bar.position == Vector3(1, 0, 1.5) and absf((bar.transform * bar.get_aabb()).size.z - 3.0) < 1e-3, "A bar, two caps and the words")
	check(line.get_child(3).text == "3.00 m" and marks.tape(Vector3.ONE, Vector3.ONE, "0").get_child_count() == 1, "Without a length only the words")
	check(marks.tape(Vector3.ZERO, Vector3.UP * 2, "2").get_child(0).transform.basis.determinant() > 0.999, "Straight up")
	var ghost := marks.piece(Vector3(2, 0.3, 1), Vector2(0.8, 1), 0.5, {"state": "fits", "strip": Rect2(2.8, 0, 0.6, 2)})
	check(ghost.get_child_count() == 14 and ghost.position == Vector3(2, 0.3, 1), "A box, its edges and the open floor")
	check((ghost.get_child(13).position + ghost.position).is_equal_approx(Vector3(3.1, 0.304, 1)), "The floor beside it")
	var all := AABB(ghost.get_child(0).position, Vector3.ZERO)
	for n in ghost.get_children(): if n != ghost.get_child(13): all = all.merge(n.transform * n.get_aabb())
	check(all.position.distance_to(Vector3(-0.806, -0.006, -1.006)) < 1e-3 and all.size.distance_to(Vector3(1.612, 0.512, 2.012)) < 1e-3, "As large as the piece: %s" % all)
	for i in range(1, 13):
		var out: Vector3 = (ghost.get_child(i).position - Vector3(0, 0.25, 0)).abs() / Vector3(0.8, 0.25, 1)
		check(absf(out.x + out.y + out.z - 2.0) < 1e-5 and absf(maxf(out.x, maxf(out.y, out.z)) - 1.0) < 1e-5, "Along an edge: %s" % out)
	for n in marks.find_children("*", "VisualInstance3D", true, false): check(n.layers == 16, "On its own layer")
	check(marks.pin(Vector3.ONE).position == Vector3.ONE, "A pin")
