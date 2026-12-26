extends Node3D
## What a car sounds like from inside and from beside it: tyres, wind, motor, rain on the roof, doors, wipers, indicators and knocks. It watches the car
## (vehicles/car.gd) and never changes it.
##
##   sound.setup(bank, voices, car)                 # audio/bank.gd with the names below, audio/voices.gd
##   sound.sync(dt, ear, {"inside": seated, "rain": rain, "awake": seated})
##   ride.bumped.connect(sound.knock)
##   var kit := sound.enable_impacts(ride.driver)    # optional spatial kit in place of the door slam
##
## Levels are dB(A) at the ear. Rolling noise grows 9 dB for each doubling of speed, wind noise about 15. A quiet electric car holds about 67 dB(A)
## at 70 mph with the windows shut. That is taken 3 dB lower here, so the radio still carries. The motor is a faint whine that is only plain when
## pulling away: a car with an engine needs a bed of its own.

const Bank := preload("bank.gd")
const Bed := preload("bed.gd")
const Outdoors := preload("outdoors.gd")
const Impacts := preload("impact_kit/impacts.gd")
const NONE := -100.0

## What shut glass takes from the sounds outside, for whoever mixes those. 0 outside.
var loss := 0.0
var beds := {}
var _voices
var _car
var _was := {}
var _impacts: Impacts
var _driver


func setup(bank: Bank, voices, car) -> void:
	_voices = voices
	_car = car
	var out := Outdoors.setup()
	for name in ["tyres", "tyres_wet", "horn"]: _bed(bank, name, out)
	for name in ["rain_roof", "cabin_road", "cabin_wind", "motor", "window"]: _bed(bank, name, &"Master")


func _bed(bank: Bank, name: String, bus: StringName) -> void:
	# A place may leave out what it does not need.
	if not bank.clips.has(name): return
	var player := AudioStreamPlayer.new()
	player.bus = bus
	add_child(player)
	beds[name] = Bed.new(bank, name, player)


func _level(name: String, loudness: float, dt: float, rate := 7.0, pitch := 1.0) -> void:
	if beds.has(name): beds[name].set_level(loudness, dt, rate, pitch)


func stop() -> void:
	for name in beds: beds[name].stop()
	if _impacts: _impacts.stop()


## Once after setup(), during loading. A driver may be replaced on a new road.
func enable_impacts(driver) -> Impacts:
	if not _impacts:
		_impacts = Impacts.new()
		_impacts.bus = Outdoors.setup()
		_impacts.top_level = true
		add_child(_impacts)
	if _driver != driver:
		if _driver: _driver.crashed.disconnect(_crash)
		_driver = driver
		_driver.crashed.connect(_crash)
	return _impacts


func _crash(hit: Dictionary) -> void:
	# The driver lives in a flat plane. The player's car stands on the road.
	var at: Vector3 = hit.at
	at.y += _car.global_position.y
	_impacts.crash(hit.merged({"at": at}, true))


## Every frame. `now`: `inside`, `awake`, `rain` from 0 to 1, `load` from 0 to 1 for the pedal, `horn`.
func sync(dt: float, ear: Vector3, now := {}) -> void:
	if dt <= 0.0: return
	var inside: bool = now.get("inside", false)
	var rain: float = now.get("rain", 0.0)
	var open := 0.0
	for pane in _car.windows: open = maxf(open, _car.windows[pane])
	for door in _car.doors: open = maxf(open, _car.doors[door])
	loss = 24.0 * (1.0 - open) + 5.0 if inside else 0.0
	Outdoors.muffle(1.0 - open if inside else 0.0, dt)
	# From outside it is a point some way off.
	var away := 0.0 if inside else Bank.spread(maxf(ear.distance_to(_car.global_position), 5.0) / 5.0)
	_level("rain_roof", 42.0 + 22.0 * rain if inside and rain > 0.02 else NONE, dt)
	_level("horn", (82.0 if inside else 86.0 - away) if now.get("horn", false) else NONE, dt, 70.0)
	_road(dt, inside, open, smoothstep(0.05, 0.5, rain), away, now.get("load", 0.0))
	_events(dt, inside, now.get("awake", inside))


func _road(dt: float, inside: bool, open: float, wet: float, away: float, load: float) -> void:
	var speed: float = absf(_car.speed)
	if speed < 0.15:
		for name in ["tyres", "tyres_wet", "cabin_road", "cabin_wind", "motor"]: _level(name, NONE, dt)
		return
	var rolling := 30.0 * log(speed / 31.3) / log(10.0)
	var rushing := 50.0 * log(speed / 31.3) / log(10.0)
	var pitch := clampf(0.72 + speed / 70.0, 0.72, 1.3)
	var outside := 72.0 + rolling - (22.0 * (1.0 - open) + 3.0 if inside else away)
	_level("tyres", outside - 14.0 * wet, dt, 7.0, pitch)
	_level("tyres_wet", outside + 3.0 if wet > 0.0 else NONE, dt, 7.0, pitch)
	_level("cabin_road", 63.0 + rolling if inside else NONE, dt, 7.0, pitch)
	_level("cabin_wind", minf(57.0 + 14.0 * open + rushing, 76.0) if inside else NONE, dt, 7.0, 0.9 + speed / 160.0)
	var pulling := 9.0 * clampf(load, 0.0, 1.0) - 8.0 * smoothstep(6.0, 25.0, speed)
	_level("motor", minf(40.0 + 6.0 * speed, 47.0) + pulling - away, dt, 9.0, clampf(0.35 + speed / 16.0, 0.35, 2.6))


# In the car they are all round, outside each comes from its place.
func _say(name: String, loud: float, from: Vector3, inside: bool, vary := 0.04) -> Node:
	return _voices.play(name, loud, null if inside else _car.global_transform * from, &"Master" if inside else Outdoors.BUS, vary)


func _events(dt: float, inside: bool, awake: bool) -> void:
	for door in _car.doors:
		var ajar: float = _car.doors[door]
		var before: float = _was.get(door, 0.0)
		var pivot: Array = _car.sheet.parts[door].get("pivot", [0, 1, 0])
		var hinge := Vector3(pivot[0], 0.9, pivot[2] + 0.9)
		if before <= 0.02 and ajar > 0.02: _say("door_open", 62.0, hinge, false)
		if before > 0.02 and ajar <= 0.02: _say("door_shut_in" if inside else "door_shut", 72.0, hinge, inside)
		_was[door] = ajar
	var moves := false
	for pane in _car.windows:
		if _was.get(pane, _car.windows[pane]) != _car.windows[pane]: moves = true
		_was[pane] = _car.windows[pane]
	_level("window", (52.0 if inside else 40.0) if moves else NONE, dt, 30.0)
	var ticking: bool = awake and _car.lights.ticking
	if ticking != _was.get("ticking", false): _say("indicator", 50.0 if inside else 26.0, Vector3(0, 0.8, 0), inside, 0.02)
	_was.ticking = ticking
	if not _car.glass: return
	# A blade is at the end of its travel twice in each turn of the crank.
	var wipers = _car.glass.state
	var back: bool = wipers.phase >= PI
	var parked: bool = wipers.phase == 0.0
	if not parked and (back != _was.get("back", false) or _was.get("parked", true)):
		var wipe := _say("wiper", 47.0 if inside else 44.0, Vector3(0, 1.1, -1.2), inside)
		if wipe: wipe.pitch_scale *= clampf(wipers.rate / 4.2, 0.85, 1.3)
	_was.back = back
	_was.parked = parked


## Something was touched, at so many metres a second. Sheet metal on sheet metal is a hard slam, lower the harder it is.
func knock(closing: float, inside := true) -> void:
	if _impacts and _impacts.available(): return  # The detailed crash signal now supplies the sound.
	var share := clampf(closing / 8.0, 0.0, 1.0)
	if share < 0.04: return
	var hit := _say("door_shut_in" if inside else "door_shut", 66.0 + 18.0 * share, Vector3(0, 0.6, -2.0), inside)
	if hit: hit.pitch_scale *= lerpf(0.9, 0.62, share)
