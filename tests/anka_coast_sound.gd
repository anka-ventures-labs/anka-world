extends SceneTree
## The sound of a shore and of birds, without recordings: a straight coast is as loud as was measured, an edge hides the sea and its hiss more than its roar,
## and every bird keeps to its place.  -- FOLDER [FOLDER of a coast made by tests/country.py ...]
const Coast := preload("res://addons/anka_world/audio/coast_sound.gd")
const Calls := preload("res://addons/anka_world/audio/calls.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Land := preload("res://addons/anka_world/landscape/land.gd")
const Growth := preload("res://addons/anka_world/planting/growth.gd")
var failed := 0


# A level top `high` metres over the sea, which ends `back` metres from the water.
class Cliff:
	var high := 0.0
	var back := 0.0
	func height_at(x: float, _z: float) -> float: return high if x > back else 0.0


class Ridge:
	var at := 0.0
	func height_at(x: float, _z: float) -> float: return lerpf(1.0, 44.0, x / 290.0) + 14.0 - absf(x - at) * 2.0 if absf(x - at) < 12.0 else 0.0


class Tones extends RefCounted:
	static func bank(folder: String) -> RefCounted:
		var index := {"name": "test", "clips": {}, "credits": {}}
		var data := FileAccess.open(folder.path_join("coast.bin"), FileAccess.WRITE)
		var at := 0
		for name in ["shore", "foam", "breaker", "wren", "jay"]:
			var pcm := PackedByteArray()
			pcm.resize(22050 * 2)
			for i in 22050: pcm.encode_s16(i * 2, int(8000 * sin(TAU * 220.0 * i / 22050.0)))
			var wav := AudioStreamWAV.new()
			wav.format = AudioStreamWAV.FORMAT_16_BITS
			wav.mix_rate = 22050
			wav.data = pcm
			wav.save_to_wav(folder.path_join("coast.wav"))
			var clip := AudioStreamWAV.load_from_file(folder.path_join("coast.wav"), {"compress/mode": 2})
			index.clips[name] = [{"at": at, "bytes": clip.data.size(), "frames": 22050, "rate": 22050, "stereo": false, "loop": name in ["shore", "foam"], "peak": 0.5, "from": "x"}]
			data.store_buffer(clip.data)
			at += clip.data.size()
		data.close()
		FileAccess.open(folder.path_join("coast.json"), FileAccess.WRITE).store_string(JSON.stringify(index))
		return Bank.open(folder.path_join("coast.json"), folder.path_join("coast.bin"))


func expect(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error(what)


func _init() -> void: run.call_deferred()


static func whole(c: Coast) -> float: return 10.0 * log(10.0 ** (c.roar * 0.1) + 10.0 ** (c.hiss * 0.1)) / log(10.0)


func run() -> void:
	var folders := OS.get_cmdline_user_args()
	var bank := Tones.bank(folders[0])
	shore(bank)
	birds(bank)
	for i in range(1, folders.size()): place(folders[i], bank)
	if failed == 0: print("ANKA COAST SOUND OK")
	quit(1 if failed else 0)


func line(open: float) -> Dictionary:
	var rows := []
	for i in range(-200, 201): rows.append([0.0, i * 20.0, 20.0, open])
	return {"level": 0.0, "shore": rows}


func shore(bank: Bank) -> void:
	var flat := Cliff.new()
	var c := Coast.new()
	root.add_child(c)
	c.setup(bank, line(1.0), flat)
	# Figure 1 of Tollefsen and Byrne: height of the waves and dB(A) at 30 m. Air takes a little that their law has in it.
	for row in [[0.4, 55.3], [0.6, 59.0], [1.0, 62.6], [1.5, 65.6]]:
		c.swell(row[0], 100.0)
		c.listen(Vector3(30, 1.7, 0))
		expect(absf(whole(c) - row[1]) < 1.0, "Waves of %.1f m are heard at %.1f dB(A) instead of %.1f" % [row[0], whole(c), row[1]])
	expect(c.from.x < -0.95 and c.spread < 0.5, "The sea is not heard from where it is: %s, %.2f" % [c.from, c.spread])
	# Twice as far from a line of sound is 3 dB less, and the hiss goes first.
	var near := [c.roar, c.hiss]
	c.listen(Vector3(60, 1.7, 0))
	expect(near[0] - c.roar > 2.9 and near[0] - c.roar < 4.2 and near[1] - c.hiss > near[0] - c.roar + 0.5, "Twice as far takes %.1f and %.1f dB" % [near[0] - c.roar, near[1] - c.hiss])
	c.along(line(0.1), flat)
	c.listen(Vector3(30, 1.7, 0))
	expect(whole(c) < 59.0 and whole(c) > 54.0, "A sheltered shore is as loud as an open one")

	# On a bluff: at its edge one hears the sea, thirty metres back the edge is in the way.
	c.along(line(1.0), Cliff.new())
	c._ground.high = 8.0
	c._ground.back = 40.0
	c.listen(Vector3(40.5, 9.7, 0))
	var brink := [c.roar, c.hiss]
	c.listen(Vector3(70, 9.7, 0))
	expect(brink[0] - c.roar > 6.0 and brink[1] - c.hiss > brink[0] - c.roar + 3.0, "Behind the edge the sea loses %.1f and %.1f dB" % [brink[0] - c.roar, brink[1] - c.hiss])
	# Little by little it comes to the same, and no step costs a jump.
	var all := whole(c)
	c._ear = Vector3(70, 9.7, 0)
	for i in 600: c.sync(1 / 60.0, Vector3(70, 9.7, 0))
	expect(absf(whole(c) - all) < 0.1, "In small steps the shore sounds different: %.2f and %.2f" % [whole(c), all])

	# Breakers fall as often as waves of this length do: some 8 s for 100 m.
	c.along(line(1.0), flat)
	c.swell(1.5, 100.0)
	# However little of the shore is gone round in a frame, each is as loud as its height and the stretch it falls on.
	for budget in [1, 40, 3000]:
		c.along(line(1.0), flat)
		c.budget = budget
		c.listen(Vector3(20, 1.7, 0))
		var right := c._near_level
		var falls := 0
		var turn := c._turn
		for i in 2000:
			c.sync(0.05, Vector3(20, 1.7, 0))
			if c._turn == turn: continue
			falls += 1
			var played: AudioStreamPlayer3D = c.waves[turn]
			turn = c._turn
			var wanted := Bank.gain(right + Coast.PEAK + 17.7 * log(c._high) / log(10.0))
			expect(absf(played.volume_db - wanted) < 0.5, "A breaker plays at %.1f dB instead of %.1f with a budget of %d" % [played.volume_db, wanted, budget])
		expect(absi(falls - 12) <= 3, "%d breakers in a hundred seconds" % falls)
	c.budget = 200
	expect(c.beds.shore.level > 0.1, "No surf is heard on the beach")

	# Far from there nothing of it is still played, and without a shore nothing at all.
	c.sync(0.05, Vector3(1500, 1.7, 0))
	expect(c.waves.all(func(p): return not p.playing) and c.beds.shore.level < 0.1, "The surf came along on a jump")
	c.sync(0.05, Vector3(20, 1.7, 0))
	for i in 60: c.sync(0.05, Vector3(20, 1.7, 0))
	c.along({"level": 0.0, "shore": []}, flat)
	for i in 60: c.sync(0.05, Vector3(20, 1.7, 0))
	expect(c.roar == Coast.NONE and not c.beds.shore.player.playing and c.waves.all(func(p): return not p.playing), "A shore that is gone is still heard")

	# Two thousand pieces, none of which matters by itself, sound the same in every round.
	var ring := []
	for i in 2000: ring.append([100.0 * cos(TAU * i / 2000.0), 100.0 * sin(TAU * i / 2000.0), 0.314, 1.0])
	c.along({"level": 0.0, "shore": ring}, flat)
	c.budget = 3000
	c.listen(Vector3(0, 1.7, 0))
	var first := whole(c)
	for i in 40:
		c.sync(1 / 60.0, Vector3(0, 1.7, 0))
		expect(absf(whole(c) - first) < 0.15, "A still shore goes from %.2f to %.2f dB(A)" % [first, whole(c)])
	expect(c.spread > 0.95, "The sea all around is heard from one side")

	# A ridge in the middle of a long way, 24 m wide and 14 m over the line of sight, as one stands behind at Bixby Creek.
	var ridge := Ridge.new()
	for middle in [60.0, 101.0, 143.0, 187.0, 230.0]:
		ridge.at = middle
		c.along(line(1.0), ridge)
		var over := c.detour(Vector3(290, 44, 0), Vector3(0, 1, 0))
		var fine := -INF
		for k in range(1, 290):
			var y: float = ridge.height_at(k, 0) - lerpf(1.0, 44.0, k / 290.0)
			fine = maxf(fine, y * absf(y) * 0.5 / (290.0 * (k / 290.0) * (1.0 - k / 290.0)))
		expect(over > 0.7 * fine and over <= fine * 1.02, "A ridge at %d m makes the way %.2f m longer instead of %.2f" % [middle, over, fine])
	c.free()


func birds(bank: Bank) -> void:
	var c := Calls.new()
	root.add_child(c)
	var kinds := {"wren": {"level": 86, "lives": "scrub", "share": 3, "songs": [2, 4], "every": [5, 8], "rest": [20, 60]},
		"jay": {"level": 92, "lives": "tree", "share": 1, "songs": [1, 2], "every": [2, 4], "rest": [30, 90]}, "none": {"level": 90, "lives": "tree", "share": 9, "songs": [1, 1], "every": [1, 1], "rest": [1, 1]}}
	# Bushes to the west, trees to the east.
	var perches := func(part: Rect2, on: String) -> PackedVector3Array:
		return PackedVector3Array([Vector3(part.get_center().x, 2, part.get_center().y)]) if (part.position.x < 0) == (on == "scrub") else PackedVector3Array()
	c.setup(bank, kinds, perches)
	for i in 3000: c.sync(0.1, Vector3.ZERO, {"day": 0.0})
	expect(c.heard == 0, "They sing at night")
	for i in 3000: c.sync(0.1, Vector3.ZERO)
	expect(c.heard > 20 and c.heard < 400, "%d songs in five minutes" % c.heard)
	var names := {}
	for key in c.singers:
		var one: Dictionary = c.singers[key]
		if one.at == Vector3.INF: continue
		names[one.name] = true
		expect((one.at.x < 0) == (one.name == "wren"), "A %s sits at %s" % [one.name, one.at])
		expect(Vector2i(floori(one.at.x / c.square), floori(one.at.z / c.square)) == key, "One left its square")
	expect(names.size() == 2, "Not every kind is there")
	# Whoever goes away and comes back finds the same birds.
	var before := {}
	for key in c.singers: before[key] = c.singers[key].name
	c.sync(0.1, Vector3(5000, 0, 0))
	expect(not c.singers.has(Vector2i.ZERO), "Those far away are still thought of")
	c.sync(0.1, Vector3.ZERO)
	for key in before: expect(c.singers.has(key) and c.singers[key].name == before[key], "Another bird lives there now")
	c.free()


# A coast out of the tools, with what tools/landscape/shore.py found on it.
func place(folder: String, bank: Bank) -> void:
	var read := func(path: String): return JSON.parse_string(FileAccess.get_file_as_string(folder.path_join(path)))
	var known: Dictionary = read.call("known.json")
	var land := Land.new()
	root.add_child(land)
	expect(land.open(read.call("town/town.json").land, folder.path_join("town")), "The land does not open")
	var c := Coast.new()
	root.add_child(c)
	c.setup(bank, read.call("shore.json"), land)
	c.swell(1.5, 100.0)
	var side := signf(known.sea[0])
	var road := Vector2(known.road[0][0], known.road[0][1])
	var stand := func(x: float, z: float) -> Vector3: return Vector3(x, maxf(land.height_at(x, z), 0.0) + 1.7, z)
	c.listen(stand.call(side * 195.0, road.y))
	var brink := whole(c)
	expect(c.from.x * side > 0.5, "The sea is heard from the land: %s" % c.from)
	c.listen(stand.call(road.x, road.y))
	var on_road := whole(c)
	c.listen(stand.call(-side * 300.0, road.y))
	expect(brink > on_road + 3.0 and on_road > whole(c) + 3.0, "From the brink over the road into the hills: %.1f, %.1f, %.1f dB(A)" % [brink, on_road, whole(c)])
	print("%s: %.1f dB(A) at the brink, %.1f on the road, %.1f in the hills" % [folder.get_file(), brink, on_road, whole(c)])

	var growth := Growth.new()
	expect(growth.open(folder.path_join("growth.json"), land), "The plants do not open")
	var part := Rect2(-120, 60, 240, 200)
	var trees := growth.perches(part, "tree")
	var bushes := growth.perches(part, "scrub")
	expect(trees.size() > 3 and bushes.size() > 100 and growth.perches(part).size() == trees.size() + bushes.size(), "%d trees and %d bushes to sit on" % [trees.size(), bushes.size()])
	for i in range(-20, 20):
		for j in range(-20, 20):
			var small := Rect2(i * 12.0, j * 12.0, 12, 12)
			for p in growth.perches(small): expect(small.has_point(Vector2(p.x, p.z)) and p.y > land.height_at(p.x, p.z) + 0.29, "A bird would sit in the ground or next door, at %s" % p)
	# Nobody hears at which line the ground is cut into blocks.
	for i in range(-3, 4):
		for j in range(-30, 30):
			for way in [Vector3(1, 0, 0), Vector3(0, 0, 1)]:
				var at := Vector3(i * 64.0, 0, j * 7.0) if way.x else Vector3(j * 7.0, 0, i * 64.0)
				expect(absf(growth.leafy(at + way * 0.01) - growth.leafy(at - way * 0.01)) < 0.13, "The leaves jump from %.2f to %.2f at %s" % [growth.leafy(at - way * 0.01), growth.leafy(at + way * 0.01), at])
	expect(growth.leafy(trees[0]) > growth.leafy(Vector3(known.sea[0], 0, known.sea[1])) + 0.05, "As many leaves over the sea as beside a tree")
	c.free()
	land.free()
