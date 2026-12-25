extends RefCounted
## Lanes, and the turns between them. Both are lines with a direction, called lanes here.

const LATERAL := 2.2     # metres a second squared that people accept in a bend
# Metres over which a lane goes over to its place beside parked cars, and back.
const TAPER := 12.0
const EASE := 1.4        # and with which they slow down for one
const STEP := 2.0        # metres between two places of a lane that have a pace of their own, or a little less

var side := "right"
var lanes: Array = []
var at: Array[PackedVector3Array] = []
var along: Array[PackedFloat32Array] = []
## For every turn: the other turns from the same lane, and for how many metres they are still one path.
var forks: Array[Dictionary] = []
# Which pieces of which lanes come near a square of CELL metres: rows of a lane and the first point of a piece.
const CELL := 32.0
var _near := {}
var _boxes: Array[Rect2] = []
var _fastest := 0.0
# Which turns come near a square, made when the first body stands.
var _turns := {}
## Whether bodies stand beside or in some lanes: see narrow().
var narrowed := false
var _before: Array[PackedInt32Array] = []


func open(folder: String) -> bool:
	var got = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("network.json")))
	if not got is Dictionary or not got.get("lanes") is Array:
		push_error("No lanes in " + folder)
		return false
	# Where people park on the road, if anybody has said so.
	var parking := folder.path_join("parking.json")
	if FileAccess.file_exists(parking):
		var said: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(parking))
		give_way(got, PackedInt32Array(said.lanes), said.strip)
	setup(got)
	return true


## Before setup(): people park along the kerb of these lanes on a strip that many metres wide. Whoever drives there keeps to what is left of the road: all lanes of it share that evenly and lie side by side
## between the parked cars, and go back to their old line over the last metres before each junction. A lane then says `strip`: how wide the cars stand beside it, 0 on the other side of such a road.
## For roads with one lane or one each way. The kerb, the markings and the turns stay where they are. Returns how many roads were changed: those too short, or left with less than `least` a lane, stay.
static func give_way(data: Dictionary, beside_: PackedInt32Array, strip: float, least := 2.4) -> int:
	var roads := {}
	for id in data.lanes.size():
		var row: Dictionary = data.lanes[id]
		if row.has("junction") or not row.has("road"): continue
		if not roads.has(row.road): roads[row.road] = PackedInt32Array()
		roads[row.road].append(id)
	var done := {}
	for id in beside_:
		var road = data.lanes[id].get("road")
		if road == null or done.has(road) or roads[road].size() > 2: continue
		var whole := 0.0
		var strips := 0.0
		var short := INF
		for other in roads[road]:
			whole += data.lanes[other].width
			strips += strip * float(beside_.has(other))
			var long := 0.0
			var p: Array = data.lanes[other].points
			for i in range(3, p.size(), 3): long += Vector3(p[i] - p[i - 3], p[i + 1] - p[i - 2], p[i + 2] - p[i - 1]).length()
			short = minf(short, long)
		var each: float = (whole - strips) / roads[road].size()
		if each < least or short < TAPER * 2.0 + 8.0: continue
		done[road] = true
		for other in roads[road]:
			var row: Dictionary = data.lanes[other]
			var own := strip * float(beside_.has(other))
			# From its own kerb: before, and then.
			_aside(row, row.width * 0.5 - own - each * 0.5, 1.0 if data.side == "right" else -1.0)
			row.width = each
			row.strip = own
	return done.size()


# Moves a lane so many metres to the kerb it drives along, away from it if less than nothing, but not where it begins and ends.
static func _aside(row: Dictionary, by: float, right: float) -> void:
	var line := PackedVector3Array()
	for i in range(0, row.points.size(), 3): line.append(Vector3(row.points[i], row.points[i + 1], row.points[i + 2]))
	var long := 0.0
	for i in range(1, line.size()): long += line[i - 1].distance_to(line[i])
	var out := PackedFloat32Array()
	var gone := 0.0
	for i in range(1, line.size()):
		var a := line[i - 1]
		var b := line[i]
		var piece := a.distance_to(b)
		if piece < 0.01: continue
		var to := Vector3(b.x - a.x, 0, b.z - a.z).normalized().cross(Vector3.UP) * right
		var many := ceili(piece / 3.0)
		for k in many + int(i == line.size() - 1):
			var s := gone + piece * k / many
			var p := a.lerp(b, float(k) / many) + to * by * smoothstep(0.0, TAPER, minf(s, long - s))
			out.append_array([p.x, p.y, p.z])
		gone += piece
	row.points = Array(out)


func setup(data: Dictionary) -> void:
	side = data.side
	lanes = data.lanes
	at.clear()
	along.clear()
	_before.clear()
	_turns.clear()
	narrowed = false
	_fastest = 0.0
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
	_boxes.clear()
	for line in at:
		var box := Rect2(line[0].x, line[0].z, 0, 0)
		for p in line: box = box.expand(Vector2(p.x, p.z))
		_boxes.append(box)
	_near.clear()
	for id in at.size():
		if is_turn(id): continue
		for i in at[id].size() - 1:
			var a := at[id][i]
			var b := at[id][i + 1]
			for x in range(floori(minf(a.x, b.x) / CELL), floori(maxf(a.x, b.x) / CELL) + 1):
				for z in range(floori(minf(a.z, b.z) / CELL), floori(maxf(a.z, b.z) / CELL) + 1):
					var key := Vector2i(x, z)
					if not _near.has(key): _near[key] = PackedInt32Array()
					_near[key].append(id)
					_near[key].append(i)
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
## or beside it, each keeps to a lane as wide as itself. `who` is "car", "motorcycle" or "bus". With `empty` nobody is parked there.
func takes(id: int, width: float, who := "", empty := false) -> bool:
	var lane: Dictionary = lanes[id]
	var clear: float = lane.get("open", lane.clear) if empty else lane.clear
	# A long body needs more room round a corner than the line that it follows.
	var room: float = clear if width <= 1.0 else minf(clear, lane.get("swept", INF))
	if room < width + 0.3 or not (who == "" or lane.get("who", [who]).has(who)): return false
	return is_turn(id) or lane.alone or lane.width >= width + 0.1


## Bodies that stand still and reach into lanes, { pose, half } each: a lane is only as wide there as they leave it on both sides of its middle. What is passed
## by does not count. An empty list gives everything back. With `more` they come to those that stand already. Returns the lanes that have less room now, and how much they had:
## { lane: metres }.
func narrow(bodies: Array, more := false) -> Dictionary:
	var less := {}
	if not more:
		narrowed = false
		for lane in lanes:
			if not lane.has("open"): continue
			lane.clear = lane.open
			lane.erase("open")
			lane.erase("beside")
	if bodies.is_empty(): return less
	narrowed = true
	# Each body is held against the lanes that come near it, and not each lane of a town against all bodies.
	var least := {}
	for body in bodies:
		var near_: Dictionary = passing(body)
		for id: int in near_: least[id] = minf(near_[id], least.get(id, INF))
	for id: int in least:
		var room: float = least[id] * 2.0
		if not lanes[id].has("open"): lanes[id].open = lanes[id].clear
		lanes[id].beside = minf(room, lanes[id].get("beside", INF))
		if room < lanes[id].clear: less[id] = lanes[id].clear
		lanes[id].clear = minf(lanes[id].clear, room)
	return less


## The lanes and turns beside a body { pose, half }, and how many metres their middles pass from its side, up to `most`: { lane: metres }.
func passing(body: Dictionary, most := 4.0) -> Dictionary:
	_sort_turns()
	var out := {}
	var at_: Vector3 = body.pose.origin
	var middle := Vector2(at_.x, at_.z)
	var reach: float = body.half.length() + most
	var asked := {}
	for x in range(floori((at_.x - reach) / CELL), floori((at_.x + reach) / CELL) + 1):
		for z in range(floori((at_.z - reach) / CELL), floori((at_.z + reach) / CELL) + 1):
			var there: PackedInt32Array = _near.get(Vector2i(x, z), PackedInt32Array())
			for k in range(0, there.size(), 2): asked[there[k]] = true
			for id in _turns.get(Vector2i(x, z), PackedInt32Array()): asked[id] = true
	for id: int in asked:
		if not _boxes[id].grow(reach).has_point(middle): continue
		var line := at[id]
		for i in line.size() - 1:
			var a := Vector2(line[i].x, line[i].z)
			var b := Vector2(line[i + 1].x, line[i + 1].z)
			if middle.distance_to(Geometry2D.get_closest_point_to_segment(middle, a, b)) > reach: continue
			# Neither on the bridge above nor on the road below.
			if at_.y < minf(line[i].y, line[i + 1].y) - 2.5 or at_.y > maxf(line[i].y, line[i + 1].y) + 2.5: continue
			var away := _from_box(a, b, body.pose, body.half)
			if away <= most: out[id] = minf(away, out.get(id, INF))
	return out


func _sort_turns() -> void:
	if not _turns.is_empty(): return
	for id in lanes.size():
		if not is_turn(id): continue
		var box := _boxes[id]
		for x in range(floori(box.position.x / CELL), floori(box.end.x / CELL) + 1):
			for z in range(floori(box.position.y / CELL), floori(box.end.y / CELL) + 1):
				var key := Vector2i(x, z)
				if not _turns.has(key): _turns[key] = PackedInt32Array()
				_turns[key].append(id)


# Metres between a stretch from a to b and the outline of a body, seen from above. Nothing if they meet.
static func _from_box(a: Vector2, b: Vector2, pose: Transform3D, half: Vector2) -> float:
	var corners := []
	for c in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		var p: Vector3 = pose * Vector3(c.x * half.x, 0, c.y * half.y)
		corners.append(Vector2(p.x, p.z))
	if Geometry2D.is_point_in_polygon(a, PackedVector2Array(corners)): return 0.0
	var least := INF
	for i in 4:
		var on := Geometry2D.get_closest_points_between_segments(a, b, corners[i], corners[(i + 1) % 4])
		least = minf(least, on[0].distance_to(on[1]))
	return least


## How fast one drives there, in metres a second, already slowing down for the bend to come.
func pace(id: int, s: float) -> float:
	var row: Dictionary = lanes[id]
	return row.speed if not row.has("paces") else row.paces[clampi(roundi(s / length(id) * (row.paces.size() - 1)), 0, row.paces.size() - 1)]


# The same for every two metres or so of a lane between junctions, from its first point to its last. The points lie as close as slopes and rounding put
# them, so two neighbours point anywhere. What counts is how far the road turns over some way: 12 metres, as a wide bend is drawn with corners that
# far apart, or 4 round a real corner.
static func _paces(line: PackedVector3Array, s: PackedFloat32Array, limit: float) -> PackedFloat32Array:
	# A short lane may bend as well.
	var parts := maxi(ceili(s[-1] / STEP), 1 if line.size() < 3 else 4)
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


## So many metres to the right of a lane. Before its beginning and past its end it lies as far off as there.
func beside(id: int, s: float, side_: float) -> Vector3:
	var a := along[id]
	var p := at[id]
	var i := clampi(a.bsearch(s) - 1, 0, a.size() - 2)
	var on := p[i].lerp(p[i + 1], clampf((s - a[i]) / maxf(a[i + 1] - a[i], 1e-6), 0, 1))
	return on if side_ == 0.0 else on + (p[i + 1] - p[i]).normalized().cross(Vector3.UP) * side_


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


## The lanes and turns that lead right into this one.
func before(id: int) -> PackedInt32Array:
	if _before.is_empty():
		_before.resize(lanes.size())
		for i in lanes.size(): _before[i] = PackedInt32Array()
		for i in lanes.size():
			for n in lanes[i].next: _before[n].append(i)
	return _before[id]


## All lanes from which one gets to that one, itself included. The turns are among them.
func leading(to: int, wide := 0.0, who := "") -> Dictionary:
	before(to)
	var found := {to: true}
	var open_ := [to]
	while not open_.is_empty():
		var here: int = open_.pop_back()
		# Whoever stands on a lane may leave it. To come onto it one must fit.
		if not takes(here, wide, who): continue
		for b in _before[here]:
			if found.has(b): continue
			found[b] = true
			open_.append(b)
	return found


## { lane, s, off }: the lane nearest to a point, `off` metres to the right of it. With a heading, only
## lanes that go that way.
func nearest(p: Vector3, heading := Vector3.ZERO, within := 40.0) -> Dictionary:
	var best := {}
	var pieces: Array[PackedInt32Array] = []
	if within < CELL * 4.0:
		for x in range(floori((p.x - within) / CELL), floori((p.x + within) / CELL) + 1):
			for z in range(floori((p.z - within) / CELL), floori((p.z + within) / CELL) + 1):
				if _near.has(Vector2i(x, z)): pieces.append(_near[Vector2i(x, z)])
	else: pieces.assign(_near.values())
	for some in pieces:
		for k in range(0, some.size(), 2):
			var id := some[k]
			var i := some[k + 1]
			var a := at[id][i]
			var b := at[id][i + 1]
			var on := Geometry3D.get_closest_point_to_segment(p, a, b)
			var d := on.distance_to(p)
			if d >= within or (heading != Vector3.ZERO and heading.dot(b - a) <= 0.0): continue
			within = d
			best = {"lane": id, "s": along[id][i] + a.distance_to(on), "off": (p - on).dot((b - a).normalized().cross(Vector3.UP))}
	return best


## The lanes that may come within so many metres of a point, seen from above, turns as well. project() tells which do.
func about(p: Vector3, within: float) -> PackedInt32Array:
	var out := PackedInt32Array()
	var there := Vector2(p.x, p.z)
	for id in _boxes.size():
		if there.distance_to(there.clamp(_boxes[id].position, _boxes[id].end)) <= within: out.append(id)
	return out


## The quickest lanes and turns from one lane to another, both included. Empty if there is no way. `wide` leaves out
## what does not take a vehicle of that width, and `who` where its like may not drive.
func route(from: int, to: int, wide := 0.0, who := "") -> PackedInt32Array:
	var asks := seek(from, to, wide, who)
	asks.go_on(1 << 30)
	return asks.way


## The same for whoever has time: a search that goes on by so many lanes whenever it is told to. In a town of 8,000 lanes a way far round takes 60 ms.
##   var asks := net.seek(from, to, 2.5, "bus")
##   if asks.go_on(90): asks.way
func seek(from: int, to: int, wide := 0.0, who := "") -> Search:
	if _fastest == 0.0:
		for row in lanes: _fastest = maxf(_fastest, row.speed)
	var asks := Search.new()
	asks.net = self
	asks.from = from
	asks.to = to
	asks.wide = wide
	asks.who = who
	asks.cost = {from: 0.0}
	asks.heaps = {0: [from]}
	return asks


# Towards the goal first: nobody gets there quicker than in a straight line at the highest speed there is. Those at hand lie in heaps of half a second each, which spares sorting them.
class Search extends RefCounted:
	var net: RefCounted
	var from := 0
	var to := 0
	var wide := 0.0
	var who := ""
	var done := false
	## Empty if there is none, or not yet.
	var way := PackedInt32Array()
	var cost := {}
	var heaps := {}
	var _back := {}
	var _closed := {}
	var _least := 0
	var _most := 0

	## True once it is done.
	func go_on(count: int) -> bool:
		var goal: Vector3 = net.at[to][0]
		while not done and count > 0:
			if _least > _most:
				_end()
				break
			if not heaps.has(_least) or heaps[_least].is_empty():
				heaps.erase(_least)
				_least += 1
				# Everybody else would come later.
				if _closed.has(to): _end()
				continue
			var here: int = heaps[_least].pop_back()
			if _closed.has(here) and _closed[here] <= cost[here]: continue
			_closed[here] = cost[here]
			count -= 1
			for n: int in net.lanes[here].next:
				if not net.takes(n, wide, who): continue
				var c: float = cost[here] + net.length(n) / net.lanes[n].speed + (1.5 if net.is_turn(n) else 0.0)
				if c < cost.get(n, INF):
					cost[n] = c
					_back[n] = here
					var heap := maxi(_least, int((c + (0.0 if n == to else net.at[n][-1].distance_to(goal) / net._fastest)) * 2.0))
					if not heaps.has(heap): heaps[heap] = []
					heaps[heap].append(n)
					_most = maxi(_most, heap)
		return done

	func _end() -> void:
		done = true
		if cost.has(to):
			way = PackedInt32Array([to])
			while _back.has(way[-1]) and way[-1] != from: way.append(_back[way[-1]])
			way.reverse()
		for kept in [cost, heaps, _back, _closed]: kept.clear()
