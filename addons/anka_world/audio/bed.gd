extends RefCounted
# One continuous sound: surf, rain, tyres. Say how loud it is now and it
# eases there. It stops when nobody could hear it, and comes back somewhere
# else in the recording, so a return does not begin with the same wave.
const Bank := preload("bank.gd")

var player: Node # AudioStreamPlayer or AudioStreamPlayer3D
var level := 0.0 # current linear gain
var _length := 1.0


func _init(bank: Bank, name: String, on: Node) -> void:
	player = on
	player.stream = bank.stream(name)
	_length = player.stream.get_length()
	player.volume_linear = 0.0


# `loudness` in dB(A) at the listener. `rate` is how fast it follows, per second.
func set_level(loudness: float, dt: float, rate := 7.0, pitch := 1.0) -> void:
	var target := db_to_linear(Bank.gain(loudness))
	if target < 0.0005: target = 0.0
	level = lerpf(level, target, 1.0 - exp(-dt * rate))
	if level < 0.0003 and target == 0.0:
		level = 0.0
		if player.playing: player.stop()
	elif not player.playing and player.is_inside_tree():
		player.play(randf() * _length)
	player.volume_linear = level
	player.pitch_scale = pitch


func stop() -> void:
	level = 0.0
	player.volume_linear = 0.0
	player.stop()
