extends MeshInstance3D
## A cable, hose or rope between two ends, that hangs and lies as heavy rubber does. It is laid along a few points, falls, comes to rest and
## then costs nothing until it is laid again.
##
##   var lead := Cable.new()
##   add_child(lead)
##   lead.lay([outlet, sill, rear_corner, behind_port, port], 0.0125, func(p): return 0.0)
##   lead.advance(delta)     # every frame; or lead.settle() to have it at rest at once
##
## Points in the parent's frame, metres, Y up, and `ground` gives the height of what is under a point of it. The first and the last stretch keep
## the direction they were given, as a cable does where it leaves a socket.

# Short steps, because a taut row of beads stretches by gravity times the square of them.
const STEP := 1.0 / 480.0
const GRAVITY := 9.81
## How far apart the beads are. Between them the mesh is a smooth curve.
var spacing := 0.09
## How much longer than the way it was laid.
var slack := 1.03
## The tightest it bends, metres.
var bend := 0.09
## How strongly it straightens, 0 for a rope to 0.5 for thick rubber.
var stiff := 0.2
var sides := 9
var resting := true

var _at := PackedVector3Array()
var _was := PackedVector3Array()
var _link := 0.0
var _radius := 0.01
var _ground := Callable()
var _left := 0.0
var _age := 0.0
var _before := PackedVector3Array()
var _looked := 0.0


## The shortest way over the ground from one point to another that stays out of a rectangle, such as a car seen from above with some room
## round it: both points and the corners between them. A point inside goes out by the nearest side first.
static func around(from: Vector2, to: Vector2, room: Rect2) -> PackedVector2Array:
	var start := _outside(from, room)
	var end := _outside(to, room)
	var corners := [room.position, Vector2(room.end.x, room.position.y), room.end, Vector2(room.position.x, room.end.y)]
	var best := PackedVector2Array([start, end])
	var shortest := INF if _crosses(start, end, room) else 0.0
	for first in 4 if shortest > 0.0 else 0:
		for turn in [1, 3]:
			var path := PackedVector2Array([start])
			var length := 0.0
			for k in 4:
				var corner: Vector2 = corners[(first + turn * k) % 4]
				if _crosses(path[-1], corner, room): break
				length += path[-1].distance_to(corner)
				path.append(corner)
				if _crosses(corner, end, room): continue
				if length + corner.distance_to(end) < shortest:
					shortest = length + corner.distance_to(end)
					best = path + PackedVector2Array([end])
				break
	if start != from: best.insert(0, from)
	if end != to: best.append(to)
	return best


static func _outside(p: Vector2, room: Rect2) -> Vector2:
	if not room.grow(-1e-4).has_point(p): return p
	var ways := [Vector2(room.position.x, p.y), Vector2(room.end.x, p.y), Vector2(p.x, room.position.y), Vector2(p.x, room.end.y)]
	ways.sort_custom(func(a, b): return a.distance_squared_to(p) < b.distance_squared_to(p))
	return ways[0]


# Through the inside, not along a side.
static func _crosses(a: Vector2, b: Vector2, room: Rect2) -> bool:
	var inner := room.grow(-1e-3)
	var enter := 0.0
	var leave := 1.0
	for axis in 2:
		var go := b[axis] - a[axis]
		if absf(go) < 1e-9:
			if a[axis] <= inner.position[axis] or a[axis] >= inner.end[axis]: return false
			continue
		var one := (inner.position[axis] - a[axis]) / go
		var two := (inner.end[axis] - a[axis]) / go
		enter = maxf(enter, minf(one, two))
		leave = minf(leave, maxf(one, two))
	return enter < leave


func lay(way: Array, radius: float, ground: Callable) -> void:
	var length := 0.0
	for i in range(1, way.size()): length += way[i - 1].distance_to(way[i])
	var n := maxi(5, roundi(length / spacing))
	_at.resize(n + 1)
	var i := 1
	var gone := 0.0
	for k in n + 1:
		var s := length * k / n
		while i < way.size() - 1 and s > gone + way[i - 1].distance_to(way[i]):
			gone += way[i - 1].distance_to(way[i])
			i += 1
		_at[k] = way[i - 1].move_toward(way[i], s - gone)
	_was = _at.duplicate()
	_link = length * slack / n
	_radius = radius
	_ground = ground
	_age = 0.0
	_left = 0.0
	_looked = 0.0
	_before = _at.duplicate()
	resting = false
	_draw_it()


## True if it moved.
func advance(delta: float) -> bool:
	if resting: return false
	_left = minf(_left + delta, 0.05)
	while _left >= STEP and not resting:
		_left -= STEP
		_fall()
	_draw_it()
	return true


func settle() -> void:
	while not resting: _fall()
	_draw_it()


## Where it is, from the first end to the last.
func beads() -> PackedVector3Array:
	return _at


func length() -> float:
	var out := 0.0
	for i in range(1, _at.size()): out += _at[i - 1].distance_to(_at[i])
	return out


func _fall() -> void:
	var n := _at.size()
	for i in range(2, n - 2):
		var p := _at[i]
		var v := (p - _was[i]) * 0.9925
		# What lies on the ground does not slide.
		if p.y < _ground.call(p) + _radius + 0.0005: v = Vector3(v.x * 0.7, v.y, v.z * 0.7)
		_was[i] = p
		_at[i] = p + v + Vector3.DOWN * (GRAVITY * STEP * STEP)
	# Bending has its own moment: a bead goes towards the line between its neighbours, and they the other way.
	for i in range(1, n - 1):
		var off := ((_at[i - 1] + _at[i + 1]) * 0.5 - _at[i]) * (stiff * 0.25)
		if i > 1 and i < n - 2: _at[i] += off
		if i > 2: _at[i - 1] -= off * 0.5
		if i < n - 3: _at[i + 1] -= off * 0.5
	var fold := 2.0 * _link * cos(minf(_link / (2.0 * bend), 1.4))
	for pass_ in 3:
		# From either end in turn, or the far one would hang lower.
		for k in range(1, n):
			var i := k if pass_ % 2 else n - k
			_pull(i - 1, i, _link, false)
			if i > 1: _pull(i - 2, i, fold, true)
	for i in range(2, n - 2):
		var low: float = _ground.call(_at[i]) + _radius
		if _at[i].y < low: _at[i].y = low
	_age += STEP
	if _age < _looked + 0.25: return
	# At rest once no bead creeps by more than 2 cm a second, where rubber on concrete would hold.
	var moved := 0.0
	for i in n: moved = maxf(moved, _at[i].distance_squared_to(_before[i]))
	_before = _at.duplicate()
	_looked = _age
	resting = _age > 6.0 or moved < 2.5e-5


# `apart`: only ever pushes, which is what keeps it from folding.
func _pull(a: int, b: int, want: float, apart: bool) -> void:
	var way := _at[b] - _at[a]
	var far := way.length()
	if far < 1e-6 or (apart and far > want): return
	var free_a := 0.0 if a < 2 else 1.0
	var free_b := 0.0 if b > _at.size() - 3 else 1.0
	if free_a + free_b == 0.0: return
	way *= (far - want) / far / (free_a + free_b)
	_at[a] += way * free_a
	_at[b] -= way * free_b


func _draw_it() -> void:
	var curve := PackedVector3Array()
	var n := _at.size()
	for i in n - 1:
		var before := _at[maxi(i - 1, 0)]
		var after := _at[mini(i + 2, n - 1)]
		for k in 3: curve.append(_at[i].cubic_interpolate(_at[i + 1], before, after, k / 3.0))
	curve.append(_at[-1])
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var triangles := PackedInt32Array()
	var side := Vector3.ZERO
	for i in curve.size():
		var along := (curve[mini(i + 1, curve.size() - 1)] - curve[maxi(i - 1, 0)]).normalized()
		# Carried along, so that it does not twist.
		if i == 0: side = along.cross(Vector3.RIGHT if absf(along.x) < 0.7 else Vector3.UP)
		side = (side - along * side.dot(along)).normalized()
		var up := along.cross(side)
		for k in sides:
			var a := TAU * k / sides
			var out := side * cos(a) + up * sin(a)
			points.append(curve[i] + out * _radius)
			normals.append(out)
			if i == 0: continue
			var here := i * sides + k
			var next := i * sides + (k + 1) % sides
			triangles.append_array([here - sides, here, next, here - sides, next, next - sides])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = triangles
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh = made
