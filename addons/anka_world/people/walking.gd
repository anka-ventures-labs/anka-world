extends "standing.gd"
## Somebody of standing.gd who also walks: out of the stance, step by step along a path, and back into it. The steps are recorded with the way that they go, so the feet stay where they
## are set down.
##
##   var walker := Walking.new()
##   walker.open("res://assets/people/lookout/f03")     # a sheet with `walk` in it
##   walker.floor_ = func(p): return height_there       # if the ground is not level
##   walker.go(PackedVector3Array([here, corner, there]))
##   walker.step(delta)                                 # every drawn frame; `arrived` says that they stand at the end
##
## They turn as the path turns, so round off nothing: a corner is walked in half a metre. Begin a path ahead of them, for nobody turns on the spot. The number of steps is whole, and
## the stride a few hundredths longer or shorter than recorded to fit.

signal arrived
## Seconds in which they leave off what they are doing.
const LEAVE := 0.35
## How far ahead and behind the path is looked at for where they face.
const REACH := 0.45
const TURNS := 4.0
## Times the recorded pace, for who hurries.
var pace := 1.0
var floor_ := Callable()
var _path := PackedVector3Array()
var _long := 0.0
var _steps := 0
var _stride := 1.0
var _part := ""
var _gone := 0.0
# Of the way, before this part began, and how far ahead of its origin this part has the body.
var _gone_before := 0.0
var _baked := 0.0
var _fade := 0.0
var _y := NAN


func can_walk() -> bool:
	return sheet.has("walk")


func walks() -> bool:
	return _part != ""


## Metres that are left to go.
func left() -> float:
	return maxf(_long - _gone, 0.0) if walks() else 0.0


## Metres a second at the recorded pace.
func speed() -> float:
	return sheet.walk.on.gone[-1] / _lasts("on")


## Along these points, from where they stand. False if there is no walking for them, or too little way for it: then they stay.
func go(points: PackedVector3Array) -> bool:
	if not can_walk() or points.size() < 2: return false
	var way := 0.0
	for i in points.size() - 1: way += _flat(points[i], points[i + 1])
	var ends: float = sheet.walk.start.gone[-1] + sheet.walk.stop.gone[-1]
	if way < ends * 0.8: return false
	_path = points
	_long = way
	_steps = maxi(roundi((way - ends) / sheet.walk.on.gone[-1]), 0)
	_stride = way / (ends + _steps * sheet.walk.on.gone[-1])
	_gone = 0.0
	_gone_before = 0.0
	_leave()
	_part = "start"
	since = 0.0
	_place(0.0)
	return true


# What they did goes on for a moment while the next thing begins.
func _leave() -> void:
	set_instance_shader_parameter("before", get_instance_shader_parameter("row"))
	set_instance_shader_parameter("ahead", _baked)
	_fade = LEAVE
	set_instance_shader_parameter("fading", 1.0)


## At once somewhere on the way, for who comes into sight there.
func skip(metres: float) -> void:
	while walks() and _gone < minf(metres, _long - 0.01): step(0.1)
	_fade = 0.0
	set_instance_shader_parameter("fading", 0.0)


## Stands still where they are, as one does before a car.
func halt() -> void:
	if not walks(): return
	var here := at()
	_leave()
	_part = ""
	_baked = 0.0
	position = here
	doing = ""
	since = 0.0
	super.step(0.0)


## The way that they go, which their body follows a moment later. One metre long.
func ahead() -> Vector3:
	var way := (_at(minf(_gone + REACH, _long)) - _at(_gone)) * Vector3(1, 0, 1) if walks() else Vector3.ZERO
	return way.normalized() if way.length() > 0.05 else -basis.z


## The rest of a way that somebody stopped on, or walks. Without so many metres of it, if they take another way for those: then it begins with where they are all the same.
func rest(without := 0.0) -> PackedVector3Array:
	var out := PackedVector3Array([_at(_gone)])
	var way := 0.0
	for i in range(1, _path.size()):
		way += _flat(_path[i - 1], _path[i])
		if way > _gone + maxf(without, 0.05): out.append(_path[i])
	if out.size() == 1 and without > 0.0: out.append(_path[-1])
	return out


func _lasts(part: String) -> float:
	return (sheet.walk[part].frames - 1) / sheet.walk[part].rate


func step(dt: float) -> void:
	if _fade > 0.0:
		_fade = maxf(_fade - dt, 0.0)
		set_instance_shader_parameter("fading", smoothstep(0.0, LEAVE, _fade))
	if not walks():
		super.step(dt)
		return
	since += dt * pace
	while walks() and since >= _lasts(_part):
		since -= _lasts(_part)
		_gone_before += sheet.walk[_part].gone[-1] * _stride
		if _part == "stop":
			_stand()
			return
		if _part == "on": _steps -= 1
		_part = "on" if _steps > 0 else "stop"
	_place(dt)


func _stand() -> void:
	_gone = _long
	_baked = 0.0
	_put(0.05)
	_part = ""
	doing = ""
	var spare := since
	since = 0.0
	super.step(spare)
	arrived.emit()


func _place(dt: float) -> void:
	var row: Dictionary = sheet.walk[_part]
	var on := minf(since * row.rate, row.frames - 1.001)
	set_instance_shader_parameter("row", row.first + on)
	_baked = lerpf(row.gone[int(on)], row.gone[int(on) + 1], fposmod(on, 1.0))
	_gone = clampf(_gone_before + _baked * _stride, 0.0, _long)
	_put(dt)


# The body is ahead of the origin by itself, so the origin stays behind by as much.
func _put(dt: float) -> void:
	var here := _at(_gone)
	var ahead := (_at(minf(_gone + REACH, _long)) - _at(maxf(_gone - REACH, 0.0))) * Vector3(1, 0, 1)
	# Who stood facing another way comes round in the first steps.
	if ahead.length() > 0.01: rotation.y = rotate_toward(rotation.y, atan2(-ahead.x, -ahead.z), TURNS * dt)
	if floor_.is_valid():
		var y: float = floor_.call(here)
		# A kerb is stepped up in one stride and not in one frame.
		if not is_nan(y): _y = y if is_nan(_y) or absf(_y - y) > 0.5 else lerpf(_y, y, 1.0 - exp(-dt * 9.0))
	if not is_nan(_y): here.y = _y
	position = here + Basis(Vector3.UP, rotation.y).z * _baked


## Where they are, wherever the mesh has its origin.
func at() -> Vector3:
	return position - Basis(Vector3.UP, rotation.y).z * _baked if walks() else position


func _at(metres: float) -> Vector3:
	var way := 0.0
	for i in _path.size() - 1:
		var long := _flat(_path[i], _path[i + 1])
		if way + long >= metres and long > 0.0: return _path[i].lerp(_path[i + 1], (metres - way) / long)
		way += long
	return _path[-1]


static func _flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()
