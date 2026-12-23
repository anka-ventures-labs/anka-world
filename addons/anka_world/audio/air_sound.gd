extends Node3D
## The air of a place: wind, rain, leaves and crickets, as loud as it now blows and rains.
##
##   air.setup(bank)
##   air.sync(dt, {"rain": rain, "night": 1.0 - rig.day, "leaves": 0.0, "loss": car_sound.loss})
##
## Levels are dB(A) at the ear. What a bank lacks is not heard.

const Bank := preload("bank.gd")
const Bed := preload("bed.gd")
const Outdoors := preload("outdoors.gd")
const NONE := -100.0

var beds := {}
var _clock := 0.0


func setup(bank: Bank) -> void:
	var out := Outdoors.setup()
	for name in ["wind", "rain", "leaves", "crickets"]:
		if not bank.clips.has(name): continue
		var player := AudioStreamPlayer.new()
		player.bus = out
		add_child(player)
		beds[name] = Bed.new(bank, name, player)


func _level(name: String, loudness: float, dt: float, rate := 7.0) -> void:
	if beds.has(name): beds[name].set_level(loudness, dt, rate)


func stop() -> void:
	for name in beds: beds[name].stop()


## Every frame. `now`: `rain`, `night`, `leaves` and `crickets` from 0 to 1 (how much of them there is here), `loss` in dB for walls and glass.
func sync(dt: float, now := {}) -> void:
	if dt <= 0.0: return
	_clock += dt
	var rain: float = now.get("rain", 0.0)
	var leaves: float = now.get("leaves", 0.0)
	var singing: float = now.get("crickets", 0.0) * now.get("night", 0.0)
	var loss: float = now.get("loss", 0.0)
	var gust := 2.4 * sin(_clock * 0.71) + 1.4 * cos(_clock * 1.11)
	_level("wind", 39.0 + 15.0 * rain + gust - loss, dt)
	_level("rain", 41.0 + 22.0 * rain - loss if rain > 0.02 else NONE, dt)
	_level("leaves", 35.0 * leaves + 9.0 * rain + 1.3 * gust - loss if leaves > 0.0 else NONE, dt)
	_level("crickets", 43.0 * singing * (1.0 - rain) - loss if singing > 0.3 else NONE, dt, 1.5)
