extends SceneTree
# When and how loud shots are heard, in two unlike cases: a rifle on a cool field, and a small fast gun in hot thin air at a place that is
# turned and raised. With a bank of tones made here, so nothing hangs on a recording. Headless.
# The bullet's crack is held to `flight.gd` and to a measured one: Cooper and Shaw 2018, https://zenodo.org/records/3997406.
const Report := preload("res://addons/anka_world/weapons/report.gd")
const Flight := preload("res://addons/anka_world/weapons/flight.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const RIFLE := {"load": {"mass": 0.00402, "speed": 880.0, "bc": 0.151, "drag": "G7", "powder": 0.0017, "gas": 1.75}, "feed": {"bolt_time": 0.08}, "sound": "shot_556"}
const SMALL := {"load": {"mass": 0.002, "speed": 715.0, "bc": 0.12, "drag": "G1", "powder": 0.0004, "gas": 1.0}, "feed": {"bolt_time": 0.06}, "sound": "shot_9mm"}
const SLOW := {"load": {"mass": 0.0149, "speed": 253.0, "bc": 0.195, "drag": "G1", "powder": 0.00035, "gas": 1.75}, "feed": {"bolt_time": 0.12}, "sound": "shot_9mm"}
const TONES := {"shot_556": [1.2, 4], "shot_9mm": [0.8, 3], "shot_heavy": [0.18, 3], "shot_far": [1.6, 2], "shot_roll": [2.2, 2], "crack": [0.05, 3], "explosion": [2.0, 1],
		"hit_stone": [0.3, 3], "steel": [2.0, 2], "hit_metal": [0.3, 2], "scope_click": [0.05, 2]}
var failed := false
var bank: Bank
var heard: Array = [] # [name, time, volume, place]


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.5f, not %.5f" % [label, a, b])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	bank = tones(OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args() else OS.get_cache_dir())
	await physics_frame
	for case in [[RIFLE, Flight.air_at(5.0), Transform3D.IDENTITY], [SMALL, Flight.air_at(35.0, 840.0, 0.3), Transform3D(Basis(Vector3.UP, 2.1), Vector3(300, 1500, -80))]]:
		arrivals(case[0], case[1], case[2])
		cracks(case[0], case[1], case[2])
	recorded()
	stalls()
	bursts()
	torn()
	crowd()
	quiet()
	ducks()
	places()
	hits()
	names()
	await create_timer(0.3).timeout # the audio thread lets go of what it played
	if not failed: print("ANKA REPORT OK")
	quit(1 if failed else 0)


# The same files that tools/sound_pack.gd writes, made here without Python. Each take has a tone of its own.
func tones(folder: String) -> Bank:
	var index := {"name": "report", "clips": {}, "credits": {}}
	var path := folder.path_join("anka_report_%d" % OS.get_process_id())
	var data := FileAccess.open(path + ".bin", FileAccess.WRITE)
	var at := 0
	for name in TONES:
		index.clips[name] = []
		for take in TONES[name][1]:
			var size := int(22050 * TONES[name][0])
			var wav := AudioStreamWAV.new()
			wav.format = AudioStreamWAV.FORMAT_16_BITS
			wav.mix_rate = 22050
			var pcm := PackedByteArray()
			pcm.resize(size * 2)
			for i in size: pcm.encode_s16(i * 2, int(12000 * exp(-8.0 * i / size) * sin(TAU * (200.0 + 40.0 * take) * i / 22050.0)))
			wav.data = pcm
			wav.save_to_wav(path + ".wav")
			var clip := AudioStreamWAV.load_from_file(path + ".wav", {"compress/mode": 2})
			index.clips[name].append({"at": at, "bytes": clip.data.size(), "frames": size, "rate": 22050, "stereo": false, "loop": false, "peak": 0.0, "from": "x"})
			data.store_buffer(clip.data)
			at += clip.data.size()
	data.close()
	FileAccess.open(path + ".json", FileAccess.WRITE).store_string(JSON.stringify(index))
	var out := Bank.open(path + ".json", path + ".bin")
	for name in TONES:
		for take in TONES[name][1]: out.stream(name, take) # into memory, so that the files can go
	for end in [".json", ".bin", ".wav"]: DirAccess.remove_absolute(path + end)
	return out


func ears(at := Vector3.ZERO, air := Flight.air_at()) -> Report:
	var r := Report.new()
	root.add_child(r)
	r.setup(bank)
	r.set_process(false)
	r.air = air
	r.listen(Transform3D(Basis.IDENTITY, at))
	heard = []
	r.played.connect(func(name, place, volume): heard.append([name, r.time, volume, place]))
	return r


func pass_time(r: Report, seconds: float, rate := 60.0) -> void:
	for i in roundi(seconds * rate): r.tick(1.0 / rate)


func times(name: String) -> Array: return heard.filter(func(h): return h[0] == name).map(func(h): return h[1])
func first(name: String) -> float: return times(name)[0] if times(name) else INF


# Ahead of the gun and behind it. The shot is due after the distance at the speed of sound, the crack before it and only ahead.
func arrivals(sheet: Dictionary, air: Dictionary, place: Transform3D) -> void:
	for far in [10.0, 100.0, 600.0]:
		for ahead in [true, false]:
			var r := ears(place * Vector3(2, 0, -far if ahead else far), air)
			r.shot(sheet, place.origin, -place.basis.z)
			pass_time(r, 3.0, 144.0)
			var bang := minf(first(sheet.sound), first("shot_far"))
			var label := "%s %d m %s" % [sheet.sound, far, "ahead" if ahead else "behind"]
			near(bang, Vector2(far, 2).length() / air.sound, 0.5 / 144.0 + 1e-6, label)
			if not ahead: check(times("crack").is_empty(), label + " hears a crack")
			# Too slow before it came past: no crack, as with the flight.
			elif not r.passing(sheet.load, place.origin, -place.basis.z, r.ear.origin): check(far == 600.0 and sheet == SMALL and times("crack").is_empty(), label + " has no crack")
			else: check(first("crack") < bang - (0.004 if far < 50.0 else 0.1), label + ": crack at %.3f, bang at %.3f" % [first("crack"), bang])
			r.free()
	var r := ears(Vector3(2, 0, -100), air)
	r.shot(SLOW, Vector3.ZERO, Vector3.FORWARD)
	pass_time(r, 1.0)
	check(times("crack").is_empty() and times("shot_9mm").size() == 1, "A slow bullet cracks")
	r.free()


# `passing` knows at once what the flight finds out on the way.
func cracks(sheet: Dictionary, air: Dictionary, place: Transform3D) -> void:
	var r := ears(Vector3.ZERO, air)
	var some := 0
	var exact := 0
	for there in [Vector3(1, 0, -30), Vector3(12, 3, -90), Vector3(-40, 0, -160), Vector3(0.5, 1, -350), Vector3(5, 0, 20), Vector3(60, 0, -5), Vector3(0, 9, -1200)]:
		var f := Flight.new()
		f.air = air
		f.gravity = Vector3.ZERO
		f.ear = place * there
		var told := []
		f.cracked.connect(func(shot, at, wait): told.append([shot.time + wait, at]))
		f.fire(place.origin, -place.basis.z, sheet.load)
		while f.shots: f.tick(1.0 / 60.0, root.world_3d.direct_space_state)
		var mine: Dictionary = r.passing(sheet.load, place.origin, -place.basis.z, f.ear)
		check(mine.is_empty() == told.is_empty(), "%s cracks for one only: %s, %s" % [there, mine, told])
		if told and mine:
			some += 1
			# The flight says so at the end of its step, 1/60 s at most after a crack that is heard within it.
			check(told[0][0] > mine.time - 0.0005 and told[0][0] < mine.time + 1.0 / 60.0, "Crack at %s: %.4f, not %.4f" % [there, mine.time, told[0][0]])
			if there.length() > 20.0 and Vector2(there.x, there.y).length() > 10.0:
				exact += 1
				near(mine.time, told[0][0], 0.0005, "Crack at %s" % there)
			check(mine.place.distance_to(told[0][1]) < 1.0, "The crack comes from %s, not %s" % [mine.place, told[0][1]])
	check(some >= 3 and exact >= 1, "Only %d cracks compared, %d of them exactly" % [some, exact])
	r.free()


# Three real rifles, a microphone 40 m ahead and 3 m beside the line: from the crack to the bang, measured in the recordings.
# Speeds are those printed, the 5.56 from its usual 940 m/s less 2 percent for the 18 inch barrel. A summer day at 1,500 m: ESTIMATE.
func recorded() -> void:
	var air := Flight.air_at(24.0, 850.0, 0.3)
	var r := ears(Vector3.ZERO, air)
	for row in [[920.0, 0.151, 0.061], [792.0, 0.243, 0.055], [762.0, 0.243, 0.0535]]:
		var there := Vector3(3, 0, -40)
		var crack: Dictionary = r.passing({"speed": row[0], "bc": row[1], "drag": "G7"}, Vector3.ZERO, Vector3.FORWARD, there)
		near(there.length() / air.sound - crack.time, row[2], 0.004, "Crack to bang at %d m/s" % row[0])
	r.free()


# The same sounds at the same moments at any rate of frames. After one long stall nothing that is over is made up for.
func stalls() -> void:
	var told := {}
	for rate in [24.0, 60.0, 144.0]:
		var r := ears(Vector3(3, 0, -200))
		r.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD)
		pass_time(r, 3.0, rate)
		told[rate] = heard.map(func(h): return h[0])
		near(first("crack"), r.passing(RIFLE.load, Vector3.ZERO, Vector3.FORWARD, r.ear.origin).time, 0.5 / rate + 1e-6, "Crack at %d frames" % rate)
		r.free()
	check(told[24.0] == told[60.0] and told[60.0] == told[144.0] and told[60.0].size() >= 3, "Frames change what is heard: %s" % told)
	var r := ears(Vector3(3, 0, -200))
	r.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD)
	r.tick(1.0)
	check(times("crack").is_empty() and times("shot_556").size() == 1, "After a stall: %s" % [heard])
	r.tick(5.0)
	check(r.voices() == 0 and r.ducked() == 0.0 and r._waiting.is_empty(), "Something is left after a long stall")
	r.free()


# Ten a second: never the same take twice running, few voices, and the land answers once, after the last.
func bursts() -> void:
	for own in [true, false]:
		var r := ears(Vector3(0, 0, 8))
		var most := 0
		var last = null
		var same := 0
		for i in 20:
			r.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD, own)
			for k in 5:
				r.tick(0.016)
				most = maxi(most, r.voices())
			var takes: Array = r._voices.filter(func(v): return v.name == "shot_556").map(func(v): return v.player.stream)
			if takes.size() and takes[-1] == last: same += 1
			last = takes[-1] if takes else null
		check(same == 0, "%d takes were repeated" % same)
		check(most <= (6 if own else 4), "A burst takes %d voices" % most)
		check(times("shot_556").size() == 20 and times("shot_roll").is_empty(), "20 shots gave %d" % times("shot_556").size())
		pass_time(r, 4.0)
		check(times("shot_roll").size() == 1, "The land answers %d times" % times("shot_roll").size())
		check(r.voices() == 0, "%d voices never end" % r.voices())
		r.free()


# Fifty a second is one long noise: a loop, and one whole shot at the end.
func torn() -> void:
	var sheet := RIFLE.duplicate(true)
	sheet.feed.bolt_time = 0.02
	for rate in [24.0, 60.0, 144.0]:
		var r := ears()
		r.prepare(sheet)
		var most := 0
		var gaps := 0
		var clock := 0.0
		var fired := 0
		while clock < 2.0:
			clock += 1.0 / rate
			while fired * 0.02 < clock:
				r.shot(sheet, Vector3.ZERO, Vector3.FORWARD, true)
				fired += 1
			r.tick(1.0 / rate)
			most = maxi(most, r.voices())
			if clock > 0.2 and not r._voices.any(func(v): return v.end == INF and v.fade > r.time): gaps += 1
		check(most <= 7 and gaps == 0, "At %d frames the noise takes %d voices and has %d gaps" % [rate, most, gaps])
		var before := times("shot_556").size()
		check(before <= 4, "%d of %d shots play apart" % [before, fired])
		pass_time(r, 4.0, rate)
		check(times("shot_556").size() == before + 1 and r.voices() == 0, "At %d frames it does not end in one shot" % rate)
		r.free()
	# The shots in it are as far apart as the gun's, whatever the pitch.
	var r := ears()
	for pitch in [1.0, 0.8]:
		var loop: AudioStreamWAV = r._tear("shot_556", 0.02, pitch)
		near(loop.loop_end / float(loop.mix_rate) / pitch / 32.0, 0.02, 0.0001, "Shots in the loop")
	r.free()


# Many guns at once: a set number of voices, and the nearest is among them.
func crowd() -> void:
	var r := ears()
	r.most = 24
	for round in 12:
		for i in 40: r.shot(RIFLE, Vector3(20.0 + i * 9.0, 0, 5.0 * i), Vector3.BACK)
		for i in 3: r.shot(RIFLE, Vector3(9.0 * i, 0, 0), Vector3.BACK, true)
		if round == 11: r.shot(SMALL, Vector3(0, 0, 4), Vector3.BACK)
		for k in 5:
			r.tick(0.016)
			check(r.voices() <= 24, "%d voices" % r.voices())
			check(r.voices() == r._voices.filter(func(v): return v.player.playing).size(), "A voice without a player")
	pass_time(r, 0.05)
	check(r._voices.any(func(v): return v.name == "shot_9mm"), "The nearest gun is not heard")
	pass_time(r, 5.0)
	check(r.voices() == 0 and r._rows.is_empty(), "The crowd leaves %d voices" % r.voices())
	# Of a loud one and faint ones a faint one makes room, and for a fainter one nobody does.
	r.most = 4
	r.at("explosion", Vector3(0, 0, 1))
	for i in 4: r.at("hit_stone", Vector3(0, 0, 3 + i))
	pass_time(r, 0.05)
	r.at("steel", Vector3(0, 0, 2))
	pass_time(r, 0.02)
	var now: Array = r._voices.map(func(v): return v.name)
	check(now.has("steel") and now.has("explosion") and now.size() == 4, "Of the loud and the faint are left: %s" % [now])
	r.free()


# A suppressor quiets the muzzle by far, not the crack.
func quiet() -> void:
	var sheet := RIFLE.duplicate(true)
	sheet.load.gas = 0.0
	var bang := []
	var crack := []
	for one in [RIFLE, sheet]:
		var r := ears(Vector3(2, 0, -60))
		seed(3)
		r.shot(one, Vector3.ZERO, Vector3.FORWARD)
		pass_time(r, 1.0)
		bang.append(heard.filter(func(h): return h[0] == "shot_556")[0][2])
		crack.append(heard.filter(func(h): return h[0] == "crack")[0][2])
		r.free()
	near(bang[0] - bang[1], -Report.QUIET * Bank.RATIO, 0.01, "What the suppressor takes off")
	check(bang[0] - bang[1] > 10.0 and is_equal_approx(crack[0], crack[1]), "Cracks of %s dB" % [crack])


# The world goes down and comes back to what the player had set, also when shots overlap and when he moves the slider meanwhile.
func ducks() -> void:
	for name in ["Birds", "Late"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, name)
	var birds := AudioServer.get_bus_index("Birds")
	AudioServer.set_bus_volume_db(birds, -7.3)
	AudioServer.add_bus_effect(birds, AudioEffectChorus.new())
	var back := {}
	for rate in [24.0, 60.0, 144.0]:
		var r := ears()
		var turn := func() -> AudioEffectAmplify: return AudioServer.get_bus_effect(birds, 1)
		check(AudioServer.get_bus_effect_count(birds) == 2 and not AudioServer.is_bus_effect_enabled(birds, 1), "The world is ducked before a shot")
		r.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD, true)
		var deep: float = r.ducked()
		check(deep > 3.0 and AudioServer.is_bus_effect_enabled(birds, 1) and is_equal_approx(turn.call().volume_db, -deep), "The world is not ducked")
		pass_time(r, 0.25, rate)
		for i in 3:
			r.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD, true)
			check(r.ducked() <= deep + 1e-5, "Shots add up to %.1f dB" % r.ducked())
			pass_time(r, 0.125, rate)
		AudioServer.set_bus_volume_db(birds, -9.1)
		var clock := 0.0
		while r.ducked() > 0.0 and clock < 5.0:
			r.tick(1.0 / rate)
			clock += 1.0 / rate
		back[rate] = clock
		check(is_equal_approx(AudioServer.get_bus_volume_db(birds), -9.1), "The slider was moved back")
		check(turn.call().volume_db == 0.0 and not AudioServer.is_bus_effect_enabled(birds, 1), "The world stays %.3f dB down" % turn.call().volume_db)
		AudioServer.set_bus_volume_db(birds, -7.3)
		r.free()
		check(AudioServer.get_bus_effect_count(birds) == 1 and AudioServer.get_bus_effect(birds, 0) is AudioEffectChorus, "Something stays on the game's bus")
	# A pause menu is not to be quiet because of the last shot, and a Report that was taken out and put back goes on ducking.
	var r := ears()
	r.process_mode = Node.PROCESS_MODE_PAUSABLE
	r.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD, true)
	check(r.ducked() > 3.0, "The world is not ducked before the pause")
	paused = true
	check(r.ducked() == 0.0 and not AudioServer.is_bus_effect_enabled(birds, 1), "The world stays down in a pause")
	paused = false
	root.remove_child(r)
	check(AudioServer.get_bus_effect_count(birds) == 1, "Something stays on the bus of a Report that is out")
	root.add_child(r)
	pass_time(r, 1.0)
	r.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD, true)
	check(AudioServer.get_bus_effect_count(birds) == 2 and AudioServer.is_bus_effect_enabled(birds, 1), "A Report put back does not duck: %d, %.2f" % [AudioServer.get_bus_effect_count(birds), r.ducked()])
	r.room = 0.8
	var wet: float = AudioServer.get_bus_effect(AudioServer.get_bus_index(Report.ROOM), 0).wet
	var other := ears()
	check(AudioServer.get_bus_effect(AudioServer.get_bus_index(Report.ROOM), 0).wet == wet and is_equal_approx(other.room, r.room), "A second Report takes the echo away: %s %s, %s %s" % [AudioServer.get_bus_effect(AudioServer.get_bus_index(Report.ROOM), 0).wet, wet, other.room, r.room])
	other.free()
	root.remove_child(r)
	var next := ears()
	check(next.room == 0.0 and not AudioServer.is_bus_effect_enabled(AudioServer.get_bus_index(Report.ROOM), 0), "The next place begins with the echo of the last one")
	next.free()
	root.add_child(r)
	check(AudioServer.get_bus_effect(AudioServer.get_bus_index(Report.ROOM), 0).wet == wet, "A Report put back has lost its echo")
	r.free()
	check(not AudioServer.is_bus_effect_enabled(AudioServer.get_bus_index(Report.ROOM), 0), "An echo stays behind")
	near(back[24.0], back[144.0], 1.0 / 24.0 + 0.01, "How long the world is down")
	check(back[60.0] > 0.2 and back[60.0] < 1.5, "The world is down for %.2f s" % back[60.0])
	check(AudioServer.get_bus_effect_count(0) == 1, "More than one limiter on Master")


# Two listeners, a wall, and an echo that is off in the open.
func places() -> void:
	var near_by := ears(Vector3(20, 0, 0))
	near_by.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD)
	pass_time(near_by, 1.5)
	var close: float = heard[0][2]
	var when: float = heard[0][1]
	near_by.free()
	var other := ears(Vector3(0, 0, 160))
	other.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD)
	pass_time(other, 1.5)
	check(heard[0][2] < close - 8.0 and heard[0][1] > when + 0.35, "160 m away is as here")
	check(times("shot_far").size() == 1, "No far shot at 160 m")
	var clear: int = other._which(Vector3.ZERO, 160.0)
	other.walls = func(_at): return 1.0
	check(other._which(Vector3.ZERO, 160.0) > clear and Report.CORNERS[other._which(Vector3.ZERO, 1.0)] < 1000.0, "A wall lets the treble through")
	heard = []
	other.shot(RIFLE, Vector3.ZERO, Vector3.FORWARD)
	pass_time(other, 1.0)
	check(heard.is_empty() or heard[0][2] < close - 14.0, "A wall takes nothing off")
	var echo := AudioServer.get_bus_index(Report.ROOM)
	check(not AudioServer.is_bus_effect_enabled(echo, 0), "The open field echoes")
	other.room = 1.0
	check(AudioServer.is_bus_effect_enabled(echo, 0) and AudioServer.get_bus_effect(echo, 0).wet > 0.3, "The street does not echo")
	other.free()


func hits() -> void:
	var r := ears()
	r.strike("steel", Vector3(0, 0, -170), 1500.0)
	r.strike("no such thing", Vector3(0, 0, -34), 1500.0)
	pass_time(r, 2.0, 144.0)
	for row in [["steel", 170.0], ["hit_metal", 170.0], ["hit_stone", 34.0]]: near(first(row[0]), row[1] / r.air.sound, 0.5 / 144.0 + 1e-6, row[0])
	heard = []
	r.strike("metal", Vector3(0, 0, -5), 1500.0)
	pass_time(r, 0.5)
	check(times("hit_metal").size() == 1 and times("steel").is_empty(), "A car door rings like a hung plate")
	heard = []
	for i in 9: r.strike("stone", Vector3(0.1 * i, 0, -20), 200.0)
	pass_time(r, 0.5)
	check(heard.size() == 2, "Nine pellets make %d sounds" % heard.size())
	heard = []
	r.near("scope_click")
	r.near("not in the bank")
	r.at("not in the bank", Vector3.ZERO)
	check(heard.size() == 1, "Small sounds: %s" % [heard])
	r.free()


# The recordings of this repository have what is asked for.
func names() -> void:
	var real := "res://assets/sounds/guns/sounds.json"
	if not FileAccess.file_exists(real): return
	var clips: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(real)).clips
	for surface in Report.STRIKES: check(clips.has(Report.STRIKES[surface][0][0]) or surface == "cloth_body", "No recording for " + surface)
	for name in Report.RECORDED: check(clips.has(name), "No " + name)
	for name in ["crack", "steel", "shot_roll", "shot_far", "scope_click", "bolt_open", "bolt_close", "magazine_out", "magazine_in", "breath_in", "breath_out", "cloth"]: check(clips.has(name) and clips[name].size() > 0, "No " + name)
