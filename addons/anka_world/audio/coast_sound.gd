extends Node3D
## The sea as one hears it from here: along its real shore, as loud as the waves are high, and quieter behind the edge of a cliff.
##
##   coast.setup(bank, shore, land)            # shore: what tools/landscape/shore.py wrote. land: anything with height_at(x, z)
##   coast.swell(1.6, 110.0)                   # height and length of the waves in metres
##   coast.sync(dt, ear, car_sound.loss)       # every frame. `loss` in dB for walls and glass
##
## How loud: 62.6 + 17.7 log10(height) dB(A), 30 m from the break. That is a line of ours through the spectra in figure 1 of Tollefsen and Byrne,
## Dependence of Airborne Surf Noise on Wave Height, Canadian Acoustics 39 (3), 2011, for waves from 0.4 to 1.5 m, heard 20 m from the high-water mark on a cliff
## 6 m high. We read the bands off, weighted them with A and took the break to be 30 m away: neither stands in the paper. Higher waves are guessed from it.
## A shore is many small sources. An edge in the way takes from each what Maekawa's rule says, more from the hiss than from the roar.
## A bank should have "shore", "foam" and "breaker". What it lacks is not heard.

const Bank := preload("bank.gd")
const Bed := preload("bed.gd")
const Outdoors := preload("outdoors.gd")
const NONE := -100.0
# Metres from the break at which surf was measured, as we take it.
const HEARD := 30.0
# The roar and the hiss: their share of the whole beside the water in dB(A), with the half decibel that
# air and level ground take on 30 m. Half of 343 m/s over their pitch (500 and 4000 Hz),
# and what the air takes for each metre at 15 degrees and 70 % humidity, by ISO 9613-1.
const SHARE: Array[float] = [-1.0, -5.0]
const HALF_WAVE: Array[float] = [0.343, 0.043]
const AIR: Array[float] = [0.0024, 0.027]
# An edge never takes more, by ISO 9613-2: some sound always comes round about, and wind from the sea bends it down.
const MOST := 20.0
# A sheltered shore still has the waves that bend into it.
const LEAST := 0.05
# Metres from the line of the shore within which nothing hides a wave: it breaks before it gets there.
const BREAKS := 10.0
# Metres between two looks at the ground, at most.
const GAP := 8.0
# Of how long a stretch one breaker is, and how much louder it is than its stretch on average.
const STRETCH := 30.0
const PEAK := 6.0

## How many spots of ground are looked at in a frame. All of the shore is gone round again and again, and what is far or faint is looked at less often.
var budget := 200
## dB(A) at the ear, and where from. `spread` is 0 when all comes from one side and 1 when it comes from all around.
var roar := NONE
var hiss := NONE
var from := Vector3.FORWARD
var spread := 1.0
var beds := {}
var waves: Array[AudioStreamPlayer3D] = []
# x, z, metres, and what of the energy a shore open to the swell would have here.
var _shore := PackedFloat32Array()
# How much longer the way over the ground was to each piece when it was last looked at.
var _more := PackedFloat32Array()
var _ground: Object
var _level := 0.0
var _bank: Bank
var _loud := NONE
var _period := 8.0
var _next := 0.0
var _coming := {}
var _high := 1.0
var _turn := 0
var _random := RandomNumberGenerator.new()
# One round along the shore: energy of roar and hiss, the way that it comes, and the stretch that is heard most.
var _i := 0
var _sum := [0.0, 0.0]
var _way := Vector3.ZERO
var _best := 0.0
var _best_at := Vector3.ZERO
var _best_level := NONE
var _near := Vector3.ZERO
var _near_level := NONE
var _ear := Vector3.INF
var _looked := 0


func setup(bank: Bank, shore: Dictionary, ground: Object) -> void:
	_bank = bank
	along(shore, ground)
	_random.seed = 7
	var out := Outdoors.setup()
	for name in ["shore", "foam"]:
		if bank.clips.has(name): beds[name] = Bed.new(bank, name, _player(out))
	if bank.clips.has("breaker"):
		for i in 3: waves.append(_player(out))


## Another shore, or other ground.
func along(shore: Dictionary, ground: Object) -> void:
	_level = shore.level
	_shore.clear()
	for row in shore.shore: _shore.append_array([row[0], row[1], row[2], maxf(row[3], LEAST) ** 0.885])
	var lent = ground.get("heights")
	_ground = lent if lent is Object and lent.has_method("height_at") else ground
	_more.resize(_shore.size() / 4)
	_forget()


## More of the same shore, or the whole world has moved by `by` under the ear: what is heard goes on, and changes as it is gone round again.
func carry_over(shore: Dictionary, ground: Object, by := Vector3.ZERO) -> void:
	var stood := _ear
	var heard := [roar, hiss, spread, _near, _near_level]
	_level = shore.level
	_shore.clear()
	for row in shore.shore: _shore.append_array([row[0], row[1], row[2], maxf(row[3], LEAST) ** 0.885])
	var lent = ground.get("heights")
	_ground = lent if lent is Object and lent.has_method("height_at") else ground
	_more.resize(_shore.size() / 4)
	_more.fill(0.0)
	_begin()
	roar = heard[0]
	hiss = heard[1]
	spread = heard[2]
	_near = heard[3] + by
	_near_level = heard[4]
	_ear = stood + by if stood.is_finite() else stood
	for player in waves: player.position += by


# Nothing of another shore, or of where one stood before, is heard any longer.
func _forget() -> void:
	stop()
	_coming = {}
	_next = _period
	_ear = Vector3.INF
	roar = NONE
	hiss = NONE
	spread = 1.0
	_near_level = NONE
	_begin()


func _begin() -> void:
	_i = 0
	_sum = [0.0, 0.0]
	_way = Vector3.ZERO
	_best = 0.0
	_best_level = NONE


func _player(out: StringName) -> AudioStreamPlayer3D:
	var player := AudioStreamPlayer3D.new()
	# The level is worked out here, for all the shore.
	player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
	player.attenuation_filter_cutoff_hz = 20500.0
	player.bus = out
	add_child(player)
	return player


## Significant height and length of the waves in metres. They fall as often as waves of that length do in deep water.
func swell(high: float, length: float) -> void:
	_loud = beside(high)
	_period = sqrt(TAU * maxf(length, 1.0) / 9.81)


## dB(A) at 30 m from a long shore on which waves of this height break.
static func beside(high: float) -> float:
	return 62.6 + 17.7 * log(maxf(high, 0.05)) / log(10.0)


## What an edge takes, in dB, from a sound whose way over it is `more` metres longer than straight. `more` is below zero for an edge that does not reach
## into the way.
static func edge(more: float, half_wave: float) -> float:
	return clampf(10.0 * log(maxf(3.0 + 20.0 * more / half_wave, 1.0)) / log(10.0), 0.0, MOST)


## How much longer the way becomes that sound takes over the ground from `a` to `b`, in metres. Below zero, all of it lies below the line of sight.
## What reaches over the line for GAP metres is seen, for a long way for a fortieth of it, and then its highest part is looked for.
func detour(a: Vector3, b: Vector3) -> float:
	var long := a.distance_to(b)
	var gap := maxf(GAP, long * 0.025)
	var most := -INF
	var half := maxf(long * 0.5, 0.01)
	# An edge takes most near either end: close steps there, which grow toward the middle.
	var d := minf(2.0, half)
	var step := 1.2
	var top := 0.5
	var wide := 0.0
	while true:
		for t: float in ([d / long, 1.0 - d / long] if d >= BREAKS and d < half else [minf(d / maxf(long, 0.01), 0.5)]):
			var more := _over(a, b, t, long)
			if more > most:
				most = more
				top = t
				wide = step
		if d >= half: break
		d = minf(d + step, half)
		step = minf(step * 1.6, gap)
	if most <= 0.0: return most
	for k in 3:
		wide *= 0.5
		for t: float in [top - wide / long, top + wide / long]:
			if t * long < 1.0 or (1.0 - t) * long < BREAKS: continue
			var more := _over(a, b, t, long)
			if more > most:
				most = more
				top = t
	return most


func _over(a: Vector3, b: Vector3, t: float, long: float) -> float:
	var p := a.lerp(b, t)
	var over: float = _ground.height_at(p.x, p.z) - p.y
	_looked += 1
	return over * absf(over) * 0.5 / maxf(long * t * (1.0 - t), 0.01)


# Some more of the round, until `looks` spots of ground were looked at.
func _go(ear: Vector3, looks: int, all := false) -> bool:
	var count := _shore.size() / 4
	# Of what cannot be told from the rest, a fiftieth of it in all, the way is taken as it was found last.
	var worth := 10.0 ** (roar * 0.1) * 0.02 / count
	var loud := 10.0 ** (_loud * 0.1) * HEARD / PI
	_looked = 0
	while _i < count:
		var at := Vector3(_shore[_i * 4], _level + 1.0, _shore[_i * 4 + 1])
		var way := at - ear
		var far := maxf(way.length(), 6.0)
		var energy := loud * _shore[_i * 4 + 2] * _shore[_i * 4 + 3] / (far * far)
		if all or energy > worth: _more[_i] = detour(ear, at)
		var whole := 0.0
		for k in 2:
			var part := energy * 10.0 ** (0.1 * (SHARE[k] - AIR[k] * far - edge(_more[_i], HALF_WAVE[k])))
			_sum[k] += part
			whole += part
		_way += way / far * whole
		if whole > _best:
			_best = whole
			_best_at = at
			_best_level = _db(whole * STRETCH / _shore[_i * 4 + 2])
		_i += 1
		if _looked >= looks and _i < count: return false
	var sum: float = _sum[0] + _sum[1]
	roar = _db(_sum[0])
	hiss = _db(_sum[1])
	if sum > 0.0:
		spread = 1.0 - clampf(_way.length() / sum, 0.0, 1.0)
		if _way.length() > 1e-9: from = _way.normalized()
	# The stretch and how loud it is belong together, and both to a whole round.
	_near = _best_at
	_near_level = _best_level
	_begin()
	return true


static func _db(energy: float) -> float: return 10.0 * log(maxf(energy, 1e-10)) / log(10.0)


## All of the shore at once, for whoever cannot wait for a round: after a jump, and in tests.
func listen(ear: Vector3) -> void:
	_begin()
	if _shore.is_empty(): return
	_go(ear, 1 << 30, true)
	_ear = ear


func sync(dt: float, ear: Vector3, loss := 0.0) -> void:
	if dt <= 0.0 or _shore.is_empty() or _loud <= NONE: return
	if ear.distance_to(_ear) > 60.0:
		# Somewhere else: what was still to be heard there stays there.
		_forget()
		listen(ear)
	else:
		_go(ear, budget)
		_ear = ear
	# From all around it is heard in the middle, from one side there.
	for name in beds:
		beds[name].player.panning_strength = 0.8 * (1.0 - spread)
		beds[name].player.global_position = ear + from * 5.0
		beds[name].set_level((roar if name == "shore" else hiss) - loss, dt, 2.0)
	if waves.is_empty(): return
	_next -= dt
	if _coming.is_empty():
		_coming = _bank.take("breaker")
		# Heights of single waves spread as Rayleigh has it, about the significant one.
		_high = clampf(sqrt(-0.5 * log(maxf(_random.randf(), 1e-4))), 0.15, 1.8)
	if _next > _coming.peak: return
	_next += _period * _random.randf_range(0.8, 1.2)
	var level := _near_level + PEAK + 17.7 * log(_high) / log(10.0) - loss
	if Bank.gain(level) > -50.0:
		var player := waves[_turn]
		_turn = (_turn + 1) % waves.size()
		player.stream = _coming.stream
		player.volume_db = Bank.gain(level)
		player.global_position = ear + (_near - ear).normalized() * 5.0
		player.panning_strength = 0.8
		player.play()
	_coming = {}


func stop() -> void:
	for name in beds: beds[name].stop()
	for player in waves: player.stop()
