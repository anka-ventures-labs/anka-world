extends "../walking/ground.gd"
## The ground of a town for walker.gd: how high it is, and the walls of houses. Rooms go into `floors`
## and `gaps` lets somebody through a wall into them. The same walls stop a car.

enum {NOTHING, FLUSH, RAISED, HOUSE, WET}
const Contact := preload("../vehicles/contact.gd")
const Underfoot := preload("../underfoot.gd")
const BLOCK := 8.0
# Somebody's head, in metres above their feet. What begins higher up does not stop them.
const HEAD := 2.0
# Metres between a road and the ground below it from which on somebody may be under it.
const UNDER := 2.5
# Whoever can pace off so many square metres of open country is not shut in: a hectare.
const WIDE := 10000

## Openings in outer walls: { at: Vector3, width }.
var gaps: Array = []
## Rooms behind walls that broke, on any bearing, by ruins.gd: {at: Transform3D, on the floor in the middle of its open side, X along the wall, Z out of it, half: metres to either side, deep, rise: Vector2, how much higher
## the ground outside lies at its left and right end}. Whoever gets through an opening stands on their floor, and rooms that touch are one.
var rooms: Array = []
var _rooms_in := {} # block -> those that reach into it
## Which stretches of a wall are open at the foot, by its number: pairs of metres from its first end. See ruins.gd.
var breaches := {}
## What moves and stops only those who walk, such as cars: name -> { at, size, rotation }, as in `blocks`.
var bodies := {}
var kerb := 0.0
var cell := 0.1
var size := 64.0
var slope := {}
var _heights := PackedFloat32Array()
var _rows := {}
var _levels := PackedByteArray()
var _open := {}
var _walls := PackedFloat32Array()
# How high above the sea a wall begins. Those of houses go all the way down.
var _feet := PackedFloat32Array()
var _near := {}
var _folder := ""
# The middle of every lane, in metres.
var _streets := {}


## `ground` are the heights of open country, landscape/heights.gd, on which its streets lie. Without them they are read again.
func open(plan: Dictionary, folder: String, ground: RefCounted = null) -> void:
	_folder = folder
	kerb = plan.kerb
	cell = plan.cell
	size = plan.section
	if plan.slope:
		slope = plan.slope
		if slope.get("over") == "land": _lay_over(ground if ground else preload("../landscape/heights.gd").read(plan.land, folder).get("heights"))
		else: _heights = PackedFloat32Array(slope.y)
	for row in plan.sections: _rows[Vector2i(roundi(row.at[0] / size), roundi(row.at[1] / size))] = row
	_levels = FileAccess.get_file_as_bytes(folder.path_join("levels.bin"))
	_walls = FileAccess.get_file_as_bytes(folder.path_join("walls.bin")).to_float32_array()
	_feet.resize(_walls.size() / 5)
	_feet.fill(-INF)
	_sort_walls(0)


# The ground, and what a bridge carries above it.
func _lay_over(ground: RefCounted) -> void:
	var wide := int(slope.columns)
	var first := Vector2i(roundi((slope.x - ground.x) / ground.cell), roundi((slope.z - ground.z) / ground.cell))
	if first == Vector2i.ZERO and wide == ground.columns and int(slope.rows) == ground.rows: _heights = ground.y.duplicate()       # or its bridges would dam the valleys
	else:
		for j in int(slope.rows):
			var at: int = (first.y + j) * ground.columns + first.x
			_heights.append_array(ground.y.slice(at, at + wide))
	for k in slope.points.size(): _heights[int(slope.points[k])] = slope.y[k]
	for spent in ["points", "y"]: slope.erase(spent)


# Which walls stand in which block.
func _sort_walls(first: int) -> void:
	for i in range(first, _walls.size() / 5):
		var a := wall(i)
		for x in range(floori(minf(a[0].x, a[1].x) / BLOCK), floori(maxf(a[0].x, a[1].x) / BLOCK) + 1):
			for z in range(floori(minf(a[0].y, a[1].y) / BLOCK), floori(maxf(a[0].y, a[1].y) / BLOCK) + 1):
				var key := Vector2i(x, z)
				if not _near.has(key): _near[key] = PackedInt32Array()
				_near[key].append(i)


## More walls, such as the railings of a bridge: rows of x, z, x, z, the height of the top and that of the foot, or without the last if it goes all the way down.
func add_walls(rows: Array) -> void:
	var first := _walls.size() / 5
	for row in rows:
		_walls.append_array(PackedFloat32Array(row.slice(0, 5)))
		_feet.append(row[5] if row.size() > 5 else -INF)
	_sort_walls(first)


# What still stands of a wall that broke, or all of it.
func _stretches(i: int) -> Array:
	var w := wall(i)
	if not breaches.has(i): return [w]
	var out := []
	var long: float = w[0].distance_to(w[1])
	var from := 0.0
	for open_ in breaches[i] + [Vector2(long, long)]:
		if open_.x - from > 0.01: out.append([w[0].lerp(w[1], from / long), w[0].lerp(w[1], open_.x / long)])
		from = open_.y
	return out


const JAMB := 0.35 # metres before a wall that the map still counts as the house
const RAMP := 1.5 # metres in which rubble leads from the ground outside to the floor
const ARM := 0.2 # metres that somebody keeps from the walls of a room

func add_room(one: Dictionary) -> void:
	rooms.append(one)
	var box := AABB(one.at.origin, Vector3.ZERO)
	for x in [-one.half, one.half]: for z in [JAMB, -one.deep]: box = box.expand(one.at * Vector3(x, 0, z))
	for x in range(floori(box.position.x / BLOCK), floori(box.end.x / BLOCK) + 1):
		for z in range(floori(box.position.z / BLOCK), floori(box.end.z / BLOCK) + 1): _rooms_in.get_or_add(Vector2i(x, z), []).append(one)


func drop_rooms(which: Callable) -> void:
	var left := rooms.filter(func(one): return not which.call(one))
	rooms.clear()
	_rooms_in.clear()
	for one in left: add_room(one)


func _rooms_at(x: float, z: float) -> Array: return _rooms_in.get(Vector2i(floori(x / BLOCK), floori(z / BLOCK)), [])


# The room somebody is in, that whose floor is nearest to them if they say how high they are.
func _room(x: float, z: float, y := NAN) -> Dictionary:
	var best := {}
	var least := INF
	for one in _rooms_at(x, z):
		var p := _within(one, x, z)
		if p == Vector2.INF: continue
		var free := true
		for off in [Vector2(-ARM, 0), Vector2(ARM, 0), Vector2(0, -ARM)]:
			var q: Vector3 = one.at * Vector3(p.x + off.x, 0, minf(p.y + off.y, -0.05))
			if _within(one, q.x, q.z) == Vector2.INF and not _rooms_at(q.x, q.z).any(func(other): return absf(other.at.origin.y - one.at.origin.y) < 0.3 and _within(other, q.x, q.z) != Vector2.INF): free = false
		if not free: continue
		var away := 0.0 if is_nan(y) else absf(_floor(one, p) - y)
		if away >= least: continue
		least = away
		best = {"room": one, "at": p}
	return best


# Where that is in a room, or INF.
func _within(one: Dictionary, x: float, z: float) -> Vector2:
	var d := Vector2(x - one.at.origin.x, z - one.at.origin.z)
	var p := Vector2(d.x * one.at.basis.x.x + d.y * one.at.basis.x.z, d.x * one.at.basis.z.x + d.y * one.at.basis.z.z)
	if absf(p.x) > one.half or p.y > JAMB or p.y < -one.deep: return Vector2.INF
	# Before the wall the ground is as it was, but for the cells that the map gives to the house. And no room sticks out into a street.
	return Vector2.INF if (p.y > 0.0 or p.y < -0.6) and _drawn(x, z) != HOUSE else p


func _floor(one: Dictionary, p: Vector2) -> float:
	return one.at.origin.y + lerpf(one.rise.x, one.rise.y, p.x / one.half * 0.5 + 0.5) * clampf(1.0 + p.y / RAMP, 0.0, 1.0)


func wall(i: int) -> Array:
	return [Vector2(_walls[i * 5], _walls[i * 5 + 1]), Vector2(_walls[i * 5 + 2], _walls[i * 5 + 3])]


## What lies there: one of the words above.
func kind(x: float, z: float) -> int:
	if rooms and _room(x, z): return FLUSH
	return _drawn(x, z)


func _drawn(x: float, z: float) -> int:
	var key := Vector2i(floori(x / size), floori(z / size))
	if not _rows.has(key): return NOTHING
	var n := roundi(size / cell)
	if not _open.has(key):
		var part: Array = _rows[key].levels
		_open[key] = _levels.slice(int(part[0]), int(part[0] + part[1])).decompress(n * n, FileAccess.COMPRESSION_DEFLATE)
		# A town unpacked in full is large. The last few are enough.
		if _open.size() > 16: _open.erase(_open.keys()[0])
	return _open[key][clampi(int((z - key.y * size) / cell), 0, n - 1) * n + clampi(int((x - key.x * size) / cell), 0, n - 1)]


## Who knows the ground where the town has none, such as landscape/land.gd, or whatever answers to COUNTRY in underfoot.gd.
var beyond: Object = null:
	set(on):
		beyond = on
		Underfoot.check(on, Underfoot.COUNTRY)
## And who knows it beyond even that, such as the next stretch of a road: takes x and z, gives the height of the street or NAN.
var elsewhere := Callable()


## Whether anybody knows how high the ground is there. On a road of many stretches a car may be left in one that is no longer there.
func knows(x: float, z: float) -> bool:
	if slope.is_empty(): return true
	if x >= slope.x and z >= slope.z and x <= slope.x + (slope.columns - 1) * slope.cell and z <= slope.z + (slope.rows - 1) * slope.cell: return true
	return beyond != null and Underfoot.inside(beyond, x, z)


## The ground without its kerbs, also where no one may stand.
func base(x: float, z: float) -> float:
	if slope.is_empty(): return 0.0
	var w := int(slope.columns)
	var u: float = (x - slope.x) / slope.cell
	var v: float = (z - slope.z) / slope.cell
	if beyond and (u < 0.0 or v < 0.0 or u > w - 1 or v > int(slope.rows) - 1): return beyond.height_at(x, z)
	var i := clampi(floori(u), 0, w - 2)
	var j := clampi(floori(v), 0, int(slope.rows) - 2)
	u = clampf(u - i, 0, 1)
	v = clampf(v - j, 0, 1)
	var a := _heights[j * w + i]
	var b := _heights[j * w + i + 1]
	var c := _heights[j * w + w + i]
	var d := _heights[j * w + w + i + 1]
	return a + (b - a) * u + (c - a) * v if u + v <= 1.0 else d + (c - d) * (1.0 - u) + (b - d) * (1.0 - v)


func floor_height_at(p: Vector3) -> float:
	var y := height(floors, p)
	if not is_nan(y): return y
	if rooms:
		var one := _room(p.x, p.z, p.y)
		if one: return _floor(one.room, one.at)
	var what := kind(p.x, p.z)
	# Off the road the open ground goes on, and below a bridge it always did.
	if beyond and (what == NOTHING or below(p)): return beyond.floor_at(p.x, p.z)
	match what:
		FLUSH: return base(p.x, p.z)
		RAISED: return base(p.x, p.z) + kerb
	return NAN


## Whether somebody there is under a bridge and not on it.
func below(p: Vector3) -> bool:
	if not beyond: return false
	var over := base(p.x, p.z)
	return p.y < over - UNDER and beyond.height_at(p.x, p.z) < over - UNDER


func level(from: Vector3, to: Vector3, step: float) -> bool:
	var last := floor_height_at(from)
	var count := maxi(1, ceili(Vector2(to.x - from.x, to.z - from.z).length() / (cell * 0.5)))
	for i in range(1, count + 1):
		var y := floor_height_at(from.lerp(to, float(i) / count))
		# Someone who stands where nobody can may step out of it.
		if is_nan(y): return false
		if not is_nan(last) and absf(y - last) > step + HAIR: return false
		last = y
	return true


## The nearest place to stand from which one can walk to a public street: not in a house, in water or in a closed yard. INF if there is
## none.
func standing(near: Vector3, radius := 0.184, step := 0.2) -> Vector3:
	var known := {}
	var tried := 0
	var away := 0.0
	while away < 400.0:
		# Every half metre close by. Far off, as from the middle of a bay, that would be millions of places.
		var gap := maxf(0.5, away * 0.05)
		var count := maxi(1, roundi(away * 6.0 / gap))
		for i in count:
			var p := near + Vector3(away, 0, 0).rotated(Vector3.UP, i * TAU / count)
			if known.has(Vector2i(roundi(p.x), roundi(p.z))) or not room(p, radius): continue
			tried += 1
			if gets_out(p, radius, step, known): return Vector3(p.x, floor_height_at(p), p.z)
			if tried > 400: return Vector3.INF
		away += gap
	return Vector3.INF


## Whether somebody gets from there to the nearest public street, in paces of a metre, or over a hectare of open country. `known` collects where one does not.
func gets_out(from: Vector3, radius: float, step: float, known: Dictionary) -> bool:
	if _streets.is_empty(): _find_streets()
	if _streets.is_empty(): return true
	var here := Vector2(from.x, from.z)
	var street := Vector2(INF, INF)
	for p: Vector2i in _streets:
		if here.distance_squared_to(p) < here.distance_squared_to(street): street = p
	# Those nearest to it first, so that a way out is found long before a whole square has been paced off.
	var ways := {0: [from]}
	var been := {Vector2i(roundi(from.x), roundi(from.z)): true}
	var wild := 0
	while not ways.is_empty():
		# In open country cliffs may cut a hillside off from every road, and pacing off all of it takes minutes. Nothing but that ground counts: a yard in a town is one however large it is.
		if wild > WIDE: return true
		var least: int = ways.keys().min()
		var at: Vector3 = ways[least].pop_back()
		if ways[least].is_empty(): ways.erase(least)
		for i in 8:
			var to := at + Vector3.RIGHT.rotated(Vector3.UP, i * TAU / 8)
			var key := Vector2i(roundi(to.x), roundi(to.z))
			if been.has(key) or not opens(at, to, radius, step): continue
			# Uphill and down, so that nobody ends up under a bridge by standing still in height.
			to.y = floor_height_at(to)
			if _streets.has(key) and not below(to): return true
			var left := street.distance_to(Vector2(to.x, to.z))
			been[key] = true
			if beyond != null and kind(to.x, to.z) == NOTHING: wild += 1
			if not ways.has(int(left)): ways[int(left)] = []
			ways[int(left)].append(to)
	known.merge(been)
	return false


# Points along the lanes, without the drives and yards that belong to a house.
func _find_streets() -> void:
	var net = JSON.parse_string(FileAccess.get_file_as_string(_folder.path_join("network.json")))
	if not net is Dictionary: return
	var drives := {}
	for row in net.lanes:
		if row.has("junction"): continue
		var of: Dictionary = drives if row.kind in ["service", "track"] else _streets
		var last := Vector2.INF
		for i in range(0, row.points.size(), 3):
			var p := Vector2(row.points[i], row.points[i + 2])
			var paces := ceili(p.distance_to(last)) if last != Vector2.INF else 1
			for k in paces: of[Vector2i((p.lerp(last, k / float(paces)) if k else p).round())] = true
			last = p
	if _streets.is_empty(): _streets = drives


## The first wall in the way of a body, or -1.
func hit(from: Vector3, to: Vector3, radius: float) -> int:
	var a := Vector2(from.x, from.z)
	var b := Vector2(to.x, to.z)
	var best := -1
	var least := radius
	var seen := {}
	for x in range(floori((minf(a.x, b.x) - radius) / BLOCK), floori((maxf(a.x, b.x) + radius) / BLOCK) + 1):
		for z in range(floori((minf(a.y, b.y) - radius) / BLOCK), floori((maxf(a.y, b.y) + radius) / BLOCK) + 1):
			for i in _near.get(Vector2i(x, z), PackedInt32Array()):
				if seen.has(i): continue
				seen[i] = true
				if _feet[i] > from.y + HEAD: continue
				for w in _stretches(i):
					var pair := Geometry2D.get_closest_points_between_segments(a, b, w[0], w[1])
					var d := pair[0].distance_to(pair[1])
					if d >= least: continue
					# On the way out of it. Who only stands there is not.
					var now := Geometry2D.get_closest_point_to_segment(a, w[0], w[1]).distance_to(a)
					if a != b and d >= now - HAIR and Geometry2D.get_closest_point_to_segment(b, w[0], w[1]).distance_to(b) >= now - HAIR and d > 0.0: continue
					if gaps.any(func(g): return Vector2(g.at.x, g.at.z).distance_to(pair[1]) < g.width * 0.5 - radius): continue
					least = d
					best = i
	return best


func opens(from: Vector3, to: Vector3, radius: float, step: float, without := []) -> bool:
	return hit(from, to, radius) < 0 and super(from, to, radius, step, without) and passes(_beside(from), from, to, radius, without)


## Whether somebody has room to stand there, among walls, blocks and cars.
func room(at: Vector3, radius := 0.184) -> bool:
	return not is_nan(floor_height_at(at)) and hit(at, at, radius) < 0 and passes(blocks, at, at, radius) and passes(_beside(at), at, at, radius)


# The cars that are not on another level.
func _beside(p: Vector3) -> Dictionary:
	if not beyond or bodies.is_empty(): return bodies
	var out := {}
	var under := below(p)
	for id in bodies:
		# Cars drive on the streets, never below them.
		if not under or base(bodies[id].at.x, bodies[id].at.z) < p.y + HEAD: out[id] = bodies[id]
	return out


## Where a step ends that goes along the wall in its way.
func slide(from: Vector3, change: Vector3, radius: float, step: float) -> Vector3:
	var i := hit(from, from + change, radius)
	if i < 0:
		# Along the wall of a room that is no wall of the map.
		var one := _room(from.x, from.z, from.y) if rooms else {}
		var best := from
		for axis in [one.room.at.basis.x, one.room.at.basis.z] if one else []:
			var by: Vector3 = axis * axis.dot(Vector3(change.x, 0, change.z))
			if by.length() > best.distance_to(from) and opens(from, from + by, radius, step): best = from + by
		return best
	var w := wall(i)
	var along: Vector2 = (w[1] - w[0]).normalized()
	var way := along * along.dot(Vector2(change.x, change.z))
	var to := from + Vector3(way.x, 0, way.y)
	return to if opens(from, to, radius, step) else from


## Whether a body, half as wide and long as `half`, stands clear of houses, water, the edge of the map and `blocks`.
func body_clear(pose: Transform3D, half: Vector2) -> bool:
	var back := pose.affine_inverse()
	# Whoever drives in the plane does not say how high.
	var high := base(pose.origin.x, pose.origin.z)
	for x in [-1, 0, 1]:
		for z in [-1, 0, 1]:
			var p := pose * Vector3(x * half.x, 0, z * half.y)
			var what := kind(p.x, p.z)
			if what == NOTHING and beyond:
				# A wheel that leaves the road finds ground, or it stays on the road.
				if not absf(beyond.floor_at(p.x, p.z) - high) < 0.35 * half.length(): return false
			elif what in [NOTHING, HOUSE, WET]: return false
	var reach := half.length()
	var seen := {}
	for i in range(floori((pose.origin.x - reach) / BLOCK), floori((pose.origin.x + reach) / BLOCK) + 1):
		for j in range(floori((pose.origin.z - reach) / BLOCK), floori((pose.origin.z + reach) / BLOCK) + 1):
			for n in _near.get(Vector2i(i, j), PackedInt32Array()):
				if seen.has(n): continue
				seen[n] = true
				for w in _stretches(n):
					var a := back * Vector3(w[0].x, pose.origin.y, w[0].y)
					var b := back * Vector3(w[1].x, pose.origin.y, w[1].y)
					if _crosses(Vector2(a.x, a.z), Vector2(b.x, b.z), half): return false
	for b in blocks.values():
		var size_: Vector3 = b.size
		if Vector2(b.at.x - pose.origin.x, b.at.z - pose.origin.z).length() > reach + Vector2(size_.x, size_.z).length() * 0.5: continue
		if Contact.overlap(pose, Transform3D(Basis(Vector3.UP, b.get("rotation", 0.0)), b.at), half, Vector2(size_.x, size_.z) * 0.5).depth > 0.0: return false
	return true


# Whether a line meets a box around the origin.
static func _crosses(a: Vector2, b: Vector2, half: Vector2) -> bool:
	var low := 0.0
	var high := 1.0
	for k in 2:
		var d := b[k] - a[k]
		if absf(d) < 1e-9:
			if absf(a[k]) > half[k]: return false
			continue
		var t0 := (-half[k] - a[k]) / d
		var t1 := (half[k] - a[k]) / d
		low = maxf(low, minf(t0, t1))
		high = minf(high, maxf(t0, t1))
	return low <= high


## The same pose on the ground, tilted as its four wheels stand.
func ride(pose: Transform3D, axles: float, width: float) -> Transform3D:
	var y := PackedFloat32Array()
	for corner: Vector3 in [Vector3(-1, 0, -1), Vector3(1, 0, -1), Vector3(-1, 0, 1), Vector3(1, 0, 1)]:
		var p := pose * (corner * Vector3(width, 0, axles) * 0.5)
		p.y = base(p.x, p.z)
		var h := floor_height_at(p)
		y.append(base(p.x, p.z) if is_nan(h) else h)
	var ahead := -pose.basis.z * axles + Vector3.UP * (y[0] + y[1] - y[2] - y[3]) * 0.5
	var right := pose.basis.x * width + Vector3.UP * (y[1] + y[3] - y[0] - y[2]) * 0.5
	return Transform3D(Basis.looking_at(ahead, right.cross(ahead)), Vector3(pose.origin.x, (y[0] + y[1] + y[2] + y[3]) * 0.25, pose.origin.z))
