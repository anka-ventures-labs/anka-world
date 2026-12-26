extends RefCounted
## What a traffic light shows and when: a main road that stays green until somebody wants to cross it. No drawing: signals.gd shows it, and whoever drives asks `must_stop`.
##
##   var clock := Clock.new(Clock.times(20.1, 24.8))        # drivers come at 20 m/s, 24.8 m to walk
##   clock.call_()                                          # somebody presses the button
##   clock.step(dt)
##   clock.lamp()      "green", "amber" or "red" for the road
##   clock.walk()      "walk", "hurry" or "wait" for people, and clock.left() seconds of it
##
## The rules are those of the American manual (MUTCD) that most of the world's lights resemble: amber as long as a driver needs who can still stop, some seconds to set
## out, and the rest of the way at a slow walk.

const RESTS := "green"
## Seconds: how long the road has green at least, amber, everybody waits, set out, walk on, and everybody waits again.
var plan := {"green": 20.0, "amber": 4.3, "clear": 1.0, "walk": 7.0, "hurry": 23.0, "last": 2.0}
const ORDER := ["green", "amber", "clear", "walk", "hurry", "last"]
var now := RESTS
var since := 0.0
## Somebody has pressed and waits.
var called := false
## Somebody is still on the road, says whoever watches it: all stay at red until they are off.
var held := false


func _init(plan_ := {}) -> void:
	plan.merge(plan_, true)
	since = plan.green


## The lengths for a road whose drivers come at `speed`, metres a second, and that is `wide` metres to walk. `grade` is uphill for who comes. A second to see it, then 3.05 m/s² of
## braking. People walk 1.07 m/s, the slower ones among them.
static func times(speed: float, wide: float, grade := 0.0, pace := 1.07) -> Dictionary:
	return {"amber": snappedf(clampf(1.0 + speed / (2.0 * 3.05 + 2.0 * 9.81 * grade), 3.0, 6.0), 0.1), "hurry": ceilf(wide / pace)}


## Pressed. Once it has said that it will change, pressing again changes nothing, and at "walk" one may go.
func call_() -> void:
	if not now in ["amber", "clear", "walk"]: called = true


func step(dt: float) -> void:
	# It may have waited here for somebody to come. That time is not the amber's.
	if now == RESTS: since = minf(since, plan.green)
	since += dt
	while since >= plan[now]:
		if now == RESTS:
			if not called: return
			called = false
		if now == ORDER[-1] and held:
			since = plan[now]
			return
		since -= plan[now]
		now = ORDER[(ORDER.find(now) + 1) % ORDER.size()]


func lamp() -> String:
	return now if now in ["green", "amber"] else "red"


func walk() -> String:
	return now if now in ["walk", "hurry"] else "wait"


## Whether the hand is lit in this instant, once a second while people hurry.
func hand() -> bool:
	return now != "walk" and (now != "hurry" or fmod(since, 1.0) < 0.5)


## Seconds left of what people see, of "hurry" above all.
func left() -> float:
	return plan[now] - since if now != RESTS else 0.0


## Seconds until somebody who presses now may set out.
func wait() -> float:
	if now == "walk": return 0.0
	var time := 0.0
	var k := ORDER.find(now)
	var gone := since
	while ORDER[k] != "walk":
		time += maxf(plan[ORDER[k]] - gone, 0.0)
		gone = 0.0
		k = (k + 1) % ORDER.size()
	return time


## Afterwards it is where it was: [now, since, called] for a save.
func state() -> Array:
	return [now, since, called]


func restore(kept: Array) -> void:
	if kept.size() == 3 and kept[0] in ORDER:
		now = kept[0]
		since = clampf(float(kept[1]), 0.0, plan[now])
		called = bool(kept[2])


## Whether somebody who drives at `v` stops for this lamp with `gap` metres to the line. Who could only stop hard goes on through amber if they get over the line in the `seconds` that
## are left() of it, and nobody changes their mind: hand back the last answer as `did`. At red everybody stops who can at all.
static func must_stop(lamp_: String, gap: float, v: float, wet := 0.0, did := false, seconds := INF) -> bool:
	if lamp_ == "green" or gap < -0.5: return false
	if v < 1.0: return true
	var hard := v * v / (2.0 * maxf(gap, 0.01))
	if hard > 8.0 * (1.0 - 0.3 * wet): return false
	return lamp_ == "red" or did or hard < 3.05 * (1.0 - 0.25 * wet) or v * (seconds - 0.3) < gap
