extends RefCounted
## Where a pair of wipers stands, and how far the water on the glass has run. Radians, seconds. No drawing.
const MODES := ["Auto", "Off", "I", "II", "III", "IV"]
const OFF := 1

## Resting angle over the bottom of the glass, and half of the stroke.
var park := 0.054
var throw := 0.729
var mode := 0
var phase := 0.0
var rate := 0.0
var wait := 0.0
var park_age := 20.0
var last_rate := 1.0
var seconds := 0.0
# Summed here once a step: a change of speed must not move every drop that already ran.
var wind_seconds := 0.0
var front_travel: float:
	get:
		return -0.74 * seconds + 2.10 * wind_seconds
var angle: float:
	get:
		return park + throw * (1.0 - cos(phase))


func advance(dt: float, requested: int, rain: float, speed: float) -> void:
	seconds += dt
	wind_seconds += dt * minf(1.0, absf(speed) * 0.041)
	if mode != requested:
		mode = requested
		wait = 0.0
	# What is left of the step after the pause is the start of a stroke, or strokes would depend on the frame rate.
	var run := maxf(0, dt - wait)
	wait = maxf(0, wait - dt)
	park_age = minf(20, park_age + dt)
	var intermittent := mode == 2 or mode == 3
	var target := 0.0
	match mode:
		0:
			if rain > 0.07: target = 2.95 + 2.2 * rain + minf(1, absf(speed) * 0.028)
		2, 3: target = 4.15
		4: target = 4.22
		5: target = 6.48
	rate = 0.0 if wait > 0 else target
	if rate == 0 and phase > 0: rate = 5.0 # Finish the stroke after switching off or drying out.
	phase += run * rate
	if phase < TAU: return
	park_age = (phase - TAU) / rate
	last_rate = rate
	if intermittent: wait = maxf(0, (3.6 if mode == 2 else 1.4) - park_age)
	if intermittent or target == 0:
		phase = 0.0
		rate = 0.0
	else: phase = fmod(phase, TAU)
