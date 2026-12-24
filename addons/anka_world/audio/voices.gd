extends Node3D
# Short sounds: a step, a door, a wiper stroke. A fixed set of players takes
# turns, so a burst of events never builds nodes or cuts a frame.
const Bank := preload("bank.gd")

var bank: Bank
var listener := Vector3.ZERO
var muted := false
var _near: Array[AudioStreamPlayer] = []
var _placed: Array[AudioStreamPlayer3D] = []


func setup(source: Bank, count := 10) -> void:
	bank = source
	for i in count:
		var near := AudioStreamPlayer.new()
		add_child(near)
		_near.append(near)
		var placed := AudioStreamPlayer3D.new()
		# The level is worked out from the distance when a sound starts.
		placed.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		placed.attenuation_filter_cutoff_hz = 20500.0
		placed.panning_strength = 0.7
		add_child(placed)
		_placed.append(placed)


# `level` is dB(A) one metre away, or at the ear when no place is given.
# `vary` is the spread in pitch that keeps repeats from sounding copied.
func play(name: String, level: float, at = null, bus := &"Master", vary := 0.04, from := 0.0) -> Node:
	if muted or not bank or not bank.clips.has(name): return null
	if at != null: level -= Bank.spread(listener.distance_to(at))
	var volume := Bank.gain(level)
	if volume < -58.0: return null
	var player := _free(_placed if at != null else _near)
	var clip := bank.take(name)
	player.stream = clip.stream
	player.volume_db = volume
	player.pitch_scale = 1.0 + randf_range(-vary, vary)
	player.bus = bus
	if at != null: player.global_position = at
	player.play(from)
	return player


## The whole world has moved by `by`, with all that sounds in it: onward/road.gd.
func carry_over(by: Vector3) -> void:
	listener += by
	for player in _placed: player.position += by


# An idle player, or the quietest one.
func _free(from: Array) -> Node:
	var best: Node = from[0]
	for player in from:
		if not player.playing: return player
		if player.volume_db < best.volume_db: best = player
	return best


func silence(value: bool) -> void:
	if muted == value: return
	muted = value
	if muted:
		for player in _near + _placed: player.stop()
