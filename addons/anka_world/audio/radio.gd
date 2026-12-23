extends Node
## Music in the car or a room: one piece at a time, and a soft change from one to the next. The game brings pieces that it may use, with their credits.
##
##   radio.setup([{"title": "Slow Coast", "by": "A. Player, CC BY 4.0", "stream": load("res://data/slow_coast.ogg")}])
##   radio.play(0)                              # -1 turns it off
##   radio.next()
##   radio.paused = true                        # goes on where it was

signal changed(index: int)

var pieces: Array = []
var current := -1
## 0 to 1, as on a knob.
var volume := 0.7: set = _set_volume
var muted := false: set = _set_muted
var paused := false: set = _set_paused
## Seconds from one piece to the next, and for a turn of the knob.
var fade := 0.9
var bus := &"Master"
var _players := {}
var _level := 0.0


func setup(all: Array) -> void:
	for p in _players: _players[p].queue_free()
	_players.clear()
	pieces = all
	current = -1
	set_process(false)


## The title and who made it, as most licences ask.
func line() -> String:
	return "" if current < 0 else " · ".join([pieces[current].title, pieces[current].get("by", "")].filter(func(s): return s != ""))


func play(index: int) -> void:
	if index >= pieces.size() or index < -1 or index == current: return
	current = index
	if index >= 0 and not _players.has(index):
		var player := AudioStreamPlayer.new()
		player.stream = pieces[index].stream
		player.bus = bus
		player.set_meta("share", 0.0)
		player.volume_linear = 0.0
		player.finished.connect(_over.bind(index, player))
		add_child(player)
		_players[index] = player
		player.play()
		player.stream_paused = paused
	# From silence there is nothing to fade from.
	if _players.size() == 1 and index >= 0:
		_players[index].set_meta("share", 1.0)
		_level = _loud()
	_mix()
	set_process(not paused)
	changed.emit(current)


## The next one, and after the last one silence, as on most car radios' one button.
func next() -> void:
	play(-1 if current == pieces.size() - 1 else current + 1)


# One that does not loop gives way to the next, and the only one begins again.
func _over(index: int, player: AudioStreamPlayer) -> void:
	if _players.get(index) != player: return
	if index == current and pieces.size() == 1:
		player.play()
		return
	# It has ended, though it may still be fading. Whoever asks for it again gets it from the start.
	_players.erase(index)
	player.queue_free()
	if index == current: play((index + 1) % pieces.size())


func _loud() -> float: return 0.0 if muted else volume * volume


func _set_volume(to: float) -> void:
	volume = clampf(to, 0.0, 1.0)
	set_process(not paused)


func _set_muted(on: bool) -> void:
	muted = on
	set_process(not paused)


func _set_paused(on: bool) -> void:
	paused = on
	for p in _players: _players[p].stream_paused = on
	set_process(not on)


func _process(dt: float) -> void:
	_level = move_toward(_level, _loud(), dt / 0.15)
	var moving := _level != _loud()
	for index in _players.keys():
		var player: AudioStreamPlayer = _players[index]
		var goal := 1.0 if index == current else 0.0
		var share := move_toward(player.get_meta("share"), goal, dt / maxf(fade, 0.01))
		player.set_meta("share", share)
		if share != goal: moving = true
		elif goal == 0.0:
			_players.erase(index)
			player.queue_free()
	_mix()
	if not moving: set_process(false)


# Of equal power, so that nothing dips halfway.
func _mix() -> void:
	for index in _players: _players[index].volume_linear = _level * sin(_players[index].get_meta("share") * PI * 0.5)
