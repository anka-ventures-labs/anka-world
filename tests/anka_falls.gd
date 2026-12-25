extends SceneTree
## The two falls of tests/falls.py, drawn and heard: godot --script tests/anka_falls.gd -- FOLDER
const Fall := preload("res://addons/anka_world/water/fall.gd")
const Sound := preload("res://addons/anka_world/audio/fall_sound.gd")
const Coast := preload("res://addons/anka_world/audio/coast_sound.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
var failed := 0


class Beach:
	func height_at(x: float, _z: float) -> float: return 30.0 if x > 0.0 else 4.0 + x * 0.1


class Lake:
	func height_at(_x: float, z: float) -> float: return 120.0 if z < 0.2 else 90.0


class Hill:
	func height_at(x: float, _z: float) -> float: return 60.0 if absf(x + 30.0) < 4.0 else 0.0


func expect(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error(what)


func _init() -> void: run.call_deferred()


func row(folder: String) -> Dictionary: return JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("falls.json"))).falls[0]


func tones(folder: String) -> Bank:
	var pcm := PackedByteArray()
	pcm.resize(22050 * 2)
	for i in 22050: pcm.encode_s16(i * 2, int(8000 * sin(TAU * 220.0 * i / 22050.0)))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 22050
	wav.data = pcm
	wav.save_to_wav(folder.path_join("fall.wav"))
	var clip := AudioStreamWAV.load_from_file(folder.path_join("fall.wav"), {"compress/mode": 2})
	var data := FileAccess.open(folder.path_join("fall.bin"), FileAccess.WRITE)
	data.store_buffer(clip.data)
	data.close()
	var index := FileAccess.open(folder.path_join("fall.json"), FileAccess.WRITE)
	index.store_string(JSON.stringify({"name": "test", "credits": {},
		"clips": {"fall": [{"at": 0, "bytes": clip.data.size(), "frames": 22050, "rate": 22050, "stereo": false, "loop": true, "peak": 0.5, "from": "x"}]}}))
	index.close()
	return Bank.open(folder.path_join("fall.json"), folder.path_join("fall.bin"))


func run() -> void:
	var work: String = OS.get_cmdline_user_args()[0].path_join("falls")
	var thread := row(work.path_join("thread"))
	var curtain := row(work.path_join("curtain"))
	drawn(thread, Beach.new(), -INF)
	drawn(curtain, Lake.new(), 95.0)
	heard(thread, curtain, tones(work))
	if failed == 0: print("ANKA FALLS OK")
	quit(1 if failed else 0)


func drawn(of: Dictionary, ground: Object, level: float) -> void:
	var fall := Fall.new()
	root.add_child(fall)
	expect(fall.setup(of, ground), "It is not drawn")
	expect(fall.get_child_count() == 2 and fall.materials.size() == 2 and fall.lip.y - fall.foot.y > 20.0, "%d draws" % fall.get_child_count())
	var strip: Mesh = fall.get_child(0).mesh
	var shape: AABB = strip.get_aabb()
	expect(absf(shape.size.y - of.drop - Fall.INTO) < 0.1 and absf(shape.position.y + Fall.INTO) < 0.1, "The strip is %.1f m high and falls %.1f" % [shape.size.y, of.drop])
	expect(strip.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0].size() == strip.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size() * 4, "Half of what the shader reads is missing")
	# What lies at its foot lies on the ground or on the water, and climbs no wall.
	var pool: PackedVector3Array = fall.get_child(1).mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var out := 0.0
	for p in pool:
		var at := p + fall.position
		out = maxf(out, Vector2(p.x, p.z).length())
		expect(at.y <= maxf(ground.height_at(at.x, at.z), level) + 0.11 and at.y < fall.foot.y + Fall.CLIMB * Vector2(p.x, p.z).length() + 0.1, "The ring climbs to %.1f m over its foot" % p.y)
		if level > -INF: expect(at.y > level and at.y < level + 0.1, "The ring lies %.2f m over the lake" % (at.y - level))
	expect(out >= of.pool - 0.01, "The ring is %.1f m wide instead of %.1f" % [out, of.pool])
	# The shader moves the points of the strip to its sides, which their own box does not know.
	var broad := 0.0
	for p in of.path: broad = maxf(broad, p[4])
	expect(fall.get_child(0).extra_cull_margin >= broad * 0.75 + 0.05 * of.path[-1][3] ** 2, "It vanishes at the edge of the view")
	fall.show_at(0.25)
	fall.show_at(3600.0)
	expect(absf(fall.materials[0].get_shader_parameter("clock") - 0.25) < 0.01, "It stands still, or its clock runs out")
	fall.free()


func heard(thread: Dictionary, curtain: Dictionary, bank: Bank) -> void:
	# Ten times the water, or ten times as high, is ten times the power.
	expect(absf(Sound.power(0.5, 20) - Sound.power(0.05, 20) - 10.0) < 0.01 and absf(Sound.power(0.05, 200) - Sound.power(0.05, 20) - 10.0) < 0.01, "More water is not louder")
	# A cubic metre a second over the weir of Johnson and others, 2.2 m high: 103 dB of sound.
	expect(absf(Sound.power(1.0, 2.2) - 103.3) < 0.5, "The weir sounds with %.1f dB" % Sound.power(1.0, 2.2))
	var end := Vector3(thread.path[-1][0], thread.path[-1][1], thread.path[-1][2])
	var away := func(d: float) -> float: return Sound.heard(thread, end + Vector3(-d, 1, 0))
	expect(away.call(0.0) < 90.0 and away.call(0.0) > away.call(4.0) and away.call(50.0) - away.call(100.0) > 6.0 and away.call(50.0) - away.call(100.0) < 8.5, "Twice as far is %.1f dB less" % (away.call(50.0) - away.call(100.0)))
	# Behind a hill it is quieter by what a hill takes.
	var hill := Hill.new()
	var coast := Coast.new()
	root.add_child(coast)
	coast.setup(bank, {"level": 0.0, "shore": []}, hill)
	var sound := Sound.new()
	root.add_child(sound)
	sound.setup(bank, coast)
	sound.along([thread])
	var ear := end + Vector3(-70, 1, 0)
	for i in 120: sound.sync(1 / 60.0, ear)
	var behind := sound.levels[0]
	expect(away.call(70.0) - behind > 12.0 and away.call(70.0) - behind < 30.0, "A hill takes %.1f dB" % (away.call(70.0) - behind))
	sound.free()
	coast.free()

	# Another comes, and the one that is heard goes on without a break. The same list, emptied and filled again, is no trouble.
	sound = Sound.new()
	root.add_child(sound)
	sound.setup(bank)
	var list := [thread]
	sound.along(list)
	ear = end + Vector3(-15, 1, 0)
	for i in 240: sound.sync(1 / 60.0, ear)
	var on: float = sound.beds[0].level
	list.push_front(curtain)
	sound.along(list)
	expect(sound._plays[0] == 1 and sound.beds[0].level == on and on > 0.0 and sound.beds[0].player.playing, "It breaks off when another fall comes")
	sound.sync(1 / 60.0, ear)
	expect(absf(sound.beds[0].level - on) < 0.02 * on, "It jumps when another fall comes")
	list.clear()
	sound.along(list)
	for i in 3: sound.sync(1 / 60.0, ear)
	list.append(thread)
	sound.sync(1 / 60.0, ear)
	sound.along(list)
	for i in 3: sound.sync(1 / 60.0, ear)
	expect(sound._plays.has(0) and sound.levels.size() == 1, "It does not come back")
	sound.free()

	# In the open, with two falls and room for both. The loudest plays, the world moves and nothing starts again.
	sound = Sound.new()
	root.add_child(sound)
	sound.setup(bank)
	sound.along([thread, curtain])
	ear = end + Vector3(-15, 1, 0)
	for i in 240: sound.sync(1 / 60.0, ear)
	var beds := sound.beds.filter(func(bed): return bed.level > 0.0)
	expect(sound.beds.size() == 2 and beds.size() == 2 and sound.beds.all(func(bed): return bed.player.playing), "%d of two are heard" % beds.size())
	var loud: float = sound.beds[sound._plays.find(0)].level
	expect(absf(loud - db_to_linear(Bank.gain(sound.levels[0]))) < 0.02 * loud, "It does not play as loud as it is")
	var by := Vector3(-1920, 0, 384)
	var moved := [thread, curtain].map(func(one):
		var other: Dictionary = one.duplicate()
		other.path = one.path.map(func(p): return [p[0] + by.x, p[1], p[2] + by.z] + p.slice(3))
		return other)
	var before := sound.levels.duplicate()
	sound.along(moved)
	sound.sync(1 / 60.0, ear + by)
	expect(absf(sound.levels[0] - before[0]) < 0.05 and absf(sound.beds[sound._plays.find(0)].level - loud) < 0.02 * loud, "It breaks off when the world moves")
	expect(sound.beds[sound._plays.find(0)].player.global_position.distance_to(ear + by) < 5.01, "It is heard from where it was")
	# Three falls and room for two: the nearest take over, and one that is gone falls silent.
	var third: Dictionary = thread.duplicate()
	third.id = "third"
	third.path = thread.path.map(func(p): return [p[0] - 400.0, p[1], p[2]] + p.slice(3))
	sound.along([thread, curtain, third])
	for i in 900: sound.sync(1 / 60.0, ear + Vector3(-400, 0, 0))
	expect(sound._plays.has(2) and sound.beds[sound._plays.find(2)].level > 0.0, "The one that one stands at is not heard")
	sound.along([])
	for i in 60: sound.sync(1 / 60.0, ear)
	expect(sound.beds.all(func(bed): return bed.level == 0.0), "What is gone is still heard")
	sound.free()
