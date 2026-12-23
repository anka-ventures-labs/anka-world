extends SceneTree
# What every game needs beside its world: keys, saves, photographs, the time of day and music.  godot --headless --script tests/anka_everyday.gd -- WORK

const Keys := preload("res://addons/anka_world/interface/keys.gd")
const Keep := preload("res://addons/anka_world/interface/keep.gd")
const Photo := preload("res://addons/anka_world/interface/photo.gd")
const Dial := preload("res://addons/anka_world/interface/dial.gd")
const Legend := preload("res://addons/anka_world/interface/legend.gd")
const Clock := preload("res://addons/anka_world/lighting/clock.gd")
const Radio := preload("res://addons/anka_world/audio/radio.gd")

var failed := 0


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	printerr("FAIL ", what)


func _initialize() -> void: run.call_deferred(OS.get_cmdline_user_args()[0])


func run(work: String) -> void:
	keys()
	saves(work.path_join("saves"))
	clock()
	dial()
	await photos(work.path_join("Photos"))
	await radio()
	# Sounds that were just stopped let go of their streams a moment later.
	await create_timer(0.2).timeout
	if failed == 0: print("ANKA EVERYDAY OK")
	quit(mini(failed, 1))


func press(code: int, shift := false, echo := false) -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.pressed = true
	e.shift_pressed = shift
	e.echo = echo
	return e


func keys() -> void:
	var k := Keys.new([
		{"id": "walk", "keys": [KEY_W, KEY_A, KEY_S, KEY_D], "says": "Walk", "in": ["foot"], "hint": true},
		{"id": "drive", "keys": [KEY_W, KEY_A, KEY_S, KEY_D], "says": "Drive", "in": ["car"], "hint": true},
		{"id": "enter", "keys": [KEY_F], "says": "Get in", "in": ["foot"], "hint": true},
		{"id": "leave", "keys": [KEY_F], "says": "Get out", "in": ["car"], "hint": true},
		{"id": "wipers", "keys": [KEY_SLASH], "shift": false, "says": "Wipers", "in": ["car"]},
		{"id": "guide", "keys": [KEY_SLASH], "shift": true, "says": "All keys", "shows": "?", "hint": true},
		{"id": "photo", "keys": [KEY_7, KEY_KP_7], "says": "Photograph", "group": "Picture"}])
	check(k.clashes().is_empty(), "no two on one key")
	check(k.pressed(press(KEY_F), "foot") == "enter" and k.pressed(press(KEY_F), "car") == "leave", "one key, two states")
	check(k.pressed(press(KEY_SLASH), "car") == "wipers" and k.pressed(press(KEY_SLASH, true), "car") == "guide" and k.pressed(press(KEY_SLASH), "foot") == "", "with and without Shift")
	check(k.pressed(press(KEY_F, false, true), "foot") == "" and k.pressed(press(KEY_F, true), "foot") == "enter", "a held key does not repeat, and Shift for running disturbs nothing")
	check(k.pressed(press(KEY_KP_7), "car") == "photo", "either key")
	var quit := press(KEY_W)
	quit.meta_pressed = true
	check(k.pressed(quit, "foot") == "", "the system's own shortcuts are left alone")
	Input.parse_input_event(press(KEY_W))
	Input.parse_input_event(press(KEY_D))
	Input.flush_buffered_events()
	check(k.way("walk", "foot") == Vector2(1, 1) and k.way("walk", "car") == Vector2.ZERO and k.held("drive", "car"), "forward and to the right")
	for code in [KEY_W, KEY_D]:
		var up := press(code)
		up.pressed = false
		Input.parse_input_event(up)
	Input.flush_buffered_events()
	check(k.way("walk", "foot") == Vector2.ZERO, "and let go")
	var two := Keys.new([
		{"id": "slow", "keys": [KEY_W, KEY_A, KEY_S, KEY_D], "says": "Walk", "shift": false},
		{"id": "fast", "keys": [KEY_W, KEY_A, KEY_S, KEY_D], "says": "Run", "shift": true}])
	for shift in [false, true]:
		if shift: Input.parse_input_event(press(KEY_SHIFT))
		Input.parse_input_event(press(KEY_W, shift))
		Input.flush_buffered_events()
		check(two.held("fast", "") == shift and two.held("slow", "") != shift and two.way("fast", "").y == float(shift) and two.way("slow", "").y == float(not shift), "held with Shift or without")
	for code in [KEY_W, KEY_SHIFT]:
		var up := press(code)
		up.pressed = false
		Input.parse_input_event(up)
	Input.flush_buffered_events()
	var legend := Legend.new()
	legend.show_rows(k.hint("foot", ["E", "Order"]))
	check(legend.text == "E Order\nWASD Walk   F Get in   ? All keys", "the hint says what works here: " + legend.text)
	var guide := k.guide({"wipers": "Wipers · Auto"})
	check(guide[0].map(func(c): return c[1]) == ["FOOT", "CAR", "ALWAYS", "PICTURE"] and guide.size() == 4 and guide[3][1] == ["/", "Wipers · Auto"] and guide[3][3] == ["", ""], "all of them under their headings, %s" % [guide])
	legend.free()
	# What a push_error would say, without one.
	k.rows.append({"id": "horn", "keys": [KEY_F], "says": "Horn", "in": ["car"], "hint": false, "group": "Car"})
	check(k.clashes() == PackedStringArray(["leave and horn are both on F"]), "a clash is named")


func saves(folder: String) -> void:
	var at := folder.path_join("deeper/place")
	var keep := Keep.new(at, 2, func(from, data):
		if from < 2: data.coins = 5
		return data)
	check(keep.read("auto").is_empty() and not keep.has("auto") and keep.trouble == "", "nothing yet, and nothing wrong")
	var car := Transform3D(Basis(Vector3.UP, 1.0), Vector3(1, 2, 3))
	check(keep.write("auto", {"car": car, "hour": 7.5}) and keep.read("auto") == {"car": car, "hour": 7.5}, "back as it was")
	check(keep.write("auto", {"hour": 8.0}) and keep.read("auto").hour == 8.0, "and again")
	# A crash while writing leaves the old one.
	var out := FileAccess.open(at + ".auto.tmp", FileAccess.WRITE)
	out.store_string("half")
	out.close()
	check(keep.read("auto").hour == 8.0, "half a file is no save")
	# The disk lost the end of it.
	var whole := FileAccess.get_file_as_bytes(at + ".auto")
	for spoilt in [whole.slice(0, whole.size() - 3), whole.slice(0, 10), PackedByteArray(), "something else entirely, and long enough to be a save".to_ascii_buffer()]:
		out = FileAccess.open(at + ".auto", FileAccess.WRITE)
		out.store_buffer(spoilt)
		out.close()
		check(keep.read("auto").get("hour") == 7.5 and keep.trouble != "", "the one before is read, and the player hears of it")
	check(FileAccess.file_exists(at + ".auto.damaged"), "and nothing is thrown away")
	check(keep.write("auto", {"hour": 9.0}) and FileAccess.get_file_as_bytes(at + ".auto.old").size() > 60, "a damaged one never takes the place of the good one before")
	DirAccess.remove_absolute(at + ".auto")
	check(keep.has("auto") and keep.read("auto").hour == 7.5, "gone between two renames")
	# Versions.
	var old := Keep.new(at, 1)
	old.write("trip", {"hour": 3.0})
	check(keep.read("trip") == {"hour": 3.0, "coins": 5}, "an older one is brought up to date")
	keep.write("trip", {"hour": 4.0, "coins": 1})
	check(old.read("trip").is_empty() and old.trouble != "" and not old.write("trip", {"hour": 0.0}) and keep.read("trip").coins == 1, "a newer one is neither read nor lost")
	check(not Keep.new(at, 1).write("trip", {}), "not even by a game that has not read it")
	# Left by a crash between two renames, it is only in reserve.
	DirAccess.rename_absolute(at + ".trip", at + ".trip.old")
	for i in 2: check(not Keep.new(at, 1).write("trip", {}), "nor from the reserve")
	check(keep.read("trip").coins == 1, "it is still there")
	# What cannot be opened is not lost to the next save, and neither is what cannot be moved out of the way.
	keep.write("shut", {"n": 1})
	FileAccess.set_unix_permissions(at + ".shut", 0)
	check(keep.read("shut").is_empty() and keep.trouble != "" and not keep.write("shut", {"n": 2}) and keep.trouble != "", "a save that cannot be opened")
	FileAccess.set_unix_permissions(at + ".shut", FileAccess.UNIX_READ_OWNER | FileAccess.UNIX_WRITE_OWNER)
	for i in 2: check(not keep.write("shut", {"n": 3}), "is not lost either once it can be opened again")
	check(keep.read("shut") == {"n": 1} and keep.write("shut", {"n": 1}) and keep.read("shut") == {"n": 1}, "until it has been read")
	DirAccess.remove_absolute(at + ".shut.old")
	DirAccess.make_dir_recursive_absolute(at + ".shut.old/full")
	check(not keep.write("shut", {"n": 2}) and keep.trouble != "" and keep.read("shut") == {"n": 1}, "nor one that cannot be moved")
	# A save that lacks something, or has it as something else.
	keep.write("part", {"hour": 9.0, "rain": "wet", "at": Vector3(NAN, 0, 0), "ride": {"seated": true}, "coins": 3})
	var now := {"hour": 1.0, "held": false, "rain": 0.0, "at": Vector3.ONE, "ride": {"seated": false, "outside": true}}
	check(keep.read("part", now) == {"hour": 9.0, "held": false, "rain": 0.0, "at": Vector3.ONE, "ride": {"seated": true, "outside": true}, "coins": 3}, "is filled up, %s" % keep.read("part", now))
	check(keep.trouble != "" and FileAccess.file_exists(at + ".part.damaged"), "says so, and what it was is kept")
	var typed: Dictionary[String, float] = {"hour": 9.0}
	keep.write("part", typed)
	check(keep.read("part", now).at == Vector3.ONE and keep.trouble == "", "an older game had less to keep, and that is no damage")
	# By itself.
	var made := [0]
	var make := func():
		made[0] += 1
		return {"n": made[0]}
	for i in 60 * 30: keep.tick(1 / 60.0, make)
	check(made[0] == 2 and keep.read("auto").n == 2, "every twelve seconds, %d" % made[0])
	var nowhere := Keep.new("/dev/null/place")
	check(not nowhere.write("auto", {"a": 1}) and nowhere.trouble != "", "no room is no crash")


func clock() -> void:
	# Sunrise and sunset at the solstices, sun's centre on a flat horizon: Hanoi, Oslo and Wellington.
	for row in [[21.03, 172, 13.27], [21.03, 355, 10.73], [59.91, 172, 18.45], [-41.29, 355, 14.97], [0.0, 80, 12.0]]:
		var c := Clock.new(row[0], Clock.season(row[1]))
		var e := c.edges()
		check(absf(e[1] - e[0] - row[2]) < 0.05, "%s° on day %d: %.2f hours of day" % [row[0], row[1], e[1] - e[0]])
		c.hour = e[0]
		check(absf(c.sun().y) < 0.001 and c.sun().x > 0.3, "it rises in the east")
	check(absf(Clock.season(80)) < 0.6 and absf(Clock.season(172) - 23.44) < 0.05, "the seasons")
	var ends := []
	for rate in [20.0, 120.0]:
		var c := Clock.new(34.0, 0.0, 17.0)
		for i in int(rate * 180): c.step(1 / rate)
		ends.append(c.hour)
	check(absf(ends[0] - ends[1]) < 0.003, "as fast at any frame rate, %s" % [ends])
	var c := Clock.new(34.0, 0.0, 12.0)
	check(is_equal_approx(c.pace(), 1.0), "full pace at noon")
	c.hour = 18.0
	check(is_equal_approx(c.pace(), 0.33), "slow at sunset")
	c.held = true
	c.step(100.0)
	check(c.hour == 18.0, "held")
	c = Clock.new(70.0, 23.4, 1.0)
	check(c.edges().is_empty() and c.moments().size() > 3 and c.sun().y > 0.0, "midnight sun")
	c = Clock.new(21.0, 0.0, 12.0)
	var seen := []
	for i in 8:
		c.next()
		seen.append(c.hour)
	check(seen[0] > 17.0 and seen[0] < 18.0 and is_equal_approx(seen[7], seen[0]), "round the day by its best hours, %s" % [seen])
	c.hour = 23.999
	check(c.words() == "00:00", "midnight reads as midnight")


func dial() -> void:
	var c := Clock.new(21.0, 0.0, 9.5)
	var d := Dial.new()
	root.add_child(d)
	d.words.time = "Giờ"
	d.setup(c)
	var rains := []
	d.rain_changed.connect(func(a): rains.append(a))
	d.show_now(0.25)
	check(d._time.value == 570 and d._rain.value == 25 and d._said.text == "Giờ   09:30" and rains.is_empty() and not c.held, "it shows and does not touch")
	d._time.value = 1080
	check(is_equal_approx(c.hour, 18.0) and c.held and d._hold.button_pressed, "the player sets the time, and it stays")
	d._rain.value = 80
	check(rains == [0.8], "and the rain")
	d.free()


func photos(folder: String) -> void:
	var p := Photo.new()
	root.add_child(p)
	p.folder = folder
	var done := []
	p.saved.connect(func(path): done.append(path))
	p.failed.connect(func(path): done.append("failed"))
	var picture := Image.create(64, 32, false, Image.FORMAT_RGB8)
	picture.fill(Color.RED)
	var one := p.store(picture)
	var two := p.store(picture)
	check(one != two and one.get_file().begins_with("Photos ") and not one.get_file().contains(":"), "two in one second are two files")
	for i in 200:
		if done.size() == 2: break
		await create_timer(0.01).timeout
	check(done.size() == 2 and done.has(one) and Image.load_from_file(two).get_size() == Vector2i(64, 32), "both are there, %s" % [done])
	p.folder = "/dev/null"
	p.store(picture)
	for i in 200:
		if done.size() == 3: break
		await create_timer(0.01).timeout
	check(done.size() == 3 and done[2] == "failed", "and the player hears if one could not be kept")
	p.folder = folder
	var last := p.store(picture)
	p.free()
	check(FileAccess.file_exists(last), "leaving at once still finishes it")


func radio() -> void:
	var tone := func(seconds: float):
		var s := AudioStreamWAV.new()
		s.mix_rate = 8000
		s.format = AudioStreamWAV.FORMAT_8_BITS
		var data := PackedByteArray()
		data.resize(int(seconds * 8000))
		s.data = data
		return s
	var r := Radio.new()
	root.add_child(r)
	r.setup([{"title": "One", "by": "A", "stream": tone.call(30.0)}, {"title": "Two", "stream": tone.call(30.0)}, {"title": "Three", "stream": tone.call(0.2)}])
	check(r.line() == "" and not r.is_processing(), "off, it costs nothing")
	r.play(0)
	check(r.line() == "One · A" and r._players[0].volume_linear > 0.4, "from silence at once")
	r.next()
	var power := []
	for i in 60:
		r._process(1 / 60.0)
		power.append(r._players.values().reduce(func(sum, p): return sum + pow(p.volume_linear, 2), 0.0))
	check(r.line() == "Two" and r._players.size() == 1 and power.min() > power[0] * 0.95 and power.max() < power[0] * 1.05, "one goes as the other comes, and nothing dips, %.3f to %.3f" % [power.min(), power.max()])
	r.paused = true
	check(r._players[1].stream_paused and not r.is_processing(), "paused")
	r.next()
	check(r.current == 2 and r._players[2].stream_paused, "changed while paused, it stays quiet")
	r.paused = false
	for i in 100: r._process(1 / 60.0)
	r.muted = true
	for i in 30: r._process(1 / 60.0)
	check(r._players.values().all(func(p): return p.volume_linear == 0.0), "mute")
	r.muted = false
	for i in 300:
		if r.current == 0: break
		await create_timer(0.01).timeout
	check(r.current == 0, "after the last piece the first")
	r.fade = 30.0
	r.play(2)
	for i in 5: r._process(1 / 60.0)
	r.play(1)
	for i in 300:
		if not r._players.has(2): break
		await create_timer(0.01).timeout
	r.play(2)
	check(r._players[2].playing, "one that ended as it faded can be heard again")
	r.fade = 0.9
	r.play(-1)
	for i in 100: r._process(1 / 60.0)
	check(r._players.is_empty() and r.line() == "" and not r.is_processing(), "off again")
	r.free()
