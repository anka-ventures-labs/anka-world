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
const WHISKERS := [9.0, 18.0, 28.0]
const SLOPE := 0.105

var shortest := 0.48
## How fast the arm follows, in 1/s: in, out and across.
var draw_in := 16.0
var let_out := 3.4
var sidestep := 7.0
## Extra metres a second when a wall is already in the way.
var hurry := 5.0

var length := 0.0
var offset := 0.0
var _speed := 0.0
var _slide := 0.0
var _set := false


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
## takes a world point and says whether a camera fits there. A `dt` of zero
## cuts straight to the answer.
func place(clear: Callable, focus: Vector3, ray: Vector3, most: float, side: Vector3, shoulder: float, dt: float) -> Vector3:
	var goal := reach(clear, focus, ray, most)
	var hard := goal
	for angle in WHISKERS:
		var slack: float = angle * SLOPE
		if slack >= goal: break
		for way in [-1.0, 1.0]:
			var felt: float = reach(clear, focus, ray.rotated(Vector3.UP, deg_to_rad(angle * way)), goal - slack)
			goal = minf(goal, felt + slack)
	goal = clampf(goal, minf(shortest, most), most)
	hard = maxf(hard, minf(shortest, most))
	var cut := dt <= 0.0 or not _set
	if cut:
		length = goal
		_speed = 0.0
	else:
		length = _ease(length, goal, draw_in if goal < length else let_out, dt, true)
		# Never stay behind a wall for more than a moment.
		if length > hard:
			length = move_toward(length, hard, hurry * dt)
	var eye := focus + ray * length
	# The shoulder draws in where there is a wall beside it.
	var room := reach(clear, eye, side * signf(shoulder), absf(shoulder)) * signf(shoulder) if shoulder != 0.0 else 0.0
	# Close behind the head there is no shoulder to look over.
	room *= smoothstep(0.35, 1.3, length)
	if cut:
		offset = room
		_slide = 0.0
	else:
		offset = _ease(offset, room, sidestep, dt, false)
	_set = true
	return eye + side * offset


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
