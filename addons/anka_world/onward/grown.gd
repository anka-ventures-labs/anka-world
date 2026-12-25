extends RefCounted
## What grows on several stretches of a road, told as one ground in the world: each knows its own part, and nobody tells of another's. Never changed once it is asked on other threads.
##
##   for thicket.gd, which asks scrub(Rect2), trees(Rect2) and under(Rect2), and for whoever hears birds and wind: perches() and leafy()

## [growth.gd, where its zero lies in the world, its own ground in its own metres], for each.
const NAMES := {"trees": "tall", "scrub": "low", "under": "shaded"}

var parts: Array = []
## The kinds that a row counts, {"scrub": [...], "trees": [...], "under": [...]}: every stretch counts its own.
var kinds := {}


func trees(part: Rect2) -> PackedFloat32Array: return _rows(part, "trees")


func scrub(part: Rect2) -> PackedFloat32Array: return _rows(part, "scrub")


func under(part: Rect2) -> PackedFloat32Array: return _rows(part, "under")


# Many threads ask at once: see threads.gd about types.
func _rows(part: Rect2, what: String) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for one: Array in parts:
		var zero: Vector2 = one[1]
		var own: Rect2 = one[2]
		var there := Rect2(part.position - zero, part.size).intersection(own)
		if not there.has_area(): continue
		var rows: PackedFloat32Array = one[0].call(what, there)
		var names: Array = one[0].get(NAMES[what])
		var number := PackedFloat32Array()
		for name in names: number.append(maxi(kinds[what].find(name), 0))
		for i in range(0, rows.size(), 8):
			rows[i] = number[int(rows[i])]
			rows[i + 1] += zero.x
			rows[i + 3] += zero.y
		out.append_array(rows)
	return out


func perches(part: Rect2, on := "either") -> PackedVector3Array:
	var out := PackedVector3Array()
	for one in parts:
		var there := Rect2(part.position - one[1], part.size).intersection(one[2])
		if not there.has_area(): continue
		for top in one[0].perches(there, on): out.append(top + Vector3(one[1].x, 0, one[1].y))
	return out


func leafy(at: Vector3, wide := 12.0) -> float:
	for one in parts:
		if one[2].has_point(Vector2(at.x, at.z) - one[1]): return one[0].leafy(at - Vector3(one[1].x, 0, one[1].y), wide)
	return 0.0
