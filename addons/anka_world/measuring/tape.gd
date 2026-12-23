extends RefCounted
# A tape between two points on surfaces. It finds the corner of two faces near a finger and
# straightens a line that nearly follows an axis. The exact points are kept, so snapping can be
# switched off afterwards.

const NEAR := 0.03
const STRAIGHT := deg_to_rad(3.0)

var surfaces
var snap := true
# The first point of a line that has only one, or null.
var pending = null


# Give it hits of surfaces.gd. After the second one: { a, b, sa, sb, owners }, the ends as pointed at
# and as snapped. After the first one nothing.
func add(hit: Dictionary) -> Dictionary:
	hit = hit.duplicate()
	hit.fine = corner(hit)
	if pending == null:
		pending = hit
		return {}
	var line := {"a": pending.position, "b": hit.position, "sa": pending.fine, "sb": straight(pending.fine, hit),
		"owners": [pending.owner, hit.owner]}
	pending = null
	return line


func ends(line: Dictionary) -> Array:
	return [line.sa, line.sb] if snap else [line.a, line.b]


func length(line: Dictionary) -> float:
	return ends(line)[0].distance_to(ends(line)[1])


func corner(hit: Dictionary) -> Vector3:
	# The line where two faces meet, if the finger is within 3 cm of it.
	var p: Vector3 = hit.position
	var out: Vector3 = hit.normal * 0.006
	var side: Vector3 = hit.normal.cross(Vector3.UP if absf(hit.normal.y) < 0.9 else Vector3.RIGHT).normalized()
	for along: Vector3 in [side, side.cross(hit.normal).normalized()]:
		var best := NEAR
		var step := Vector3.ZERO
		for d: Vector3 in [along, -along]:
			var wall: Dictionary = surfaces.ray(p + out, d, best)
			if wall.is_empty() or wall.glass or wall.soft or absf(wall.normal.dot(hit.normal)) > 0.1: continue
			best = wall.distance
			# Straight at the wall, which may stand at an angle to the way it was found.
			var at: Vector3 = wall.normal.slide(hit.normal).normalized()
			step = at * (d * best).dot(at)
		p += step
	return p


func straight(a: Vector3, hit: Dictionary) -> Vector3:
	# Along one axis, if it was within 3 cm and 3 degrees of that and stays on the same face.
	var d: Vector3 = hit.fine - a
	for axis in 3:
		var line := Vector3.ZERO
		line[axis] = d[axis]
		var off := (d - line).length()
		if off < 1e-5 or off > NEAR or line.length() < 1e-3 or atan2(off, line.length()) > STRAIGHT: continue
		var there := a + line
		var again: Dictionary = surfaces.ray(there + hit.normal * 0.02, -hit.normal, 0.03)
		if again.get("owner", "?") == hit.owner and absf(again.distance - 0.02) < 0.001: return there
	return hit.fine
