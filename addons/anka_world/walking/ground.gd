extends RefCounted
# What a walker can stand on and what stops them: level floors as rectangles, and boxes. One
# storey, in metres, Y up. A host with its own ground needs only `blocks` and floor_height_at().

# Rounding neither makes a step too high nor puts someone on the very edge beside the floor.
const HAIR := 1e-4

# { min_x, max_x, min_z, max_z, y }. Where two overlap the first one counts.
var floors: Array = []
# name -> { at: Vector3, the middle, size: Vector3, rotation: radians about Y, or none }. Whatever
# is in here stops the walker at any height, so leave out what hangs above a head.
var blocks: Dictionary = {}


func floor_height_at(p: Vector3) -> float:
	for f in floors:
		if (p.x >= f.min_x - HAIR and p.x <= f.max_x + HAIR and p.z >= f.min_z - HAIR
				and p.z <= f.max_z + HAIR): return f.y
	return NAN


static func inside(b: Dictionary, p: Vector3, radius: float) -> float:
	# How deep a body stands in a box, or 0.
	var q: Vector3 = (p - b.at).rotated(Vector3.UP, -b.get("rotation", 0.0))
	return maxf(0.0, minf(b.size.x * 0.5 + radius - absf(q.x), b.size.z * 0.5 + radius - absf(q.z)))


static func crosses(b: Dictionary, from: Vector3, to: Vector3, radius: float) -> bool:
	# The whole way against the grown box, not samples along it.
	var turn: float = -b.get("rotation", 0.0)
	var p: Vector3 = (from - b.at).rotated(Vector3.UP, turn)
	var d := (to - from).rotated(Vector3.UP, turn)
	var low := 0.0
	var high := 1.0
	for axis in [0, 2]:
		var half: float = b.size[axis] * 0.5 + radius
		if absf(d[axis]) < 1e-9:
			if absf(p[axis]) >= half: return false
			continue
		var t0 := (-half - p[axis]) / d[axis]
		var t1 := (half - p[axis]) / d[axis]
		low = maxf(low, minf(t0, t1))
		high = minf(high, maxf(t0, t1))
		if low >= high: return false
	return true


static func level(ground, from: Vector3, to: Vector3, step: float) -> bool:
	# Floor all the way, and no edge higher than a step.
	var parts := maxi(1, ceili(Vector2(to.x - from.x, to.z - from.z).length() / 0.025))
	var last: float = ground.floor_height_at(from)
	for i in range(parts + 1):
		var y: float = ground.floor_height_at(from.lerp(to, float(i) / parts))
		if is_nan(y) or absf(y - last) > step + HAIR: return false
		last = y
	return true
