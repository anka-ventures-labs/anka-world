extends SceneTree
# Packs a small bank from generated tones, then checks what a game relies on:
# seamless loops, no repeats, level by distance, the outdoor bus, a passing
# car timed to its nearest moment and steps timed to the shoes.
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Bed := preload("res://addons/anka_world/audio/bed.gd")
const Voices := preload("res://addons/anka_world/audio/voices.gd")
const Outdoors := preload("res://addons/anka_world/audio/outdoors.gd")
const Passes := preload("res://addons/anka_world/audio/passes.gd")
const Footfall := preload("res://addons/anka_world/audio/footfall.gd")

var failed := 0


func check(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error("Failed: " + what)


# The same file tools/sound_pack.gd writes, made here without Python.
func fixture(folder: String) -> RefCounted:
	var index := {"name": "test", "clips": {}, "credits": {}}
	var data := FileAccess.open(folder.path_join("test.bin"), FileAccess.WRITE)
	var at := 0
	for row in [["bed", 1.0, true], ["pass", 4.0, false], ["pass", 4.0, false], ["pass", 4.0, false], ["knock", 0.2, false]]:
		var size := int(22050 * row[1])
		var wav := AudioStreamWAV.new()
		wav.format = AudioStreamWAV.FORMAT_16_BITS
		wav.mix_rate = 22050
		var pcm := PackedByteArray()
		pcm.resize(size * 2)
		for i in size: pcm.encode_s16(i * 2, int(8000 * sin(TAU * 220.0 * i / 22050.0)))
		wav.data = pcm
		var path := folder.path_join("clip.wav")
		wav.save_to_wav(path)
		var clip := AudioStreamWAV.load_from_file(path, {"compress/mode": 2})
		if not index.clips.has(row[0]): index.clips[row[0]] = []
		index.clips[row[0]].append({"at": at, "bytes": clip.data.size(), "frames": size, "rate": 22050,
			"stereo": false, "loop": row[2], "peak": 2.0 if row[0] == "pass" else 0.0, "from": "x"})
		data.store_buffer(clip.data)
		at += clip.data.size()
	data.close()
	FileAccess.open(folder.path_join("test.json"), FileAccess.WRITE).store_string(JSON.stringify(index))
	return Bank.open(folder.path_join("test.json"), folder.path_join("test.bin"))


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var folder := OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args() else OS.get_cache_dir()
	var bank := fixture(folder)
	check(bank != null, "bank opens")
	var loop: AudioStreamWAV = bank.stream("bed")
	check(loop.format == AudioStreamWAV.FORMAT_QOA and loop.loop_end == 22050 and absf(loop.get_length() - 1.0) < 0.01, "loop length survives packing")
	check(bank.stream("bed") == loop, "streams are shared")
	var before = null
	for i in 20:
		var clip = bank.take("pass").stream
		check(clip != before, "no recording twice in a row")
		before = clip
	check(is_equal_approx(Bank.gain(72.0), 0.0) and Bank.gain(60.0) < Bank.gain(61.0) and Bank.gain(-400.0) == -80.0, "gain")
	check(absf(Bank.spread(2.0) - 6.02) < 0.01, "six decibels a doubling")

	var bus := Outdoors.setup()
	check(Outdoors.setup() == bus and AudioServer.get_bus_index(bus) > 0, "one outdoor bus")
	var filter: AudioEffectLowPassFilter = AudioServer.get_bus_effect(AudioServer.get_bus_index(bus), 0)
	Outdoors.muffle(1.0, 10.0)
	check(filter.cutoff_hz < 640.0, "shut glass keeps the bass only")
	Outdoors.muffle(0.0, 10.0)
	check(filter.cutoff_hz > 20000.0, "open air")

	Bank.protect()
	Bank.protect()
	check(AudioServer.get_bus_effect_count(0) == 1, "one limiter")

	var flat := AudioStreamPlayer.new()
	root.add_child(flat)
	var bed := Bed.new(bank, "bed", flat)
	bed.set_level(60.0, 5.0)
	check(flat.playing and absf(linear_to_db(bed.level) - Bank.gain(60.0)) < 0.1, "a bed reaches its level")
	for i in 40: bed.set_level(-80.0, 0.1)
	check(not flat.playing, "an inaudible bed stops")

	var voices := Voices.new()
	root.add_child(voices)
	voices.setup(bank, 3)
	voices.listener = Vector3(0, 0, 10)
	var close = voices.play("knock", 60.0, Vector3(0, 0, 9))
	var far = voices.play("knock", 60.0, Vector3(0, 0, 0))
	check(absf(close.volume_db - far.volume_db - 20.0 * Bank.RATIO) < 0.01, "ten times the distance, 20 dB less")
	check(voices.play("knock", 20.0, Vector3(0, 0, -900)) == null, "nothing for what cannot be heard")
	for i in 9: voices.play("knock", 60.0)
	check(voices.get_child_count() == 6, "a burst builds nothing")
	voices.silence(true)
	check(voices.play("knock", 60.0) == null and not close.playing, "silence")

	# Two places: a kerb with cars crossing left to right, and a moving
	# listener meeting a slower one at another angle.
	check(Passes.meeting(Vector3(-30, 0, 4), Vector3(15, 0, 0)).is_equal_approx(Vector2(2, 4)), "nearest moment")
	for scene in [[Vector3.ZERO, Vector3(-90, 0, 4), Vector3(20, 0, 0)], [Vector3(9, 0, -12), Vector3(60, 0, -76), Vector3(-3, 0, 0)]]:
		var passes := Passes.new()
		root.add_child(passes)
		passes.setup(bank, bus)
		var ear := Vector3.ZERO
		var car: Vector3 = scene[1]
		var started := -1.0
		var nearest := INF
		var when := 0.0
		var pitch := 1.0
		var skipped := 0.0
		for i in 1200:
			var dt := 1.0 / 60.0
			ear += scene[0] * dt
			car += scene[2] * dt
			passes.update(dt, ear, {7: car})
			if started < 0.0 and passes._going.has(7):
				started = i * dt
				pitch = passes._going[7].player.pitch_scale
				skipped = maxf(0.0, 2.0 - passes._going[7].ends * pitch)
			if ear.distance_to(car) < nearest:
				nearest = ear.distance_to(car)
				when = i * dt
		check(started > 0.0, "the pass was heard")
		check(absf(started + (2.0 - skipped) / pitch - when) < 0.1, "loudest when nearest")
		passes.queue_free()
	var still := Passes.new()
	root.add_child(still)
	still.setup(bank, bus)
	for i in 300: still.update(1.0 / 60.0, Vector3(0, 0, i * 0.2), {1: Vector3(2, 0, 20 + i * 0.21)})
	check(still._going.is_empty(), "a car keeping pace makes no pass")
	# Names that come and go for good leave nothing behind, and a car cut off
	# by silence on its way in is heard again.
	for i in 300: still.update(1.0 / 60.0, Vector3.ZERO, {"car %d" % i: Vector3(-20, 0, 4)})
	for i in 6: still.update(1.0 / 60.0, Vector3.ZERO, {})
	check(still._seen.size() == 1 and still._next.is_empty() and still._done.is_empty(), "nobody is remembered")
	var again := 0
	for i in 200:
		still.update(1.0 / 60.0, Vector3.ZERO, {3: Vector3(-40 + i * 0.3, 0, 4)})
		if i in [100, 101]:
			check(still._going.has(3) == (i == 100), "heard, then silenced")
		if i == 100:
			still.silence(true)
			still.silence(false)
		if i > 101 and still._going.has(3): again += 1
	check(again > 0, "heard again after a silence")
	still.update(1.0 / 60.0, Vector3.ZERO, {})
	for i in 30:
		for k in 9: still.update(1.0 / 60.0, Vector3.ZERO, {"new %d" % i: Vector3(-60 + k * 0.2, 0, 4)})
		still.silence(true)
		still.silence(false)
	check(still._next.is_empty(), "nothing waits for a car that was silenced")
	check(Passes.loudness(27.8, 7.5) - Passes.loudness(13.9, 7.5) > 8.9, "nine decibels for twice the speed")

	var walk := Footfall.new()
	var steps := 0
	for i in 240:
		var side := signf(sin(i / 60.0 * TAU)) if absf(sin(i / 60.0 * TAU)) > 0.3 else 0.0
		if walk.landed(side, true, Vector3(0, 0, i * 0.025), 1.0 / 60.0): steps += 1
	check(steps == 7, "two steps a second, the first unheard")
	check(not walk.landed(-1.0, true, Vector3(500, 0, 0), 0.016), "no step on arriving elsewhere")
	voices.queue_free()
	still.queue_free()
	flat.queue_free()
	await process_frame
	await process_frame
	if failed == 0: print("ANKA AUDIO OK")
	quit(mini(failed, 1))
