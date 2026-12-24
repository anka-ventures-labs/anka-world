extends Node3D
## Birds, or whatever else calls from a place of its own: each lives in a square of ground, sits where its kind sits, sings a few songs and moves on.
##
##   calls.setup(bank, kinds, func(part: Rect2, lives: String) -> PackedVector3Array: return growth.perches(part, lives))
##   calls.sync(dt, ear, {"day": rig.day, "rain": rain, "loss": car_sound.loss})
##
## `kinds` is what stands in the "calls" of a bank's own list or in a place's data, for each clip of the bank:
##   {"wrentit": {"level": 86, "lives": "scrub", "share": 3, "songs": [2, 5], "every": [8, 15], "rest": [60, 240]}}
## level: dB(A) at 1 m. share: how many there are beside the others. songs: in one go. every: seconds from one to the next. rest: seconds between two goes.
## The same square always has the same bird, so whoever comes back hears it where it was.

const Bank := preload("bank.gd")
const Voices := preload("voices.gd")
const Outdoors := preload("outdoors.gd")

## Metres to a side of a square, and how many squares around the ear are listened to.
var square := 60.0
var reach := 2
## Where the world's zero lies on the map of a long road, so that the squares stay where they are when it moves.
var origin := Vector2.ZERO
## How many of the squares have somebody who calls.
var kept := 0.6
var voices := Voices.new()
var singers := {}
var heard := 0
var _kinds := {}
var _names: Array = []
var _shares := 0.0
var _perches: Callable
var _clock := 0.0
var _bus: StringName


func setup(bank: Bank, kinds: Dictionary, perches: Callable) -> void:
	_perches = perches
	_bus = Outdoors.setup()
	add_child(voices)
	voices.setup(bank, 6)
	for name in kinds:
		if not bank.clips.has(name): continue
		_kinds[name] = kinds[name]
		_names.append(name)
		_shares += kinds[name].share


func _somebody(key: Vector2i) -> Dictionary:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(key)
	var one := {"dice": dice, "name": "", "at": Vector3.INF, "left": 0, "next": INF}
	if dice.randf() > kept: return one
	var pick := dice.randf() * _shares
	for name in _names:
		one.name = name
		pick -= _kinds[name].share
		if pick <= 0.0: break
	# Whoever comes by finds it somewhere in its round.
	one.next = _clock + dice.randf() * _between(dice, _kinds[one.name].rest)
	return one


static func _between(dice: RandomNumberGenerator, pair: Array) -> float: return dice.randf_range(pair[0], pair[1])


## The whole world has moved by `by`, and its zero now lies at `from` on the map: onward/road.gd.
func carry_over(by: Vector3, from: Vector2) -> void:
	origin = from
	voices.carry_over(by)
	for one in singers.values():
		if one.at.is_finite(): one.at += by


# A place to sit, looked for in a corner of the square: a whole one can hold a thousand bushes.
func _sit(key: Vector2i, one: Dictionary) -> bool:
	var dice: RandomNumberGenerator = one.dice
	for k in 4:
		var part := Rect2(Vector2(key) * square - origin + Vector2(dice.randf(), dice.randf()) * (square - 12.0), Vector2(12, 12))
		var spots: PackedVector3Array = _perches.call(part, _kinds[one.name].lives)
		if spots.is_empty(): continue
		one.at = spots[dice.randi() % spots.size()]
		return true
	return false


## Every frame. `now`: `day` and `rain` from 0 to 1, `loss` in dB for walls and glass.
func sync(dt: float, ear: Vector3, now := {}) -> void:
	if dt <= 0.0 or _names.is_empty(): return
	_clock += dt
	voices.listener = ear
	var here := Vector2i(floori((ear.x + origin.x) / square), floori((ear.z + origin.y) / square))
	for key in singers.keys():
		if maxi(absi(key.x - here.x), absi(key.y - here.y)) > reach + 1: singers.erase(key)
	var looked := false
	for i in range(-reach, reach + 1):
		for j in range(-reach, reach + 1):
			var key := here + Vector2i(i, j)
			if not singers.has(key): singers[key] = _somebody(key)
			var one: Dictionary = singers[key]
			if one.next > _clock: continue
			var kind: Dictionary = _kinds[one.name]
			# At night and in the rain they are still.
			if now.get("day", 1.0) < 0.3 or now.get("rain", 0.0) > 0.3:
				one.next = _clock + _between(one.dice, kind.rest)
				continue
			if one.left <= 0:
				# One search a frame.
				if looked: continue
				looked = true
				one.next = _clock + _between(one.dice, kind.rest)
				if not _sit(key, one): continue
				one.left = one.dice.randi_range(int(kind.songs[0]), int(kind.songs[1]))
			one.left -= 1
			if voices.play(one.name, kind.level - now.get("loss", 0.0), one.at, _bus, 0.02): heard += 1
			one.next = _clock + _between(one.dice, kind.every if one.left > 0 else kind.rest)
