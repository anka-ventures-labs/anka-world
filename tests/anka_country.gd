extends SceneTree
## Open country without a graphics device, on the two coasts and the plants that tests/country.py and tests/planting.py made in the folder that follows `--`:
## the ground is where it was measured, feet go over the bridge and not through its railing, nobody walks in the sea, and every plant stands on the ground once.

const Town := preload("res://addons/anka_world/streets/town.gd")
const Bridge := preload("res://addons/anka_world/streets/bridge.gd")
const Land := preload("res://addons/anka_world/landscape/land.gd")
const Sea := preload("res://addons/anka_world/water/sea.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const Surface := preload("res://addons/anka_world/landscape/ground.gd")
const Growth := preload("res://addons/anka_world/planting/growth.gd")
const Thicket := preload("res://addons/anka_world/planting/thicket.gd")
var failed := 0


## Scans that need no pictures from the net.
class Scans:
	extends RefCounted
	var rows := {}
	func surface(name: String) -> StandardMaterial3D:
		rows[name] = {"metres": [3.0, 3.0]}
		var mat := StandardMaterial3D.new()
		mat.albedo_texture = ImageTexture.create_from_image(Image.create(4, 4, false, Image.FORMAT_RGB8))
		mat.normal_texture = mat.albedo_texture
		return mat


class Plain:
	var heights := PackedFloat32Array([3.0])
	func height_at(_x: float, _z: float) -> float: return heights[0]


# Land begins some metres to the east.
class Bay:
	extends "res://addons/anka_world/streets/footing.gd"
	var land := 0.0
	var asked := 0
	func room(at: Vector3, _radius := 0.184) -> bool:
		asked += 1
		return at.x > land
	func gets_out(_from: Vector3, _radius: float, _step: float, _known: Dictionary) -> bool: return true
	func floor_height_at(_p: Vector3) -> float: return 0.0


# Level country without an end.
class Steppe:
	func height_at(_x: float, _z: float) -> float: return 0.0
	func floor_at(_x: float, _z: float) -> float: return 0.0


# A yard of 144 metres between walls, on soil or on the pavement of a town.
class Yard:
	extends "res://addons/anka_world/streets/footing.gd"
	var paved := false
	func _init() -> void:
		beyond = Steppe.new()
		_streets = {Vector2i(500, 0): true}
	func kind(_x: float, _z: float) -> int: return RAISED if paved else NOTHING
	func opens(_from: Vector3, to: Vector3, _radius: float, _step: float, _without := []) -> bool: return maxf(absf(to.x), absf(to.z)) < 72.0
	func floor_height_at(_p: Vector3) -> float: return 0.0
	func below(_p: Vector3) -> bool: return false


func expect(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error(what)


func _init() -> void: run.call_deferred()


func run() -> void:
	var work: String = OS.get_cmdline_user_args()[0]
	for shader in ["landscape/ground", "water/sea", "planting/far", "planting/far_air", "planting/leaf", "planting/stem"]:
		var look: Shader = load("res://addons/anka_world/%s.gdshader" % shader)
		expect(look.get_shader_uniform_list().size() > 3, "Unreadable shader " + shader)
	# To the shore from close by, to half a metre. And from the middle of a bay, without asking of a million places.
	for metres in [7.3, 350.0]:
		var bay := Bay.new()
		bay.land = metres
		var ashore := bay.standing(Vector3.ZERO)
		expect(ashore.x > metres and ashore.length() < metres * 1.06 + 0.5 and bay.asked < 20000, "The shore %.1f m away is found at %s after %d places" % [metres, ashore, bay.asked])
	for paved in [false, true]:
		var yard := Yard.new()
		yard.paved = paved
		expect(yard.gets_out(Vector3.ZERO, 0.184, 0.2, {}) != paved, "A paved yard is no hillside, however large" if paved else "On a wide hillside one is shut in")
		yard.beyond = null
	for name in ["coast_right", "coast_left"]: coast(work.path_join(name), work.path_join("planting/plants"))
	if failed == 0: print("ANKA COUNTRY OK")
	quit(1 if failed else 0)


func read(path: String) -> Dictionary: return JSON.parse_string(FileAccess.get_file_as_string(path))


func coast(folder: String, plants: String) -> void:
	var known := read(folder.path_join("known.json"))
	var town := Town.new()
	root.add_child(town)
	expect(town.open(folder.path_join("town")), "The town does not open")
	var land := Land.new()
	root.add_child(land)
	expect(land.open(town.plan.land, folder.path_join("town")), "The land does not open")
	land.water = 0.0
	town.footing.beyond = land
	land.fill(Vector3.ZERO)
	# 16 squares. Four of them lie so deep that nobody sees their ground.
	expect(land.complete() and land.pieces.size() == 12, "%d pieces of land" % land.pieces.size())
	var bridge := Bridge.new()
	root.add_child(bridge)
	expect(bridge.open(folder.path_join("bridge"), town.footing), "The bridge does not open")

	# Along the road, over the gorge, in steps as feet take them.
	var last := NAN
	var road := []
	for p in known.road: road.append(Vector2(p[0], p[1]))
	for i in road.size() - 1:
		for k in 20:
			var at: Vector2 = road[i].lerp(road[i + 1], k / 20.0)
			var y: float = town.footing.floor_height_at(Vector3(at.x, known.deck, at.y))
			expect(is_finite(y) and (is_nan(last) or absf(y - last) < 0.5), "No footing on the road at %s: %.2f after %.2f" % [at, y, last])
			last = y
	var middle: Vector2 = road[road.size() / 2]
	expect(absf(town.footing.floor_height_at(Vector3(middle.x, known.deck, middle.y)) - known.deck) < 0.5, "The deck is not where it was measured")
	expect(land.height_at(middle.x, middle.y) < known.deck - 40.0, "No gorge below the bridge")
	expect(town.footing.hit(Vector3(middle.x, known.deck, middle.y), Vector3(middle.x + 8.0, known.deck, middle.y), 0.2) >= 0, "One walks through the railing")
	# Under the bridge nothing that is on it is in the way, neither railing nor car.
	var low := land.height_at(middle.x, middle.y)
	var foot := Vector3(middle.x, low, middle.y)
	expect(town.footing.below(foot) and not town.footing.below(Vector3(middle.x, known.deck, middle.y)), "Below and above are not told apart")
	expect(town.footing.hit(foot, foot + Vector3(8, 0, 0), 0.2) < 0, "The railing stops whoever walks under it")
	var ride := Ride.new()
	root.add_child(ride)
	expect(ride.setup(town, {"own": "res://assets/cars/model_y", "with": {"probe": false}}), "Nobody drives here")
	var way: Vector2 = road[road.size() / 2 + 1] - middle
	ride.set_down(Transform3D(Basis.looking_at(Vector3(way.x, 0, way.y)), Vector3(middle.x, known.deck, middle.y)))
	ride.enter()
	ride.step(1 / 60.0)
	expect(absf(ride.car.position.y - known.deck) < 0.5, "The car is not on the bridge")
	var out := ride.leave()
	expect(out.is_finite() and absf(out.y - known.deck) < 0.5 and ride.near(out), "Whoever gets out on the bridge falls off it, to %s" % out)
	# As near to the railing as it can be parked: one door opens onto the drop.
	var across := Vector2(way.y, -way.x).normalized()
	for side in [-1.0, 1.0]:
		var most := Transform3D()
		for i in 60:
			var spot: Vector2 = middle + across * side * i * 0.1
			var pose := Transform3D(Basis.looking_at(Vector3(way.x, 0, way.y)), Vector3(spot.x, 0, spot.y))
			if town.footing.body_clear(pose, ride._half + Vector2(0.15, 0.3)): most = pose
		ride.set_down(most)
		ride.enter()
		ride.step(1 / 60.0)
		var there := ride.leave()
		expect(there.is_finite() and absf(there.y - known.deck) < 0.5 and ride.near(there), "Beside the railing one gets out to %s" % there)
	ride.set_down(Transform3D(Basis.looking_at(Vector3(way.x, 0, way.y)), Vector3(middle.x, known.deck, middle.y)))
	ride.step(1 / 60.0)
	expect(not ride.near(foot), "Somebody under the bridge gets into the car on it")
	var walker := Walker.new()
	walker.setup(town.footing)
	walker.place(foot)
	ride.step(1 / 60.0, Vector2.ZERO, false, 0.0, foot)
	expect(town.footing.room(foot), "A car on the bridge stands in the way below it")
	ride.step(1 / 60.0, Vector2.ZERO, false, 0.0, out)
	expect(not town.footing.room(ride.car.position), "One walks through the car on the bridge")
	ride.free()
	shut_in(town, land)
	expect(is_nan(land.floor_at(known.sea[0], known.sea[1])) and land.height_at(known.sea[0], known.sea[1]) < -5.0, "One walks on the bed of the sea")
	expect(is_nan(land.floor_at(9999, 0)) and not land.inside(9999, 0), "There is ground where none was measured")

	var beyond := Land.new()
	root.add_child(beyond)
	expect(beyond.open(read(folder.path_join("far.json")), folder), "The hills beyond do not open")
	expect(beyond.taken(0, 0) and not beyond.taken(1500, 1500), "The hills have no opening, or it is elsewhere")
	beyond.fill(Vector3.ZERO)
	expect(beyond.complete(), "The hills beyond are not drawn")
	beyond.free()

	var sea := Sea.new()
	root.add_child(sea)
	sea.setup(0.0, land.picture(), land.frame())
	sea.blow(7.0, Vector2(3, 4))
	sea.show_at(0.5, Vector3(100, 30, -50))
	expect(is_equal_approx(sea.clock, 0.5) and is_equal_approx(Vector2(sea.water.get_shader_parameter("swell_way")).length(), 1.0), "The sea stands still")
	sea.free()

	var growth := Growth.new()
	expect(growth.open(folder.path_join("growth.json"), land), "The plants do not open")
	expect(growth.count == known.trees, "%d trees" % growth.count)
	# The ground below the trees lies where they stand: a pixel for each cell, whose middles the survey names.
	var under := Surface.picture(folder.path_join(growth.below))
	expect(growth.below == "floor.webp" and under and Vector2(under.get_size()) * 2.0 == growth.ground().size and growth.ground().position == Vector2(-401, -401), "Below the trees: %s" % growth.ground())
	# What lies there is a scan of its own, or the ground is as it was.
	for litter in [{}, {"litter": "e"}]:
		var ground_ := Surface.surface(Scans.new(), under, growth.ground(), {"plants": "a", "soil": "b", "rock": "c", "cliff": "d"}.merged(litter))
		expect(ground_.get_shader_parameter("litter_size") == (3.0 if litter else null) and (ground_.get_shader_parameter("litter") != null) == not litter.is_empty(), "Litter %s" % litter)
	# In a copy out of Git the word beside it names a file that nobody has made.
	var copy: String = folder.path_join("copied.webp")
	DirAccess.copy_absolute(folder.path_join(growth.below), copy)
	var word := FileAccess.open(copy + ".import", FileAccess.WRITE)
	word.store_string("[remap]\n\nimporter=\"texture\"\ntype=\"CompressedTexture2D\"\npath.bptc=\"res://.godot/imported/copied.bptc.ctex\"\npath.astc=\"res://.godot/imported/copied.astc.ctex\"\n")
	word.close()
	expect(Surface.picture(copy) != null, "A picture out of a fresh copy does not open")
	var floor_ := ShaderMaterial.new()
	floor_.shader = Surface.Look
	Surface.below(floor_, under, growth.ground(), 80.0)
	expect(floor_.get_shader_parameter("below_to") == 80.0 and is_equal_approx(floor_.get_shader_parameter("below_frame").z, 1.0 / growth.ground().size.x), "The ground does not know what is below its trees")
	# The same squares side by side hold each plant once.
	var trees := 0
	var broad := 0.0
	var bushes := 0
	for i in range(-5, 5):
		for j in range(-5, 5):
			var part := Rect2(i * 90.0, j * 90.0, 90, 90)
			var rows := growth.trees(part)
			trees += rows.size() / Thicket.ROW
			for n in range(6, rows.size(), Thicket.ROW): broad += rows[n]
			bushes += growth.scrub(part).size() / Thicket.ROW
			for n in range(0, rows.size(), Thicket.ROW):
				expect(absf(rows[n + 2] - land.height_at(rows[n + 1], rows[n + 3])) < 0.7, "A tree floats, or is buried")
	expect(trees == known.trees and bushes == known.scrub, "%d trees and %d bushes out of %d and %d" % [trees, bushes, known.trees, known.scrub])
	expect(absf(broad / known.broad - 1.0) < 0.001, "Crowns %.1f m broad in all, and not %.1f: what is trimmed grows again" % [broad, known.broad])
	# Below the trees each fern once, as well, on the ground, off the road, and in the shade.
	var ferns := growth.under(Rect2(-450, -450, 900, 900))
	along(growth, land, "scrub", growth.scrub(Rect2(-450, -450, 900, 900)))
	along(growth, land, "under", ferns)
	expect(growth.slopes("trees", growth.trees(Rect2(-90, -90, 180, 180))).is_empty(), "A tree leans with the hill")
	var parts := 0
	for i in range(-5, 5):
		for j in range(-5, 5): parts += growth.under(Rect2(i * 90.0, j * 90.0, 90, 90)).size()
	expect(growth.shaded == ["ball", "storeys"] and ferns.size() / Thicket.ROW > 200 and parts == ferns.size(), "%d ferns, and %d in all parts" % [ferns.size() / Thicket.ROW, parts / Thicket.ROW])
	var all := growth.trees(Rect2(-450, -450, 900, 900))
	var kinds := {}
	for n in range(0, ferns.size(), Thicket.ROW):
		var beside := INF
		for k in range(0, all.size(), Thicket.ROW): beside = minf(beside, Vector2(ferns[n + 1] - all[k + 1], ferns[n + 3] - all[k + 3]).length_squared())
		expect(beside < 144.0 and absf(ferns[n + 2] - land.height_at(ferns[n + 1], ferns[n + 3])) < 0.1, "A fern in the open, %.0f m from a tree, or in the air" % sqrt(beside))
		expect(ferns[n + 5] > 0.299 and ferns[n + 5] < 0.801 and ferns[n + 6] == 0.0 and ferns[n + 7] == -1.0, "A fern %.2f m high" % ferns[n + 5])
		kinds[ferns[n]] = true
	expect(kinds.size() == 2, "One kind for all")
	# With all their breadth beside the lanes as they are built, not only as the map has them.
	var net := town.network()
	var closest := INF
	for id in net.lanes.size():
		for s in range(0, int(net.length(id)), 3):
			var p := net.point(id, s)
			for n in range(0, ferns.size(), Thicket.ROW): closest = minf(closest, Vector2(ferns[n + 1] - p.x, ferns[n + 3] - p.z).length() - net.lanes[id].width * 0.5)
	expect(closest > 0.8, "A fern %.2f m beside a lane" % closest)
	# A file of version 1 has them as they were counted, and they are made broader here.
	var old: Dictionary = read(folder.path_join("growth.json"))
	old.version = 1
	FileAccess.open(folder.path_join("growth1.json"), FileAccess.WRITE).store_string(JSON.stringify(old))
	var first_kind := Growth.new()
	expect(first_kind.open(folder.path_join("growth1.json"), land), "Plants of version 1 are refused")
	var now := growth.trees(Rect2(-400, -400, 800, 800))
	var then := first_kind.trees(Rect2(-400, -400, 800, 800))
	for n in range(0, now.size(), Thicket.ROW): expect(is_equal_approx(then[n + 6], maxf(now[n + 6] * 1.15, now[n + 5] * 0.22)), "A crown of version 1 is not as broad as it was")
	# Whoever has heights of a kind of their own may lend the ground as well.
	var own := Plain.new()
	expect(Growth.new().open(folder.path_join("growth.json"), own) and own.height_at(0, 0) == 3.0, "Heights of another kind are refused")
	var lent := Growth.new()
	lent.open(folder.path_join("growth.json"), own)
	expect(lent.trees(Rect2(-400, -400, 800, 800)).size() == known.trees * Thicket.ROW, "Nothing grows on them")
	var level := lent.slopes("scrub", lent.scrub(Rect2(-400, -400, 800, 800)))
	expect(not level.is_empty() and level.count(0.0) == level.size(), "Level ground climbs")
	var scrub := Thicket.new()
	root.add_child(scrub)
	expect(scrub.open(plants, {"far": 150.0, "mid": 50.0, "near": 15.0}), "The scrub does not open")
	scrub.take(growth, "scrub", growth.low)
	var eye := Vector3(road[-1].x, known.deck + 2.0, road[-1].y)
	scrub.fill(eye)
	var first := scrub.counts()
	expect(first.plants > 500 and first.near > 0 and first.mid > first.near, "The scrub does not grow: %s" % first)
	scrub.fill(eye)
	expect(scrub.counts() == first, "It grows twice")
	scrub.fill(eye + Vector3(5000, 0, 0))
	expect(scrub.counts().plants == 0 and scrub.counts().near == 0, "Scrub stays behind, out of sight")
	# Shade that ends before the plants do: thrown once by all within it, whichever form they show.
	var shades := func() -> int: return scrub._kinds.values().reduce(func(sum, kind): return sum + kind.shades.reduce(func(n, node): return n + node.multimesh.instance_count, 0), 0)
	var throwing := func() -> int: return scrub._kinds.values().reduce(func(sum, kind): return sum + kind.forms.filter(func(node): return node.cast_shadow).size(), 0)
	scrub.fill(eye)
	expect(shades.call() == first.near, "%d plants throw the shade of %d near ones" % [shades.call(), first.near])
	expect(throwing.call() > 0, "The second form throws no shade")
	scrub.open(plants, {"far": 150.0, "mid": 50.0, "near": 15.0, "shade": 30.0})
	scrub.take(growth, "scrub", growth.low)
	scrub.fill(eye)
	expect(shades.call() > first.near and shades.call() < first.near + first.mid and throwing.call() == 0, "%d plants throw shade as far as 30 m, %s stand there" % [shades.call(), first])
	expect(scrub.counts().mid == first.mid, "Less shade, fewer plants")
	# Never farther than plants have leaves, nor nearer than those near, and nothing far off throws any.
	for ask in [[500.0, 50.0], [2.0, 15.0]]:
		scrub.open(plants, {"far": 150.0, "mid": 50.0, "near": 15.0, "shade": ask[0], "far_shadows": true})
		scrub.take(growth, "scrub", growth.low)
		scrub.fill(eye)
		expect(scrub.profile.shade == ask[1] and throwing.call() == 0, "Shade for %s m" % ask[0])
		expect(shades.call() == first.near if ask[0] < 50.0 else shades.call() >= first.mid, "%d plants throw it, %s stand there" % [shades.call(), first])
		for tile in scrub._tiles.values(): expect(tile.node == null or tile.node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "Panes throw shade beyond it")
	# Those that are as broad as they are made keep their shape and their green.
	scrub.open(plants, {"far": 150.0, "mid": 50.0, "near": 15.0})
	scrub.take(growth, "under", growth.shaded)
	scrub.fill(Vector3(ferns[1], ferns[2], ferns[3]))
	expect(scrub.counts().plants > 0 and scrub.counts().near > 0, "No fern grows: %s" % scrub.counts())
	for tile in scrub._tiles.values():
		if tile.node == null: continue
		var laid: PackedFloat32Array = Thicket._grow(Vector2i((Vector2(tile.rows[1], tile.rows[3]) / 48.0).floor()), 48.0, growth, "under", scrub._shapes, 2).far
		for n in range(0, laid.size(), 16):
			# On a slope both ways across it, taken together, are as much narrower as the slope asks.
			var over := laid[n] * laid[n + 10] - laid[n + 2] * laid[n + 8]
			var climb := Vector2(laid[n + 4] * laid[n + 10] - laid[n + 6] * laid[n + 8], laid[n + 6] * laid[n] - laid[n + 4] * laid[n + 2]) / over
			expect(absf(over / laid[n + 5] ** 2 * pow(1.0 + climb.length_squared(), 0.25) - 1.0) < 0.002 and laid[n + 15] == 128.0 * 65793.0, "A fern is pressed flat, or painted")
	# The same one opened again for something else has nothing left of the first.
	expect(scrub.open(plants, {"far": 200.0, "mid": 60.0, "near": 20.0}), "It does not open again")
	scrub.fill(eye)
	expect(scrub.counts().plants == 0, "It still grows what it was told before")
	scrub.take(growth, "trees", growth.tall)
	scrub.fill(Vector3(0, known.deck, 0))
	var again := 0
	for tile in scrub._tiles.values(): again += tile.rows.size() / Thicket.ROW
	expect(scrub.counts().plants == again and again > 0 and again <= known.trees, "%d trees after the scrub" % scrub.counts().plants)
	expect(scrub.afar().get_shader_parameter("span") == Vector2(60, 200), "The old distances still hold")
	# Without this a distant tree in a town stands sharp in the haze.
	expect(scrub.afar().shader.code.contains("ANKA_AIR_BEFORE") and not load("res://addons/anka_world/planting/far.gdshader").code.contains("ANKA_AIR_BEFORE"), "Only open country brings its own air")
	# The land goes while plants are still being asked for, and then they do.
	scrub.open(plants, {"far": 400.0})
	scrub.take(growth, "scrub", growth.low)
	scrub.follow(eye)
	land.free()
	scrub.free()
	for one in [bridge, town]: one.free()
	# So may the land itself, half made.
	for i in 10:
		var short := Land.new()
		root.add_child(short)
		short.open(read(folder.path_join("far.json")) if i % 2 else read(folder.path_join("town/town.json")).land, folder if i % 2 else folder.path_join("town"))
		short.follow(Vector3.ZERO)
		short.free()


# What is low lies along the ground, uphill and downhill, and still grows straight up.
func along(growth: Growth, land: Land, what: String, rows: PackedFloat32Array) -> void:
	var climbs := growth.slopes(what, rows)
	expect(climbs.size() == rows.size() / 4, "%d slopes for %d plants" % [climbs.size() / 2, rows.size() / 8])
	var gap := 0.0
	var flat := 0.0
	var many := 0
	var row := PackedFloat32Array()
	row.resize(16)
	for i in range(0, rows.size(), 8):
		var climb := Vector2(climbs[i / 4], climbs[i / 4 + 1])
		if climb.length() < 0.3 or climb.length() > 1.5: continue
		var root := Vector3(rows[i + 1], land.height_at(rows[i + 1], rows[i + 3]), rows[i + 3])
		var wide := maxf(rows[i + 5], rows[i + 6])
		for k in 12: row[k] = 0.0
		row[0] = wide * cos(rows[i + 4])
		row[2] = wide * sin(rows[i + 4])
		row[5] = rows[i + 5]
		row[8] = -row[2]
		row[10] = row[0]
		Thicket._lean(row, 0, climb.x, climb.y)
		expect(row[1] == 0.0 and row[9] == 0.0 and row[5] == rows[i + 5], "It leans over")
		for side in [Vector3(0.4, 0, 0), Vector3(-0.4, 0, 0), Vector3(0, 0, 0.4), Vector3(0, 0, -0.4)]:
			var to := Vector3(row[0] * side.x + row[2] * side.z, row[4] * side.x + row[6] * side.z, row[8] * side.x + row[10] * side.z)
			var ground := land.height_at(root.x + to.x, root.z + to.z) - root.y
			gap += absf(to.y - ground)
			flat += absf(ground)
			many += 1
	expect(many > 40 and gap < flat * 0.35, "%s: %.2f m off the ground on a slope, and %.2f if it lay level (%d)" % [what, gap / maxi(many, 1), flat / maxi(many, 1), many / 4])


# In a small yard one is shut in. Whoever can walk over a hectare is not, though no way leads from there to a road: a hillside between cliffs is no yard, and pacing off all of it takes minutes.
func shut_in(town: Town, land: Land) -> void:
	var middle := Vector3.INF
	for x in range(-320, 321, 40):
		for z in range(-320, 321, 40):
			var good := true
			for i in 49: good = good and is_finite(land.floor_at(x + (i % 7 - 3) * 24.0, z + (i / 7 - 3) * 24.0)) and town.footing.kind(x + (i % 7 - 3) * 24.0, z + (i / 7 - 3) * 24.0) == 0
			if good and not middle.is_finite(): middle = Vector3(x, land.height_at(x, z), z)
	expect(middle.is_finite(), "The coast has no wild place")
	var yard := func(half: float) -> Array:
		var a := middle.x - half
		var b := middle.z - half
		var c := middle.x + half
		var d := middle.z + half
		return [[a, b, c, b, 999.0], [c, b, c, d, 999.0], [c, d, a, d, 999.0], [a, d, a, b, 999.0]]
	town.footing.add_walls(yard.call(72.0))
	var shut := {}
	expect(town.footing.gets_out(middle, 0.184, 0.2, shut) and shut.is_empty(), "On a wide hillside one is shut in")
	shut = {}
	town.footing.add_walls(yard.call(12.0))
	expect(not town.footing.gets_out(middle, 0.184, 0.2, shut) and shut.size() > 400 and shut.size() < 700, "In a small yard one is not shut in: %d" % shut.size())
