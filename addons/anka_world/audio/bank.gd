extends RefCounted
# Recordings packed by tools/sound_bank.py. Every clip arrives at one
# loudness, so callers state how loud a thing really is, in dB(A), and
# gain() turns that into a playback level.

# The level at which a clip plays unchanged, and how far quiet and loud are
# pulled together. A real horn is 70 dB above a footstep, more than a room
# with a laptop in it can hold.
const REFERENCE := 72.0
const RATIO := 0.6
const SILENT := -80.0

var clips := {}
var credits := {}
var _data: FileAccess
var _streams := {}
var _last := {}
var _random := RandomNumberGenerator.new()


# `index` is NAME.json and `data` NAME.bin. Null when either is missing.
static func open(index: String, data: String) -> RefCounted:
	var record = JSON.parse_string(FileAccess.get_file_as_string(index))
	var file := FileAccess.open(data, FileAccess.READ)
	if not record is Dictionary or not file:
		push_error("No sound bank at " + index)
		return null
	var bank = load("res://addons/anka_world/audio/bank.gd").new()
	bank.clips = record.clips
	bank.credits = record.credits
	bank._data = file
	bank._random.seed = hash(record.name)
	var end := 0
	for name in record.clips:
		for row in record.clips[name]: end = maxi(end, int(row.at + row.bytes))
	if end != file.get_length():
		push_error("The sound bank and its index differ: " + data)
		return null
	return bank


# Playback level in dB for a sound of `level` dB(A) where the listener is.
static func gain(level: float) -> float:
	return maxf(SILENT, (level - REFERENCE) * RATIO)


# Many true levels at once can pass full scale. Catch the sum on the way out,
# so a truck beside an open window is loud and not broken.
static func protect(bus := 0, ceiling := -1.0) -> void:
	for i in AudioServer.get_bus_effect_count(bus):
		if AudioServer.get_bus_effect(bus, i) is AudioEffectHardLimiter: return
	var limiter := AudioEffectHardLimiter.new()
	limiter.ceiling_db = ceiling
	limiter.release = 0.25
	AudioServer.add_bus_effect(bus, limiter, 0)


# What a small source loses by `distance` metres, given its level at 1 m.
static func spread(distance: float) -> float:
	return 20.0 * log(maxf(distance, 0.3)) / log(10.0)


func stream(name: String, i := 0) -> AudioStreamWAV:
	var key := "%s/%d" % [name, i]
	if not _streams.has(key):
		var row: Dictionary = clips[name][i]
		var clip := AudioStreamWAV.new()
		clip.format = AudioStreamWAV.FORMAT_QOA
		clip.mix_rate = int(row.rate)
		clip.stereo = row.stereo
		_data.seek(int(row.at))
		clip.data = _data.get_buffer(int(row.bytes))
		if row.loop:
			clip.loop_mode = AudioStreamWAV.LOOP_FORWARD
			clip.loop_end = int(row.frames)
		_streams[key] = clip
	return _streams[key]


# Another recording of the same event, never the one just heard.
# `peak` is when it is loudest, in seconds.
func take(name: String) -> Dictionary:
	var count: int = clips[name].size()
	var i := _random.randi() % count
	if count > 1 and i == _last.get(name, -1):
		i = (i + 1 + _random.randi() % (count - 1)) % count
	_last[name] = i
	return {"stream": stream(name, i), "peak": float(clips[name][i].peak)}
