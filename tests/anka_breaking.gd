extends SceneTree
# Things that break: pieces fill the thing exactly, from a tile to a wall, know their neighbours, and hold together or fall as they
# should. Headless.
const Cells := preload("res://addons/anka_world/breaking/cells.gd")
const Patterns := preload("res://addons/anka_world/breaking/patterns.gd")
const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
const Chunk := preload("res://addons/anka_world/breaking/chunk.gd")
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	await physics_frame
	filled()
	cracks()
	splinters()
	await window()
	await wall()
	await crate()
	await slab()
	await many()
	await joined()
	await hurried()
	await thrown_far()
	await woken()
	await rubble()
	await odd()
	if not failed: print("ANKA BREAKING OK")
	quit(int(failed))


func scattered(size: Vector3, many: int, seed: int) -> PackedVector3Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var out := PackedVector3Array()
	for i in many: out.append(Vector3(rng.randf() - 0.5, rng.randf() - 0.5, rng.randf() - 0.5) * size)
	return out


func filled() -> void:
	for size in [Vector3(0.1, 0.1, 0.01), Vector3(0.08, 0.25, 0.08), Vector3.ONE * 0.5, Vector3(1.5, 1.0, 0.006), Vector3(2.0, 0.2, 0.025), Vector3(6, 2.5, 0.2)]:
		for grain in [Basis.IDENTITY, Basis.from_scale(Vector3(8, 1, 1)) , Basis(Vector3(0.3, 1, 0.2).normalized(), 0.7) * Basis.from_scale(Vector3(4, 1, 1))]:
			for many in [1, 2, 12, 60]:
				var pieces := Cells.cut(Cells.box(size), scattered(size, many, many + 5), grain)
				var name := "%s in %d" % [size, many]
				check(pieces.size() == many, "%s: %d pieces" % [name, pieces.size()])
				var all := 0.0
				var skin := 0.0
				for i in pieces.size():
					var p := pieces[i]
					all += p.volume
					var closed := Vector3.ZERO
					for f in p.faces:
						closed += f.normal * f.area
						if f.to == -1:
							skin += f.area
							continue
						var other: Array = pieces[f.to].faces.filter(func(g): return g.to == i)
						check(other.size() == 1 and absf(other[0].area - f.area) < f.area * 0.02 + size.length() ** 2 * 1e-6, "%s: %d and %d share one face" % [name, i, f.to])
						check(other.size() == 1 and other[0].normal.dot(f.normal) < -0.99, "%s: back to back" % name)
					check(closed.length() < size.length() ** 2 * 1e-4, "%s: piece %d is not closed" % [name, i])
				check(absf(all / (size.x * size.y * size.z) - 1.0) < 1e-3, "%s: %.4f of it is left" % [name, all / (size.x * size.y * size.z)])
				check(absf(skin / (2.0 * (size.x * size.y + size.y * size.z + size.z * size.x)) - 1.0) < 1e-3, "%s: %.4f of its skin" % [name, skin])
	# Two sites in one place are one piece, and a wedge is cut as well as a box.
	check(Cells.cut(Cells.box(Vector3.ONE), PackedVector3Array([Vector3.ZERO, Vector3.ZERO, Vector3(0.2, 0, 0)])).size() == 2, "two in one place")
	var wedge := Cells.box(Vector3.ONE)
	wedge.append(Plane(Vector3(1, 1, 0).normalized(), 0.0))
	var half := 0.0
	for p in Cells.cut(wedge, scattered(Vector3.ONE * 0.4, 9, 3)): half += p.volume
	check(absf(half - 0.5) < 1e-3, "half a cube: %.4f" % half)
	var t := Time.get_ticks_usec()
	for i in 5: Cells.cut(Cells.box(Vector3(1.5, 1, 0.006)), scattered(Vector3(1.5, 1, 0.006), 40, i))
	var a := (Time.get_ticks_usec() - t) / 5000.0
	t = Time.get_ticks_usec()
	for i in 5: Cells.cut(Cells.box(Vector3.ONE), scattered(Vector3.ONE, 40, i))
	print("40 pieces of a pane %.1f ms, of a block %.1f ms" % [a, (Time.get_ticks_usec() - t) / 5000.0])


func ground() -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(200, 1, 200)
	body.add_child(shape)
	body.position.y = -0.5
	root.add_child(body)
	return body


func wait(seconds: float) -> void:
	for i in roundi(seconds * 60.0): await physics_frame


func fallen(thing: Node3D) -> Array:
	return thing.chunks.filter(func(c): return not c.held)


# No lump is under the ground or on its way to the moon, and all come to rest.
func sane(thing: Node3D, label: String, floor_ := 0.0) -> void:
	for c in fallen(thing):
		check(c.middle().is_finite() and c.middle().y > floor_ - 0.03 and c.middle().length() < 60.0, "%s: a lump is at %s" % [label, c.middle()])
		check(c.sleeping or c.linear_velocity.length() < 0.5, "%s: a lump still goes at %.2f m/s" % [label, c.linear_velocity.length()])
	var volume := 0.0
	var seen := {}
	for c in thing.chunks:
		for i in c.bits:
			check(not seen.has(i), "%s: a piece is in two lumps" % label)
			seen[i] = true
			volume += thing.bits[i].volume
	var whole := 0.0
	for p in thing.parts: whole += p.size.x * p.size.y * p.size.z
	check(absf(volume / whole - 1.0) < 2e-3, "%s: %.4f of it is left" % [label, volume / whole])


# As counted on photographs: some ten long cracks that point at the hit, one ring close to it and no second one, long shards.
func cracks() -> void:
	var rng := RandomNumberGenerator.new()
	for seed in 6:
		rng.seed = seed
		var size := Vector3(1.5, 1.0, 0.006)
		var at := Vector3(0.2, 0.1, 0)
		var pieces := Cells.cut(Cells.box(size), Patterns.sites("star", size, at, 0.16, rng))
		var points := 0
		var long := 0.0
		for p in pieces:
			var box := AABB(p.corners[0], Vector3.ZERO)
			for q in p.corners: box = box.expand(q)
			if box.size.length() < 0.25: continue
			for f in p.faces:
				if f.to == -1 or absf(f.normal.z) > 0.5: continue
				var way := f.normal.cross(Vector3.BACK).normalized()
				var edge := 0.0
				for q in f.points: edge = maxf(edge, absf((q - f.points[0]).dot(way)))
				if edge < 0.2: continue
				long += edge
				# It passes near the hole.
				if absf((f.points[0] - at).dot(f.normal)) < 0.09: points += 1
		check(points >= 12 and long > 4.0, "seed %d: %d sides of long cracks point at the hit, %.1f m" % [seed, points, long])


# Splinters of a board run along it, whichever way it lies, and are several times as long as wide.
func splinters() -> void:
	var rng := RandomNumberGenerator.new()
	for size in [Vector3(1.2, 0.2, 0.02), Vector3(0.2, 0.02, 1.2), Vector3(0.02, 1.2, 0.2)]:
		var along: int = size.max_axis_index()
		var across: int = 3 - along - size.min_axis_index()
		var sum := 0.0
		var n := 0
		for seed in 8:
			rng.seed = seed
			var pieces := Cells.cut(Cells.box(size), Patterns.sites("grain", size, Vector3.ZERO, 0.05, rng), Patterns.grain("grain", size, 5.0))
			for p in pieces:
				var box := AABB(p.corners[0], Vector3.ZERO)
				for q in p.corners: box = box.expand(q)
				sum += box.size[along] / box.size[across]
				n += 1
		check(sum / n > 2.8, "splinters are %.1f times as long as wide" % (sum / n))


func window() -> void:
	for place in [Transform3D(Basis.IDENTITY, Vector3(0, 1.5, 0)), Transform3D(Basis(Vector3.UP, 0.9), Vector3(20, 4, -7))]:
		for threaded in [false, true]:
			var said := []
			var pane := Breakable.new("glass", [{"size": Vector3(1.5, 1.0, 0.006), "place": Transform3D.IDENTITY}], 3)
			pane.fixed = func(p): return absf(p.x) > 0.745 or absf(p.y) > 0.495
			pane.threaded = threaded
			pane.transform = place
			pane.broke.connect(func(at, material, _energy, _n): said.append([at, material]))
			var floor_ := StaticBody3D.new()
			var shape := CollisionShape3D.new()
			shape.shape = BoxShape3D.new()
			shape.shape.size = Vector3(60, 1, 60)
			floor_.add_child(shape)
			floor_.position = place.origin + Vector3(0, -2.0, 0)
			root.add_child(floor_)
			root.add_child(pane)
			await physics_frame
			check(pane.standing() == 1 and not pane.strike(place.origin, Vector3.FORWARD, 0.5), "a pebble does nothing")
			var hit: Vector3 = place * Vector3(0.2, 0.1, 0.003)
			check(pane.strike(hit, -place.basis.z, 480.0), "a pistol bullet breaks it")
			while pane._late: await process_frame # the thread takes its own time
			await wait(0.3)
			var stay: int = pane.standing()
			check(stay >= 6 and fallen(pane).size() >= 5, "a hole, and the rest stays in the frame: %d stay, %d fall" % [stay, fallen(pane).size()])
			check(said.size() >= 1 and said[0][1] == "glass" and said[0][0].distance_to(hit) < 0.01, "it says where")
			# One flies through the hole. Beside it the pane is still there.
			var space := root.world_3d.direct_space_state
			var ray := func(at: Vector3) -> Dictionary: return space.intersect_ray(PhysicsRayQueryParameters3D.create(place * (at + Vector3(0, 0, 0.4)), place * (at - Vector3(0, 0, 0.4))))
			await wait(1.2)
			check(ray.call(Vector3(0.2, 0.1, 0)).is_empty() and not ray.call(Vector3(-0.6, 0.35, 0)).is_empty(), "open at the hole, closed beside it")
			await wait(2.5)
			sane(pane, "window", place.origin.y - 1.5)
			pane.blast(place * Vector3(0, 0, 1.5), 8.0, 45000.0)
			await wait(4.5)
			check(pane.standing() == 0, "nothing stays in the frame after a grenade: %d" % pane.standing())
			sane(pane, "window after a grenade", place.origin.y - 1.5)
			pane.queue_free()
			floor_.queue_free()
			await physics_frame


func wall() -> void:
	var earth := ground()
	var made := func(seed: int) -> Node3D:
		var out := Breakable.new("brick", Breakable.bricks(Vector3(2.2, 1.8, 0.2)), seed)
		out.gap = 0.01
		out.threaded = false
		out.fixed = func(p): return p.y < 0.01
		root.add_child(out)
		return out
	var bricks: Node3D = made.call(5)
	await physics_frame
	var all: int = bricks.standing()
	check(all > 400 and bricks.bonds.size() > all * 3, "joined all round: %d bricks, %d joints" % [all, bricks.bonds.size()])
	bricks.strike(Vector3(0.1, 1.1, 0.1), Vector3.FORWARD, 480.0)
	await wait(0.5)
	check(fallen(bricks).is_empty(), "a pistol bullet takes no brick out")
	for i in 60: bricks.strike(Vector3(-0.6, 0.9, 0.1), Vector3.FORWARD, 200.0, 0.08)
	await wait(0.5)
	check(fallen(bricks).is_empty(), "nor does a knife, however often")
	for i in 3: bricks.strike(Vector3(0.1, 1.1, 0.1), Vector3.FORWARD, 17000.0)
	await wait(3.5)
	var out := fallen(bricks).size()
	check(out > 0 and out < 60 and bricks.standing() > all * 0.85, "three heavy ones take some out: %d lumps, %d stand" % [out, bricks.standing()])
	sane(bricks, "wall")
	# What stands hangs together with what is held. Its foot gone, the rest comes down.
	check(bricks._groups(bricks.chunks.filter(func(c): return c.held)[0].bits).size() == 1, "nothing hangs in the air")
	bricks.queue_free()
	var tower: Node3D = made.call(6)
	await physics_frame
	for k in tower.bonds:
		if absf(k.at.y - 0.225) < 0.05 and k.at.x < 1.0: k.harm = INF
	tower.strike(Vector3(-0.6, 0.6, 0.1), Vector3.FORWARD, 9000.0)
	await wait(4.0)
	check(tower.standing() < all * 0.6, "a wall that hangs on its last bricks comes down: %d of %d stand" % [tower.standing(), all])
	sane(tower, "a wall without a foot")
	tower.queue_free()
	earth.queue_free()
	await physics_frame


func crate() -> void:
	var earth := ground()
	var box := Breakable.new("wood", Breakable.crate(Vector3.ONE * 0.6), 9)
	box.lies = true
	box.threaded = false
	box.position = Vector3(0, 0.32, 0)
	root.add_child(box)
	await wait(1.5)
	check(box.chunks.size() == 1 and absf(box.chunks[0].middle().y - 0.3) < 0.02, "a crate stands on the ground, whole: %.3f" % box.chunks[0].middle().y)
	check(absf(box.chunks[0].mass - 19.0) < 8.0, "as heavy as one: %.1f kg" % box.chunks[0].mass)
	box.strike(Vector3(0.05, 0.35, 0.3), Vector3.FORWARD, 5400.0)
	await wait(1.0)
	check(box.bits.size() > 30 and fallen(box).size() < 14, "a rifle bullet splits a board and leaves the rest: %d lumps" % fallen(box).size())
	# Pieces of a board are long along it.
	var slim := 0
	for b in box.bits:
		if not b.loose: continue
		var s: Array = [b.box.size.x, b.box.size.y, b.box.size.z]
		s.sort()
		if s[2] > 2.5 * s[1]: slim += 1
	check(slim > 0, "splinters are long")
	box.blast(Vector3(0.2, 0.3, 1.2), 8.0, 45000.0)
	await wait(5.0)
	check(fallen(box).size() > 15, "a grenade leaves boards: %d" % fallen(box).size())
	sane(box, "crate")
	box.queue_free()
	# Dropped from a roof it breaks where it lands, and from a hand it does not.
	for case in [[0.5, false], [14.0, true]]:
		var other := Breakable.new("wood", Breakable.crate(Vector3.ONE * 0.6), 9)
		other.lies = true
		other.threaded = false
		other.position = Vector3(0, 0.3 + case[0], 0)
		root.add_child(other)
		await wait(4.0)
		check((other.chunks.size() > 1) == case[1] and (other.bits.size() > other.parts.size()) == case[1], "dropped %.1f m: %d lumps, %d pieces" % [case[0], other.chunks.size(), other.bits.size()])
		other.queue_free()
	earth.queue_free()
	await physics_frame


func slab() -> void:
	var earth := ground()
	var small := []
	for at in [Vector3(-0.35, 1.0, 0.075), Vector3(0.35, 0.4, 0.075)]:
		var stone := Breakable.new("concrete", [{"size": Vector3(1.2, 1.4, 0.15), "place": Transform3D(Basis.IDENTITY, Vector3(0, 0.7, 0))}], 4)
		stone.threaded = false
		stone.fixed = func(p): return p.y < 0.01
		root.add_child(stone)
		await physics_frame
		check(not stone.strike(at, Vector3.FORWARD, 200.0) and stone.bits.size() == 1, "a slow bullet leaves it whole")
		stone.strike(at, Vector3.FORWARD, 6000.0)
		var near := 0.0
		var far := 0.0
		var n := 0
		for b in stone.bits:
			if not b.loose: continue
			if b.centre.distance_to(at) < 0.22:
				near += b.volume
				n += 1
			else: far = maxf(far, b.volume)
		check(n > 4 and near / n < far * 0.35, "small pieces where it was hit: %d of %.5f, the largest %.5f" % [n, near / maxf(n, 1), far])
		await wait(3.0)
		sane(stone, "slab")
		stone.queue_free()
	earth.queue_free()
	await physics_frame


# Not more lumps in the world than there may be, none is left when a thing goes, and a thing may go while it is being cut.
func many() -> void:
	var earth := ground()
	var before: int = Chunk.most
	Chunk.most = 25
	var boxes := []
	for i in 3:
		var box := Breakable.new("wood", Breakable.crate(Vector3.ONE * 0.6), i)
		box.lies = true
		box.threaded = false
		box.position = Vector3(i * 1.5, 0.32, 0)
		root.add_child(box)
		boxes.append(box)
	await wait(0.3)
	for box in boxes: box.blast(box.position + Vector3(0.2, 0, 1.0), 8.0, 45000.0)
	await wait(1.0)
	var lumps := 0
	for box in boxes: lumps += box.chunks.size()
	check(Chunk.loose.size() <= 25 and lumps == Chunk.loose.size(), "%d lumps, %d may lie about" % [lumps, Chunk.loose.size()])
	for box in boxes: box.queue_free()
	var pane := Breakable.new("glass", [{"size": Vector3(1.5, 1.0, 0.006), "place": Transform3D(Basis.IDENTITY, Vector3(0, 1, 0))}], 3)
	root.add_child(pane)
	await physics_frame
	pane.strike(Vector3(0, 1, 0), Vector3.FORWARD, 900.0)
	pane.free()
	# At any moment of the cut, a thread is in the middle of it.
	for i in 40:
		pane = Breakable.new("glass", [{"size": Vector3(1.5, 1.0, 0.006), "place": Transform3D.IDENTITY}], i)
		root.add_child(pane)
		pane.strike(Vector3.ZERO, Vector3.FORWARD, 900.0)
		OS.delay_usec(i * 250)
		pane.free()
	await wait(0.2)
	check(Chunk.loose.is_empty(), "none is left: %d" % Chunk.loose.size())
	Chunk.most = before
	earth.queue_free()


func block(of: String, parts: Array, hold := Callable(), threaded := false) -> Node3D:
	var out := Breakable.new(of, parts, 3)
	out.threaded = threaded
	out.fixed = hold
	root.add_child(out)
	return out


func part(size: Vector3, at := Vector3.ZERO, turn := Basis.IDENTITY) -> Dictionary:
	return {"size": size, "place": Transform3D(turn, at)}


# What touches is joined whatever its size, and what does not is not.
func joined() -> void:
	for side in [0.1, 0.5, 1.0, 3.0]:
		var two := block("concrete", [part(Vector3.ONE * side), part(Vector3.ONE * side, Vector3(0, side, 0))])
		check(two.bonds.size() == 1, "two blocks of %.1f m are joined: %d" % [side, two.bonds.size()])
		two.free()
	for side in [0.5, 0.8, 1.2, 1.75]:
		var box := block("wood", Breakable.crate(Vector3.ONE * side))
		check(box._groups(box.chunks[0].bits).size() == 1, "a crate of %.2f m is one thing" % side)
		box.free()
	var turn := Basis(Vector3.UP, PI / 4.0)
	# Two sticks that cross askew, a hand's breadth apart or touching.
	for case in [[0.12, 0], [0.05, 1]]:
		var a := Basis(Vector3.UP, 0.6) * Basis(Vector3.BACK, 0.3)
		var b := Basis(Vector3.UP, -0.7) * Basis(Vector3.BACK, 0.2)
		var way := a.x.cross(b.x).normalized()
		# One stick turned so that an edge of it faces the other.
		var sticks := block("wood", [part(Vector3(1, 0.05, 0.05), Vector3.ZERO, Basis(a.x, way, a.x.cross(way)) * Basis(Vector3.RIGHT, 0.7)), part(Vector3(1, 0.05, 0.05), way * case[0], Basis(b.x, way, b.x.cross(way)) * Basis(Vector3.RIGHT, 0.7))])
		check(sticks.bonds.size() == case[1], "sticks askew, %.2f m apart: %d joints" % [case[0], sticks.bonds.size()])
		sticks.free()
	for case in [[0.71, 0], [0.05, 1]]:
		var boards := block("wood", [part(Vector3(2, 1, 0.05), Vector3.ZERO, turn), part(Vector3(2, 1, 0.05), turn.z * case[0], turn)])
		check(boards.bonds.size() == case[1], "boards askew, %.2f m apart: %d joints" % [case[0], boards.bonds.size()])
		boards.free()
	# A wall is tight, also at its joints.
	var wall := block("brick", Breakable.bricks(Vector3(2.2, 1.8, 0.2)), func(p): return p.y < 0.01)
	wall.gap = 0.01
	await physics_frame
	await physics_frame
	var space := root.world_3d.direct_space_state
	var through := 0
	for i in 3000:
		var at := Vector3(randf_range(-1.0, 1.0), randf_range(0.1, 1.7), 0)
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3(0, 0, 1), at - Vector3(0, 0, 1))).is_empty(): through += 1
	check(through < 3, "%d of 3000 bullets find a slit in a whole wall" % through)
	# It is drawn: faces, insides and mortar.
	check(wall.chunks[0]._view.mesh.get_surface_count() == 2 and wall.chunks[0]._view.mesh.get_faces().size() >= wall.bits.size() * 72, "bricks and mortar are drawn")
	check(absf(wall.chunks[0]._view.mesh.get_aabb().size.x - 2.2) < 1e-3, "no mortar beyond the ends of the wall: %.4f" % wall.chunks[0]._view.mesh.get_aabb().size.x)
	wall.free()


# Many blows at once, also while it is being cut on the thread: nothing is doubled, nothing lost, and the frame holds as without.
func hurried() -> void:
	var stay := []
	for threaded in [false, true]:
		var sum := 0
		for turn in 4:
			var pane := block("glass", [part(Vector3(1.5, 1.0, 0.006))], func(p): return absf(p.x) > 0.745 or absf(p.y) > 0.495, threaded)
			await physics_frame
			for i in 9: pane.strike(Vector3(0.1 + cos(i * 2.4) * 0.05, sin(i * 2.4) * 0.05, 0.003), Vector3.FORWARD, 250.0)
			while pane._late or pane._waiting or pane._blows: await physics_frame
			sum += pane.standing()
			pane.free()
		stay.append(sum / 4.0)
	check(stay[0] > 5.0 and stay[1] > stay[0] * 0.6, "nine pellets leave glass in the frame, %.0f pieces, and %.0f with the thread" % stay)
	for turn in 8:
		var row := block("glass", [part(Vector3(0.8, 1, 0.006), Vector3(-0.8, 0, 0)), part(Vector3(0.8, 1, 0.006)), part(Vector3(0.8, 1, 0.006), Vector3(0.8, 0, 0))], func(p): return p.y > 0.495, true)
		await physics_frame
		row.strike(Vector3(-0.42, 0.1, 0), Vector3.FORWARD, 1800.0)
		row.strike(Vector3(0.42, -0.1, 0), Vector3.FORWARD, 1800.0)
		row.blast(Vector3(0, 0, 1), 5.0, 9000.0)
		while row._late or row._waiting or row._blows: await physics_frame
		check(row._cut.size() == 3, "no blow is forgotten while another is cut: %d of 3 panes broke" % row._cut.size())
		var volume := 0.0
		for c in row.chunks: for i in c.bits: volume += row.bits[i].volume
		check(absf(volume / 0.0144 - 1.0) < 2e-3, "three panes hit at once: %.3f of the glass is there" % (volume / 0.0144))
		row.free()
	# Many panes in one frame: the first comes apart soon, not when the last is cut. And nothing flies faster than a hard ball.
	var many_ := []
	for i in 8: many_.append(part(Vector3(0.8, 1, 0.006), Vector3(i * 0.8, 0, 0)))
	var front := block("glass", many_, func(p): return p.y > 0.495, true)
	await physics_frame
	for i in 8: front.strike(Vector3(i * 0.8, 0.1, 0), Vector3.FORWARD, 1800.0)
	while front._cut.is_empty() or not front._blows.is_empty(): await physics_frame
	check(front.chunks.size() > 1 and front._cut.size() < 8, "the first pane falls while others are cut: %d lumps, %d panes" % [front.chunks.size(), front._cut.size()])
	front.free()
	var shot := block("glass", [part(Vector3(1.5, 1.0, 0.006))])
	await physics_frame
	for i in 9: shot.strike(Vector3(cos(i * 2.4) * 0.05, sin(i * 2.4) * 0.05, 0.003), Vector3.FORWARD, 250.0)
	shot._physics_process(0.0)
	var top := 0.0
	for c in shot.chunks: top = maxf(top, c.linear_velocity.length())
	check(top > 1.0 and top < 14.1, "nine pellets throw a shard at %.0f m/s" % top)
	shot.free()
	# A grenade that goes off while a shot is being worked on still reaches all that came off, from its own side.
	var both := block("glass", [part(Vector3(1.5, 1.0, 0.006))], func(p): return absf(p.x) > 0.745, true)
	await physics_frame
	both.strike(Vector3.ZERO, Vector3.FORWARD, 480.0)
	both.blast(Vector3(0, 0, -1.2), 8.0, 45000.0)
	while both._late or both._waiting or both._blows: await physics_frame
	var way_ := 0.0
	for c in both.chunks: way_ += c.linear_velocity.z / both.chunks.size()
	check(both.standing() == 0 and way_ > 1.0, "a shot and a grenade at once: %d stay, %.1f m/s" % [both.standing(), way_])
	both.free()
	# Out of the world and back while it is cut: it can still break.
	var away := block("glass", [part(Vector3(1.5, 1.0, 0.006))], Callable(), true)
	await physics_frame
	away.strike(Vector3.ZERO, Vector3.FORWARD, 480.0)
	root.remove_child(away)
	root.add_child(away)
	away.strike(Vector3.ZERO, Vector3.FORWARD, 480.0)
	while away._late or away._blows: await physics_frame
	check(away.chunks.size() > 3, "breaks after it was away: %d" % away.chunks.size())
	away.free()


# Pushes go the right way, lumps keep their speed when they part, cover holds, and what fell from high is broken.
func thrown_far() -> void:
	for case in [[Vector3(0, 0, 1.5), -1.0], [Vector3(0, 0, -1.5), 1.0]]:
		var pane := block("glass", [part(Vector3(1.0, 1.0, 0.006), Vector3(0, 0, 0))])
		await physics_frame
		pane.blast(case[0], 8.0, 45000.0)
		await physics_frame
		await physics_frame
		var way := 0.0
		for c in pane.chunks: way += c.linear_velocity.z / pane.chunks.size()
		check(way * case[1] > 1.0, "a blast pushes away from itself: %.1f" % way)
		pane.free()
	var pane := block("glass", [part(Vector3(1.0, 1.0, 0.006))])
	pane.chunks[0].settle(false)
	await physics_frame
	pane.chunks[0].linear_velocity = Vector3(8, 0, 0)
	pane.strike(Vector3.ZERO, Vector3.FORWARD, 300.0)
	pane._physics_process(0.0) # before the engine has pushed them about
	var slow := INF
	for c in pane.chunks: slow = minf(slow, c.linear_velocity.x)
	check(pane.chunks.size() > 3 and slow > 5.0, "pieces go on with the speed of the whole: %.1f of 8 m/s" % slow)
	pane.free()
	var screen := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(6, 6, 0.5)
	screen.add_child(shape)
	screen.position.z = 1.0
	screen.collision_layer = 4
	root.add_child(screen)
	for case in [[0, false], [4, true]]:
		var behind := block("glass", [part(Vector3(1.0, 1.0, 0.006))], func(p): return absf(p.x) > 0.49)
		await physics_frame
		await physics_frame
		behind.blast(Vector3(0, 0, 2.0), 8.0, 45000.0, case[0])
		await physics_frame
		check((behind.bits.size() == 1) == case[1], "behind a wall, asked for cover %s: %d pieces" % [case[1], behind.bits.size()])
		behind.free()
	# A plate right in front of it covers it too, and one over its near edge only half.
	shape.shape.size = Vector3(6, 6, 0.01)
	screen.position.z = 0.05
	var seen := block("glass", [part(Vector3(1.0, 1.0, 0.006))])
	await physics_frame
	await physics_frame
	var open := func() -> float: return seen._open(Vector3(3, 0, 4), seen.chunks[0].nearest(Vector3(3, 0, 4)), seen.chunks[0].middle(), 4, [seen.chunks[0].get_rid()] as Array[RID])
	check(open.call() == 0.0, "a plate 5 cm before it covers it")
	shape.shape.size = Vector3(0.4, 6, 0.01)
	screen.position.x = 0.6
	await physics_frame
	await physics_frame
	check(open.call() == 0.5, "half is covered: %.1f" % open.call())
	seen.free()
	screen.free()
	var earth := ground()
	for case in [["glass", Vector3(1, 1, 0.006), 6.0, true], ["ceramic", Vector3(0.3, 0.02, 0.3), 6.0, true], ["brick", Vector3(0.215, 0.065, 0.1025), 0.5, false]]:
		var one := block(case[0], [part(case[1])])
		one.position.y = case[2] + case[1].y * 0.5
		one.chunks[0].settle(false)
		await wait(3.0)
		check((one.bits.size() > 1) == case[3], "%s dropped %.1f m: %d pieces" % [case[0], case[2], one.bits.size()])
		one.free()
	earth.free()


# What lay on a piece that is cleared away does not hang in the air.
func woken() -> void:
	var earth := ground()
	var under := block("concrete", [part(Vector3(1, 0.15, 1))])
	under.position.y = 0.075
	under.chunks[0].settle(false)
	var on := block("wood", Breakable.crate(Vector3.ONE * 0.5))
	on.position.y = 0.401
	on.chunks[0].settle(false)
	await wait(3.0)
	check(on.chunks[0].sleeping and absf(on.chunks[0].middle().y - 0.4) < 0.02, "a crate sleeps on a slab")
	under.chunks[0].leave()
	await wait(1.5)
	check(absf(on.chunks[0].middle().y - 0.25) < 0.02, "and falls when it is gone: %.2f" % on.chunks[0].middle().y)
	on.free()
	under.free()
	earth.free()


# What is whole stays however much lies about, old small pieces go before large and new ones, and a freed lump harms nobody.
func rubble() -> void:
	var earth := ground()
	var before: int = Chunk.most
	Chunk.most = 12
	var whole := []
	for i in 4:
		# A crate, and a tile lighter than any rubble.
		var box := block("wood", Breakable.crate(Vector3.ONE * 0.5)) if i % 2 else block("ceramic", [part(Vector3(0.05, 0.005, 0.05))])
		box.position = Vector3(20 + i * 1.5, 0.25 if i % 2 else 0.0025, 0)
		box.chunks[0].settle(false)
		whole.append(box)
	var heap := []
	for i in 4:
		var slab_ := block("concrete", [part(Vector3(0.6, 0.6, 0.1))])
		slab_.position = Vector3(i * 2.0, 0.3, 0)
		await physics_frame
		slab_.strike(slab_.position, Vector3.FORWARD, 17000.0)
		await wait(0.3)
		heap.append(slab_)
	for box in whole: check(box.chunks.size() == 1 and is_instance_valid(box.chunks[0]), "what is whole is never cleared away")
	check(Chunk.loose.size() == 12 and heap[3].chunks.size() > 2, "the newest pieces lie there: %d" % heap[3].chunks.size())
	var wall_ := block("brick", Breakable.bricks(Vector3(1.0, 1.0, 0.2)), func(p): return p.y < 0.01)
	wall_.gap = 0.01
	for k in wall_.bonds: k.harm = INF
	wall_._part(wall_.chunks[0], [])
	check(wall_.standing() == wall_.bits.filter(func(b): return b.fixed).size() and wall_.get_child_count() < 40, "no more lumps are made than may lie about: %d" % wall_.get_child_count())
	wall_.free()
	Chunk.most = before
	# One is gone and one is about to go.
	heap[3].chunks[1].queue_free()
	await process_frame
	await process_frame
	heap[3].chunks.push_front(gone())
	heap[3].chunks.back().queue_free()
	heap[3].blast(heap[3].position, 5.0, 20000.0)
	heap[3].strike(heap[3].position, Vector3.FORWARD, 900.0)
	check(heap[3].standing() == 0, "a freed lump is forgotten")
	await wait(0.2)
	for thing in whole + heap: thing.free()
	earth.free()


# Small panes, wrong numbers, and two standing halves that each carry something.
func odd() -> void:
	for size in [Vector3(0.03, 0.03, 0.004), Vector3(0.05, 0.05, 0.004), Vector3(1.0, 0.02, 0.006)]:
		var bit := block("glass", [part(size)])
		await physics_frame
		bit.strike(Vector3.ZERO, Vector3.FORWARD, 2000.0)
		await physics_frame
		check(bit.bits.size() > 2, "glass of %s breaks" % size)
		bit.free()
	var pane := block("glass", [part(Vector3(1, 1, 0.006))])
	await physics_frame
	for wrong in [NAN, INF, -5.0, 0.0]:
		check(not pane.strike(Vector3.ZERO, Vector3.FORWARD, wrong), "a blow of %s is none" % wrong)
		pane.blast(Vector3(0, 0, 1), 5.0, wrong)
	check(pane.bits.size() == 1, "and does nothing")
	pane.layer = 8
	pane.mask = 16
	pane.strike(Vector3.ZERO, Vector3.ZERO, 480.0)
	await physics_frame
	await physics_frame
	check(pane.chunks.all(func(c): return c.collision_layer == 8 and c.collision_mask == 16 and c.linear_velocity.is_finite()), "layers are kept")
	pane.free()
	# One leg is shot away. What stands on the other, thin one is more than it bears, though more pieces stand elsewhere.
	var parts := [part(Vector3(0.03, 1, 0.03), Vector3(0, 0.5, 0)), part(Vector3(1, 0.4, 0.4), Vector3(0.4, 1.2, 0)), part(Vector3(0.1, 1, 0.1), Vector3(0.8, 0.5, 0))]
	for i in 4: parts.append(part(Vector3(0.1, 0.1, 0.1), Vector3(0.9 + i * 0.1, 0.05, 0)))
	var table := block("brick", parts, func(p): return p.y < 0.01)
	await physics_frame
	for bond in table.bonds:
		if bond.a == 1 and bond.b == 2 or bond.a == 2 and bond.b == 1: bond.harm = INF
	table._blows[table.chunks[0]] = []
	for i in 5: await physics_frame
	check(table.chunks.any(func(c): return not c.held and c.bits.has(1)), "a load on a thin leg comes down")
	table.free()


# What is left in a list when its body was freed.
func gone() -> Variant:
	var body := Chunk.new()
	body.free()
	return body
