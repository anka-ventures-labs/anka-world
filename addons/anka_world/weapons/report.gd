extends Node3D
# How a shot sounds where the listener is: his own with weight and a tail, somebody else's late, dull and far, the bullet's
# crack before the bang, a burst that does not pile up, and what was hit, heard after the way back. Every sound is a recording
# out of the bank. What is done to them: level, pitch, a low-pass by distance and walls, and a reverb on a bus of its own.
# Metres, seconds, dB(A) at one metre, +Y up. Anything that is not marked otherwise is an ESTIMATE, set for play.
#
#   report.setup(bank)                    once, `add_child` before it
#   report.listen(camera.global_transform)      each drawn frame
#   report.shot(sheet, muzzle, direction, own)  each shot
#   report.strike(surface, place, energy)       each hit
#
# Left and right come from Godot's current camera or `AudioListener3D`, so `listen` should get the place of that one.
const Bank := preload("../audio/bank.gd")
const Outdoors := preload("../audio/outdoors.gd")
const Flight := preload("flight.gd")

# A sound starts now: its name, where, and its playback level in dB. For subtitles, for creatures that hear, for tests.
signal played(name: String, place: Vector3, volume: float)

const CLOSE := &"ReportClose" # the listener's own shots
const ROOM := &"ReportRoom" # everything of this script goes through it. The echo of the place
const DEEP := &"ReportDeep" # the weight: only what lies below 150 Hz
const CORNERS := [20500.0, 10000.0, 5000.0, 2500.0, 1250.0, 620.0] # Hz. One bus each, taken by distance and walls

# How loud at one metre, for play. A real rifle is some 70 dB above what can be mixed with anything.
const RIFLE := 88.0 # with the powder below. Ten times the powder is 10 dB more, as ten times the energy is
const POWDER := 0.0017 # kg, a .223
const QUIET := -31.0 # what a suppressor takes off the muzzle. Published for real ones: some 20 to 35 dB
const ASIDE := 9.5 # dB. Somebody else's gun 3 m away is as loud as the listener's own: levels stop at what can be played, a real one does not
const CRACK := 86.0 # of a 4 g bullet, one metre from its way
const LEVEL := {
	"explosion": 97.0, "explosion_m67": 97.0, "explosion_far": 97.0, "bow_release": 66.0, "spark": 68.0, "case_fall": 58.0,
	"scope_click": 46.0, "bolt_open": 60.0, "bolt_close": 62.0, "magazine_out": 58.0, "magazine_in": 60.0, "breath_in": 47.0,
	"breath_out": 47.0, "cloth": 46.0, "ricochet": 80.0, "hammer_click": 54.0, "hammer_cock": 56.0, "slide_rack": 62.0, "pump_back": 64.0,
	"pump_forward": 64.0, "grenade_bounce": 62.0, "smoke_pop": 72.0, "blade_hit_metal": 74.0,
}
# The powder of the gun that was recorded, kg. A bang lasts longer by the cube root of its charge (Hopkinson's rule for blasts),
# so another gun's bang is the recording played that much slower or faster. Loads as usual for these cartridges.
const RECORDED := {"shot_556": 0.0017, "shot_308": 0.0029, "shot_9mm": 0.0004, "shot_38": 0.00035, "shot_12ga": 0.0019, "shot_heavy": 0.0028, "shot_45": 0.00035}
const FAR := {"explosion": "explosion_far", "explosion_m67": "explosion_far"} # any other bang is `shot_far` from far away
# What is heard when a bullet lands: names in order of preference, and the level for 1000 J.
const STRIKES := {
	"metal": [["hit_metal", "blade_hit_metal"], 86.0], "steel": [["hit_metal", "blade_hit_metal"], 86.0], "wood": [["hit_wood", "club_hit"], 80.0], "stone": [["hit_stone", "grenade_bounce"], 82.0],
	"earth": [["hit_earth", "club_hit"], 77.0], "water": [["hit_water", "blade_hit_soft"], 79.0], "glass": [["hit_glass", "hit_stone"], 82.0],
	"cloth_body": [["hit_body", "blade_hit_soft"], 72.0],
}
const LIKE := {"concrete": "stone", "brick": "stone", "plaster": "stone", "soil": "earth", "sand": "earth", "grass": "earth", "body": "cloth_body"}
const FADE := 0.15 # s. A shot of a burst gives way to the next in this time, only the last keeps its tail
const LONE := 0.2 # s without another shot until the land answers. As the trees did where `shot_roll` was recorded
const NEAR := 12 # players without a place, for what is at the ear
const FAST := 0.034 # s between shots below which single ones are not told apart and a loop is played

var most := 24 # voices at once. Set it before `setup`
var air := Flight.air_at() # the same as the flight's
var cracks := true # false where a game connects `flight.cracked` to `crack`, which also knows what stood in the bullet's way
var walls := Callable() # place -> 0 in sight of the listener to 1 behind a shut house, asked when a sound starts
var weight := 1.0 # of the low end under the listener's own shots, 0 for none
var ducking := 1.0 # how far the world goes down after a loud bang, 0 for not at all
var room := 0.0: # 0 an open field to 1 a narrow street or a hall
	set(value):
		room = clampf(value, 0.0, 1.0)
		_room()

static var _alive := 0 # Reports in the tree. The buses outlive them

var bank: Bank
var ear := Transform3D.IDENTITY
var time := 0.0
var _waiting: Array[Dictionary] = [] # what is still on its way, soonest first
var _voices: Array[Dictionary] = []
var _rows: Array[Dictionary] = [] # guns firing now
var _plain: Array[Node] = []
var _placed: Array[Node] = []
var _ducks := {} # bus -> its AudioEffectAmplify
var _out := [] # the buses it ducked when it was taken out of the tree
var _down := 0.0
var _hold := 0.0
var _ways := {}
var _tears := {}


func setup(source: Bank) -> void:
	bank = source
	Bank.protect()
	_bus(ROOM, &"Master")
	_bus(CLOSE, ROOM)
	var low := AudioEffectLowPassFilter.new()
	low.cutoff_hz = 150.0
	low.db = AudioEffectFilter.FILTER_12DB
	low.resonance = 0.3
	_bus(DEEP, ROOM, low)
	for i in CORNERS.size():
		var filter := AudioEffectLowPassFilter.new()
		filter.cutoff_hz = CORNERS[i]
		filter.db = AudioEffectFilter.FILTER_12DB
		filter.resonance = 0.3
		_bus(_band(i), ROOM, filter if i > 0 else null)
	# One echo for all: a second Report takes over what the first one set.
	if _alive > int(is_inside_tree()) and room == 0.0 and AudioServer.get_bus_effect_count(AudioServer.get_bus_index(ROOM)):
		room = _heard_room()
	else: _room()
	for i in NEAR:
		_plain.append(AudioStreamPlayer.new())
		add_child(_plain[i])
	for i in most:
		var player := AudioStreamPlayer3D.new()
		player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED # worked out here, once, when a sound starts
		player.attenuation_filter_cutoff_hz = 20500.0
		player.panning_strength = 0.8
		_placed.append(player)
		add_child(player)
	for i in range(1, AudioServer.bus_count):
		if not str(AudioServer.get_bus_name(i)).begins_with("Report"): duck(AudioServer.get_bus_name(i))


# Makes a bus of the game go down for a moment after a loud bang. `setup` does it for all that exist by then, but never for Master, which
# carries the shots too. It is an effect at the end of that bus: the volume a player has set is never touched.
func duck(bus: StringName) -> void:
	var i := AudioServer.get_bus_index(bus)
	if i <= 0 or _ducks.has(bus): return
	var turn := AudioEffectAmplify.new()
	AudioServer.add_bus_effect(i, turn)
	_ducks[bus] = turn
	_quieten()


# Gives the game's buses back as they were.
func _exit_tree() -> void:
	for bus in _ducks:
		var i := AudioServer.get_bus_index(bus)
		if i < 0: continue
		for k in range(AudioServer.get_bus_effect_count(i) - 1, -1, -1):
			if AudioServer.get_bus_effect(i, k) == _ducks[bus]: AudioServer.remove_bus_effect(i, k)
	_out = _ducks.keys()
	_ducks.clear()
	# The next place does not begin with the echo of this one.
	_alive -= 1
	var i := AudioServer.get_bus_index(ROOM)
	if _alive == 0 and i >= 0 and AudioServer.get_bus_effect_count(i): AudioServer.set_bus_effect_enabled(i, 0, false)


func _enter_tree() -> void:
	_alive += 1
	if bank and room > 0.0: _room()
	for bus in _out: duck(bus)
	_out = []


# A menu over a paused game is heard as loud as ever.
func _notification(what: int) -> void:
	if what != NOTIFICATION_PAUSED: return
	_down = 0.0
	_quieten()


func listen(place: Transform3D) -> void:
	ear = place


# Works out while loading what would else cost some 10 ms at the first shots of a gun.
func prepare(sheet: Dictionary) -> void:
	if _supersonic(sheet): _way(sheet.load)
	if sheet.get("feed", {}).get("bolt_time", 1.0) < FAST: _tear(_clip(sheet), sheet.feed.bolt_time, _pitch(sheet))


# A shot that leaves `at` towards `way` now. `own` for the listener's own gun.
func shot(sheet: Dictionary, at: Vector3, way: Vector3, own := false) -> void:
	if not bank: return
	var load: Dictionary = sheet.get("load", {})
	var powder: float = load.get("powder", 0.0)
	var name := _clip(sheet)
	var quiet: bool = powder > 0.0 and load.get("gas", 1.75) == 0.0
	var level := RIFLE + 10.0 * log(powder / POWDER) / log(10.0) if powder > 0.0 else float(LEVEL.get(name, 70.0))
	_wait({"kind": "bang", "due": time + (0.0 if own else at.distance_to(ear.origin) / air.sound), "name": name, "at": at, "own": own,
			"level": level + (QUIET if quiet else 0.0), "pitch": _pitch(sheet), "quiet": quiet, "every": sheet.get("feed", {}).get("bolt_time", 1.0),
			"answer": level - (17.0 if quiet else 0.0) if powder > 0.0 and (not quiet or _supersonic(sheet)) else 0.0})
	if own or not cracks or not _supersonic(sheet): return
	var heard := passing(load, at, way, ear.origin)
	if heard.is_empty(): return
	_crack(load, heard.place, time + heard.time)


# For `flight.cracked`. Set `cracks` to false then, or it is heard twice.
func crack(shot: Dictionary, place: Vector3, wait: float) -> void:
	_crack(shot.load, place, time + wait)


# What a bullet hits. `energy` in joules, as `flight.struck` gives it. `glance` from 0 straight on to 1 along the surface: how likely it
# whines away, if it is stone or metal.
func strike(surface: String, at: Vector3, energy: float, glance := 0.0) -> void:
	if not bank: return
	var row: Array = STRIKES[LIKE.get(surface, surface)] if STRIKES.has(LIKE.get(surface, surface)) else STRIKES.stone
	var due: float = time + at.distance_to(ear.origin) / air.sound
	# A load of shot is not nine sounds.
	var same := _waiting.filter(func(e): return e.kind == "hit" and absf(e.due - due) < 0.03 and e.at.distance_to(at) < 2.0)
	if same.size() >= 2: return
	for name in row[0]:
		if not bank.clips.has(name): continue
		_wait({"kind": "hit", "due": due, "name": name, "at": at, "level": row[1] + 7.0 * log(maxf(energy, 1.0) / 1000.0) / log(10.0),
				"pitch": randf_range(0.92, 1.08)})
		break
	if surface == "steel" and bank.clips.has("steel"): # a thick plate that hangs rings on. `metal` is sheet, as on a car, and does not
		_wait({"kind": "small", "due": due, "name": "steel", "at": at, "level": 90.0 + 5.0 * log(maxf(energy, 1.0) / 1000.0) / log(10.0), "pitch": randf_range(0.95, 1.05)})
	if bank.clips.has("ricochet") and row in [STRIKES.stone, STRIKES.metal, STRIKES.steel] and randf() < glance:
		_wait({"kind": "small", "due": due + 0.01, "name": "ricochet", "at": at, "level": LEVEL.ricochet, "pitch": randf_range(0.9, 1.1)})


# A small sound at the ear: `scope_click`, `bolt_open`, `magazine_in`, `breath_in`. Nothing happens for a name the bank lacks.
func near(name: String) -> void:
	if bank and bank.clips.has(name): _play(name, _plain, ear.origin, Bank.gain(LEVEL.get(name, 58.0)), ROOM, randf_range(0.97, 1.03))


# Any other sound of the bank somewhere: a case that falls, an explosion.
func at(name: String, place: Vector3) -> void:
	if not bank or not bank.clips.has(name): return
	var level: float = LEVEL.get(name, 60.0)
	var event := {"kind": "small", "due": time + place.distance_to(ear.origin) / air.sound, "name": name, "at": place, "level": level, "pitch": randf_range(0.96, 1.04)}
	if FAR.has(name): event.merge({"kind": "bang", "own": false, "quiet": false, "every": 1.0, "answer": 0.0, "pitch": 1.0}, true)
	_wait(event)


# How many sound now, how far the world is down in dB.
func voices() -> int: return _voices.size()
func ducked() -> float: return _down


# When and from where the crack of a bullet reaches `there`: {} if never. The crack leaves every point of the fast part of the way, and what is
# heard is the earliest of it. The same as `flight.cracked`, but known at once and without what stands in the way. The drop is left out.
func passing(load: Dictionary, from: Vector3, way: Vector3, there: Vector3) -> Dictionary:
	var row: Array = _way(load)
	var far: PackedFloat64Array = row[0]
	way = way.normalized()
	var along := way.dot(there - from)
	var aside := (there - from - way * along).length()
	if far.size() < 2: return {}
	# Between two points of the way the bullet keeps its speed, and the earliest sound leaves at the Mach angle. The later the piece, the later
	# its own best place lies before it: halve until it lies within.
	var low := 1
	var high := far.size() - 1
	var best := 0.0
	while true:
		var i := (low + high) / 2
		var slow: float = air.sound * (row[1][i] - row[1][i - 1]) / (far[i] - far[i - 1])
		best = along - aside * slow / sqrt(maxf(1.0 - slow * slow, 1e-9))
		if best < far[i - 1] and i > low: high = i - 1
		elif best > far[i] and i < high: low = i + 1
		else:
			# Earliest from the muzzle: behind the cone. Earliest from the end: too slow before it came past.
			if (i == 1 and best < 0.02) or (i == far.size() - 1 and best > far[i] - 0.02): return {}
			best = clampf(best, far[i - 1], far[i])
			return {"place": from + way * best, "time": lerpf(row[1][i - 1], row[1][i], (best - far[i - 1]) / (far[i] - far[i - 1])) + Vector2(along - best, aside).length() / air.sound}
	return {}


# Metres and seconds of a bullet until it is slower than sound, by the flight's own drag.
func _way(load: Dictionary) -> Array:
	var key := [load.speed, load.get("bc", 0.0), load.get("drag", ""), air.sound, air.density]
	if _ways.has(key): return _ways[key]
	var far := PackedFloat64Array([0.0])
	var when := PackedFloat64Array([0.0])
	var state := [Vector3.ZERO, Vector3(0, 0, -load.speed)]
	while state[1].length() > air.sound and far.size() < 400:
		state = Flight.step(load, state[0], state[1], Flight.TICK, air, Vector3.ZERO, Vector3.ZERO)
		if state[1].length() <= air.sound: break
		far.append(-state[0].z)
		when.append(far.size() * Flight.TICK - Flight.TICK)
	_ways[key] = [far, when]
	return _ways[key]


func _supersonic(sheet: Dictionary) -> bool:
	return sheet.has("load") and sheet.load.has("bc") and sheet.load.get("speed", 0.0) > air.sound


func _clip(sheet: Dictionary) -> String:
	var name: String = sheet.get("shot", sheet.get("sound", ""))
	if name and bank.clips.has(name): return name
	return "shot_heavy" if sheet.get("load", {}).get("powder", 0.0) > 0.0024 and bank.clips.has("shot_heavy") else "shot_556"


func _pitch(sheet: Dictionary) -> float:
	var powder: float = sheet.get("load", {}).get("powder", 0.0)
	return clampf(pow(RECORDED.get(_clip(sheet), powder) / powder, 1.0 / 3.0), 0.6, 1.25) if powder > 0.0 else 1.0


func _crack(load: Dictionary, place: Vector3, due: float) -> void:
	if not bank or not bank.clips.has("crack"): return
	_wait({"kind": "crack", "due": due, "name": "crack", "at": place, "level": CRACK + 6.7 * log(load.mass / 0.004) / log(10.0), "pitch": randf_range(0.93, 1.07)})


# --- in time

func _process(dt: float) -> void:
	tick(dt)


# What falls due plays, at the same moment whatever the frames: the nearer frame takes it, and after a stall a sound that is over is not made up for.
func tick(dt: float) -> void:
	time += dt
	while _waiting and _waiting[0].due <= time + minf(dt, 0.05) * 0.5: _start(_waiting.pop_front())
	for row in _rows.duplicate():
		if row.answer > 0.0 and row.last + LONE <= time + minf(dt, 0.05) * 0.5:
			var late: float = time - row.last - LONE
			row.event.from = late if late > 0.1 else 0.0
			_place("shot_roll", row.event, row.answer, row.at.distance_to(ear.origin))
			row.answer = 0.0
		if time - row.last < (2.5 * row.every + minf(dt, 0.1) if row.tear else 1.0): continue
		if row.tear:
			# The barrels stop: the loop gives way to one whole shot with its tail.
			row.tear.fade = time
			row.tear.over = 0.05
			row.tear = null
			var last: Dictionary = row.event
			_bang(last, row, last.at.distance_to(ear.origin))
		else: _rows.erase(row)
	for voice in _voices.duplicate():
		if time < voice.end and voice.player.playing:
			if time > voice.fade:
				var part: float = (time - voice.fade) / voice.over
				if part >= 1.0: _drop(voice)
				else: voice.player.volume_db = voice.volume - 50.0 * part
			voice.now = _loud(voice)
		else: _drop(voice)
	if _down > 0.0:
		var left := dt
		if _hold > 0.0:
			left = maxf(0.0, dt - _hold)
			_hold = maxf(0.0, _hold - dt)
		_down = maxf(0.0, _down - 18.0 * left) # dB a second
		_quieten()


func _wait(event: Dictionary) -> void:
	event.late = time # what is due at once is not late, however long the last frame was
	event.due = maxf(event.due, time)
	var i := _waiting.size()
	while i > 0 and _waiting[i - 1].due > event.due: i -= 1
	_waiting.insert(i, event)
	if event.due <= time: _start(_waiting.pop_at(i))


func _start(event: Dictionary) -> void:
	var far: float = event.at.distance_to(ear.origin)
	var late := maxf(0.0, time - maxf(event.due, event.late))
	event.from = late if late > 0.1 else 0.0
	match event.kind:
		"bang": _burst(event, far)
		"crack":
			# A shock wave loses 15 dB for ten times the way, not 20 (Whitham).
			var row := _row(event, 0.03)
			if row.is_empty(): return
			_give_way(row, 0.06)
			var loud: float = event.level + Bank.spread(maxf(far, 1.0)) * 0.25
			_keep(row, _place("crack", event, loud, far * 0.5))
			row.answer = loud - 14.0
		_: _place(event.name, event, event.level, far)


# The burst that a shot belongs to: the same sound from about the same place, not long ago. {} if it came too soon after the last to be told apart.
func _row(event: Dictionary, least: float) -> Dictionary:
	for row in _rows:
		if row.name != event.name or row.own != event.get("own", false) or row.at.distance_to(event.at) > 4.0: continue
		if time - event.from - row.last < least:
			row.last = maxf(row.last, event.due)
			row.count += 1
			return {}
		row.at = event.at
		row.last = event.due
		row.answer = 0.0
		row.count += 1
		row.event = event
		return row
	_rows.append({"name": event.name, "own": event.get("own", false), "at": event.at, "last": event.due, "count": 1, "tear": null, "voices": [], "answer": 0.0,
			"every": event.get("every", 1.0), "event": event})
	return _rows[-1]


func _burst(event: Dictionary, far: float) -> void:
	var row := _row(event, 0.008)
	if row.is_empty() or (row.tear and _voices.has(row.tear)): return # a loop that had to make room starts again
	if row.every < FAST and row.count >= 3:
		_give_way(row, 0.05)
		var loop := _tear(event.name, row.every, event.pitch)
		var level: float = event.level - 5.0 # it is loud all the time, a shot for a moment
		if event.own: row.tear = _voice(loop, event.name, _plain, event.at, Bank.gain(level), CLOSE, event.pitch, 0.0)
		else: row.tear = _voice(loop, event.name, _placed, event.at, _volume(level + ASIDE, event.at, far), _band(_which(event.at, far)), event.pitch, 0.0)
		if event.own: _press(level)
		return
	_give_way(row, FADE)
	_bang(event, row, far)


func _bang(event: Dictionary, row: Dictionary, far: float) -> void:
	var name: String = event.name
	if event.own:
		var volume := Bank.gain(event.level)
		# A suppressor lets the thump out and keeps the edge.
		_keep(row, _play(name, _plain, event.at, volume, _band(3) if event.quiet else CLOSE, event.pitch * randf_range(0.98, 1.02), event.from))
		if weight > 0.0 and bank.clips.has("explosion") and event.answer > 0.0:
			var deep := _play("explosion", _plain, event.at, volume + (-4.0 if event.quiet else 4.0) + linear_to_db(weight), DEEP, clampf(event.pitch * 1.1, 0.6, 1.3), event.from)
			if deep:
				deep.fade = time + 0.25
				deep.over = 0.5
			_keep(row, deep)
	else:
		# From afar the recording of a far bang takes over: no filter makes that roll out of a near one.
		var share := smoothstep(80.0, 400.0, far) if not event.quiet else 0.0
		var other: String = FAR.get(name, "shot_far")
		if not bank.clips.has(other) or not (FAR.has(name) or RECORDED.has(name)): share = 0.0
		if share < 0.98: _keep(row, _place(name, event, event.level + ASIDE + linear_to_db(sqrt(1.0 - share)), far))
		if share > 0.02: _keep(row, _place(other, event, event.level + ASIDE + linear_to_db(sqrt(share)), far * 0.5))
	_press(event.level - (0.0 if event.own else maxf(0.0, Bank.spread(maxf(far, 1.0)) - ASIDE)))
	# The land answers, once nobody fires on.
	if event.answer > 0.0 and (event.own or far < 80.0): row.answer = event.answer - 9.0 + (0.0 if event.own else ASIDE)


# The shots before give way, so that tails do not become noise.
func _give_way(row: Dictionary, over: float) -> void:
	for voice in row.voices:
		if voice.fade <= time: continue
		voice.fade = time
		voice.over = over
	row.voices = row.voices.filter(func(v): return _voices.has(v))


func _keep(row: Dictionary, voice) -> void:
	if voice: row.voices.append(voice)


# --- one sound

func _place(name: String, event: Dictionary, level: float, dull: float) -> Variant:
	var far: float = event.at.distance_to(ear.origin)
	return _play(name, _placed, event.at, _volume(level, event.at, far), _band(_which(event.at, dull)), event.pitch, event.from)


func _volume(level: float, at: Vector3, far: float) -> float:
	return minf(Bank.gain(level - Bank.spread(maxf(far, 1.0)) - 14.0 * _shut(at)), 12.0)


func _shut(at: Vector3) -> float:
	return clampf(walls.call(at), 0.0, 1.0) if walls.is_valid() else 0.0


# Which low-pass. Air takes 11.7 dB off 8 kHz in 100 m and 0.97 off 2 kHz (ISO 9613-2, 10 degrees, 70 percent humidity, from memory): the corner is where 6 dB
# are gone. A wall closes it further, as Outdoors does.
func _which(at: Vector3, far: float) -> int:
	var corner := minf(8000.0 * pow(6.0 / (0.117 * maxf(far, 1.0)), 0.55), Outdoors.corner(_shut(at)))
	var best := 0
	for i in CORNERS.size():
		if absf(log(CORNERS[i] / corner)) < absf(log(CORNERS[best] / corner)): best = i
	return best


func _play(name: String, players: Array[Node], at: Vector3, volume: float, bus: StringName, pitch := 1.0, from := 0.0) -> Variant:
	if volume < -55.0 or not bank.clips.has(name): return null
	return _voice(bank.take(name).stream, name, players, at, volume, bus, pitch, from)


# The loudest win: with no voice left the faintest gives way, or the new one is not heard at all.
func _voice(stream: AudioStreamWAV, name: String, players: Array[Node], at: Vector3, volume: float, bus: StringName, pitch: float, from: float) -> Variant:
	var loop := stream.loop_mode != AudioStreamWAV.LOOP_DISABLED
	if not loop and from >= stream.get_length() / pitch: return null
	var player: Node = null
	for one in players:
		if not one.has_meta("busy"):
			player = one
			break
	if not player or _voices.size() >= most:
		var faintest: Dictionary = {}
		for voice in _voices:
			if not player and not players.has(voice.player): continue
			if faintest.is_empty() or voice.now < faintest.now: faintest = voice
		if faintest.is_empty() or faintest.now >= volume: return null
		if not player: player = faintest.player
		_drop(faintest)
	player.set_meta("busy", true)
	player.stream = stream
	player.volume_db = volume
	player.pitch_scale = pitch
	player.bus = bus
	if player is AudioStreamPlayer3D: player.global_position = at
	player.play(from * pitch)
	var voice := {"player": player, "name": name, "volume": volume, "now": volume, "since": time, "fade": INF, "over": 1.0,
			"end": INF if loop else time - from + stream.get_length() / pitch}
	_voices.append(voice)
	played.emit(name, at, volume)
	return voice


# A bang has died away by some 30 dB when its recording ends.
func _loud(voice: Dictionary) -> float:
	var gone: float = 0.0 if voice.end == INF else 30.0 * (time - voice.since) / maxf(voice.end - voice.since, 0.01)
	return voice.volume - gone - (50.0 * (time - voice.fade) / voice.over if time > voice.fade else 0.0)


func _drop(voice: Dictionary) -> void:
	voice.player.stop()
	voice.player.remove_meta("busy")
	_voices.erase(voice)


# Shots too fast to be told apart, laid over each other to the sample: frames would make them stutter. 0.64 s out of the same recordings.
func _tear(name: String, every: float, pitch: float) -> AudioStreamWAV:
	var key := "%s %.4f %.3f" % [name, every, pitch]
	if _tears.has(key): return _tears[key]
	var rate := int(bank.stream(name).mix_rate)
	var step := int(every * rate * pitch) # it is played at that pitch
	var count := maxi(8, int(0.64 / every))
	var long := int(0.07 * rate)
	var takes: Array[PackedFloat32Array] = []
	for i in bank.clips[name].size():
		var from: AudioStreamPlayback = bank.stream(name, i).instantiate_playback()
		from.start()
		var raw: PackedVector2Array = from.mix_audio(rate / AudioServer.get_mix_rate(), long)
		var one := PackedFloat32Array()
		one.resize(long)
		for k in mini(long, raw.size()): one[k] = raw[k].x * (1.0 - k / float(long))
		takes.append(one)
	var sum := PackedFloat32Array()
	sum.resize(step * count)
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(key)
	for n in count:
		var one := takes[n % takes.size()]
		var loud := dice.randf_range(0.8, 1.0)
		for k in long: sum[(n * step + k) % sum.size()] += one[k] * loud
	var top := 0.0
	var power := 0.0
	for x in sum:
		top = maxf(top, absf(x))
		power += x * x
	var scale := minf(0.1 / maxf(sqrt(power / sum.size()), 1e-4), 0.97 / maxf(top, 1e-4)) # as loud as the other clips of a bank
	var bytes := PackedByteArray()
	bytes.resize(sum.size() * 2)
	for k in sum.size(): bytes.encode_s16(k * 2, int(sum[k] * scale * 32767.0))
	var out := AudioStreamWAV.new()
	out.format = AudioStreamWAV.FORMAT_16_BITS
	out.mix_rate = rate
	out.data = bytes
	out.loop_mode = AudioStreamWAV.LOOP_FORWARD
	out.loop_end = sum.size()
	_tears[key] = out
	return out


# --- buses

func _bus(name: StringName, to: StringName, effect: AudioEffect = null) -> void:
	if AudioServer.get_bus_index(name) >= 0: return
	var i := AudioServer.bus_count
	AudioServer.add_bus(i)
	AudioServer.set_bus_name(i, name)
	AudioServer.set_bus_send(i, to)
	if effect: AudioServer.add_bus_effect(i, effect)


func _band(i: int) -> StringName:
	return StringName("Report%d" % i)


func _heard_room() -> float:
	var i := AudioServer.get_bus_index(ROOM)
	return pow(AudioServer.get_bus_effect(i, 0).wet / 0.4, 2.0) if AudioServer.is_bus_effect_enabled(i, 0) else 0.0


func _room() -> void:
	var i := AudioServer.get_bus_index(ROOM)
	if i < 0: return
	if AudioServer.get_bus_effect_count(i) == 0: AudioServer.add_bus_effect(i, AudioEffectReverb.new())
	var echo: AudioEffectReverb = AudioServer.get_bus_effect(i, 0)
	echo.dry = 1.0
	echo.wet = 0.4 * sqrt(room)
	echo.room_size = lerpf(0.35, 0.82, room)
	echo.damping = lerpf(0.8, 0.45, room)
	echo.hipass = 0.05
	echo.predelay_msec = lerpf(60.0, 18.0, room)
	echo.predelay_feedback = 0.25 * room
	AudioServer.set_bus_effect_enabled(i, 0, room > 0.0)


# After a bang of so many dB at the ear the world is down for a moment. Another one never adds to it, the deeper counts.
func _press(level: float) -> void:
	var deep := clampf((level - 78.0) * 0.7, 0.0, 14.0) * ducking
	if deep <= 0.0: return
	if deep >= _down: _hold = 0.12
	_down = maxf(_down, deep)
	_quieten()


func _quieten() -> void:
	for bus in _ducks:
		_ducks[bus].volume_db = -_down
		var i := AudioServer.get_bus_index(bus)
		for k in AudioServer.get_bus_effect_count(i) if i >= 0 else 0:
			if AudioServer.get_bus_effect(i, k) == _ducks[bus]: AudioServer.set_bus_effect_enabled(i, k, _down > 0.0)
