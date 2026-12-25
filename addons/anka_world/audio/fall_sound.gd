extends Node3D
## Waterfalls as one hears them from here: as loud as their water has power, from where they land, and quieter behind an edge.
##
##   sound.setup(bank, coast)            # a bank with "fall". coast: a coast_sound.gd that knows the ground, or null where no ground hides anything
##   sound.along(falls)                  # rows of tools/landscape/falls.py, in the metres of the world. Again whenever the world moves or another stretch comes
##   sound.sync(dt, ear, loss)           # every frame. `loss` in dB for walls and glass
##
## How loud: a millionth of the power of the falling water becomes sound. That is reckoned from two measurements and is good to some 5 dB. Johnson and others, Renewable Energy 71 (2014),
## have 67 to 71 dB in a third of an octave 1.6 m from weirs with drops of about 2 m: at the one 12 m wide with a cubic metre a second that makes 103 dB of sound for 22 kW of water,
## if their figure is the mean of all bands. Vistnes and Bergli (arXiv 2106.08137) have 60 dB(A) 78 m from a dam 17 m wide, which is 106 dB of sound; its flow they do not say.
## Nobody has published it for a fall as high and thin as those that this was made for. Speaking for it: a jet that breaks up gives its power to the air as well as to the ground.

const Bank := preload("bank.gd")
const Bed := preload("bed.gd")
const Coast := preload("coast_sound.gd")
const Outdoors := preload("outdoors.gd")
const SHARE := 1e-6
## Those that are heard at one time: the loudest here.
const AT_ONCE := 2
# Half of the sound lies below 2 kHz and half above, by the recording. As in coast_sound.gd: half a wave length, and what the air takes for each metre.
const HALF_WAVE: Array[float] = [0.17, 0.043]
const AIR: Array[float] = [0.005, 0.027]

var beds: Array[Bed] = []
## dB(A) at the ear, of each fall, as it was found last.
var levels := PackedFloat32Array()
var _falls := []
var _coast: Coast
var _more := PackedFloat32Array()
var _turn := 0
# Which fall each bed plays, or -1.
var _plays: Array[int] = []


func setup(bank: Bank, coast: Coast = null) -> void:
	_coast = coast
	if not bank.clips.has("fall"): return
	for i in AT_ONCE:
		var player := AudioStreamPlayer3D.new()
		player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		player.attenuation_filter_cutoff_hz = 20500.0
		player.bus = Outdoors.setup()
		add_child(player)
		beds.append(Bed.new(bank, "fall", player))
		_plays.append(-1)


func along(falls: Array) -> void:
	# Those that stay are heard on, whatever comes or goes beside them.
	var was := {}
	for i in _falls.size(): was[_falls[i].id] = [i, levels[i], _more[i]]
	_falls = falls.duplicate()
	levels.resize(_falls.size())
	_more.resize(_falls.size())
	var now := {}
	for i in _falls.size():
		var old: Array = was.get(_falls[i].id, [-1, 0.0, -INF])
		levels[i] = old[1]
		_more[i] = old[2]
		if old[0] >= 0: now[old[0]] = i
	for k in beds.size():
		if _plays[k] >= 0: _plays[k] = now.get(_plays[k], -1)
		if _plays[k] < 0: beds[k].stop()


## dB of sound power that this much water makes, in cubic metres a second and metres.
static func power(flow: float, drop: float) -> float:
	return 120.0 + 10.0 * log(maxf(SHARE * 9810.0 * flow * drop, 1e-12)) / log(10.0)


## dB(A) at `ear`, with an edge in the way that makes it `more` metres longer.
static func heard(row: Dictionary, ear: Vector3, more := -INF) -> float:
	var end: Array = row.path[-1]
	var first: Array = row.path[0]
	var a := Vector3(end[0], end[1], end[2])
	var b := Vector3(first[0], first[1], first[2])
	# It lands as broad as it is, and the lower half is what sounds. Nobody gets nearer than that.
	var near := ear.distance_to(Geometry3D.get_closest_point_to_segment(ear, a, a.lerp(b, 0.5)))
	var far := sqrt(near * near + pow(0.5 * float(end[4]) + 1.0, 2.0))
	var part := 0.0
	for k in 2: part += 0.5 * 10.0 ** (-0.1 * (AIR[k] * far + (Coast.edge(more, HALF_WAVE[k]) if more > -INF else 0.0)))
	# Over ground, which gives back what goes down.
	return power(row.flow, row.drop) - 10.0 * log(TAU * far * far / part) / log(10.0)


func sync(dt: float, ear: Vector3, loss := 0.0) -> void:
	if beds.is_empty() or dt <= 0.0: return
	if not _falls.is_empty():
		_turn = (_turn + 1) % _falls.size()
		for i in _falls.size():
			# One look at the ground in a frame.
			if _coast and (i == _turn or _more[i] == -INF):
				var end: Array = _falls[i].path[-1]
				_more[i] = _coast.detour(ear, Vector3(end[0], end[1] + 1.0, end[2]))
			levels[i] = heard(_falls[i], ear, _more[i])
	var order := range(_falls.size())
	order.sort_custom(func(a, b): return levels[a] > levels[b])
	order = order.slice(0, beds.size())
	for k in beds.size():
		if _plays[k] >= 0 and not order.has(_plays[k]) and beds[k].level == 0.0: _plays[k] = -1
	for i in order:
		if _plays.has(i): continue
		var free := _plays.find(-1)
		if free >= 0: _plays[free] = i
	for k in beds.size():
		var i := _plays[k]
		if i < 0: continue
		var end: Array = _falls[i].path[-1]
		var way := Vector3(end[0], end[1], end[2]) + Vector3.UP * minf(2.0, _falls[i].drop * 0.3) - ear
		beds[k].player.global_position = ear + way.limit_length(5.0)
		# Beside it, it is everywhere.
		beds[k].player.panning_strength = 0.8 * smoothstep(1.0, 15.0, way.length())
		beds[k].set_level(levels[i] - loss if order.has(i) else -100.0, dt, 2.0)


func stop() -> void:
	for bed in beds: bed.stop()
