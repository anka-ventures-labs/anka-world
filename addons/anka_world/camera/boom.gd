extends RefCounted
## A follow camera's arm that shortens for walls without jumping.
##
## Testing one ray and taking the last clear step makes the view snap
## whenever a corner crosses it, and a shoulder offset that is either on or
## off jumps sideways. Here the arm also feels to both sides, so it starts
## to shorten before a wall arrives, and its length and offset are eased.
## It draws in quickly, since the alternative is a view from inside a wall,
## and lets out slowly.

## Metres between tests along a ray.
const STRIDE := 0.22
## Degrees to either side that are felt, and how much arm a wall there may
## leave per degree. A steeper slope reacts later.
const WHISKERS := [4.0, 9.0, 18.0, 28.0]
const SLOPE := 0.105

var shortest := 0.48
## How fast the arm follows, in 1/s: in, out and across.
var draw_in := 16.0
var let_out := 3.4
var sidestep := 9.0
## Metres a second, and more the deeper, when a wall is already in the way.
var hurry := 9.0
## Farthest a turn is felt ahead, in degrees.
var foresight := 45.0

var length := 0.0
var offset := 0.0
var _speed := 0.0
var _slide := 0.0
var _set := false
var _ray := Vector3.BACK
var _turn := 0.0


## Forget the last frame, for a cut.
func reset() -> void:
	_set = false


# Clear metres from `from` along `ray`, no more than `most`.
static func reach(clear: Callable, from: Vector3, ray: Vector3, most: float) -> float:
	var steps := maxi(1, ceili(most / STRIDE))
	var last := 0.0
	for i in range(1, steps + 1):
		var at := most * i / steps
		if clear.call(from + ray * at):
			last = at
			continue
		var high := at
		for k in 5:
			var mid := (last + high) * 0.5
			if clear.call(from + ray * mid): last = mid
			else: high = mid
		return last
	return most


## The eye behind `focus`. `ray` points from the focus to the eye and turns
## about the vertical; `side` is a unit vector to the shoulder. `clear`
## takes a world point and says whether a camera fits there. After reset() it
## cuts straight to the answer. A `dt` of zero asks again without moving on.
func place(clear: Callable, focus: Vector3, ray: Vector3, most: float, side: Vector3, shoulder: float, dt: float) -> Vector3:
	var cut := not _set
	if cut: offset = 0.0
	var goal := _along(clear, focus, ray, side, 0.0, most)
	var hard := goal
	# Easing in lags a steady turn by two time constants. Feel that far ahead,
	# so the arm is short by the time the wall is behind the eye.
	var flat := Vector2(ray.x, ray.z).normalized()
	if dt > 0.0 and _set:
		var now := -flat.angle_to(Vector2(_ray.x, _ray.z)) / dt
		# A mouse reports in bursts. Forget a turn more slowly than it starts.
		_turn = now if absf(now) > absf(_turn) else lerpf(now, _turn, exp(-9.0 * dt))
	else:
		_turn = 0.0
	_ray = ray
	var ahead := clampf(-rad_to_deg(_turn) * 2.0 / draw_in, -foresight, foresight)
	for step in ceili(absf(ahead) / 7.0):
		goal = minf(goal, _along(clear, focus, ray, side, ahead * (step + 1) / ceilf(absf(ahead) / 7.0), goal))
	for angle in WHISKERS:
		var slack: float = angle * SLOPE
		if slack >= goal: break
		for way in [-1.0, 1.0]:
			var past: float = angle * way + (ahead if ahead * way > 0.0 else 0.0)
			var felt: float = _along(clear, focus, ray, side, past, goal - slack)
			goal = minf(goal, felt + slack)
	goal = clampf(goal, minf(shortest, most), most)
	hard = maxf(hard, minf(shortest, most))
	if cut:
		length = goal
		_speed = 0.0
	elif dt > 0.0:
		length = _ease(length, goal, draw_in if goal < length else let_out, dt, true)
		# Never stay behind a wall for more than a moment.
		if length > hard:
			# Something slim that passes in front is better let by than snapped
			# to. The eye itself may not be inside anything.
			var inside: bool = not clear.call(focus + ray * length + side * offset)
			length = move_toward(length, hard, (hurry + (24.0 if inside else 5.0) * (length - hard)) * dt)
	var eye := focus + ray * length
	# The shoulder draws in where there is a wall beside it.
	var room := reach(clear, eye, side * signf(shoulder), absf(shoulder)) * signf(shoulder) if shoulder != 0.0 else 0.0
	# A post that would pass between the head and the shoulder eye pulls the
	# eye back in line with the head, starting before it arrives.
	if shoulder != 0.0 and length > 0.0:
		for angle in [0.0, 12.0, 24.0]:
			var felt := _along(clear, focus, ray, side, angle * signf(shoulder), length, shoulder)
			room *= smoothstep(0.6 - angle * 0.02, 1.0, felt / length)
	# Close behind the head there is no shoulder to look over.
	room *= smoothstep(0.35, 1.3, length)
	if cut:
		offset = room
		_slide = 0.0
	elif dt > 0.0:
		offset = _ease(offset, room, sidestep, dt, false)
	_set = true
	return eye + side * offset


# Clear arm length `degrees` further round. The eye sits over the shoulder,
# so what matters is the line to there, not the one behind the head.
func _along(clear: Callable, focus: Vector3, ray: Vector3, side: Vector3, degrees: float, most: float, out := offset) -> float:
	var turn := deg_to_rad(degrees)
	var line := ray.rotated(Vector3.UP, turn) * most + side.rotated(Vector3.UP, turn) * out
	var full := line.length()
	if full < 0.001: return most
	return most * reach(clear, focus, line / full, full) / full


# Critically damped, so it starts and stops softly at any frame rate.
func _ease(value: float, goal: float, omega: float, dt: float, along: bool) -> float:
	var rate := _speed if along else _slide
	var x := value - goal
	var push := (rate + omega * x) * dt
	var fade := exp(-omega * dt)
	rate = (rate - omega * push) * fade
	if along: _speed = rate
	else: _slide = rate
	return goal + (x + push) * fade
