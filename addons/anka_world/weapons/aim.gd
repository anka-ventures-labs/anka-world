extends RefCounted
# How somebody holds a gun: brings it to the eye, breathes, wanders, holds the breath, lags behind a quick turn, and takes the
# kick. Knows no keys, sounds or nodes. Everything it does to the look is small and on top of where the player looks.
#
#   camera.global_transform = look * aim.view()          look: the head, turned where the player points it
#   model.global_transform = look * aim.gun()            and that is where a bullet goes, not where the camera looks
#
# How strong a kick is comes from the sheet's momentum and mass, so a pistol, a rifle and a .50 differ without tuning. A sheet may
# show more of it by `hold.feel`, set by eye. The wander, the breath and the shake are ESTIMATES, set by eye and not yet judged by a player.
const Recoil := preload("res://addons/anka_world/weapons/recoil.gd")

signal held # the breath is held
signal let_go(spent: bool) # and let go, `spent` when it ran out by itself

enum { STANDING, CROUCHED, RESTED } # rested: lying, or on a bipod, a wall, a table
const WANDER := [15.0, 7.0, 2.0] # minutes of angle about the middle, by stance
const BREATH := 6.0 # seconds it can be held
const FILL := 5.0 # seconds to get it back
const STEP := 1.0 / 120.0
const HOLD := {"shoulder": 30.0, "aim": 14.0, "lever": 0.03} # for a sheet without `hold`: a launcher that hardly kicks

var aiming := false # wants the sight at the eye
var steady := false # wants to hold the breath. May be set every frame: after a gasp it has to be false once
var stance := STANDING
var speed := 0.0 # of the feet, m/s
var ready := 0.0 # 0 at the hip, 1 at the eye
var air := 1.0 # what is left of the breath
var effort := 0.0 # 0 calm to 1 out of breath. Rises with running, or set it
var hip := Vector3(0.115, -0.135, -0.3) # where the grip is from the eye when not aiming. `hold.hip` in a sheet says it for one that is carried otherwise
var sheet: Dictionary
var recoil: RefCounted
var points := {} # Eye, Shoulder and Grip of the model, in its own space
var shake := 0.0
var feel := 1.0 # `hold.feel`: how much more a kick shows than momentum gives. A screen cannot push a shoulder
var holding := false
var _time := 0.0
var _phase := 0.0 # of the breath, in turns
var _calm := 1.0 # what is left of the wander
var _wander := 1.0
var _lag := Vector2.ZERO
var _lag_speed := Vector2.ZERO
var _stride := 0.0
var _walk := 0.0
var _stay := Vector2.ZERO
var _punch := 0.0
var _side := 1.0
var _hold: Dictionary
var _spent := false


# `model` has the nodes `Eye`, and `Shoulder` or `Grip`.
func _init(data: Dictionary, model: Node) -> void:
	sheet = data
	_hold = data.get("hold", HOLD)
	recoil = Recoil.new(_hold)
	feel = _hold.get("feel", 1.0)
	if _hold.has("hip"): hip = Vector3(_hold.hip[0], _hold.hip[1], _hold.hip[2])
	for name in ["Eye", "Grip", "Shoulder"]:
		var node := model.find_child(name, true, false) as Node3D
		if node: points[name] = _within(node, model)
	points.Eye = points.get("Eye", Vector3(0, sheet.body.sight, 0.1))
	points.Grip = points.get("Grip", Vector3(0, -0.08, 0.05))
	# A pistol turns about the wrists, a long gun about the shoulder.
	points.Shoulder = points.get("Shoulder", points.Grip + Vector3(0, 0.02, 0.03))


static func _within(node: Node3D, model: Node) -> Vector3:
	var at := node.position
	var above := node.get_parent()
	while above != model and above is Node3D:
		at = above.transform * at
		above = above.get_parent()
	return at


# Seconds to bring it to the eye. A heavy gun takes longer. ESTIMATE
func raise_time() -> float:
	return 0.13 + 0.035 * sheet.body.mass


# Recoil energy in joules: what one feels at the shoulder.
func energy() -> float:
	return Recoil.impulse(sheet.load) ** 2 / (2.0 * sheet.body.mass)


# Call when a shot goes off. `chance` from -1 to 1 leans it to a side.
func fire(chance := 0.0) -> void:
	if not sheet.has("load"): return
	recoil.kick(sheet.load, sheet.body.mass, sheet.body.length, chance * 0.5)
	var push := sqrt(energy())
	shake = minf(shake + push * 0.17, 1.6)
	_punch = minf(_punch + push * 0.011, 0.08)
	_side = signf(chance) if chance != 0.0 else -_side
	# Part of the climb stays, and the player brings the sight back.
	var peak: float = Recoil.impulse(sheet.load) * _hold.lever / (sheet.body.mass * sheet.body.length ** 2 / 3.0) / (_hold.aim * 2.718)
	_stay += Vector2(chance * 0.3, 1.0) * peak * feel * _hold.get("stay", 0.2) * (0.5 if stance == RESTED else 1.0)


# What a kick has moved the look by for good since the last call: right and up, in radians. Add it to where the player looks.
func moved() -> Vector2:
	var by := _stay
	_stay = Vector2.ZERO
	return by


# `turned` is how far the player turned the look since the last call: right and up, in radians.
func tick(dt: float, turned := Vector2.ZERO) -> void:
	if dt <= 0.0: return
	var steps := ceili(dt / STEP - 1e-6)
	for i in steps: _step(dt / steps, turned / dt)


func _step(dt: float, turning: Vector2) -> void:
	_time += dt
	ready = move_toward(ready, float(aiming), dt / raise_time())
	effort = clampf(effort + dt * (0.12 if speed > 3.5 else -0.1), 0.0, 1.0)
	_breathe(dt)
	_wander = lerpf(_wander, WANDER[stance] / WANDER[STANDING] * (1.0 + effort * 1.6), 1.0 - exp(-dt * 5.0))
	# The gun comes after the hands. Nearly nothing of it is left at the eye.
	var want := (-turning * 0.022).clampf(-0.09, 0.09) * lerpf(1.0, 0.12, ready)
	var stiff: float = 13.0 / (1.0 + 0.06 * sheet.body.mass)
	_lag_speed += ((want - _lag) * stiff * stiff - _lag_speed * 1.5 * stiff) * dt
	_lag += _lag_speed * dt
	_walk = lerpf(_walk, clampf(speed / 1.5, 0.0, 2.2), 1.0 - exp(-dt * 8.0))
	_stride += dt * (0.55 + 0.45 * _walk) if speed > 0.1 else 0.0
	recoil.tick(dt)
	shake *= exp(-dt * 11.0)
	_punch *= exp(-dt * 16.0)


func _breathe(dt: float) -> void:
	if not steady: _spent = false
	if steady and not holding and not _spent and ready > 0.6 and air > 0.25:
		holding = true
		held.emit()
	elif holding and (not steady or ready < 0.4 or air <= 0.0):
		holding = false
		let_go.emit(air <= 0.0)
		# Kept too long: a few gasps. The player has to let go before trying again.
		if air <= 0.0:
			effort = maxf(effort, 0.7)
			_spent = true
	air = clampf(air + dt * (-1.0 / BREATH if holding else 1.0 / FILL), 0.0, 1.0)
	_calm = lerpf(_calm, 0.12 if holding else 1.0, 1.0 - exp(-dt * (7.0 if holding else 3.0)))
	# Some fourteen breaths a minute, and up to forty after a run.
	if not holding: _phase += dt * lerpf(0.235, 0.66, effort)


# Where the gun wanders to: right and up, in radians. A slow figure of eight from the breath, a finer unrest from the
# muscles, and the heart, which is what is left when the breath is held.
func wander() -> Vector2:
	var breath := Vector2(0.35 * sin(TAU * _phase * 0.5), 0.75 * sin(TAU * _phase)) * _calm
	var unrest := Vector2(sin(_time * 1.31) + 0.6 * sin(_time * 2.93 + 1.0) + 0.3 * sin(_time * 6.7 + 2.0),
			sin(_time * 1.13 + 4.0) + 0.6 * sin(_time * 2.57 + 2.0) + 0.3 * sin(_time * 7.3)) / 1.9 * 0.5 * lerpf(0.15, 1.0, _calm)
	var beat := fposmod(_time * lerpf(1.15, 2.4, effort), 1.0)
	var heart := Vector2(0.02, 0.07) * exp(-beat * 9.0) * sin(beat * 22.0)
	return (breath + unrest + heart) * deg_to_rad(WANDER[STANDING] / 60.0) * _wander


func _bob() -> Vector2:
	return Vector2(sin(TAU * _stride * 0.9), -absf(cos(TAU * _stride * 0.9)) + 0.6) * 0.012 * _walk * lerpf(1.0, 0.22, ready)


# What a kick does to the head: follows the gun a part of the way, is pushed back and shaken.
func view() -> Transform3D:
	var w := wander() * ready # at the eye the head goes with the gun
	var follow := lerpf(0.35, 0.62, ready)
	var noise := Vector3(sin(_time * 83.0) + 0.5 * sin(_time * 131.0 + 1.0), sin(_time * 71.0 + 2.0) + 0.5 * sin(_time * 149.0),
			sin(_time * 59.0 + 4.0)) * shake * 0.0045
	var turn := Basis(Vector3.UP, -w.x - recoil.turn * feel * follow + noise.y) * Basis(Vector3.RIGHT, w.y + recoil.rise * feel * follow + noise.x) \
			* Basis(Vector3.BACK, _side * shake * 0.012 + noise.z)
	return Transform3D(turn, Vector3(0, 0, recoil.back * 0.55))


# The camera behind a scope. `share` 0 is `view()`, 1 turns with the tube, so the cross-hair stays in the middle and the
# picture jumps, as it does. Where the eye is stays the head's: `off_eye()` then closes the picture from one side.
func through(share: float) -> Transform3D:
	var v := view()
	var tube := gun().basis * Basis(Vector3.BACK, _side * shake * 0.012)
	return Transform3D(v.basis.slerp(tube, clampf(share, 0.0, 1.0)), v.origin)


# How far the eye is from where it should be behind the sight, seen from the gun: right, up and too close, in metres.
func off_eye() -> Vector3:
	return gun().affine_inverse() * view().origin - points.Eye


# A push on the gun by the hands, in radians a second: working a bolt, a magazine that goes home, a door frame.
func nudge(by: Vector2) -> void:
	_lag_speed += by


# The gun, from the head: at the hip or at the eye, and turned about the shoulder by all that moves it.
func gun() -> Transform3D:
	var s := smoothstep(0.0, 1.0, ready)
	var at_hip: Vector3 = hip - points.Grip
	var at_eye: Vector3 = -points.Eye
	# Up and in a small bow, a little rolled on the way.
	var place := at_hip.lerp(at_eye, s) + Vector3(0, -0.022, 0.01) * sin(s * PI)
	var w := wander()
	var bob := _bob()
	var turn := Basis(Vector3.UP, -w.x - recoil.turn * feel - _lag.x) * Basis(Vector3.RIGHT, w.y + recoil.rise * feel + _lag.y) \
			* Basis(Vector3.BACK, deg_to_rad(-7.0) * sin(s * PI) + _lag.x * 0.6 * (1.0 - s))
	var about: Vector3 = points.Shoulder
	return Transform3D(Basis.IDENTITY, place + Vector3(bob.x, bob.y, 0)) * Transform3D(turn, about - turn * about + turn * Vector3(0, 0, recoil.back))


# The camera's field of view: `wide` when not aiming, `near` at the eye, a little wider for an instant with a kick.
func field(wide: float, near: float) -> float:
	var s := smoothstep(0.15, 1.0, ready)
	return 2.0 * rad_to_deg(atan(lerpf(tan(deg_to_rad(wide) / 2.0), tan(deg_to_rad(near) / 2.0), s) * (1.0 + _punch - 0.05 * (1.0 - _calm) * s)))
