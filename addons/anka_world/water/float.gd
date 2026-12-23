extends RefCounted
## Rides a hull on a wave field.
##
## The caller gives surface(x, z, seconds) in metres above still water, the
## same formula its water shader draws. A hull spans several samples, so it
## answers long swell and ignores ripples shorter than itself. It heaves,
## pitches and rolls with lag from its own periods.

## Metres on the waterline, seconds to roll and to pitch back.
var length := 7.6
var beam := 3.0
var roll_period := 3.2
var pitch_period := 2.3
var heave := 0.0
var pitch := 0.0
var roll := 0.0
var _rates := Vector3.ZERO
var _set := false


## The hull's transform on the water. `yaw` turns −Z to the heading, `heel`
## leans it in radians, positive to starboard.
func ride(surface: Callable, at: Vector2, yaw: float, heel: float, still: float, seconds: float, dt: float) -> Transform3D:
	var ahead := Vector2(-sin(yaw), -cos(yaw))
	var right := Vector2(cos(yaw), -sin(yaw))
	var fore := 0.0
	var aft := 0.0
	var port := 0.0
	var star := 0.0
	for s in [0.18, 0.42]:
		for w in [-0.3, 0.3]:
			fore += surface.call(at.x + ahead.x * s * length + right.x * w * beam, at.y + ahead.y * s * length + right.y * w * beam, seconds) * 0.25
			aft += surface.call(at.x - ahead.x * s * length + right.x * w * beam, at.y - ahead.y * s * length + right.y * w * beam, seconds) * 0.25
	for s in [-0.3, 0.0, 0.3]:
		port += surface.call(at.x + ahead.x * s * length - right.x * 0.4 * beam, at.y + ahead.y * s * length - right.y * 0.4 * beam, seconds) / 3.0
		star += surface.call(at.x + ahead.x * s * length + right.x * 0.4 * beam, at.y + ahead.y * s * length + right.y * 0.4 * beam, seconds) / 3.0
	var goal := Vector3((fore + aft) * 0.5, atan2(fore - aft, 0.6 * length), atan2(port - star, 0.8 * beam) + heel)
	if not _set or dt > 0.5:
		heave = goal.x
		pitch = goal.y
		roll = goal.z
		_rates = Vector3.ZERO
		_set = true
	else:
		var left := minf(dt, 0.25)
		while left > 1e-6:
			var h := minf(left, 0.02)
			left -= h
			# Heave follows closely; buoyancy is stiff beside the hull's weight.
			_rates.x += ((goal.x - heave) * 30.0 - _rates.x * 9.0) * h
			_rates.y += ((goal.y - pitch) * pow(TAU / pitch_period, 2) - _rates.y * TAU / pitch_period) * h
			_rates.z += ((goal.z - roll) * pow(TAU / roll_period, 2) - _rates.z * 0.7 * TAU / roll_period) * h
			heave += _rates.x * h
			pitch += _rates.y * h
			roll += _rates.z * h
	var basis := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch) * Basis(Vector3.BACK, -roll)
	return Transform3D(basis, Vector3(at.x, still + heave, at.y))
