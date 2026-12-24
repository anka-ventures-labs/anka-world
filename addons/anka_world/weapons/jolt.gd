extends RefCounted
# What a body feels besides its own gun: the blow of its weapon meeting something, a blow it takes, an explosion near or far.
# `view()` goes on top of the camera, `slow(dt)` gives a hand weapon its time, which stands still for a moment when it bites.
# Knows no nodes and no sounds. All strengths are ESTIMATES by eye.
#
#   blade.struck.connect(func(hit): jolt.blow(hit.energy, head.basis.inverse() * hit.direction))
#   blade.tick(jolt.slow(dt), head, space); jolt.tick(dt); camera.global_transform = head * jolt.view()
#   jolt.blast(ear.distance_to(at), sheet.blast.radius)         when it goes off. It is felt when the wave arrives
const Recoil := preload("res://addons/anka_world/weapons/recoil.gd")
const SOUND := 343.0
const STOP := 0.09 # seconds a weapon stands still at the most
const CRAWL := 0.05 # share of its pace it keeps meanwhile, so that it does not look frozen
const QUICK := 17.0 # 1/s, how fast the head comes back

var strength := 1.0 # 0 for players who are made sick by it. The stop of the blade stays
var shake := 0.0
var _stop := 0.0
var _turn := Vector3.ZERO # radians: up, to the left, tilt
var _speed := Vector3.ZERO
var _waves: Array[Vector2] = [] # [seconds until it arrives, how strong]
var _time := 0.0


# The own weapon meets something with so many joules, going `way` as the eye sees it.
func blow(energy: float, way: Vector3) -> void:
	var hard := clampf(sqrt(maxf(energy, 0.0)) / 14.0, 0.0, 1.0) # 200 J, a heavy blow of a pole, counts in full
	_stop = maxf(_stop, lerpf(0.02, STOP, hard))
	shake = maxf(shake, hard * 0.45)
	_push(way * hard * 0.6)


# A blow that is taken, or one's own that is parried.
func knock(energy: float, way: Vector3) -> void:
	var hard := clampf(sqrt(maxf(energy, 0.0)) / 14.0, 0.0, 1.4)
	shake = maxf(shake, hard * 0.7)
	_push(way * hard * 1.5)


# An explosion `metres` away, whose blast reaches `radius`. Beyond some six radii nothing is felt.
func blast(metres: float, radius: float) -> void:
	var near := metres / maxf(radius, 0.1)
	var hard := 1.6 / (1.0 + 2.2 * near * near) - 0.02
	if radius > 0.0 and hard > 0.0: _waves.append(Vector2(metres / SOUND, hard))


# The time a hand weapon gets of this frame. Call it once a frame, before `tick`.
func slow(dt: float) -> float:
	var held := minf(dt, _stop)
	_stop -= held
	return dt - held + held * CRAWL


func tick(dt: float) -> void:
	_time += dt
	var left := dt
	while left > 0.0:
		# To the next wave, so that a frame's length does not move it.
		var step := left
		for w in _waves: step = minf(step, maxf(w.x, 0.0))
		_settle(step)
		left -= step
		for i in range(_waves.size() - 1, -1, -1):
			_waves[i].x -= step
			if _waves[i].x > 1e-6: continue
			shake = maxf(shake, _waves[i].y)
			_push(Vector3(0, 0.5, 0.6) * _waves[i].y)
			_waves.remove_at(i)


func busy() -> bool:
	return shake > 1e-3 or _turn.length() > 1e-5 or _speed.length() > 1e-4 or not _waves.is_empty()


func view() -> Transform3D:
	var noise := Vector3(sin(_time * 67.0) + 0.5 * sin(_time * 113.0 + 1.0), sin(_time * 59.0 + 2.0) + 0.5 * sin(_time * 127.0),
			sin(_time * 47.0 + 4.0)) * shake * 0.011
	var by := (_turn + noise) * strength
	return Transform3D(Basis(Vector3.UP, by.y) * Basis(Vector3.RIGHT, by.x) * Basis(Vector3.BACK, by.z), Vector3(noise.z, noise.x, absf(_turn.x)) * 0.25 * strength)


# The head goes after what meets it: `way` right, up and back.
func _push(way: Vector3) -> void:
	_speed += Vector3(way.y - way.z * 0.4, -way.x, -way.x * 0.6) * 1.1


func _settle(dt: float) -> void:
	if dt <= 0.0: return
	for i in 3:
		var s: Vector2 = Recoil._settle(_turn[i], _speed[i], QUICK, dt)
		_turn[i] = s.x
		_speed[i] = s.y
	shake *= exp(-dt * 5.5)
