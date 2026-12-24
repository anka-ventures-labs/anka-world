extends RefCounted
## Lanes, and the turns between them. Both are lines with a direction, called lanes here.

const LATERAL := 2.2     # metres a second squared that people accept in a bend
const EASE := 1.4        # and with which they slow down for one
const STEP := 2.0        # metres between two places of a lane that have a pace of their own, or a little less

var side := "right"
var lanes: Array = []
var at: Array[PackedVector3Array] = []
var along: Array[PackedFloat32Array] = []
## For every turn: the other turns from the same lane, and for how many metres they are still one path.
var forks: Array[Dictionary] = []


func open(folder: String) -> void:
	setup(JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("network.json"))))


func setup(data: Dictionary) -> void:
	side = data.side
	lanes = data.lanes
	at.clear()
	along.clear()
	for row in lanes:
		var p := PackedVector3Array()
		for i in range(0, row.points.size(), 3): p.append(Vector3(row.points[i], row.points[i + 1], row.points[i + 2]))
		var s := PackedFloat32Array([0.0])
		for i in range(1, p.size()): s.append(s[i - 1] + p[i].distance_to(p[i - 1]))
		at.append(p)
		along.append(s)
		row.next = PackedInt32Array(row.next)
		if row.has("cross"): row.cross = PackedInt32Array(row.cross)
		row.erase("points")
		if row.has("junction"): row.speed = minf(row.speed, _bend(p))
		else:
			row.paces = _paces(p, s, row.speed)
			# What is left of it over the whole lane.
			var time := 0.0
			for v in row.paces: time += 1.0 / v
			row.speed = row.paces.size() / time
	var beside := {}
	for row in lanes:
		if row.has("road"): beside[row.road] = beside.get(row.road, 0) + 1
	for row in lanes: row.alone = beside.get(row.get("road", -1), 1) == 1
	forks.assign(lanes.map(func(_row): return {}))
	for row in lanes:
		if row.has("junction"): continue
		for a in row.next:
			for b in row.next:
				if a == b: continue
				var apart: float = (lanes[a].width + lanes[b].width) * 0.42
				var s := 0.0
				while s < minf(length(a), length(b)) and point(a, s).distance_to(point(b, s)) < apart: s += 0.5
				forks[a][b] = s


## Whether a vehicle that wide belongs there: it fits between the walls, may drive there, and where others come towards it
## or beside it, each keeps to a lane as wide as itself. `who` is "car", "motorcycle" or "bus".
func takes(id: int, width: float, who := "") -> bool:
	var lane: Dictionary = lanes[id]
	# A long body needs more room round a corner than the line that it follows.
	var room: float = lane.clear if width <= 1.0 else minf(lane.clear, lane.get("swept", INF))
	if room < width + 0.3 or not (who == "" or lane.get("who", [who]).has(who)): return false
	return is_turn(id) or lane.alone or lane.width >= width + 0.1


## How fast one drives there, in metres a second, already slowing down for the bend to come.
func pace(id: int, s: float) -> float:
	var row: Dictionary = lanes[id]
	return row.speed if not row.has("paces") else row.paces[clampi(roundi(s / length(id) * (row.paces.size() - 1)), 0, row.paces.size() - 1)]


# The same for every two metres or so of a lane between junctions, from its first point to its last. The points lie as close as slopes and rounding put
# them, so two neighbours point anywhere. What counts is how far the road turns over some way: 12 metres, as a wide bend is drawn with corners that
# far apart, or 4 round a real corner.
static func _paces(line: PackedVector3Array, s: PackedFloat32Array, limit: float) -> PackedFloat32Array:
	var parts := maxi(ceili(s[-1] / STEP), 1)
	var step := s[-1] / parts
	var points := PackedVector3Array()
	var i := 0
	for k in parts + 1:
		var from := minf(k * step, s[-1])
		while i < s.size() - 2 and s[i + 1] < from: i += 1
		points.append(line[i].lerp(line[i + 1], (from - s[i]) / maxf(s[i + 1] - s[i], 1e-6)))
	# How far it has turned up to each place, seen over the two parts beside it.
	var turned := PackedFloat32Array([0.0])
	for k in range(1, parts + 1):
		var a := points[k] - points[maxi(k - 2, 0)]
		var b := points[mini(k + 1, parts)] - points[k - 1]
		turned.append(turned[k - 1] + _turn(a, b))
	var out := PackedFloat32Array()
	out.resize(parts + 1)
	for k in parts + 1:
		var close := absf(turned[mini(k + 1, parts)] - turned[maxi(k - 1, 0)])
		var from := maxi(k - 3, 0)
		var to := mini(k + 3, parts)
		var bend := absf(turned[to] - turned[from]) / maxf((to - from) * step, 4.0)
		if close > 0.5: bend = maxf(bend, close / 4.0)
		out[k] = minf(maxf(sqrt(LATERAL / maxf(bend, 1e-6)), 2.0), maxf(limit, 0.1))
	for k in range(parts - 1, -1, -1): out[k] = minf(out[k], sqrt(out[k + 1] * out[k + 1] + 2.0 * EASE * step))
	return out


static func _bend(line: PackedVector3Array) -> float:
	# Points on a straight line, as slopes put there, say nothing about a bend.
	var p := PackedVector3Array()
	for i in line.size():
		if i == 0 or i == line.size() - 1 or absf(_turn(line[i] - p[-1], line[i + 1] - line[i])) > 0.004: p.append(line[i])
	# The tightest bend sets the pace of a whole lane, unless it is only a corner of a long one.
	var least := INF
	for i in range(1, p.size() - 1):
		var a := p[i] - p[i - 1]
		var b := p[i + 1] - p[i]
		var turn := absf(_turn(a, b))
		if turn > 0.02: least = minf(least, maxf((a.length() + b.length()) * 0.5, 4.0) / turn)
	return maxf(sqrt(LATERAL * least), 2.0) if least < INF else INF


static func _turn(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x, a.z).angle_to(Vector2(b.x, b.z))


func length(id: int) -> float:
	return along[id][-1]


func is_turn(id: int) -> bool:
	return lanes[id].has("junction")


func point(id: int, s: float) -> Vector3:
	var a := along[id]
	var i := clampi(a.bsearch(s) - 1, 0, a.size() - 2)
	return at[id][i].lerp(at[id][i + 1], clampf((s - a[i]) / maxf(a[i + 1] - a[i], 1e-6), 0, 1))


func way(id: int, s: float) -> Vector3:
	var a := along[id]
	var i := clampi(a.bsearch(s) - 1, 0, a.size() - 2)
	return (at[id][i + 1] - at[id][i]).normalized()


## { s, off, away }: the place on that lane nearest to a point, how far to the right of it and how far from it.
func project(id: int, p: Vector3) -> Dictionary:
	var best := {"away": INF}
	for i in at[id].size() - 1:
		var a := at[id][i]
		var b := at[id][i + 1]
		var on := Geometry3D.get_closest_point_to_segment(p, a, b)
		var d := on.distance_to(p)
		if d < best.away: best = {"s": along[id][i] + a.distance_to(on), "off": (p - on).dot((b - a).normalized().cross(Vector3.UP)), "away": d}
	return best


## { lane, s, off }: the lane nearest to a point, `off` metres to the right of it. With a heading, only
## lanes that go that way.
func nearest(p: Vector3, heading := Vector3.ZERO, within := 40.0) -> Dictionary:
	var best := {}
	for id in at.size():
		if is_turn(id): continue
		for i in at[id].size() - 1:
			var a := at[id][i]
			var b := at[id][i + 1]
			var on := Geometry3D.get_closest_point_to_segment(p, a, b)
			var d := on.distance_to(p)
			if d >= within or (heading != Vector3.ZERO and heading.dot(b - a) <= 0.0): continue
			within = d
			best = {"lane": id, "s": along[id][i] + a.distance_to(on), "off": (p - on).dot((b - a).normalized().cross(Vector3.UP))}
	return best


## The quickest lanes and turns from one lane to another, both included. Empty if there is no way. `wide` leaves out
## what does not take a vehicle of that width, and `who` where its like may not drive.
func route(from: int, to: int, wide := 0.0, who := "") -> PackedInt32Array:
	var cost := {from: 0.0}
	var back := {}
	var open_ := [from]
	while not open_.is_empty():
		var k := 0
		for i in open_.size():
			if cost[open_[i]] < cost[open_[k]]: k = i
		var here: int = open_.pop_at(k)
		if here == to:
			var found := PackedInt32Array([to])
			while back.has(found[-1]): found.append(back[found[-1]])
			found.reverse()
			return found
		for n in lanes[here].next:
			if not takes(n, wide, who): continue
			var c: float = cost[here] + length(n) / lanes[n].speed + (1.5 if is_turn(n) else 0.0)
			if c < cost.get(n, INF):
				if not open_.has(n): open_.append(n)
				cost[n] = c
				back[n] = here
	return PackedInt32Array()
