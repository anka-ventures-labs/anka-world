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
		check((other.chunks.size() > 1) == case[1], "dropped %.1f m: %d lumps" % [case[0], other.chunks.size()])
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
	await wait(0.2)
	check(Chunk.loose.is_empty(), "none is left: %d" % Chunk.loose.size())
	Chunk.most = before
	earth.queue_free()
