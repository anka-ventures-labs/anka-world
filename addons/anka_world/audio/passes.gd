extends Node3D
# Recorded cars going by. Each recording knows the moment its car was
# nearest. When a moving source is about to come past, its recording starts
# early enough for the two moments to meet, whoever is doing the moving.
const Bank := preload("bank.gd")
const SLOWEST := 5.0 # m/s of closing speed. Below this there is no "pass".
const WIDEST := 25.0 # metres at the nearest point
# Seconds between two looks at who is coming. Those that are heard already are followed in every frame.
const LOOKS := 0.06

class Pass:
	var player: AudioStreamPlayer3D
	var peak := 0.0
	var ends := 0.0 # seconds until the nearest moment, counted from the start
	var level := 0.0
	var age := 0.0
	var fading := false

var bank: Bank
var bus := &"Master"
var clip := "pass"
var most := 5
var muted := false
var _going := {}
var _done := {}
var _next := {}
var _seen := {}
var _since := 0.0
var _idle: Array[AudioStreamPlayer3D] = []


# Seconds until a source is nearest and how near it comes, from where it is
# and how it moves relative to the listener.
static func meeting(offset: Vector3, velocity: Vector3) -> Vector2:
	var speed := velocity.length_squared()
	if speed < 0.01: return Vector2(INF, offset.length())
	var time := -offset.dot(velocity) / speed
	return Vector2(time, (offset + velocity * time).length())


# Rolling noise of a car at 50 km/h is about 68 dB(A) at 7.5 m, and grows by
# 9 dB for each doubling of speed. A car is no smaller than itself, so the
# gain from coming near ends at 5 m.
static func loudness(speed: float, distance: float) -> float:
	return 68.0 + 30.0 * log(maxf(speed, 1.0) / 13.9) / log(10.0) - Bank.spread(maxf(distance, 5.0) / 7.5)


func setup(source: Bank, on: StringName) -> void:
	bank = source
	bus = on
	for i in most:
		var player := AudioStreamPlayer3D.new()
		player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		player.attenuation_filter_cutoff_hz = 20500.0
		player.panning_strength = 0.9
		player.bus = on
		add_child(player)
		_idle.append(player)


# `sources` maps an id to its position. `loss` in dB for walls and glass.
func update(dt: float, listener: Vector3, sources: Dictionary, loss := 0.0) -> void:
	if muted or dt <= 0.0 or not bank: return
	_since += dt
	if _since >= LOOKS:
		_look(_since, listener, sources)
		_since = 0.0
	else:
		for id in _going:
			if sources.has(id): _going[id].player.global_position = sources[id]
	for id in _going.keys():
		var item: Pass = _going[id]
		item.age += dt
		if not sources.has(id): item.fading = true
		var gain := db_to_linear(Bank.gain(item.level - loss))
		var toward := 0.0 if item.fading else gain
		item.player.volume_linear = move_toward(item.player.volume_linear, toward, dt * maxf(gain, 0.05) * 2.5)
		if not item.player.playing or (item.fading and item.player.volume_linear <= 0.0005):
			item.player.stop()
			_idle.append(item.player)
			_going.erase(id)


func _look(dt: float, listener: Vector3, sources: Dictionary) -> void:
	var ear: Vector3 = _seen.get("", listener)
	var ear_moves := (listener - ear) / dt
	_seen[""] = listener
	if ear_moves.length() > 90.0:
		# A new place, not a movement.
		_seen = {"": listener}
		_done.clear()
		for id in _going: _going[id].fading = true
		ear_moves = Vector3.ZERO
	for id in sources:
		var at: Vector3 = sources[id]
		var moved: Vector3 = (at - _seen.get(id, at)) / dt
		_seen[id] = at
		if moved.length() > 90.0:
			_done.erase(id)
			continue
		var offset := at - listener
		var near := meeting(offset, moved - ear_moves)
		if _going.has(id):
			_follow(_going[id], at, near)
			continue
		if near.x < 0.0:
			# Behind. Ready for the next time it comes round.
			if near.x < -4.0: _done.erase(id)
			continue
		if _done.has(id) or _idle.is_empty() or near.y > WIDEST: continue
		var closing := (moved - ear_moves).length()
		if closing < SLOWEST or near.x > 7.0: continue
		_start(id, at, near, closing, moved.length())
	# Forget who has left. The next one may never use the same name.
	if _seen.size() > sources.size() + 1:
		for id in _seen.keys():
			if sources.has(id) or (id is String and id == ""): continue
			_seen.erase(id)
			_done.erase(id)
			_next.erase(id)


## The whole world has moved by `by`, with all that drives in it: onward/road.gd.
func carry_over(by: Vector3) -> void:
	for id in _seen: _seen[id] += by
	for id in _going: _going[id].player.position += by


func _start(id, at: Vector3, near: Vector2, closing: float, speed: float) -> void:
	if not _next.has(id): _next[id] = bank.take(clip)
	var take: Dictionary = _next[id]
	# A faster car rushes by in less time, and higher.
	var pitch := clampf(pow(closing / 14.0, 0.3), 0.8, 1.35)
	if near.x * pitch > take.peak: return # Not yet.
	var item := Pass.new()
	item.player = _idle.pop_back()
	item.peak = take.peak
	item.ends = near.x
	item.level = loudness(maxf(speed, closing * 0.5), near.y)
	item.player.stream = take.stream
	item.player.pitch_scale = pitch
	item.player.volume_linear = 0.0
	item.player.global_position = at
	item.player.play(take.peak - near.x * pitch)
	_going[id] = item
	_done[id] = true
	_next.erase(id)


# Let the sound leave if the car brakes, turns off or is overtaken by events.
func _follow(item: Pass, at: Vector3, near: Vector2) -> void:
	item.player.global_position = at
	var left := item.ends - item.age
	if left > 0.6 and (near.x < 0.0 or absf(near.x - left) > 1.2 + 0.5 * left): item.fading = true


func silence(value: bool) -> void:
	if muted == value: return
	muted = value
	if not muted: return
	for id in _going:
		_going[id].player.stop()
		_idle.append(_going[id].player)
	_going.clear()
	_seen.clear()
	# A car still on its way in is heard again from where it has got to.
	_done.clear()
	_next.clear()
