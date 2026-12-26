extends SceneTree
## Two invented roads that tests/road.py has cut into stretches, driven over the end of one into the next: godot --script tests/anka_onward.gd -- FOLDER ROAD
## What must hold: nothing in the world moves against anything else, both sides know one road, one ground and one lot of plants, and what is far behind is let go.

const Road := preload("res://addons/anka_world/onward/road.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const DT := 1.0 / 60

var failed := 0
var road: Road


## Four scans that need no pictures from the net.
class Scans:
	extends RefCounted
	var rows := {}
	func surface(name: String) -> StandardMaterial3D:
		rows[name] = {"metres": [2.0, 2.0]}
		var mat := StandardMaterial3D.new()
		var image := Image.create(4, 4, false, Image.FORMAT_RGB8)
		image.fill(Color(0.4, 0.35, 0.3))
		mat.albedo_texture = ImageTexture.create_from_image(image)
		mat.normal_texture = mat.albedo_texture
		return mat


func expect(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error(what)


func _init() -> void: run.call_deferred()


func read(path: String) -> Variant: return JSON.parse_string(FileAccess.get_file_as_string(path))


func on_map(at: Vector3) -> Vector3: return at + Vector3(road.origin.x, 0, road.origin.y)


func in_world(on_map_: Array, y := 0.0) -> Vector3: return Vector3(on_map_[0] - road.origin.x, y, on_map_[1] - road.origin.y)


# In the lane there that leads this way.
func stand(ride: Ride, at: Vector3, way: Vector3) -> void:
	var net = road.here.net
	for id in net.lanes.size():
		var on = net.project(id, at)
		if net.is_turn(id) or on.away > 6.0 or net.way(id, on.s).dot(way) < 0.5: continue
		ride.set_down(Transform3D(Basis.looking_at(net.way(id, on.s)), net.point(id, on.s)))
		return
	expect(false, "No lane leads that way")


func run() -> void:
	var work: String = OS.get_cmdline_user_args()[0]
	if OS.get_cmdline_user_args()[1] == "broken":
		# This one prints errors, as it should.
		ending(work.path_join(OS.get_cmdline_user_args()[2]))
		if failed == 0: print("ANKA ROAD ENDS OK")
		quit(1 if failed else 0)
		return
	for name in OS.get_cmdline_user_args().slice(1): soon(work.path_join(name))
	await ranges(work.path_join("road_south"))
	for name in OS.get_cmdline_user_args().slice(1): await over(work.path_join(name), work.path_join("planting/plants"))
	if failed == 0: print("ANKA ONWARD OK")
	quit(1 if failed else 0)


# The streets of one stretch in squares of many sections: its own part of the ground and no more, packed files read, and as many triangles of each finish.
func joined(from: String, own: Rect2, at: Vector3) -> void:
	var counts := []
	var nodes := []
	for block in [0.0, 256.0]:
		var town := Town.new()
		town.own = own
		town.block = block
		town.reach = 5000.0
		town.position = at
		root.add_child(town)
		expect(town.open(from), "No town in " + from)
		town.fill(at)
		expect(town.complete(at), "Not all of it is there")
		var by := {}
		var many := 0
		for node: MeshInstance3D in town.find_children("*", "MeshInstance3D", true, false):
			# Draws, one for each finish of a mesh.
			many += node.mesh.get_surface_count()
			for k in node.mesh.get_surface_count():
				var finish: String = String(node.name) if block > 0.0 else node.mesh.surface_get_material(k).resource_name
				by[finish] = by.get(finish, 0) + node.mesh.surface_get_array_index_len(k) / 3
		counts.append(by)
		nodes.append(many)
		var all: int = town.plan.sections.size()
		var mine: int = town.plan.sections.filter(func(row): return own.has_point(Vector2(row.at[0], row.at[1]))).size()
		expect(mine < all and (town._rows.size() == mine if block == 0.0 else town._rows.values().reduce(func(sum, row): return sum + row.of.size(), 0) == mine), "%d of %d sections, where %d are its own" % [town._rows.size(), all, mine])
		town.free()
	expect(counts[0] == counts[1] and counts[0].get("road", 0) > 0, "In squares it has %s in place of %s" % [counts[1], counts[0]])
	expect(nodes[1] < nodes[0], "%d draws in place of %d" % [nodes[1], nodes[0]])


# A stretch that cannot be read: nobody gets into it, and the road ends before it with ground under it.
func ending(folder: String) -> void:
	var known: Dictionary = read(folder.path_join("known.json"))
	road = Road.new()
	road.look = {"scans": Scans.new(), "ground": {"plants": "a", "soil": "b", "rock": "c", "cliff": "d"}}
	root.add_child(road)
	road.open(folder.path_join("road.json"), folder.path_join("broken"))
	road.fetch = 100.0
	var gate := in_world(known.gate)
	var on := Vector3(0, 0, 1) if known.side == 3 else Vector3(1, 0, 0)
	expect(road.start("one", gate - on * 300.0), "The first is whole")
	var one = road.here
	expect(not road.start("two", Vector3.ZERO) and road.here == one and road.origin == Vector2i.ZERO and one.position == Vector3.ZERO, "What cannot be read has moved the world")
	road.light(Vector3(3, 2, 1), Vector3.UP, 0.5)
	expect(not one.box().has_point(Vector2(gate.x, gate.z) + Vector2(on.x, on.z) * 300.0), "It ends at the line at first")
	road.fill(gate)
	expect(one.houses != null and one.houses.index.sections.any(func(row): return row.low[2] > gate.z if known.side == 3 else row.low[0] > gate.x), "The houses beyond the line are gone with the road")
	expect(one.houses.materials()[0].get_shader_parameter("anka_front_outside") == Vector3(3, 2, 1), "Whoever is built again forgets the sun")
	expect(road.list.size() == 1 and one.box().has_point(Vector2(gate.x, gate.z) + Vector2(on.x, on.z) * 600.0) and one.complete(gate), "The road does not end where it does")
	if known.side == 3: expect(road.falls().size() == 4 and one.falls.all(func(f): return f.visible), "%d falls are left where the road ends, of 4" % road.falls().size())
	var to := road.onward()
	expect(to.is_finite() and one.box().has_point(Vector2(to.x, to.z)) and not road.cross(gate + on * 100.0), "One is sent off the end of the world")
	# Houses that cannot be read a second time give way to the plain ones of the town.
	one.folder = folder.path_join("nowhere")
	one.end_at(int(known.side))
	expect(one.houses == null and one.town.without.is_empty(), "Neither the houses nor those of the town are there")
	road.free()
	# Hills that cannot be read: the next nearest have to do, and later on others still come.
	road = _with_hills(folder, "broken_far")
	expect(road.start("one", Vector3.ZERO) and road.hills != null and road.hills.position != Vector3.ZERO, "One bad sheet, and there are no hills")
	road.free()
	# So do those whose frame is none, or that lack one.
	var whole: Dictionary = read(folder.path_join("far.json"))
	DirAccess.copy_absolute(folder.path_join("far.webp"), folder.path_join("odd_far.webp"))
	for frame in [[], [0, 0, 0, 100], [0, 0, "wide", 100], null, {}]:
		var odd := whole.duplicate()
		odd.frame = frame
		if frame == null: odd.erase("frame")
		FileAccess.open(folder.path_join("odd_far.json"), FileAccess.WRITE).store_string(JSON.stringify(odd))
		road = _with_hills(folder, "odd_far")
		expect(road.start("one", Vector3.ZERO) and road.hills != null and road._all_hills.size() == 1, "Hills lie in a frame that is none: %s" % [frame])
		road.free()
	for less in ["columns", "file", "cell", "first"]:
		var odd := whole.duplicate()
		odd.erase(less)
		FileAccess.open(folder.path_join("odd_far.json"), FileAccess.WRITE).store_string(JSON.stringify(odd))
		road = _with_hills(folder, "odd_far")
		expect(road.start("one", Vector3.ZERO) and road.hills != null and road._all_hills.size() == 1, "Hills without their %s" % less)
		road.free()
	road = _with_hills(folder, "broken_far")
	road._all_hills = road._all_hills.slice(0, 1)
	expect(road.start("one", Vector3.ZERO) and road.hills == null, "Hills out of nothing")
	road._all_hills = [{"file": folder.path_join("far"), "at": [0, 0]}]
	for i in 600:
		road.follow(DT, Vector3.ZERO)
		if road.hills: break
		OS.delay_msec(1)
	expect(road.hills != null and road.hills.visible, "They never come back")
	road.free()


# Whoever does not want to wait for the stretch after this one begins without it. It comes by itself, and not before it is whole.
func soon(folder: String) -> void:
	var known: Dictionary = read(folder.path_join("known.json"))
	road = Road.new()
	road.look = {"scans": Scans.new(), "ground": {"plants": "a", "soil": "b", "rock": "c", "cliff": "d"}, "hills": [{"file": folder.path_join("far"), "at": [0, 0]}]}
	root.add_child(road)
	road.open(folder.path_join("road.json"), folder.path_join("stretches"))
	road.fetch = 500.0
	var gate := in_world(known.gate)
	var at := gate + (Vector3(0, 0, -300) if known.side == 3 else Vector3(-300, 0, 0))
	expect(road.start("one", at, 100.0) and road.stretches.size() == 1 and road.here.complete(at) and road.hills.complete(), "It waits for the next stretch, or is not whole itself")
	var until := Time.get_ticks_msec() + 20000
	while Time.get_ticks_msec() < until and not (road.stretches.has("two") and road.stretches.two.visible):
		road.follow(1 / 60.0, at)
		if road.stretches.has("two"): expect(not road.stretches.two.visible or road.stretches.two.complete(at), "The next stretch is seen before it is whole")
		OS.delay_msec(2)
	expect(road.stretches.has("two") and road.stretches.two.visible, "The next stretch does not come")
	road.free()
	road = Road.new()
	road.look = {"scans": Scans.new(), "ground": {"plants": "a", "soil": "b", "rock": "c", "cliff": "d"}}
	root.add_child(road)
	road.open(folder.path_join("road.json"), folder.path_join("stretches"))
	road.fetch = 500.0
	expect(road.start("one", at, 400.0) and road.stretches.size() == 2 and road.stretches.two.visible, "What is near is not there from the start")
	road.free()


# Hills end somewhere. The next ones come while one goes on, and until they are whole the old ones stay. A sheet that cannot be read is left out.
func ranges(folder: String) -> void:
	road = Road.new()
	road.look = {"scans": Scans.new(), "ground": {"plants": "a", "soil": "b", "rock": "c", "cliff": "d"}, "hills": [{"file": folder.path_join("far"), "at": [0, 0]}]}
	root.add_child(road)
	road.open(folder.path_join("road.json"), folder.path_join("stretches"))
	road.hold = 50.0
	expect(road.start("one", Vector3.ZERO) and road.hills.complete(), "It does not start")
	var first = road.hills
	var middle := Vector3(road.row("two").at[0], 0, road.row("two").at[1])
	var frames := 0
	var hidden := 0
	while road.hills == first and frames < 3000:
		road.follow(DT, middle)
		if road._hills_new:
			hidden += 1
			expect(first.visible and not road._hills_new.visible, "Two sheets of hills in one place, or none")
		frames += 1
		await process_frame
	expect(road.hills != first and hidden > 0 and road.hills.visible and road.hills.complete(), "The next hills do not come")
	expect(road.hills.position == middle and road.hills.material.get_shader_parameter("gives") == 2 and road.hills.material.get_shader_parameter("photo_frame").x == middle.x - 1920.0, "They lie elsewhere: %s" % road.hills.position)
	expect(not is_instance_valid(first) or first.is_queued_for_deletion(), "The old hills stay in memory")
	# On the way to the next the world's zero may move.
	road.follow(DT, Vector3.ZERO)
	expect(road._hills_task >= 0, "Nobody fetches the first again")
	expect(road.cross(middle), "Not into the second")
	first = road.hills
	for i in 3000:
		road.follow(DT, -middle)
		if road.hills != first: break
		await process_frame
	expect(road.hills != first and road.hills.position == -middle, "Hills that came while the zero moved lie at %s" % road.hills.position)
	road.free()
	# Whoever turns back, or begins anew, keeps the hills that are there, however far the others have come.
	for go in 4:
		road = _with_hills(folder, "far")
		road.start("one", Vector3.ZERO)
		first = road.hills
		road.follow(DT, middle)
		if go % 2: while road._hills_new == null: road.follow(DT, middle)
		if go < 2: expect(road.start("one", Vector3.ZERO) and road._hills_task < 0, "What nobody wants is read on")
		for i in 60:
			road.follow(DT, Vector3.ZERO)
			OS.delay_msec(1)
		expect(road.hills == first and road._hills_new == null and road.hills.position == Vector3.ZERO, "Hills of elsewhere come after somebody has turned back (%d)" % go)
		road.free()
	# Freed at any moment while another thread reads them.
	for go in 12:
		road = _with_hills(folder, "far")
		road.start("one", Vector3.ZERO)
		road.follow(DT, middle)
		expect(road._hills_task >= 0, "Nobody reads them")
		OS.delay_usec(go * 400)
		road.free()


func _with_hills(folder: String, name: String) -> Node3D:
	var out := Road.new()
	out.look = {"scans": Scans.new(), "ground": {"plants": "a", "soil": "b", "rock": "c", "cliff": "d"}, "hills": [{"file": folder.path_join(name), "at": [0, 0]}]}
	root.add_child(out)
	out.open(folder.path_join("road.json"), folder.path_join("stretches"))
	out.hold = 50.0
	return out


func over(folder: String, plants: String) -> void:
	var known: Dictionary = read(folder.path_join("known.json"))
	var south: bool = known.side == 3
	var kinds := {"folder": plants, "scrub": ["ball"], "trees": ["storeys", "round"]}
	# The other road's look knows nothing of what grows below trees.
	if south: kinds.under = ["row", "ball"]
	road = Road.new()
	road.look = {"scans": Scans.new(), "ground": {"plants": "a", "soil": "b", "rock": "c", "cliff": "d"}, "plants": kinds,
		"hills": [{"file": folder.path_join("far"), "at": [0, 0]}]}
	if known.sea: road.look.sea = {"level": 0.0, "wind": 6.0, "way": [1, 0], "swell": 1.0, "length": 90.0}
	root.add_child(road)
	expect(road.open(folder.path_join("road.json"), folder.path_join("stretches")), "The road does not open")
	expect(road.list.size() == 2 and road.row("three").is_empty(), "A stretch that nobody has made is on the road")
	var seen := []
	road.came.connect(func(one): seen.append(one.id))
	road.left.connect(func(id): seen.append("-" + id))
	road.fetch = 100.0
	var gate := in_world(known.gate)
	var back := Vector3(0, 0, -1) if south else Vector3(-1, 0, 0)
	expect(road.start("one", gate + back * 300.0), "It does not start")
	gate.y = road.height_at(gate.x, gate.z)
	expect(road.here.id == "one" and road.stretches.size() == 1 and seen == ["one"], "It begins with %s" % [seen])
	expect(not road.onward(-1).is_finite() and road.onward().is_finite(), "Before the first stretch there is nothing, and after it something")

	# Nearer to its end the next is fetched while time goes on.
	var frames := 0
	while seen.size() < 2 and frames < 3000:
		road.follow(DT, gate + back * 60.0 + Vector3.UP * 3)
		frames += 1
		var told := road.falls().map(func(row): return row.id)
		expect(told.size() == (0 if not south else 3 if seen.size() < 2 else 4), "%s fall while the next stretch comes" % [told])
		await process_frame
	expect(seen == ["one", "two"] and road.stretches.two.visible, "The next stretch does not come")
	road.fill(gate)
	var one = road.stretches.one
	var two = road.stretches.two
	expect(not one.away(gate + back) and not two.away(gate - back), "Neither has the ground at its end")

	# One road and one ground, whoever is asked. The hills give way to both.
	var last := NAN
	for i in range(-100, 101, 4):
		var at := gate + back * i
		var y := road.height_at(at.x, at.z)
		expect(absf(one.land.height_at(at.x, at.z) - two.land.height_at(at.x - two.position.x, at.z - two.position.z)) < 0.05 and (is_nan(last) or absf(y - last) < 1.5), "A step in the ground at %d" % i)
		last = y
	expect(road.hills.material.get_shader_parameter("gives") == 2, "The hills know %s stretches" % road.hills.material.get_shader_parameter("gives"))
	expect(one.sea == null or two.sea.water.get_shader_parameter("part") != one.sea.water.get_shader_parameter("part"), "Two seas in one place")
	var drawn: Array = (one.bridges + two.bridges).filter(func(bridge): return bridge.visible)
	expect(drawn.size() == 1 and one.bridges.size() + two.bridges.size() >= 1, "%d bridges are drawn where one is" % drawn.size())
	road.follow(DT, gate)
	expect(one.sea == null or one.sea.clock == two.sea.clock, "Waves break off at the line")
	if one.sea:
		for id in ["one", "two"]:
			var here = road.stretches[id]
			var at: Vector4 = here.sea.water.get_shader_parameter("late_frame")
			var row: Dictionary = read(folder.path_join("stretches/%s/swell.json" % id))
			var there: Vector2 = Vector2(row.x + here.position.x, row.z + here.position.z) - Vector2.ONE * row.cell * 0.5
			expect(here.sea.water.get_shader_parameter("bends") == 1.0 and Vector2(at.x, at.y).distance_to(there) < 0.01 and absf(1.0 / at.z - row.columns * row.cell) < 0.1, "The swell bends somewhere else: %s" % at)
	expect(absf(two.town.footing.base(in_world(known.bridge).x - two.position.x, in_world(known.bridge).z - two.position.z) - known.deck) < 0.5, "Nobody can stand on the bridge")

	# Each house once, whichever of the two knows it, and lit as those were told that came first. Where nobody measured any the town draws its own.
	expect((one.houses != null) == south and (two.houses != null) == south, "Houses where none are, or none where some are")
	for at in known.houses if south else []:
		var spot := in_world(at)
		var by := 0
		for stretch in [one, two]:
			by += stretch.houses.index.sections.filter(func(row): return spot.x > row.low[0] + stretch.position.x and spot.x < row.high[0] + stretch.position.x and spot.z > row.low[2] + stretch.position.z and spot.z < row.high[2] + stretch.position.z).size()
		expect(by == 1, "%d stretches draw the house at %s" % [by, at])
	road.light(Vector3(3, 2, 1), Vector3.UP, 0.5)
	for stretch in [one, two] if south else []:
		expect(stretch.houses.materials()[0].get_shader_parameter("anka_front_outside") == Vector3(3, 2, 1), "The houses of %s stay dark" % stretch.id)
		expect(stretch.houses.materials()[0].get_shader_parameter("anka_front_zero") == Vector2(stretch.position.x, stretch.position.z), "The houses of %s are drawn by other dice" % stretch.id)

	# So is each fall, and whoever listens has it where it is.
	var falls: Array = road.falls()
	var ids := falls.map(func(row): return row.id)
	ids.sort()
	expect(ids == (["fall_0", "fall_1", "fall_2", "fall_3"] if south else []), "The falls that are there: %s" % [ids])
	for id in ids: expect([one, two].filter(func(stretch): return stretch.falls.any(func(f): return f.id == id and f.visible)).size() == 1, "%s is drawn twice or not at all" % id)
	for row in falls:
		var foot := Vector3(row.path[-1][0], row.path[-1][1], row.path[-1][2])
		expect([one, two].any(func(stretch): return stretch.falls.any(func(f): return f.visible and f.id == row.id and f.global_position.distance_to(foot) < 0.01)), "A fall is heard where none is")
		expect(Vector2(row.run[0][0], row.run[0][2]).distance_to(Vector2(foot.x, foot.z)) < 0.01, "What runs off is elsewhere than its fall")

	# Each plant once: a box over the line has as many as its two halves, and none stands where it does not belong.
	var box := Rect2(Vector2(gate.x, gate.z) - Vector2.ONE * 150.0, Vector2.ONE * 300.0)
	var whole: PackedFloat32Array = road.grown.trees(box)
	expect(whole.size() / 8 >= 6 and whole.size() / 8 <= 8, "%d trees where 7 are" % (whole.size() / 8))
	for i in range(0, whole.size(), 8): expect(whole[i] == 1.0 and absf(whole[i + 2] - road.height_at(whole[i + 1], whole[i + 3])) < 1.0, "A tree of another kind, or in the air")

	# So does what stands below them, and nowhere else.
	expect((road.under != null) == south, "Something grows below the trees, or nothing does")
	if south:
		var ferns: PackedFloat32Array = road.grown.under(box)
		var halves := 0
		for half in [Rect2(box.position, Vector2(300, gate.z - box.position.y)), Rect2(box.position.x, gate.z, 300, box.end.y - gate.z)]: halves += road.grown.under(half).size()
		expect(ferns.size() / 8 > 40 and halves == ferns.size(), "%d ferns, and %d in both halves" % [ferns.size() / 8, halves / 8])
		for i in range(0, ferns.size(), 8):
			var beside := INF
			for k in range(0, whole.size(), 8): beside = minf(beside, Vector2(ferns[i + 1] - whole[k + 1], ferns[i + 3] - whole[k + 3]).length())
			expect(ferns[i] == 1.0 and absf(ferns[i + 2] - road.height_at(ferns[i + 1], ferns[i + 3])) < 0.1 and (beside < 12.0 or not box.grow(-12).has_point(Vector2(ferns[i + 1], ferns[i + 3]))), "A fern of another kind, in the air or in the open, %.0f m from a tree" % beside)
		# Each stretch knows how its own ground climbs, in its own metres, and the nearest of them how it does on the line and just outside of all.
		for off in [-0.6, -0.005, 0.0, 0.005, 0.6]: ferns.append_array([1.0, gate.x + 30.0, 0.0, gate.z + off, 0.0, 1.0, 1.0, 0.0])
		var climbs: PackedFloat32Array = road.grown.slopes("under", ferns)
		expect(climbs.size() == ferns.size() / 4, "%d slopes for %d ferns" % [climbs.size() / 2, ferns.size() / 8])
		for i in range(0, ferns.size(), 8):
			var half: float = maxf(0.4 * maxf(ferns[i + 5], ferns[i + 6]), 0.25)
			var east: float = (road.height_at(ferns[i + 1] + half, ferns[i + 3]) - road.height_at(ferns[i + 1] - half, ferns[i + 3])) / (2.0 * half)
			var down: float = (road.height_at(ferns[i + 1], ferns[i + 3] + half) - road.height_at(ferns[i + 1], ferns[i + 3] - half)) / (2.0 * half)
			var true_ := Vector2(east, down).limit_length(1.8)
			expect(true_.distance_to(Vector2(climbs[i / 4], climbs[i / 4 + 1])) < 0.1, "A fern lies along other ground: %s, not %s" % [Vector2(climbs[i / 4], climbs[i / 4 + 1]), true_])
		var edge: Rect2 = road.grown.parts[0][2]
		edge.position += road.grown.parts[0][1]
		var out := Vector2(edge.position.x - 1.0, edge.get_center().y)
		expect(road.grown._part(PackedFloat32Array([0, out.x, 0, out.y, 0, 1, 1, 0]), 0) == 0 and road.grown._part(PackedFloat32Array([0, out.x - 40.0, 0, out.y, 0, 1, 1, 0]), 0) == -1, "A bush just outside of all ground lies flat, or one far off does not")
		road.under.fill(gate + Vector3.UP * 2)
		expect(road.under.counts().plants > 0, "Nobody sees them")

	# A car that drives itself over the line. Everything stays where it is on the map, whatever the world's numbers say.
	var ride := Ride.new()
	root.add_child(ride)
	expect(ride.setup(road.here.town, {"own": "res://assets/cars/model_y", "with": {"probe": false}, "net": road.here.net}), "Nobody drives here")
	# From the other side of the road first, whose way leads to a tight turn a kilometre off: nobody creeps all the way there.
	stand(ride, gate + back * 60.0, back)
	ride.enter()
	expect(ride.driver.go(road.onward()), "It knows no way round")
	for i in 600: ride.step(DT)
	expect(ride.driver.speed() > 8.0, "It creeps along at %.1f m/s, as a tight turn is far ahead" % ride.driver.speed())
	ride.driver.release()
	ride.driver.drive.stop()
	stand(ride, gate + back * 60.0, -back)
	ride.driver.go(road.onward())
	expect(ride.driver.driving_itself(), "It knows no way on")
	var moved := []
	road.moved.connect(func(by):
		moved.append(by)
		var there := road.onward()
		ride.carry_over(road.here.town, by, {"net": road.here.net, "to": there if there.is_finite() else ride.car.position}))
	var before := on_map(ride.car.position)
	var most := 0.0
	var rise := 0.0
	var after := 0
	var time := 0.0
	while time < 60.0 and after < 180:
		ride.step(DT)
		var stood := on_map(ride.car.position)
		var stones := on_map(two.position)
		var hills_ := on_map(road.hills.position)
		var trees := road.grown.trees(Rect2(ride.car.position.x - 100, ride.car.position.z - 100, 200, 200))
		if road.cross(ride.car.position):
			var by: Vector3 = moved[-1]
			expect(by == by.round() and int(by.x) % 192 == 0 and int(by.z) % 192 == 0, "The world moves by %s" % by)
			expect(on_map(ride.car.position).distance_to(stood) < 0.002 and on_map(two.position) == stones and on_map(road.hills.position) == hills_, "Something moved when the zero did")
			var now := road.grown.trees(Rect2(ride.car.position.x - 100, ride.car.position.z - 100, 200, 200))
			expect(now.size() == trees.size() and now.size() > 0, "%d trees round the car, and then %d" % [trees.size() / 8, now.size() / 8])
			expect(road.here.id == "two" and two.position == Vector3.ZERO, "It is not in the next stretch")
			expect(road.here.away(ride.car.position) == 0.0 and Vector2(ride.car.position.x, ride.car.position.z).distance_to(Vector2(in_world(known.gate).x, in_world(known.gate).z)) > Road.PAST - 1.0, "It crossed before the line")
			expect(two.land.material.get_shader_parameter("anka_origin") == Vector2(road.origin), "Patterns jump")
		var at := on_map(ride.car.position)
		most = maxf(most, Vector2(at.x - before.x, at.z - before.z).length())
		rise = maxf(rise, absf(at.y - before.y))
		before = at
		if road.here.id == "two": after += 1
		time += DT
	expect(moved.size() == 1 and road.here.id == "two", "It crossed %d times" % moved.size())
	expect(most < 0.6 and rise < 0.05 and ride.driver.driving_itself(), "The car jumps: %.2f m, %.2f m up, or gave up" % [most, rise])
	# Back over the line it takes as long as it did to come, or whoever stands on it goes to and fro.
	expect(not road.cross(in_world(known.gate) + back * 8.0) and road.here.id == "two", "On the line one goes to and fro")
	# It is parked, somebody walks over the line, and the game is saved there. It stands where it stood.
	ride.driver.release()
	ride.driver.drive.stop()
	ride.seated = false
	expect(road.cross(in_world(known.gate) + back * 40.0) and road.here.id == "one", "Not back over the line")
	var stands := ride.car.position
	ride.restore(ride.state(), in_world(known.gate) + back * 40.0, road.clear)
	expect(ride.car.position.distance_to(stands) < 0.1, "A parked car is %.1f m away in a saved game" % ride.car.position.distance_to(stands))
	# So does one that was left where nobody knows the ground now.
	var left := Transform3D(Basis(), Vector3(-9000, 321, 9000))
	ride.restore({"pose": left}, in_world(known.gate) + back * 40.0, road.clear)
	ride.step(DT)
	expect(ride.car.position.distance_to(left.origin) < 0.1 and ride.state().pose.origin.distance_to(left.origin) < 0.1, "A car left far behind sinks to %s" % ride.car.position)
	ride.set_down(Transform3D(Basis(), stands))
	# A game of an older version does not say how high the car stands. The stretch that it stands in does, as soon as it is there.
	expect(road.cross(in_world(known.gate) - back * 40.0), "Not over the line once more")
	var deep := in_world(known.gate) + back * 745.0
	var high: float = one.town.footing.base(deep.x - one.position.x, deep.z - one.position.z)
	expect(road.whose(deep) == one and not road.here.town.footing.knows(deep.x, deep.z), "The first stretch is too short to tell")
	road.stretches.erase("one")
	ride.restore({"pose": Transform3D(Basis(), deep)}, in_world(known.gate) - back * 40.0, road.clear)
	road.stretches.one = one
	ride.step(DT)
	expect(absf(ride.car.position.y - high) < 0.01 and absf(high) > 1.0, "It stands at %.2f and its street is at %.2f" % [ride.car.position.y, high])
	for go in road.moved.get_connections(): road.moved.disconnect(go.callable)
	ride.free()

	joined(two.folder.path_join("town"), two.town.own, two.position)

	# What lies far behind is let go, and comes again.
	var ground_: WeakRef = weakref(one.land.material)
	one = null
	road.drop = 250.0
	road.follow(DT, in_world(known.gate) - back * 300.0)
	expect(not road.stretches.has("one") and seen[-1] == "-one" and road.hills.material.get_shader_parameter("gives") == 1, "What is far behind stays: %s" % [seen])
	expect(road.cross(in_world(known.gate) + back * 40.0) == false, "Into a stretch that is not there")
	await process_frame
	expect(ground_.get_ref() == null, "Its pictures stay in memory")
	# Whoever comes faster than it is read gets there all the same, onto ground that is drawn.
	road.follow(DT, in_world(known.gate))
	expect(road._task >= 0 and road.cross(in_world(known.gate) + back * 40.0) and road.here.id == "one" and road.here.visible and road.here.complete(in_world(known.gate) + back * 40.0), "Somebody stands in a stretch that nobody sees")
	expect(road.cross(in_world(known.gate) - back * 40.0), "And back")
	road.follow(DT, in_world(known.gate) - back * 300.0)
	await process_frame
	# Freed while another thread reads: it waits, and nothing is left behind.
	road.follow(DT, in_world(known.gate))
	expect(road._task >= 0, "Nobody fetches it again")
	road.free()
	await process_frame
	print("PASS %s: over the line in %.0f s, at most %.2f m and %.3f m up a frame, %d frames for a stretch" % [folder.get_file(), time, most, rise, frames])
