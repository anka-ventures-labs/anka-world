extends SceneTree
# The two invented towns of tests/streets.py as a player meets them: godot --script tests/anka_streets.gd -- WORK

const Town := preload("res://addons/anka_world/streets/town.gd")
const Network := preload("res://addons/anka_world/streets/network.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const Contact := preload("res://addons/anka_world/vehicles/contact.gd")
const BIKE := {"length": 1.9, "width": 0.7, "axles": 1.3, "pull": 2.5, "gap": 0.8, "headway": 0.9}

var failed := 0


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	print("FAIL ", what)


func _initialize() -> void:
	var work := OS.get_cmdline_user_args()[0]
	run.call_deferred(work)


func run(work: String) -> void:
	for name in ["town_right", "town_left"]:
		var town := Town.new()
		root.add_child(town)
		check(town.open(work.path_join(name)), name + " opens")
		check(town.credit() == "Nobody, it is invented", "whoever drew the map is named")
		await loading(town)
		ground(town)
		if name == "town_right": walking(town)
		for load in [[12, []], [26, [BIKE.merged({"share": 2.0})]]]: driving(town, name, load[0], load[1])
		manners(town)
		crowded(town, name)
		carried(town, name)
		town.queue_free()
		await process_frame
	joined(work)
	enclosed(work)
	forked()
	bends()
	parked()
	if failed == 0: print("ANKA STREETS OK")
	quit(mini(failed, 1))


# The same town in squares of four sections: as many triangles of every finish, in far fewer meshes.
func joined(work: String) -> void:
	var counts := []
	var meshes := []
	var marks := {}
	var i := 0
	for finish in ["road", "pavement", "kerb", "ground", "line_centre", "line_lane", "line_stop", "zebra", "grass", "path"]:
		marks[finish] = Color8(i + 1, i % 3, 0, 0)
		i += 1
	for whole in [false, true]:
		var town := Town.new()
		root.add_child(town)
		town.reach = 5000.0
		if whole:
			town.block = 128.0
			town.together = {"material": StandardMaterial3D.new(), "marks": marks}
			town.without = ["roof"]
		town.open(work.path_join("town_right"))
		# Begun on another thread beforehand, or not: it comes to the same.
		if whole: town.ahead(Vector3.ZERO)
		town.fill(Vector3.ZERO)
		var by := {}
		var nodes := town.find_children("*", "MeshInstance3D", true, false)
		for node: MeshInstance3D in nodes:
			for k in node.mesh.get_surface_count():
				var arrays := node.mesh.surface_get_arrays(k)
				var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				if not whole:
					var finish: String = node.mesh.surface_get_material(k).resource_name
					by[finish] = by.get(finish, 0) + index.size() / 3
				elif node.name == "level":
					var mark: PackedByteArray = arrays[Mesh.ARRAY_CUSTOM0]
					for t in range(0, index.size(), 3):
						var is_: Color = Color8(mark[index[t] * 4], mark[index[t] * 4 + 1], 0, 0)
						by[marks.find_key(is_)] = by.get(marks.find_key(is_), 0) + 1
					check(node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and node.material_override == town.together.material, "level ground throws no shadow")
				elif node.name == "cast":
					by.shadow = by.get("shadow", 0) + index.size() / 3
					check(node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY, "kerbs do")
				else: by[String(node.name)] = by.get(String(node.name), 0) + index.size() / 3
		counts.append(by)
		meshes.append(nodes.size())
		check(town.complete(Vector3.ZERO), "all of it is there")
		town.reach = 10.0
		town.follow(Vector3(9000, 0, 0))
		check(town.shown.is_empty(), "and gone")
		town.free()
	check(counts[1].get("shadow", 0) == counts[0].kerb and not counts[1].has("roof"), "a kerb's shadow, and no roofs")
	for finish in counts[0]:
		if finish != "roof": check(counts[0][finish] == counts[1].get(finish, 0), "%s: %d triangles, joined %d" % [finish, counts[0][finish], counts[1].get(finish, 0)])
	check(meshes[1] < meshes[0], "%d meshes instead of %d" % [meshes[1], meshes[0]])


# A yard in which one can walk 90 metres is still a yard.
func enclosed(work: String) -> void:
	var town := Town.new()
	town.open(work.path_join("town_yard"))
	var middle := Vector3(52, 0, -52)
	check(town.footing.kind(middle.x, middle.z) in [1, 2], "the middle of the yard is open ground")
	var spot := town.footing.standing(middle)
	check(spot.is_finite() and (spot.x < 10 or spot.x > 95 or spot.z > -20 or spot.z < -82), "and nobody starts in it: %s" % spot)
	town.free()


func loading(town: Town) -> void:
	town.reach = 70.0
	var at := Vector3(80, 0, 0)
	for i in 600:
		town.follow(at)
		if town.complete(at): break
		await process_frame
	check(town.complete(at) and not town.shown.is_empty(), "what is near arrives by itself")
	var few := town.shown.size()
	check(few < town.plan.sections.size(), "and nothing else")
	at.x = -500
	town.follow(at)
	check(town.shown.is_empty(), "what is far goes")
	town.reach = 1000.0
	town.fill(Vector3.ZERO)
	check(town.shown.size() == town.plan.sections.size(), "all of it at once")
	town.materials.road = StandardMaterial3D.new()
	town.close()
	town.open(town.folder)
	town.fill(Vector3.ZERO)
	var mine := 0
	for node in town.shown.values():
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			for i in mesh.mesh.get_surface_count(): mine += int(mesh.get_active_material(i) == town.materials.road)
	check(mine > 3, "a place brings its own asphalt")


# Feet stand on what is drawn.
func ground(town: Town) -> void:
	var faces := PackedVector3Array()
	for node in town.shown.values():
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			for i in mesh.mesh.get_surface_count():
				if mesh.mesh.surface_get_material(i).resource_name in ["wall", "roof", "water"]: continue
				var a := mesh.mesh.surface_get_arrays(i)
				for k in a[Mesh.ARRAY_INDEX]: faces.append(a[Mesh.ARRAY_VERTEX][k])
	var random := RandomNumberGenerator.new()
	random.seed = 5
	var tried := 0
	var off := 0
	for n in 400:
		var p := Vector3(random.randf_range(-100, 100), 0, random.randf_range(-85, 85))
		var y := town.footing.floor_height_at(p)
		if is_nan(y): continue
		tried += 1
		var top := -INF
		for i in range(0, faces.size(), 3):
			if minf(faces[i].x, minf(faces[i + 1].x, faces[i + 2].x)) > p.x or maxf(faces[i].x, maxf(faces[i + 1].x, faces[i + 2].x)) < p.x: continue
			var hit = Geometry3D.ray_intersects_triangle(Vector3(p.x, 100, p.z), Vector3.DOWN, faces[i], faces[i + 1], faces[i + 2])
			if hit == null: hit = Geometry3D.ray_intersects_triangle(Vector3(p.x, -100, p.z), Vector3.UP, faces[i], faces[i + 1], faces[i + 2])
			if hit != null: top = maxf(top, hit.y)
		if absf(top - y) > 0.012: off += 1
	# One in a hundred may lie on the very edge of a kerb.
	check(tried > 250 and off <= 4, "feet and picture agree, %d of %d do not" % [off, tried])


func walking(town: Town) -> void:
	var walker := Walker.new()
	walker.setup(town.footing)
	walker.place(Vector3(-70, 0, 0))
	check(walker.body.y == 0.0, "on the road")
	for i in 60 * 6: walker.step(1 / 60.0, Vector2(0, 1), PI, 1.3)
	check(absf(walker.body.y - 0.13) < 1e-4 and walker.body.z > 7.0, "up the kerb")
	for i in 60 * 6: walker.step(1 / 60.0, Vector2(0, 1), PI, 1.3)
	check(absf(walker.body.z - (10 - walker.radius)) < 0.05, "a house stops a body at %.2f" % walker.body.z)
	var x := walker.body.x
	for i in 60 * 3: walker.step(1 / 60.0, Vector2(0, 1), PI - 0.7, 1.3)
	check(absf(walker.body.x - x) > 1.5 and walker.body.z < 10, "and lets it slide along")
	# A door in the wall, and a room behind it.
	town.footing.gaps = [{"at": Vector3(-75, 0, 10), "width": 1.0}]
	town.footing.floors = [{"min_x": -78.0, "max_x": -72.0, "min_z": 9.8, "max_z": 14.0, "y": 0.2}]
	walker.place(Vector3(-75, 0, 8))
	for i in 60 * 4: walker.step(1 / 60.0, Vector2(0, 1), PI, 1.3)
	check(walker.body.z > 12 and absf(walker.body.y - 0.2) < 1e-4, "through a door into a room")
	walker.place(Vector3(-74.2, 0, 8))
	for i in 60 * 4: walker.step(1 / 60.0, Vector2(0, 1), PI, 1.3)
	check(walker.body.z < 10, "not through the wall beside it")
	town.footing.gaps = []
	town.footing.floors = []
	walker.place(Vector3(-60, 0, -36))
	for i in 60 * 6: walker.step(1 / 60.0, Vector2(0, 1), 0, 1.3)
	check(walker.body.z > -40.2, "nobody walks into a pond")
	check(is_nan(town.footing.floor_height_at(Vector3(900, 0, 0))), "nor off the map")
	# Who starts in a house, in its closed yard or in the pond begins in the street all the same.
	for at in [Vector3(-75, 0, 16), Vector3(30, 0, -40), Vector3(-60, 0, -50)]:
		var spot := town.footing.standing(at)
		walker.place(spot)
		check(spot.is_finite() and not is_nan(town.footing.floor_height_at(spot)) and town.footing.hit(spot, spot, walker.radius) < 0, "a place to stand near %s" % at)
		var most := 0.0
		for i in 8:
			walker.place(spot)
			for k in 60 * 4: walker.step(1 / 60.0, Vector2(0, 1), i * TAU / 8, 1.3)
			most = maxf(most, walker.body.distance_to(spot))
		check(most > 3.0 and town.footing.kind(spot.x, spot.z) in [1, 2] and spot.distance_to(at) < 60.0, "with a way out, %.1f m" % most)


func driving(town: Town, name: String, count: int, more: Array) -> void:
	var net := town.network()
	var said := "%s, %d vehicles: " % [name, count]
	var traffic := Traffic.new()
	traffic.setup(net, 11)
	check(traffic.fill(count, [{}] + more) >= count - 3, said + "room for them")
	var went := {}
	var was := {}
	# Out at one edge and in at another is no leap.
	traffic.turned_up.connect(func(v): was.erase(v.id))
	var touching := 0
	var leaps := 0
	var red := 0
	var lane := {}
	for f in 60 * 150:
		traffic.step(1 / 60.0)
		for v in traffic.vehicles:
			if lane.get(v.id, v.lane) != v.lane and net.is_turn(v.lane) and not traffic.green(v.lane) and v.v > 0.0 and v.s < 0.5:
				# Whoever was let in on green may still be crossing the line.
				red += int(not traffic.green_before(v.lane, Traffic.AMBER))
			lane[v.id] = v.lane
		if f % 6: continue
		var poses := traffic.vehicles.map(func(v): return traffic.pose(v))
		for i in poses.size():
			var v: Dictionary = traffic.vehicles[i]
			if v.away: continue
			if was.has(i):
				var d: float = poses[i].origin.distance_to(was[i])
				if d < 4.0: went[i] = went.get(i, 0.0) + d
				elif d < 40.0: leaps += 1
			was[i] = poses[i].origin
			for j in range(i + 1, poses.size()):
				var o: Dictionary = traffic.vehicles[j]
				if o.away or poses[i].origin.distance_to(poses[j].origin) > 6.0: continue
				var deep: float = Contact.overlap(poses[i], poses[j], Vector2(v.kind.width, v.kind.length) * 0.5, Vector2(o.kind.width, o.kind.length) * 0.5).depth
				# Two riders may brush elbows.
				if deep > (0.05 if v.kind.width + o.kind.width > 1.5 else 0.25): touching += 1
	check(touching == 0, said + "touched %d times" % touching)
	check(leaps == 0, said + "%d leaps" % leaps)
	check(red == 0, said + "%d went at red" % red)
	check(went.size() == traffic.vehicles.size() and went.values().min() > (100.0 if more.is_empty() else 50.0), said + "all of them get on, the least %.0f m" % went.values().min())


# Far more than fit. Somebody always gets on.
# Four minutes with forty-five cars. That not all of them stand at once says little: where cars may drive into a junction that they cannot leave, one or two of them always find a way. So those are counted that have stood for
# half a minute at the end. With that fault there are 8, without it none.
func crowded(town: Town, name: String) -> void:
	var net := town.network()
	var last := []
	for go in 2:
		var traffic := Traffic.new()
		# The same number gives the same traffic, also where some drove before.
		if go == 1:
			traffic.setup(net, 5)
			traffic.fill(9, [{}])
			for i in 77: traffic.step(0.05)
		traffic.setup(net, 11)
		traffic.unseen = func(p): return p.length() > 80.0
		traffic.fill(45, [{}])
		var jam := 0.0
		var worst := 0.0
		for i in 20 * (240 if go == 0 else 20):
			traffic.step(0.05)
			jam = jam + 0.05 if traffic.vehicles.all(func(v): return v.away or v.v < 0.1) else 0.0
			worst = maxf(worst, jam)
			if i == 399: last.append(traffic.vehicles.map(func(v): return [v.lane, v.s, v.v]))
		check(worst < 45.0, name + ": %d cars all stand for %.0f s" % [traffic.vehicles.size(), worst])
		var stuck := traffic.vehicles.filter(func(v): return not v.away and v.get("still", 0.0) > 30.0).size()
		check(stuck <= 4, "%s: %d of %d cars have stood for half a minute" % [name, stuck, traffic.vehicles.size()])
	check(last[0] == last[1], name + ": the same traffic again")


# The same streets with their zero elsewhere, again and again while everybody drives: nobody moves by it, not in a junction either, nobody loses the way that it was let into, and nobody touches.
func carried(town: Town, name: String) -> void:
	var plain: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(town.folder.path_join("network.json")))
	var at := Vector3.ZERO
	var traffic := Traffic.new()
	traffic.setup(town.network(), 3)
	traffic.unseen = func(_p): return false
	traffic.fill(24, [{}, BIKE])
	var most := 0.0
	var turns := 0
	var held := 0
	var lost := 0
	var touching := 0
	for go in 24:
		for i in 97: traffic.step(1 / 60.0)
		var by := Vector3(192.0 * (go % 3 - 1), 0, 192.0 * (go % 5 - 2))
		at += by
		var moved: Dictionary = plain.duplicate(true)
		for lane in moved.lanes:
			for i in range(0, lane.points.size(), 3):
				lane.points[i] += at.x
				lane.points[i + 2] += at.z
		var net := Network.new()
		net.setup(moved)
		var was := traffic.vehicles.map(func(v): return [traffic.pose(v), v.lane, v.holds.duplicate(), v.away])
		traffic.carry_over(net, by)
		for i in was.size():
			var v: Dictionary = traffic.vehicles[i]
			if was[i][3]: continue
			most = maxf(most, traffic.pose(v).origin.distance_to(was[i][0].origin + by))
			turns += int(net.is_turn(was[i][1]))
			held += was[i][2].size()
			lost += int(v.away or not v.loose.is_empty() or v.lane != was[i][1]) + was[i][2].size() - v.holds.size()
	for f in 600:
		traffic.step(1 / 60.0)
		if f % 10: continue
		for i in traffic.vehicles.size():
			for j in i:
				var v: Dictionary = traffic.vehicles[i]
				var o: Dictionary = traffic.vehicles[j]
				if v.away or o.away or minf(v.kind.width, o.kind.width) < 1.0: continue
				touching += int(Contact.overlap(traffic.pose(v), traffic.pose(o), Vector2(v.kind.width, v.kind.length) * 0.5, Vector2(o.kind.width, o.kind.length) * 0.5).depth > 0.05)
	check(turns > 5 and held > 5, name + ": %d in junctions and %d ways given are too few to tell" % [turns, held])
	check(most < 0.05 and lost == 0, name + ": the zero moves and somebody with it, %.2f m, %d lost their lane or way" % [most, lost])
	check(touching == 0, name + ": they touched %d times after it" % touching)


# How fast a bend lets one go, whatever specks a slope or rounding put into the line.
func bends() -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 6
	for radius in [15.0, 60.0, 400.0]:
		for step in [1.0, 3.0]:
			var clean := PackedVector3Array()
			var specks := PackedVector3Array()
			for i in int(clampf(radius * 1.2, 60.0, 200.0) / step):
				var turn: float = i * step / radius
				var p: Vector3 = Vector3(sin(turn), 0, cos(turn)) * radius
				clean.append(p)
				specks.append(p)
				if i % 3 == 0:
					for k in 2: specks.append(p + Vector3(dice.randf_range(-0.01, 0.01), 0, dice.randf_range(-0.01, 0.01)))
			var wanted := sqrt(2.2 * radius)
			for line in [clean, specks]:
				var along := PackedFloat32Array([0.0])
				for i in range(1, line.size()): along.append(along[i - 1] + line[i].distance_to(line[i - 1]))
				var got: PackedFloat32Array = Network._paces(line, along, 60.0)
				var there := got[got.size() / 2]
				check(absf(there - wanted) < wanted * 0.1, "round %.0f m one drives %.1f instead of %.1f" % [radius, there, wanted])
	# A long straight, a corner and another straight: only at the corner is it slow, and nobody has to brake hard for it.
	var line := PackedVector3Array([Vector3.ZERO, Vector3(300, 0, 0), Vector3(300, 0, 300)])
	var paces: PackedFloat32Array = Network._paces(line, PackedFloat32Array([0, 300, 600]), 20.0)
	check(paces[20] == 20.0 and paces[150] < 4.0 and paces[180] == 20.0, "the corner: %s" % paces.slice(140, 160))
	for i in range(1, paces.size()): check((paces[i - 1] ** 2 - paces[i] ** 2) / (2.0 * 600.0 / (paces.size() - 1)) < 1.5, "it brakes too late")
	# A corner counts wherever it is: on a lane of seven metres, and just before the end of any or behind its beginning.
	for lane in [[4.0, 3.0], [101.0, 1.5], [1.5, 101.0], [37.0, 2.0], [2.0, 2.0], [1.0, 1.0]]:
		line = PackedVector3Array([Vector3.ZERO, Vector3(lane[0], 0, 0), Vector3(lane[0], 0, lane[1])])
		paces = Network._paces(line, PackedFloat32Array([0, lane[0], lane[0] + lane[1]]), 20.0)
		var i := roundi(lane[0] / (lane[0] + lane[1]) * (paces.size() - 1))
		check(paces[i] < 4.5, "a corner after %.1f m of %.1f is taken at %.1f m/s" % [lane[0], lane[0] + lane[1], paces[i]])
	check(Array(Network._paces(line, PackedFloat32Array([0, 2, 4]), 1.4)).max() <= 1.4001, "faster than one may")


# Two ways round a block, 200 m each, and cars that stand beside one of them, in it, or at the seam of the ring.
func parked() -> void:
	var net := Network.new()
	var lane := func(id: int, next: Array, points: Array, more := {}): return {"id": id, "width": 3.5, "speed": 14.0, "road": id, "name": "", "kind": "primary", "rank": 5, "who": ["car", "motorcycle"], "next": next, "clear": 9.0, "swept": 9.0,
		"enter": false, "leave": false, "points": points}.merged(more, true)
	net.setup({"side": "right", "lanes": [
		lane.call(0, [2, 4], [-60, 0, 0, 0, 0, 0]), lane.call(1, [6], [268, 0, 0, 268, 0, 90, -68, 0, 90, -68, 0, 0]),
		lane.call(2, [3], [0, 0, 0, 8, 0, 0], {"junction": 0, "turn": "straight", "from": 0, "phase": -1, "cross": []}), lane.call(3, [7], [8, 0, 0, 260, 0, 0]),
		lane.call(4, [5], [0, 0, 0, 8, 0, -8], {"junction": 0, "turn": "left", "from": 0, "phase": -1, "cross": []}), lane.call(5, [8], [8, 0, -8, 8, 0, -60, 260, 0, -60, 260, 0, -8]),
		lane.call(6, [0], [-68, 0, 0, -60, 0, 0], {"junction": 1, "turn": "straight", "from": 1, "phase": -1, "cross": []}),
		lane.call(7, [1], [260, 0, 0, 268, 0, 0], {"junction": 2, "turn": "straight", "from": 3, "phase": -1, "cross": [8]}), lane.call(8, [1], [260, 0, -8, 268, 0, 0], {"junction": 2, "turn": "left", "from": 5, "phase": -1, "cross": [7]})]})
	var half := Vector2(0.95, 2.3)
	var stood := func(x: float, z: float, y := 0.0, yaw := PI * 0.5) -> Dictionary: return {"pose": Transform3D(Basis(Vector3.UP, yaw), Vector3(x, y, z)), "half": half}
	# { what stands there, whether a car takes lane 3, whether a motorcycle does }
	for case in [[[], true, true], [[stood.call(120.0, 2.9)], true, true], [[stood.call(120.0, 1.6)], false, true], [[stood.call(120.0, 1.0)], false, false], [[stood.call(120.0, 0.0, 6.0)], true, true],
			[[stood.call(8.0, 0.0)], false, false], [[stood.call(85.0, -1.6), stood.call(93.0, 1.6)], false, true]]:
		var traffic := Traffic.new()
		traffic.setup(net, 1)
		traffic.unseen = func(_at): return false
		traffic.stand(case[0])
		_alike(traffic, "with %d bodies" % case[0].size())
		var bike := Traffic.kind({"width": 0.7, "length": 2.0, "pace": 1.3})
		# A junction piece that is shut shuts what lies behind it as well, for whoever comes from there.
		var there := func(kind): return traffic.fits(2, kind) and traffic.fits(3, kind)
		check(there.call(Traffic.kind({})) == case[1] and there.call(bike) == case[2], "room beside %s" % [case[0]])
		check(traffic.fits(5, Traffic.kind({})) and traffic.fits(1, Traffic.kind({})), "a car somewhere else shuts the way round")
		for s in [10.0, 25.0, 40.0]: traffic.add({}, 0, s)
		for s in [150.0, 160.0, 170.0]: traffic.add(bike, 1, s)
		var went := {}
		for i in 30 * 60:
			traffic.step(1 / 30.0)
			for v in traffic.vehicles:
				if v.away: continue
				went[[v.kind.as, v.lane]] = true
				for body in case[0]:
					if absf(body.pose.origin.y) < 1.0 and Contact.overlap(Traffic.flat(traffic.pose(v)), Traffic.flat(body.pose), Vector2(v.kind.width, v.kind.length) * 0.5, body.half).depth > 0.0:
						check(false, "a %s drives through a parked car at %s" % [v.kind.as, traffic.pose(v).origin])
						body.pose.origin.y = 1e3
		check(went.has(["car", 1]) and went.has(["motorcycle", 1]) and went.has(["car", 3]) == case[1] and (case[2] or not went.has(["motorcycle", 3])), "who went where beside %s: %s" % [case[0], went.keys()])
	# Told while they drive: whoever is caught there is taken away. Taken back, all is as it was.
	var late := Traffic.new()
	late.setup(net, 1)
	late.stand([])
	check(net.lanes.all(func(row): return row.clear == 9.0 and not row.has("open") and not row.has("beside")), "a lane stays narrow")
	var caught := late.add({}, 3, 118.0)
	var free := late.add({}, 5, 100.0)
	late.stand([stood.call(120.0, 0.0)])
	check(caught.away and not free.away, "somebody stands in a parked car")
	late.stand([])
	# Bit by bit, as rows by the kerb turn up: the same as all at once, and those that only stand beside a lane send nobody away.
	var all := [stood.call(120.0, 2.9), stood.call(85.0, -1.6), stood.call(8.0, 0.0), stood.call(40.0, 92.0)]
	late.stand(all)
	var wanted: Array = net.lanes.map(func(row): return [row.clear, row.get("beside", -1.0), row.get("open", -1.0)])
	late.stand([])
	var rider := late.add({}, 3, 60.0)
	late.stand([all[0]], true)
	check(not rider.is_empty() and not rider.away, "sent away by a car beside its lane")
	for body in all.slice(1): late.stand([body], true)
	check(rider.away and net.lanes.map(func(row): return [row.clear, row.get("beside", -1.0), row.get("open", -1.0)]) == wanted, "rows told one by one leave another room")
	late.stand([])


# Behind a junction the road forks at once. One way is 3 m long and shut, so whoever waits there still stands in front of the fork.
func forked() -> void:
	var lanes := []
	var lane := func(from: Vector2, to: Vector2, next: Array, more := {}): lanes.append({"id": lanes.size(), "width": 3.0, "speed": 8.0, "road": lanes.size(), "name": "", "kind": "residential", "rank": 3, "who": ["car"],
		"next": next, "clear": 9.0, "swept": 9.0, "enter": false, "leave": next.is_empty(), "points": [from.x, 0, from.y, to.x, 0, to.y]}.merged(more, true))
	lane.call(Vector2(-60, 0), Vector2(-8, 0), [1])
	lane.call(Vector2(-8, 0), Vector2(0, 0), [2], {"junction": 0, "turn": "straight", "from": 0, "phase": -1, "cross": [8]})
	lane.call(Vector2(0, 0), Vector2(13, 0), [3, 5])
	lane.call(Vector2(13, 0), Vector2(14, 0.3), [4], {"junction": 1, "turn": "right", "from": 2, "phase": -1, "cross": []})
	lane.call(Vector2(14, 0.3), Vector2(17, 1.2), [9])
	lane.call(Vector2(13, 0), Vector2(14, -0.3), [6], {"junction": 1, "turn": "left", "from": 2, "phase": -1, "cross": []})
	lane.call(Vector2(14, -0.3), Vector2(90, -30), [])
	lane.call(Vector2(-4, 40), Vector2(-4, 4), [8])
	lane.call(Vector2(-4, 4), Vector2(-4, -4), [11], {"junction": 0, "turn": "straight", "from": 7, "phase": -1, "cross": [1]})
	lane.call(Vector2(17, 1.2), Vector2(25, 3), [10], {"junction": 2, "turn": "straight", "from": 4, "phase": 9, "cross": []})
	lane.call(Vector2(25, 3), Vector2(60, 10), [])
	lane.call(Vector2(-4, -4), Vector2(-4, -60), [])
	var net := Network.new()
	net.setup({"side": "right", "lanes": lanes})
	var traffic := Traffic.new()
	traffic.setup(net, 1)
	traffic.unseen = func(_at): return false
	traffic.add({}, 0, 48.0, PackedInt32Array([0, 1, 2, 3, 4, 9, 10]))
	for i in 60 * 10: traffic.step(1 / 60.0)
	for s in [45.0, 35.0, 25.0]: traffic.add({}, 0, s, PackedInt32Array([0, 1, 2, 5, 6]))
	for i in 60 * 20: traffic.step(1 / 60.0)
	check(traffic.vehicles.filter(func(v): return v.lane == 0).size() == 2, "one more has room in front of the fork, and two wait before the junction")
	var across := traffic.add({}, 7, 10.0, PackedInt32Array([7, 8, 11]))
	for i in 60 * 20: traffic.step(1 / 60.0)
	check(across.lane == 11 or across.away, "nobody stands on the crossing, so the others get across")


func manners(town: Town) -> void:
	var net := town.network()
	var long := range(net.lanes.size()).filter(func(id): return net.lanes[id].name == "Long Road" and net.length(id) > 60.0)[0] as int
	var traffic := Traffic.new()
	traffic.setup(net, 2)
	for id in traffic.net.lanes.size():
		if not traffic.fits(id, Traffic.kind({})): check(traffic.add({}, id, 1.0).is_empty(), "no car where none fits")
	# Somebody who waits in the middle of the town stays there while anybody can see it.
	var before := traffic.unseen
	traffic.unseen = func(_at): return false
	var waits := traffic.add({}, long, 6.0)
	for i in 10 * 120: traffic.step(0.1, [{"at": traffic.net.point(long, 20.0), "radius": 0.4}])
	check(not waits.away and waits.s < 20.0, "it waits, and does not vanish")
	traffic.remove(waits)
	traffic.unseen = before
	var car := traffic.add({}, long, 5.0)
	check(traffic.add({}, long, 6.0).is_empty(), "no car on top of another")
	var person := {"at": net.point(long, 50.0), "radius": 0.4}
	var least := INF
	for i in 60 * 20:
		traffic.step(1 / 60.0, [person])
		least = minf(least, traffic.pose(car).origin.distance_to(person.at))
	check(car.v < 0.05 and least > car.kind.length * 0.5 + 0.4 and least < 8.0, "a car waits for somebody in the road, %.1f m" % least)
	check(car.brake, "with its lights on")
	for i in 60 * 10: traffic.step(1 / 60.0)
	check(traffic.pose(car).origin.distance_to(person.at) > 15.0, "and goes on")
	# A bicycle finds its way past a parked van. A car does not.
	traffic.setup(net, 2)
	var van := traffic.add({"width": 1.9, "length": 5.0}, long, 40.0)
	van.stop = 40.0
	van.v = 0.0
	van.side = 1.1
	var rider := traffic.add(BIKE, long, 5.0)
	for i in 60 * 14: traffic.step(1 / 60.0)
	_kept(net)
	_narrower(net)
	_quickest(net)
	_calm(net)
	check(rider.lane != long or rider.s > 45.0, "a rider passes a van at the side, %.1f" % rider.s)
	# A way to a place, and the end of it.
	var alley := range(net.lanes.size()).filter(func(id): return net.lanes[id].name == "Cross Street" and not net.is_turn(id))
	var way := net.route(long, alley[-1])
	check(way.size() > 2 and way[0] == long and way[-1] == alley[-1], "there is a way")
	check(net.route(long, range(net.lanes.size()).filter(func(id): return net.lanes[id].name == "Alley")[0], 1.85).is_empty() , "but none for a car through the alley")
	# Two streets as wide as before, but only 3.4 m of road: no place for two cars to meet, and enough for riders.
	var thin := Network.new()
	thin.open(town.folder)
	for row in thin.lanes: if row.name == "Long Road": row.width = 1.7
	var few := Traffic.new()
	few.setup(thin, 1)
	check(not few.fits(long, few.kind({})) and few.fits(long, few.kind(BIKE)), "a car stays out where two cannot pass")
	for row in thin.lanes: if row.name == "Long Road": row.who = ["car"]
	few.setup(thin, 1)
	check(not few.fits(long, few.kind(BIKE)), "and a rider where riding is forbidden")
	traffic.setup(net, 2)
	var guest := traffic.add({}, long, 5.0, way)

	for i in 60 * 90: traffic.step(1 / 60.0)
	check(guest.lane == alley[-1] and guest.v < 0.05, "it arrives and stands")
	var here := net.point(long, 20.0)
	var found := net.nearest(here + net.way(long, 20.0).cross(Vector3.UP) * 0.5, net.way(long, 20.0))
	check(found.lane == long and absf(found.s - 20.0) < 0.1 and absf(found.off - 0.5) < 0.05, "which lane somebody is in")


# Which lanes a sort of vehicle may take, worked out the long way: whatever leads nowhere goes, until nothing does.
func _alike(traffic: Traffic, what: String) -> void:
	var net: Network = traffic.net
	for said in [{}, {"width": 0.7, "length": 2.0}, {"width": 2.5, "length": 11.0, "as": "bus"}]:
		var kind := Traffic.kind(said)
		var good := {}
		for i in net.lanes.size(): if net.takes(i, kind.width, kind.as): good[i] = true
		var before := -1
		while good.size() != before:
			before = good.size()
			for i in good.keys(): if not net.lanes[i].get("leave", false) and not Array(net.lanes[i].next).any(func(n): return good.has(n)): good.erase(i)
		check(range(net.lanes.size()).all(func(i): return traffic.fits(i, kind) == good.has(i)), "%s: other lanes for %s than the long way finds" % [what, said])


# What costs time is counted: a town is looked through once for each sort of vehicle, however often somebody parks, and nobody's place is worked out twice.
func _kept(net: Network) -> void:
	var traffic := Traffic.new()
	traffic.setup(net, 3)
	_alike(traffic, "a town")
	var searched := traffic.searches
	for i in range(0, net.lanes.size(), 7):
		if net.is_turn(i) or net.length(i) < 12.0: continue
		var at := net.point(i, net.length(i) * 0.5)
		traffic.stand([{"pose": Transform3D(Basis.looking_at(net.way(i, net.length(i) * 0.5)), at), "half": Vector2(0.95, 2.3)}], true)
	_alike(traffic, "cars right in some lanes")
	check(traffic.searches == searched, "the whole town was looked through again %d times" % (traffic.searches - searched))
	traffic.stand([])
	_alike(traffic, "and gone again")
	traffic.fill(12, [{}])
	for i in 30: traffic.step(1 / 30.0)
	var poses := traffic.poses
	for i in 4:
		for v in traffic.vehicles: if not v.away: traffic.pose(v)
	check(traffic.poses - poses <= traffic.vehicles.size(), "%d places worked out for %d vehicles" % [traffic.poses - poses, traffic.vehicles.size()])
	# Its place is the one that its lane says, also right after it has moved.
	for v in traffic.vehicles:
		if v.away or v.loose: continue
		traffic.pose(v)
		v.s = minf(v.s + 0.5, net.length(v.lane))
		var kept := traffic.pose(v)
		v.erase("stood")
		check(kept.is_equal_approx(traffic.pose(v)), "an old place")


# Whoever drives far from the eye is moved on in every third step and glides between: as fast as before, without a jerk, and without driving into anybody.
func _calm(net: Network) -> void:
	var metres := []
	var moves := []
	var jerks := []
	for eye in [Vector3.INF, Vector3(5000, 0, 5000)]:
		var traffic := Traffic.new()
		traffic.setup(net, 11)
		traffic.unseen = func(_at): return false
		traffic.eye = eye
		traffic.fill(14, [{}, {"width": 0.7, "length": 1.9, "axles": 1.3}])
		var before := traffic.moves
		var far := 0.0
		var jerk := 0.0
		var hit := 0
		var was := {}
		for i in 30 * 40:
			traffic.step(1 / 30.0)
			for v in traffic.vehicles:
				if v.away or v.loose: continue
				var at := traffic.pose(v).origin
				if was.has(v.id):
					var went: float = Vector2(at.x - was[v.id][0].x, at.z - was[v.id][0].z).length()
					far += went
					jerk = maxf(jerk, absf(went - maxf(v.v, was[v.id][1]) / 30.0))
				was[v.id] = [at, v.v]
			if i % 15: continue
			for a in traffic.vehicles:
				for b in traffic.vehicles:
					if a.id < b.id and not a.away and not b.away and Contact.overlap(Traffic.flat(traffic.pose(a)), Traffic.flat(traffic.pose(b)), Traffic._half(a), Traffic._half(b)).depth > 0.3: hit += 1
		metres.append(far)
		moves.append(traffic.moves - before)
		check(hit == 0, "seen from %s two drive through each other %d times" % [eye, hit])
		jerks.append(jerk)
	# Whoever is near goes round a corner from one piece of his lane to the next as well.
	check(jerks[1] < jerks[0] + 0.1, "somebody jerks by %.2f m, and by %.2f where all are moved on in each step" % [jerks[1], jerks[0]])
	check(moves[1] < moves[0] * 0.4, "%d moves from afar, %d from near" % [moves[1], moves[0]])
	check(metres[1] > metres[0] * 0.8 and metres[1] < metres[0] * 1.25, "%.0f m from afar, %.0f from near" % [metres[1], metres[0]])


# The way that the search towards the goal finds takes no longer than the best one of a search in all directions.
func _quickest(net: Network) -> void:
	var cost := func(way: PackedInt32Array) -> float:
		var sum := 0.0
		for i in range(1, way.size()):
			if not net.lanes[way[i - 1]].next.has(way[i]): return INF
			sum += net.length(way[i]) / net.lanes[way[i]].speed + (1.5 if net.is_turn(way[i]) else 0.0)
		return sum
	var other := 0
	for from in range(0, net.lanes.size(), maxi(net.lanes.size() / 7, 1)):
		var best := {from: 0.0}
		var todo := [from]
		while todo:
			var here: int = todo.pop_front()
			for n in net.lanes[here].next:
				if not net.takes(n, 1.85, "car"): continue
				var c: float = best[here] + net.length(n) / net.lanes[n].speed + (1.5 if net.is_turn(n) else 0.0)
				if c < best.get(n, INF) - 1e-9:
					best[n] = c
					todo.append(n)
		for to in range(0, net.lanes.size(), maxi(net.lanes.size() / 40, 1)):
			var way := net.route(from, to, 1.85, "car")
			# In small pieces it comes to the same.
			var asks := net.seek(from, to, 1.85, "car")
			var pieces := 1
			while not asks.go_on(3): pieces += 1
			if asks.way != way or pieces > net.lanes.size(): other += 1
			if way.is_empty() == best.has(to): other += 1
			elif way and (way[0] != from or way[-1] != to or absf(cost.call(way) - best[to]) > 1e-3): other += 1
	check(other == 0, "%d ways are not the quickest" % other)


# How much room bodies leave, worked out the long way: every lane against every body.
func _narrower(net: Network) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 8
	var bodies := []
	for i in 60:
		var id := dice.randi() % net.lanes.size()
		var p := net.point(id, dice.randf() * net.length(id)) + Vector3(dice.randf_range(-6, 6), dice.randf_range(-3.5, 3.5) * float(i % 5 == 0), dice.randf_range(-6, 6))
		bodies.append({"pose": Transform3D(Basis(Vector3.UP, dice.randf() * TAU), p), "half": Vector2(dice.randf_range(0.3, 1.3), dice.randf_range(0.8, 6.0))})
	net.narrow([])
	var whole := net.lanes.map(func(lane): return lane.clear)
	net.narrow(bodies.slice(0, 25))
	net.narrow(bodies.slice(25), true)
	var other := 0
	var shut := 0
	for id in net.lanes.size():
		var least := INF
		for body in bodies:
			for i in net.at[id].size() - 1:
				var a: Vector3 = net.at[id][i]
				var b: Vector3 = net.at[id][i + 1]
				if body.pose.origin.y < minf(a.y, b.y) - 2.5 or body.pose.origin.y > maxf(a.y, b.y) + 2.5: continue
				least = minf(least, Network._from_box(Vector2(a.x, a.z), Vector2(b.x, b.z), body.pose, body.half))
		var room: float = minf(whole[id], least * 2.0) if least <= 4.0 else whole[id]
		shut += int(room < whole[id])
		if absf(net.lanes[id].clear - room) > 1e-3: other += 1
	check(other == 0 and shut > 5, "%d lanes have another room than the long way finds, %d have less" % [other, shut])
	net.narrow([])
	check(range(net.lanes.size()).all(func(id): return is_equal_approx(net.lanes[id].clear, whole[id])), "not all room is given back")
