extends SceneTree
## Houses that break: what is cut out, what stands and falls, where one gets through, a whole house, and all of it again after a saved game. With towns of tests/streets.py, and fronts for the same towns if there are any.
##   godot --headless --fixed-fps 60 --path . --script tests/anka_ruins.gd -- FRONTS WORK/town_right WORK/town_left        (FRONTS: a folder with fronts-styles.json and records by the name of each town, or none)

const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
const Bumps := preload("res://addons/anka_world/streets/bumps.gd")
const Carve := preload("res://addons/anka_world/breaking/carve.gd")
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Lands := preload("res://addons/anka_world/weapons/lands.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Ruins := preload("res://addons/anka_world/streets/ruins.gd")
const Solid := preload("res://addons/anka_world/streets/solid.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Wrecks := preload("res://addons/anka_world/streets/wrecks.gd")
const OWN := "res://assets/cars/model_y"

var failed := 0
var turned_ := 0 # such walls that were tried


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	push_error(what)


func near(got: float, want: float, off: float, what: String) -> void: check(absf(got - want) <= off, "%s: %.3f and not %.3f" % [what, got, want])


func _initialize() -> void: run.call_deferred()


func run() -> void:
	carving()
	await blocks()
	var args := OS.get_cmdline_user_args()
	for folder in args.slice(1):
		if folder.get_file() in ["town_close", "town_high", "town_yard"]:
			await corners(folder)
			await saved(folder)
			await one_by_one(folder)
			if args[0] != "none" and folder.ends_with("close"): await undressed(folder, args[0])
			continue
		await steps(folder)
		await cellar(folder)
		await town(folder)
		await falling(folder)
		await driving(folder)
		if args[0] != "none": await dressed(folder, args[0])
	check(turned_ > 0 or Array(args.slice(1)).all(func(folder): return folder.get_file() in ["town_close", "town_high", "town_yard"]), "no town has a wall that runs the other way")
	if failed == 0: print("ANKA RUINS OK")
	quit(mini(failed, 1))


func frames(n: int) -> void: for i in n: await physics_frame


static func area(faces: PackedVector3Array) -> float:
	var out := 0.0
	for i in range(0, faces.size(), 3): out += (faces[i + 1] - faces[i]).cross(faces[i + 2] - faces[i]).length() * 0.5
	return out


func carving() -> void:
	# A wall of two triangles, turned, with colours and places on a picture that follow its corners. And another one behind it.
	var turn := Transform3D(Basis(Vector3.UP, 0.7), Vector3(3, 1, -2))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var points := PackedVector3Array()
	var places := PackedVector2Array()
	for z in [0.0, -3.0]: for p in [Vector2(0, 0), Vector2(10, 0), Vector2(10, 6), Vector2(0, 6)]:
		points.append(turn * Vector3(p.x, p.y, z))
		places.append(p * 0.1)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = places
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7])
	var made := Carve.out(arrays, turn * Transform3D(Basis(), Vector3(4, 1, 0)), Vector2(3, 2))
	near(area(Carve.faces(made)), 120.0 - 6.0, 0.001, "a wall without a window")
	var to := turn.affine_inverse()
	var faces := Carve.faces(made)
	for i in range(0, faces.size(), 3):
		var middle: Vector3 = to * ((faces[i] + faces[i + 1] + faces[i + 2]) / 3.0)
		check(middle.z < -1.0 or not Rect2(2.51, 1.01, 2.98, 1.98).has_point(Vector2(middle.x, middle.y)), "a triangle is left in it: %s" % middle)
	for i in made[Mesh.ARRAY_VERTEX].size():
		var p: Vector3 = to * made[Mesh.ARRAY_VERTEX][i]
		check(made[Mesh.ARRAY_TEX_UV][i].distance_to(Vector2(p.x, p.y) * 0.1) < 1e-4, "the picture is torn at %s" % p)
	# The same side of each triangle still looks out.
	for i in range(0, faces.size(), 3): check((faces[i + 1] - faces[i]).cross(faces[i + 2] - faces[i]).dot(turn.basis.z) > 0.0 or area(faces.slice(i, i + 3)) < 1e-6, "a triangle is turned over")
	var again := Carve.out(made, turn * Transform3D(Basis(), Vector3(4, 1, 0)), Vector2(3, 2))
	near(area(Carve.faces(again)), 114.0, 0.001, "cut twice")
	near(area(Carve.faces(Carve.out(arrays, turn * Transform3D(Basis(), Vector3(5, -1, 0)), Vector2(20, 20)))), 60.0, 0.001, "all of it")
	# Of two walls back to back the one that looks along Z.
	var pair := arrays.duplicate()
	pair[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2])
	near(area(Carve.faces(Carve.out(pair, turn * Transform3D(Basis(), Vector3(4, 1, 0)), Vector2(3, 2), 0.05, true))), 114.0, 0.001, "one of two walls")
	near(area(Carve.faces(Carve.without(arrays, func(p, _out): return (to * p).z < -1.0))), 60.0, 0.001, "without the one behind")


func blocks() -> void:
	var parts := Breakable.blocks(Vector3(4, 3.2, 0.2), Vector2(0.4, 0.2), [Rect2(-1.0, 1.0, 1.23, 1.1)])
	var sum := 0.0
	for part in parts:
		sum += part.size.x * part.size.y
		var box := Rect2(part.place.origin.x - part.size.x * 0.5, part.place.origin.y - part.size.y * 0.5, part.size.x, part.size.y)
		check(not box.grow(-0.001).intersects(Rect2(-1.0, 1.0, 1.23, 1.1)), "a block stands in the window")
	near(sum, 4.0 * 3.2 - 1.23 * 1.1, 0.1, "square metres of blocks")
	var wall := Breakable.new("brick", Breakable.blocks(Vector3(4, 3.2, 0.2)), 3)
	wall.fixed = func(p): return p.y < 0.01 or absf(p.x) > 1.99
	wall.position = Vector3(500, 0, 0)
	root.add_child(wall)
	await frames(3)
	var many := wall.standing()
	check(many > 120 and wall.stands().size() == many, "%d blocks stand" % many)
	check(not wall.loosen(func(_box): return false), "nothing asked and something came off")
	check(wall.loosen(func(box: AABB): return box.get_center().distance_to(Vector3(0, 1.6, -0.1)) < 0.6), "nothing came off")
	await frames(4)
	check(wall.standing() < many - 8 and wall.standing() > many - 30, "%d of %d stand" % [wall.standing(), many])
	wall.let_go(func(_box): return true)
	await frames(4)
	check(wall.standing() == 0, "what nothing holds stands")
	wall.queue_free()
	await frames(2)


func opened(folder: String) -> Array:
	var it := Town.new()
	root.add_child(it)
	it.open(folder)
	it.fill(Vector3.ZERO)
	var solid := Solid.new()
	root.add_child(solid)
	solid.take(it)
	var ruins := Ruins.new()
	root.add_child(ruins)
	ruins.take(it, solid)
	return [it, solid, ruins]


func close(all: Array) -> void:
	for one in all: one.queue_free()
	await frames(3)


func ray(from: Vector3, to: Vector3) -> Dictionary: return root.world_3d.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to))


# Past the rubble that happens to lie in the way.
func past(from: Vector3, to: Vector3) -> Dictionary:
	var asks := PhysicsRayQueryParameters3D.create(from, to)
	for i in 200:
		var hit := root.world_3d.direct_space_state.intersect_ray(asks)
		if hit.is_empty() or not (hit.collider is RigidBody3D and not hit.collider.freeze): return hit
		asks.exclude = asks.exclude + [hit.rid]
	return {}


func sheet(name: String) -> Dictionary: return JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/%s.json" % name))


# A wall with room before it, of a house of that kind.
func a_wall(ruins: Ruins, framed: bool, long := 11.0) -> int:
	for i in ruins._walls:
		var one: Dictionary = ruins._walls[i]
		var before: Vector3 = one.at * Vector3(one.long * 0.5, 0, 6.0)
		if one.long > long and ruins.is_framed(one.house) == framed and not is_nan(ruins.town.footing.floor_height_at(before)): return i
	return -1


func town(folder: String) -> void:
	var name := folder.get_file() + ": "
	var all := opened(folder)
	var it: Town = all[0]
	var ruins: Ruins = all[2]
	var ground := it.footing
	await frames(3)
	check(ruins.state().is_empty(), name + "a town that nobody touched has much to say")
	check(ruins.houses.size() >= 5 and ruins.bays.is_empty() and ruins.get_child_count() == 0, name + "%d houses, and something is made before it is hit" % ruins.houses.size())
	for i in ruins._walls:
		var one: Dictionary = ruins._walls[i]
		var out: Vector3 = one.at * Vector3(one.long * 0.5, 0, 0.35)
		var into: Vector3 = one.at * Vector3(one.long * 0.5, 0, -0.35)
		check(ground.kind(into.x, into.z) == ground.HOUSE and ground.kind(out.x, out.z) != ground.HOUSE, name + "wall %d looks into its house" % i)
	var i := a_wall(ruins, false)
	check(i >= 0, name + "no wall to break")
	var one: Dictionary = ruins._walls[i]
	var house: Dictionary = ruins.houses[one.house]
	var spot: Vector3 = one.at * Vector3(one.long / one.many * 1.5, 1.2, 0)
	var n: Vector3 = one.at.basis.z
	var x: Vector3 = one.at.basis.x
	var lands := Lands.new()
	root.add_child(lands)
	check(ruins.bay_at(spot + n * 0.2) == Vector3i(i, 1, 0) and ruins.bay_at(spot + n * 3.0).x == -1 and ruins.bay_at(spot + Vector3.UP * house.high) == Vector3i(i, 1, 1), name + "which stretch: %s" % ruins.bay_at(spot + n * 0.2))
	near(ray(spot + n * 4.0, spot - n * 4.0).get("position", Vector3.INF).distance_to(spot), 0.0, 0.05, name + "a whole wall stops a bullet")
	check(not ground.opens(ground_at(ground, spot + n * 1.0), ground_at(ground, spot + n * 1.0) - n * 2.0, 0.2, 0.3), name + "somebody walks through a whole wall")
	# A grenade in the street breaks no house.
	lands.bang(sheet("grenade_frag"), spot + n * 2.0)
	await frames(3)
	check(ruins.bays.is_empty(), name + "a grenade two metres off opens a wall")
	# A rocket does, and only where it hits.
	lands.bang(sheet("launcher_rocket"), spot + n * 0.05, n)
	await frames(90)
	check(ruins.bays.keys() == [Vector3i(i, 1, 0)], name + "a rocket opens %s" % [ruins.bays.keys()])
	var row: Dictionary = ruins.bays.get(Vector3i(i, 1, 0), {})
	if row.is_empty(): return
	check(row.thing.standing() < row.parts - 12 and row.thing.standing() > row.parts * 0.5, name + "%d of %d blocks stand" % [row.thing.standing(), row.parts])
	var through := past(spot + n * 4.0, spot - n * 8.0)
	check(through and (spot - through.position).dot(n) > 0.5, name + "the hole stops a bullet at %s" % [through.get("position")])
	near(ray(spot + n * 4.0 + x * 4.0, spot - n * 4.0 + x * 4.0).get("position", Vector3.INF).distance_to(spot + x * 4.0), 0.0, 0.05, name + "the wall beside it")
	near(ray(spot + n * 4.0 + Vector3.UP * house.high, spot - n * 4.0 + Vector3.UP * house.high).get("position", Vector3.INF).distance_to(spot + Vector3.UP * house.high), 0.0, 0.05, name + "the wall above it")
	# What is drawn is what stops.
	for id in ruins._drawn:
		var drawn := 0.0
		for part in ruins._drawn[id].wall: drawn += area(Carve.faces(part.arrays))
		var stops := 0.0
		for holder in all[1].bodies[id].get_children(): if holder.get_meta("finish") == "wall" and not holder.disabled: stops += area(holder.shape.get_faces())
		near(drawn, stops, 0.05, name + "square metres of wall that are drawn and that stop")
	# The arch: over the hole no block hangs lower than 45 degrees allow.
	var grid: Array = ruins._grid(i, 0)[0]
	for y in grid.size(): for run in ruins._runs(grid[y]):
		var up := y + 1 + int((run.y - run.x) * 0.5 / Ruins.CELL) - 2
		if run.y - run.x > 0.7 and y > 5 and up < grid.size() and up > y: check(ruins._runs(grid[up]).any(func(r): return r.x < (run.x + run.y) * 0.5 and r.y > (run.x + run.y) * 0.5) or (run.y - run.x) * 0.5 - (up - y) * Ruins.CELL < 0.3, name + "a block hangs over %.1f m of nothing" % (run.y - run.x))
	# Down to the floor, and somebody walks in, stands on the floor, and not through the back.
	ruins.open(Vector3i(i, 1, 0)).thing.loosen(func(box: AABB): return absf(box.get_center().x) < 0.8 and box.get_center().y < 2.1)
	ruins._busy[one.house] = 40
	await frames(60)
	# Over it a triangle comes down and no more.
	grid = ruins._grid(i, 0)[0]
	var column := int(one.long / one.many * 1.5 / Ruins.CELL)
	check(grid[11][column] == 0 and grid[12][column] == 0 and grid[15][column] == 1, name + "over the door stands %s" % [grid.map(func(line): return line[column])])
	var at := ground_at(ground, (one.at as Transform3D) * Vector3(one.long / one.many * 1.5, 0, 0.8))
	check(ground.breaches.has(i) and ground.opens(at, at - n * 2.2, 0.2, 0.3), name + "nobody gets in: %s" % [ground.breaches])
	near(ground.floor_height_at(at - n * 2.2), house.foot, 0.02, name + "the floor in there")
	check(not ground.opens(at - n * 2.2, at - n * (row.deep + 3.0), 0.2, 0.3) and not ground.opens(at - n * 2.2, at - n * 2.2 + x * 4.0, 0.2, 0.3), name + "nor stays in the room")
	var stand: Vector3 = spot - n * 1.6
	near(past(stand, stand + Vector3.DOWN * 4.0).get("position", Vector3.INF).y, house.foot, 0.03, name + "the floor that is drawn")
	near(past(stand, stand + Vector3.UP * 4.0).get("position", Vector3.INF).y, house.foot + house.high - Ruins.THICK, 0.03, name + "its ceiling")
	# Along its wall one slides, on any bearing.
	var beside: Vector3 = at - n * 2.2 + x * (row.size.x * 0.5 - 0.21)
	check(ground.slide(beside, (x - n) * 0.2, 0.184, 0.2).distance_to(beside) > 0.1, name + "somebody is stuck on the wall of the room")
	check(not ground.opens(at + x * 4.0, at + x * 4.0 - n * 2.0, 0.2, 0.3), name + "somebody walks through the wall beside it")
	# Walls whose outline runs the other way open where they broke as well, and not at their other end.
	for k in ruins._walls:
		var other_: Dictionary = ruins._walls[k]
		if not other_.turned or other_.many < 3 or k == i: continue
		turned_ += 1
		ruins.open(Vector3i(k, 0, 0)).thing.loosen(func(box: AABB): return box.get_center().y < 2.1 and absf(box.get_center().x) < 0.8)
		ruins._busy[other_.house] = 40
		await frames(20)
		var middle: float = other_.long / other_.many * 0.5
		var door: Vector3 = other_.at * Vector3(middle, 0, 0)
		check(ground.hit(door + other_.at.basis.z * 0.5, door - other_.at.basis.z * 0.5, 0.2) < 0, name + "a turned wall opens elsewhere: %s" % [ground.breaches.get(k)])
		break
	# The section goes and comes again, and is still open.
	var id: String = it.shown.keys().filter(func(k): return it.box(k).grow(0.5).has_point(spot))[0]
	it._drop(id)
	await frames(2)
	it.fill(spot)
	await frames(3)
	check(not past(spot + n * 4.0, spot - n * 0.4), name + "a section that came back is whole: %s" % [past(spot + n * 4.0, spot - n * 0.4)])
	# Kept and read again, in another one.
	var kept: Dictionary = bytes_to_var(var_to_bytes(ruins.state()))
	var stood: int = row.thing.bits.size() - row.thing.bits.filter(func(b): return b.loose).size()
	lands.queue_free()
	await close(all)
	all = opened(folder)
	await frames(2)
	all[2].restore(kept)
	await frames(40)
	var other: Dictionary = all[2].bays.get(Vector3i(i, 1, 0), {})
	check(other and other.thing.standing() > 20 and other.thing.standing() <= stood and not past(spot + n * 4.0, spot - n * 0.4) and all[0].footing.breaches.has(i), name + "a saved ruin is another one")
	await close(all)


func ground_at(ground, at: Vector3) -> Vector3:
	var y: float = ground.floor_height_at(at)
	return Vector3(at.x, 0.0 if is_nan(y) else y, at.z)


func falling(folder: String) -> void:
	var name := folder.get_file() + ": "
	var all := opened(folder)
	var ruins: Ruins = all[2]
	await frames(3)
	for framed in [true, false]:
		var i := a_wall(ruins, framed, 14.0 if framed else 11.0)
		check(i >= 0, name + "no wall of a house %s" % ("on columns" if framed else "without columns"))
		if i < 0: continue
		var one: Dictionary = ruins._walls[i]
		var wide: float = one.long / one.many
		# Two stretches of the ground floor gone, more than anything bridges, and less than half of the storey.
		for bay in 2:
			ruins.open(Vector3i(i, bay, 0)).thing.loosen(func(_box): return true)
		ruins._busy[one.house] = 60
		await frames(150)
		var above: Dictionary = ruins.bays.get(Vector3i(i, 0, 1), {})
		if framed:
			check(above.is_empty() and not ruins.houses[one.house].fallen, name + "a house on columns loses what is above")
			for bay in one.many: for key in _wall_round(ruins, one.house): ruins.open(key).thing.loosen(func(_box): return true)
			ruins._busy[one.house] = 60
			await frames(60)
			check(not ruins.houses[one.house].fallen, name + "a house on columns falls")
			continue
		check(above and above.falls and above.thing.standing() == 0 and ruins.bays.has(Vector3i(i, 1, ruins.houses[one.house].storeys - 1)) and not ruins.houses[one.house].fallen, name + "nothing falls over %.1f m of nothing" % (wide * 2.0))
		check(not ruins.bays.has(Vector3i(i, 2, 1)), name + "and beside it something does")
		# More than half of the storey: the house.
		var told := []
		ruins.fell.connect(func(house, _at): told.append(house))
		var house: Dictionary = ruins.houses[one.house]
		var over: Vector3 = house.middle + Vector3.UP * (house.top - house.foot + 4.0)
		check(absf(ray(over, house.middle).get("position", Vector3.INF).y - house.top) < 0.3, name + "it has no roof")
		for key in _wall_round(ruins, one.house): if key.y < ruins._walls[key.x].many * 0.7: ruins.open(key).thing.loosen(func(_box): return true)
		ruins._busy[one.house] = 60
		await frames(30)
		check(told == [one.house] and house.fallen, name + "a house stands on nothing")
		await frames(300)
		var hit := ray(over, house.middle + Vector3.DOWN)
		check(hit and hit.position.y < house.foot + (house.top - house.foot) * 0.55, name + "it is still %.1f m high" % (hit.get("position", Vector3.UP * 99).y - house.foot))
		check(ruins.open(Vector3i(i, 2, 1)).is_empty() and not all[0].footing.breaches.has(i) and not all[0].footing.rooms.any(func(q): return q.ruins.x in house.walls), name + "one can still walk in")
		var heavy := ruins.get_children().filter(func(n): return n is RigidBody3D)
		check(heavy.size() > 60 and heavy.size() <= Ruins.PIECES * 1.4, name + "%d pieces" % heavy.size())
		for body in heavy: check(body.position.is_finite() and body.position.y > house.foot - 3.0 and body.position.distance_to(house.middle) < 80.0, name + "a piece flew to %s" % body.position)
		# What is pressed through the ground goes.
		var lost: Node3D = heavy[0]
		lost.position.y = -40.0
		await frames(12)
		check(not is_instance_valid(lost), name + "a piece falls for ever")
		# Whoever was in there gets out.
		var in_it: Vector3 = one.at * Vector3(2.0, 0.1, -2.0)
		var out_of_it: Vector3 = all[0].footing.standing(in_it)
		check(ruins.inside(in_it) == one.house and out_of_it.is_finite() and ruins.inside(out_of_it) == -1 and ruins.inside(one.at * Vector3(2.0, 0.1, 2.0)) == -1, name + "somebody is buried at %s" % out_of_it)
		ruins.fall(one.house)
		check(told.size() == 1, name + "it falls twice")
		# Read again it is a heap at once.
		var kept := ruins.state()
		await close(all)
		all = opened(folder)
		await frames(2)
		all[2].restore(kept)
		await frames(3)
		hit = ray(over, house.middle + Vector3.DOWN)
		check(all[2].houses[one.house].fallen and hit and hit.position.y < house.foot + (house.top - house.foot) * 0.4 and hit.position.y > house.foot, name + "a saved heap: %s" % [hit.get("position")])
	await close(all)


func _wall_round(ruins: Ruins, house: int) -> Array:
	var out := []
	for i in ruins.houses[house].walls: if ruins._walls.has(i): for bay in ruins._walls[i].many: out.append(Vector3i(i, bay, 0))
	return out


# The player's car through a wall, and not through one of concrete, nor slowly.
func driving(folder: String) -> void:
	var name := folder.get_file() + ": "
	for case in [["brick", 14.0], ["brick", 5.0], ["concrete", 14.0]]:
		var all := opened(folder)
		var ruins: Ruins = all[2]
		ruins.matter = case[0]
		var ride := Ride.new()
		root.add_child(ride)
		check(ride.setup(all[0], {"own": OWN, "cars": 0, "with": {"probe": false}}), name + "nobody drives")
		var wrecks := Wrecks.new()
		root.add_child(wrecks)
		ruins.join(ride)
		wrecks.join(ride)
		await frames(2)
		var ground: Object = all[0].footing
		var driver := ride.driver
		var start := Transform3D()
		var wall := -1
		for i in ruins._walls:
			var one: Dictionary = ruins._walls[i]
			var at: Transform3D = (one.at as Transform3D) * Transform3D(Basis(Vector3.UP, 0.0), Vector3(one.long * 0.5, 0, 4.5))
			at.origin.y = 0.0
			if one.long > 9.0 and ground.body_clear(at, driver._half) and wall < 0:
				start = at
				wall = i
		check(wall >= 0, name + "no wall to drive at")
		ride.enter()
		driver.place(start.origin, start.basis.get_euler().y)
		driver.drive.speed = case[1]
		var said := []
		driver.crashed.connect(func(what): said.append(what))
		var deepest := INF
		var after := 0.0
		for i in 120:
			ride.step(1.0 / 60.0, Vector2.ZERO)
			wrecks.sync(ride)
			if said and after == 0.0: after = driver.speed()
			deepest = minf(deepest, ((ruins._walls[wall].at as Transform3D).affine_inverse() * driver.pose.origin).z)
			await physics_frame
		check(said.size() >= 1, name + "%s at %.0f: nothing was met" % case)
		var own: Object = wrecks.all.get("own")
		if case == ["brick", 14.0]:
			check(said[0].get("broke", false) and after > 7.0 and after < 12.5, name + "through a wall with %.1f m/s left" % after)
			check(deepest < 0.8 and ruins.bays.size() >= 1, name + "it does not get in: its middle is at %.1f m" % deepest)
			check(own and own.depth[0] < 0.3, name + "a wall that broke: %s" % [own.depth if own else []])
			# And out again, backwards.
			for i in 200:
				ride.step(1.0 / 60.0, Vector2(0, -1))
				if i % 10 == 0: await physics_frame
			check(((ruins._walls[wall].at as Transform3D).affine_inverse() * driver.pose.origin).z > 3.0, name + "it stays in the house")
		else: check(not said[0].has("broke") and ruins.bays.is_empty() and deepest > 2.0, name + "%s at %.0f m/s gives way" % case)
		wrecks.queue_free()
		ride.queue_free()
		await close(all)


# The same with fronts: windows stay where they are, what is behind them is not drawn twice, and nothing is left of a house that fell.
func dressed(folder: String, work: String) -> void:
	var name := folder.get_file() + ", dressed: "
	var all := opened(folder)
	var ruins: Ruins = all[2]
	var fronts := Fronts.new()
	root.add_child(fronts)
	fronts.breaks = true
	check(fronts.setup(JSON.parse_string(FileAccess.get_file_as_string(work.path_join("fronts-styles.json"))), work.path_join(folder.get_file())), name + "no fronts")
	fronts.fill(Vector3.ZERO)
	ruins.fronts = fronts
	await frames(2)
	var key := Vector3i(-1, 0, 0)
	var seen := {}
	for i in ruins._walls: for bay in ruins._walls[i].many:
		var one: Dictionary = fronts.seen.callv(ruins._place(Vector3i(i, bay, 0)))
		check(one.has("colour"), name + "wall %d has no colour" % i)
		if one.has("openings") and key.x < 0:
			key = Vector3i(i, bay, 0)
			seen = one
	check(key.x >= 0, name + "no windows")
	var row := ruins.open(key)
	check(row.thing.skin.albedo_color == seen.colour and row.panes.size() == seen.openings.filter(func(o): return not o.open).size() and fronts._holes.size() == 1 and fronts._solid.get_shader_parameter("anka_front_holes") == 1, name + "it does not look like its front")
	await frames(60)
	check(row.thing.standing() == row.kept.size() and not all[0].footing.breaches.has(key.x), name + "a wall that is only opened loses %d blocks: windows have no lintels" % (row.kept.size() - row.thing.standing()))
	for i in 80: fronts.open(row.at, row.size)
	check(fronts._holes.size() == 64, name + "holes without end")
	var house: int = ruins._walls[key.x].house
	var cells := func() -> int:
		var ring: PackedVector2Array = Geometry2D.offset_polygon(ruins.houses[house].ring, 0.3)[0]
		var out := 0
		for i in range(0, fronts._records.size(), 20): if Geometry2D.is_point_in_polygon(Vector2(fronts._records[i + 3] + fronts._records[i] * fronts._records[i + 16] * 0.5, fronts._records[i + 11] + fronts._records[i + 8] * fronts._records[i + 16] * 0.5), ring) and fronts._records[i + 5] != 0.0: out += 1
		return out
	var before: int = cells.call()
	var others: int = 0
	for i in range(0, fronts._records.size(), 20): others += int(fronts._records[i + 5] != 0.0)
	ruins.fall(house)
	var left: int = 0
	for i in range(0, fronts._records.size(), 20): left += int(fronts._records[i + 5] != 0.0)
	check(before > 4 and cells.call() == 0 and left == others - before and left > 0 and not fronts.shown.is_empty(), name + "%d strips of it, %d after it fell, %d of %d in all" % [before, cells.call(), left, others])
	await frames(5)
	# Without `breaks` the shaders are the old ones.
	var plain := Fronts.new()
	root.add_child(plain)
	plain.setup(JSON.parse_string(FileAccess.get_file_as_string(work.path_join("fronts-styles.json"))), work.path_join(folder.get_file()))
	check(plain._solid.shader.resource_path.ends_with("cell.gdshader") and fronts._solid.shader.code.contains("#define ANKA_HOLES"), name + "whoever breaks nothing pays for it")
	await close(all + [fronts, plain])


# Whether somebody gets from the ground outside a stretch into the room behind it and back.
func gets_in(ruins: Ruins, i: int, bay: int) -> bool:
	var one: Dictionary = ruins._walls[i]
	var ground := ruins.town.footing
	var out := ground_at(ground, (one.at as Transform3D) * Vector3((bay + 0.5) * one.long / one.many, 0, 0.9))
	var in_: Vector3 = (one.at as Transform3D) * Vector3((bay + 0.5) * one.long / one.many, 0, -2.0)
	in_.y = ruins.houses[one.house].foot + ruins._step(i, bay).get("storey", 0) * ruins.houses[one.house].high
	in_.y = ground.floor_height_at(in_)
	return not is_nan(in_.y) and ground.opens(out, in_, 0.18, 0.2) and ground.opens(in_, out, 0.18, 0.2) and ground.room(in_)


func door(ruins: Ruins, i: int, bay: int) -> void:
	ruins.open(Vector3i(i, bay, ruins._step(i, bay).get("storey", 0))).thing.loosen(func(box: AABB): return absf(box.get_center().x) < 0.8 and box.get_center().y < 3.1)
	ruins._busy[ruins._walls[i].house] = 40


# Holes on both sides of a corner, a whole yard, and a car between two stretches.
func corners(folder: String) -> void:
	var name := folder.get_file() + ": "
	var all := opened(folder)
	var ruins: Ruins = all[2]
	await frames(3)
	var tried := 0
	for house in ruins.houses.size():
		for i in ruins.houses[house].walls: for j in ruins.houses[house].walls:
			if i == j or tried > 5 or not ruins._walls.has(i) or not ruins._walls.has(j) or ruins._walls[i].many < 2 or ruins._walls[j].many < 2: continue
			var a: Transform3D = ruins._walls[i].at
			var b: Transform3D = ruins._walls[j].at
			# The right end of one is the left end of the other.
			if (a * Vector3(ruins._walls[i].long, 0, 0)).distance_to(b.origin) > 0.05 or absf(a.basis.x.dot(b.basis.x)) > 0.3: continue
			var last: int = ruins._walls[i].many - 1
			if ruins._step(i, last).is_empty() or ruins._step(j, 0).is_empty() or ruins._shut(Vector3i(i, last, 0)) or ruins._shut(Vector3i(j, 0, 0)): continue
			tried += 1
			door(ruins, i, last)
			await frames(20)
			check(gets_in(ruins, i, last), name + "nobody gets in at the corner of %d" % i)
			door(ruins, j, 0)
			await frames(20)
			check(gets_in(ruins, i, last) and gets_in(ruins, j, 0), name + "a second hole shuts the corner of %d and %d" % [i, j])
			for key in [Vector3i(i, last, 0), Vector3i(j, 0, 0)]:
				var row: Dictionary = ruins.bays[key]
				var hit := past(row.at * Vector3(0, 1.0, 2.0), row.at * Vector3(0, 1.0, -1.5))
				check(hit.is_empty(), name + "the room next door stands in the hole %s: %s" % [key, hit])
	check(tried > 0, name + "no corner was tried")
	# Two stretches side by side are one room.
	var pairs := 0
	for i in ruins._walls:
		var one: Dictionary = ruins._walls[i]
		if one.many < 4 or pairs > 2 or range(4).any(func(bay): return ruins.bays.has(Vector3i(i, bay, 0)) or ruins._shut(Vector3i(i, bay, 0)) or ruins._step(i, bay).is_empty()): continue
		for bay in [1, 2]: door(ruins, i, bay)
		if [1, 2].any(func(bay): return ruins.bays[Vector3i(i, bay, 0)].deep < 3.0): continue
		pairs += 1
		await frames(20)
		var p: Array = [1, 2].map(func(bay): return ground_at(all[0].footing, one.at * Vector3((bay + 0.5) * one.long / one.many, 0, -1.5)))
		check(all[0].footing.opens(p[0], p[1], 0.18, 0.2) and past(p[0] + Vector3.UP, p[1] + Vector3.UP).is_empty(), name + "a wall between two stretches of %d" % i)
	check(pairs > 0, name + "no two stretches were tried")
	var yards := ruins.houses.filter(func(house): return not house.yards.is_empty())
	check(yards.size() == 1 and ruins.houses.size() == (9 if folder.ends_with("close") else 5), name + "%d houses, %d with yards" % [ruins.houses.size(), yards.size()])
	for house in yards:
		var middle := Vector2.ZERO
		for p in house.yards[0]: middle += p / house.yards[0].size()
		check(ruins.inside(Vector3(house.yards[0][0].x, house.foot, house.yards[0][0].y).lerp(Vector3(middle.x, house.foot, middle.y), 0.1)) == -1 and ruins.inside(Vector3(house.ring[0].x, house.foot + 1.0, house.ring[0].y).lerp(Vector3(middle.x, house.foot + 1.0, middle.y), 0.1)) >= 0, name + "whoever stands in the yard is in the house")
	await close(all)
	for off in [0.0, 1.0, 1.5, 2.0]:
		var there: Array = await driven(folder, 14.0, off)
		check(there[3] < 0.8, name + "%.1f m beside the middle of a stretch a car stays out, at %.1f m" % [off, there[3]])
		await close(there[0])


# The player's car straight at a wall: [everything, its Ride, the wall, how far in, what was said].
func driven(folder: String, speed: float, off: float) -> Array:
	var all := opened(folder)
	var ruins: Ruins = all[2]
	var ride := Ride.new()
	root.add_child(ride)
	ride.setup(all[0], {"own": OWN, "cars": 0, "with": {"probe": false}})
	ruins.join(ride)
	await frames(2)
	var wall := -1
	var start := Transform3D()
	for i in ruins._walls:
		var one: Dictionary = ruins._walls[i]
		var at: Transform3D = one.at * Transform3D(Basis(), Vector3((1.5 * one.long / one.many) + off, 0, 4.5))
		at.origin.y = 0.0
		if wall < 0 and one.many > 3 and ruins._step(i, 1) and not ruins._shut(Vector3i(i, 1, 0)) and all[0].footing.body_clear(at, ride.driver._half):
			wall = i
			start = at
	ride.enter()
	ride.driver.place(start.origin, start.basis.get_euler().y)
	ride.driver.drive.speed = speed
	var deepest := INF
	for i in 100:
		ride.step(1.0 / 60.0, Vector2.ZERO)
		deepest = minf(deepest, ((ruins._walls[wall].at as Transform3D).affine_inverse() * ride.driver.pose.origin).z)
		await physics_frame
	return [all + [ride], ride, wall, deepest]


# A game saved with the car in the house: it gets out all the same.
func saved(folder: String) -> void:
	var name := folder.get_file() + ": "
	var there: Array = await driven(folder, 14.0, 0.0)
	var kept: Dictionary = bytes_to_var(var_to_bytes(there[0][2].state()))
	var at: Transform3D = there[1].driver.pose
	await close(there[0])
	var all := opened(folder)
	await frames(2)
	all[2].restore(kept)
	var ride := Ride.new()
	root.add_child(ride)
	ride.setup(all[0], {"own": OWN, "cars": 0, "with": {"probe": false}})
	await frames(40)
	ride.enter()
	ride.driver.place(at.origin, at.basis.get_euler().y)
	for i in 200: ride.step(1.0 / 60.0, Vector2(0, -1))
	check(ride.driver.pose.origin.distance_to(at.origin) > 4.0, name + "a car in a saved house is stuck after %.1f m" % ride.driver.pose.origin.distance_to(at.origin))
	await close(all + [ride])


# All houses, one after another. Whoever leans on one that fell stands, and its bare wall can be broken from then on.
func one_by_one(folder: String) -> void:
	var name := folder.get_file() + ": "
	var all := opened(folder)
	var ruins: Ruins = all[2]
	await frames(3)
	var leaning := 0
	# Over a corner of each, for its middle may lie in a yard.
	var over := func(house: Dictionary) -> Dictionary:
		var p: Vector3 = Vector3(house.ring[0].x, 0, house.ring[0].y).lerp(Vector3(house.middle.x, 0, house.middle.z), 0.12)
		return past(Vector3(p.x, house.top + 9.0, p.z), Vector3(p.x, house.foot, p.z))
	var roofs := ruins.houses.map(func(house): return over.call(house).get("position", Vector3.INF).y)
	for number in ruins.houses.size():
		for i in ruins.houses[number].walls:
			if ruins._walls.has(i) and ruins._step(i, 0) and not ruins._shut(Vector3i(i, 0, ruins._step(i, 0).storey)): door(ruins, i, 0)
		await frames(14)
		var against := []
		for i in ruins._walls: for bay in ruins._walls[i].many:
			if ruins.houses[ruins._walls[i].house].fallen or ruins._walls[i].house == number: continue
			var key := Vector3i(i, bay, 0)
			var place := ruins._place(key)
			if ruins.inside(place[0] * Vector3(0, 1.0, 0.5)) != number: continue
			against.append(key)
			leaning += 1
			check(ruins.open(key).is_empty(), name + "the wall between two houses opens")
		ruins.fall(number)
		await frames(3)
		for k in ruins.houses.size():
			if ruins.houses[k].fallen: continue
			for i in ruins.houses[k].walls:
				if not ruins._walls.has(i): continue
				# High up, over all doors, and past whatever stands before it.
				var place := ruins._place(Vector3i(i, 0, ruins.houses[k].storeys - 1))
				var hit := past(place[0] * Vector3(0, 1.0, 0.1), place[0] * Vector3(0, 1.0, -0.5))
				check(hit and absf((place[0].affine_inverse() * hit.position).z) < 0.05, name + "%d fell, and wall %d of %d is gone" % [number, i, k])
			near(over.call(ruins.houses[k]).get("position", Vector3.INF).y, roofs[k], 0.01, name + "%d fell, and the roof of %d" % [number, k])
		for key in against:
			var place := ruins._place(key)
			var hit := past(place[0] * Vector3(0, 1.0, 1.0), place[0] * Vector3(0, 1.0, -1.0))
			check(hit and absf((place[0].affine_inverse() * hit.position).z) < 0.05, name + "the neighbour of %d lost its wall: %s" % [number, hit.get("position")])
			check(not ruins._shut(key), name + "a bare wall cannot be broken")
			var drawn := 0.0
			for id in ruins._drawn: for part in ruins._drawn[id].get("wall", []): drawn += area(Carve.faces(part.arrays)) - area(Carve.faces(Carve.out(part.arrays, place[0], place[1], 0.05, true)))
			near(drawn, place[1].x * place[1].y, 0.3, name + "square metres of it that are drawn")
	if folder.ends_with("close"):
		check(leaning > 2, name + "no house leans on another")
	check(all[0].footing.rooms.is_empty() and all[0].footing._rooms_in.is_empty(), name + "rooms are left of houses that are gone")
	for body in ruins.get_children(): check(not body is RigidBody3D or body.position.is_finite(), name + "a piece is nowhere")
	check(all[1].bodies.size() > 0, name + "nothing is solid")
	# At rest all pieces of a house are one thing.
	await frames(1000)
	var loose := ruins.get_children().filter(func(n): return n is RigidBody3D).size()
	check(loose == 0 and ruins.houses.all(func(house): return not house.has("pieces")), name + "%d pieces lie about one by one" % loose)
	await close(all)


# On a slope: nobody drops into a house or is shut in, and what is open can be walked, down over the rubble as well.
func steps(folder: String) -> void:
	var name := folder.get_file() + ": "
	var all := opened(folder)
	var ruins: Ruins = all[2]
	var ground: Object = all[0].footing
	await frames(3)
	var tried := 0
	var steep := 0
	var shut := 0
	for i in ruins._walls:
		var one: Dictionary = ruins._walls[i]
		var step := ruins._step(i, 0)
		var before: Vector3 = (one.at as Transform3D) * Vector3(one.long / one.many * 0.5, 0, 0.4)
		var was: float = ground.floor_height_at(ground_at(ground, before))
		if ruins._shut(Vector3i(i, 0, 0)): continue
		if step.is_empty():
			shut += 1
			ruins.open(Vector3i(i, 0, 0)).thing.loosen(func(_box): return true)
			ruins._busy[one.house] = 40
		else: door(ruins, i, 0)
		await frames(14)
		var now: float = ground.floor_height_at(Vector3(before.x, was, before.z))
		check(is_nan(was) or absf(now - was) < 0.15, name + "before wall %d the ground went from %.2f to %.2f" % [i, was, now])
		if step.is_empty(): check(not ground.breaches.has(i), name + "one falls into the cellar at %d" % i)
		else:
			tried += 1
			steep += int(maxf(step.rise.x, step.rise.y) > 0.3)
			check(gets_in(ruins, i, 0), name + "nobody gets in at %d, %s" % [i, step])
	# No room sticks out into a street, however deep it is.
	var one: Dictionary = ruins._walls[a_wall(ruins, false)]
	var beyond: Vector3 = ground_at(ground, one.at * Vector3(one.long * 0.5, 0, -1.0))
	for away in range(2, 60):
		beyond = one.at * Vector3(one.long * 0.5, 0, -away)
		if ground.kind(beyond.x, beyond.z) in [ground.FLUSH, ground.RAISED] and ruins.inside(beyond + Vector3.UP) < 0: break
	var was_: float = ground.floor_height_at(beyond)
	ground.add_room({"at": one.at.translated_local(Vector3(one.long * 0.5, 7.0, 0)), "half": 3.0, "deep": 70.0, "rise": Vector2.ZERO})
	check(is_finite(was_) and ground.floor_height_at(beyond) == was_, name + "a room reaches into the street at %s" % beyond)
	check(tried > 5 and (steep > 1 and shut > 0 if folder.ends_with("left") else steep + shut == 0), name + "%d ways, %d of them steep, %d shut" % [tried, steep, shut])
	await close(all)


# Fronts of houses that fall one after another: each takes its own strips along and nobody else's.
func undressed(folder: String, work: String) -> void:
	var name := folder.get_file() + ", undressed: "
	var all := opened(folder)
	var ruins: Ruins = all[2]
	var fronts := Fronts.new()
	root.add_child(fronts)
	fronts.breaks = true
	check(fronts.setup(JSON.parse_string(FileAccess.get_file_as_string(work.path_join("fronts-styles.json"))), work.path_join(folder.get_file())), name + "no fronts")
	fronts.fill(Vector3.ZERO)
	ruins.fronts = fronts
	await frames(2)
	# Whose each is, by a place behind it, or by the middle of what stands on a roof.
	var whose := []
	var count := []
	count.resize(ruins.houses.size())
	count.fill(0)
	for i in range(0, fronts._records.size(), 20):
		var r := fronts._records.slice(i, i + 20)
		var from := Vector2(r[3], r[11])
		var along := Vector2(r[0], r[8]) * r[16]
		var out := Vector2(r[2], r[10]).normalized()
		var body: bool = Fronts.Cells.said(fronts._styles.kinds[fronts.index.kinds[int(r[12])]], "body") > 0.0
		var of := -1
		for k in ruins.houses.size():
			# What hangs over a yard belongs to the house round it, unless one in the yard is below.
			if body and of >= 0 and ruins.houses[k].box.size.x > ruins.houses[of].box.size.x: continue
			if [0.1, 0.5, 0.9].filter(func(share): return (Geometry2D.is_point_in_polygon(from + along * share + out * r[18] * 0.5, ruins.houses[k].ring) if body else Ruins._in(ruins.houses[k], from + along * share + out * -0.3))).size() > 1: of = k
		check(of >= 0, name + "strip %d is nobody's" % (i / 20))
		whose.append(of)
		count[of] += 1
	check(count.min() > 3, name + "strips of each house: %s" % [count])
	for number in ruins.houses.size():
		ruins.fall(number)
		var wrong := 0
		for i in whose.size(): wrong += int((fronts._records[i * 20 + 5] == 0.0) != bool(ruins.houses[whose[i]].fallen))
		check(wrong == 0, name + "with house %d %d strips went that should not, or stayed" % [number, wrong])
		await frames(1)
	await close(all + [fronts])


# A house on a hill with a storey below the street. Somebody is in the one above when two stretches of the lower one go.
func cellar(folder: String) -> void:
	var name := folder.get_file() + ": "
	var all := opened(folder)
	var ruins: Ruins = all[2]
	var ground: Object = all[0].footing
	ruins.framed = func(_house, _storeys): return false
	await frames(2)
	var i := a_wall(ruins, false)
	var house: Dictionary = ruins.houses[ruins._walls[i].house]
	var down: Vector3 = Vector3.UP * house.high
	house.foot -= house.high
	house.storeys += 1
	house.middle -= down
	house.box = AABB(house.box.position - down, house.box.size + down)
	for k in house.walls: if ruins._walls.has(k): ruins._walls[k].at.origin -= down
	check(ruins._step(i, 1).get("storey", -1) == 1, name + "the street leads into %s" % [ruins._step(i, 1)])
	door(ruins, i, 1)
	await frames(30)
	check(gets_in(ruins, i, 1), name + "nobody gets in over a cellar")
	for bay in 2: ruins.open(Vector3i(i, bay, 0)).thing.loosen(func(_box): return true)
	ruins._busy[ruins._walls[i].house] = 60
	await frames(150)
	check(ruins.bays[Vector3i(i, 1, 1)].falls and not house.fallen and gets_in(ruins, i, 1), name + "somebody is shut in when the cellar goes")
	check(ruins.bays[Vector3i(i, 0, 1)].falls and not gets_in(ruins, i, 0), name + "one stands where the floor went")
	await close(all)
