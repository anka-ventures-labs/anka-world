extends RefCounted
# When does a drawn shoe land? The animation decides, not a timer, so the
# sound meets the picture at any pace, on stairs and when a walk breaks off.
const LONGEST := 1.0 # metres between frames before it counts as a new place
const SOONEST := 0.16 # seconds. Nobody's feet land faster.

var _side := 0.0
var _at := Vector3.ZERO
var _since := 1.0


# `side` is below zero for one shoe, above for the other and zero while
# neither clearly carries the body. True on the frame a new shoe takes over.
func landed(side: float, moving: bool, at: Vector3, dt: float) -> bool:
	_since += dt
	var jumped := at.distance_to(_at) > LONGEST
	_at = at
	if jumped or not moving:
		_side = 0.0 if jumped else _side
		return false
	if side == 0.0 or signf(side) == _side: return false
	var known := _side != 0.0
	_side = signf(side)
	if not known or _since < SOONEST: return false
	_since = 0.0
	return true
