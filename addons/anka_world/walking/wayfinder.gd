extends RefCounted
# Finds the way to a point on the floor. The grid from tools/walking knows what never moves. Doors
# and sliding panels are drawn over it here as they move. This file says where to go: the caller
# moves the body, or walker.gd does.

# "arrived", "blocked", or "door" when `closed_door` is what stands in the way.
signal finished(result: String)

enum { IDLE, SEARCH, WALK, ASK }
const Ground := preload("ground.gd")
# Paths keep this much more than the body's radius where there is room for it.
const MARGIN := 0.05
# Cells of room beyond which more is no better.
const TIGHT := 7
const TURN := 1.2
# Kinds of block that nobody looks over. One without a kind counts as a wall.
const SOLID := ["wall", "door", "slider", "fixed glass", "window", "rail"]
const COSTS := [1.0, 1.0, 1.0, 1.0, sqrt(2.0), sqrt(2.0), sqrt(2.0), sqrt(2.0)]

# How far beside a tap to look for a place to stand, and how many cells to try in all and per frame.
var reach := 0.4
var limit := 40000
var per_frame := 2500

var ground
var leaves := {}
var ready := false
var state := IDLE
var goal := Vector3.ZERO
var path := []
var index := 0
var expansions := 0
var replans := 0
var closed_door = null

var radius := 0.184
var step := 0.2
var width := 0
var height := 0
var cell := 0.05
var origin := Vector2.ZERO
var mask := PackedByteArray()
var clearance := PackedByteArray()
# Height of the floor in every cell.
var floor_y := PackedFloat32Array()
var live := PackedByteArray()
var stamp = null
# The tip of a turned block can lie between two free cells. Around those, steps are tested exactly.
var tips := PackedByteArray()
var fixed_tips := PackedByteArray()
var turned := []
var turned_leaves := []

var start_cell := -1
var goal_cell := -1
var score := PackedFloat32Array()
var came := PackedInt32Array()
var shut := PackedByteArray()
var heap_keys := PackedFloat32Array()
var heap := PackedInt32Array()
var ignore_live := false
var stuck := 0.0


# `leaves` names the moving blocks. Each value is a function that says whether the leaf is closed.
func setup(on, grid: Dictionary, moving := {}) -> void:
	cancel()
	ground = on
	leaves = moving
	stamp = null
	width = int(grid.dims[0])
	height = int(grid.dims[1])
	cell = grid.cell
	radius = grid.radius
	step = grid.step
	origin = Vector2(grid.origin[0], grid.origin[1])
	mask = PackedByteArray()
	var open := 0
	for count in grid.mask:
		var run := PackedByteArray()
		run.resize(int(count))
		run.fill(open)
		mask.append_array(run)
		open = 1 - open
	clearance = expand(grid.clearance)
	live = PackedByteArray()
	live.resize(width * height)
	floor_y = PackedFloat32Array()
	floor_y.resize(width * height)
	var ids := expand(grid.floor)
	for i in ids.size():
		if ids[i]: floor_y[i] = grid.floors[ids[i] - 1].y
	fixed_tips = PackedByteArray()
	fixed_tips.resize(width * height)
	turned = []
	for id in ground.blocks:
		if id in leaves or ground.blocks[id].get("rotation", 0.0) == 0.0: continue
		turned.append(ground.blocks[id])
		draw(ground.blocks[id], fixed_tips, cell)
	ready = mask.size() == width * height
	if not ready: push_error("The walking grid does not have the size it states")


func expand(pairs: Array) -> PackedByteArray:
	var out := PackedByteArray()
	for i in range(0, pairs.size(), 2):
		var run := PackedByteArray()
		run.resize(int(pairs[i + 1]))
		run.fill(int(pairs[i]))
		out.append_array(run)
	return out


# ---------- geometry ----------


func cell_at(p: Vector3) -> int:
	var x := roundi((p.x - origin.x) / cell)
	var z := roundi((p.z - origin.y) / cell)
	return -1 if x < 0 or z < 0 or x >= width or z >= height else z * width + x


func point_of(i: int) -> Vector3:
	@warning_ignore("integer_division")
	return Vector3(origin.x + (i % width) * cell, 0, origin.y + (i / width) * cell)


func clear(from: Vector3, to: Vector3, room := radius) -> bool:
	for b in ground.blocks.values():
		if Ground.crosses(b, from, to, room): return false
	return Ground.level(ground, from, to, step)


func refresh() -> bool:
	# Draw the moving leaves again if any of them moved. True when they did.
	var now := []
	for id in leaves:
		var b = ground.blocks.get(id)
		now.append(null if b == null else [b.at, b.size, b.get("rotation", 0.0)])
	if now == stamp: return false
	stamp = now
	live.fill(0)
	tips = fixed_tips.duplicate()
	turned_leaves = []
	for id in leaves:
		var b = ground.blocks.get(id)
		if b == null: continue
		draw(b, live, 0.0)
		if b.get("rotation", 0.0) != 0.0:
			turned_leaves.append(b)
			draw(b, tips, cell)
	return true


func draw(b: Dictionary, cells: PackedByteArray, more: float) -> void:
	# Mark the cells where a body would touch a block, or come within `more` of that.
	var far := Vector2(b.size.x, b.size.z).length() * 0.5 + (radius + more) * 1.5
	var x0 := maxi(0, floori((b.at.x - far - origin.x) / cell))
	var x1 := mini(width - 1, ceili((b.at.x + far - origin.x) / cell))
	var z0 := maxi(0, floori((b.at.z - far - origin.y) / cell))
	var z1 := mini(height - 1, ceili((b.at.z + far - origin.y) / cell))
	for z in range(z0, z1 + 1):
		for x in range(x0, x1 + 1):
			var i := z * width + x
			if Ground.inside(b, point_of(i), radius + more) > 0.0: cells[i] = 1


func walkable(i: int) -> bool:
	return mask[i] == 1 and (ignore_live or live[i] == 0)


func nearest(p: Vector3) -> int:
	# The closest cell to stand in on the same floor, with nothing between.
	var from := cell_at(p)
	var y: float = ground.floor_height_at(p)
	if from < 0 or is_nan(y): return -1
	var best := -1
	var distance := reach + 0.001
	var n := ceili(reach / cell)
	var flat := Vector3(p.x, 0, p.z)
	for dz in range(-n, n + 1):
		for dx in range(-n, n + 1):
			var x := from % width + dx
			@warning_ignore("integer_division")
			var z := from / width + dz
			if x < 0 or z < 0 or x >= width or z >= height or not walkable(z * width + x): continue
			var q := point_of(z * width + x)
			var d := q.distance_to(flat)
			if d >= distance or absf(floor_y[z * width + x] - y) > 0.005 or not sees(flat, q): continue
			distance = d
			best = z * width + x
	return best


func sees(from: Vector3, to: Vector3) -> bool:
	# A tap on the rug under a table may mean the floor beside it, but never the floor behind a wall.
	for b in ground.blocks.values():
		if b.get("kind", "wall") in SOLID and Ground.crosses(b, from, to, 0.0): return false
	return true


# ---------- search ----------


func go(from: Vector3, to: Vector3) -> bool:
	# Start for a point on the floor. False when nobody can stand near it.
	cancel()
	if not ready: return false
	closed_door = null
	replans = 0
	return plan(from, to)


func plan(from: Vector3, to: Vector3) -> bool:
	refresh()
	ignore_live = false
	start_cell = nearest(from)
	goal_cell = nearest(to)
	if goal_cell < 0 or start_cell < 0:
		state = IDLE
		return false
	goal = point_of(goal_cell)
	goal.y = floor_y[goal_cell]
	begin()
	state = SEARCH
	return true


func begin() -> void:
	var n := width * height
	score.resize(n)
	score.fill(INF)
	came.resize(n)
	came.fill(-1)
	shut.resize(n)
	shut.fill(0)
	heap.clear()
	heap_keys.clear()
	expansions = 0
	score[start_cell] = 0.0
	push(start_cell, octile(start_cell))


func octile(i: int) -> float:
	var dx := absi(i % width - goal_cell % width)
	@warning_ignore("integer_division")
	var dz := absi(i / width - goal_cell / width)
	return maxi(dx, dz) + 0.41421356 * mini(dx, dz)


func push(i: int, key: float) -> void:
	var at := heap.size()
	heap.append(i)
	heap_keys.append(key)
	while at > 0:
		var up := (at - 1) >> 1
		if heap_keys[up] <= key: break
		heap[at] = heap[up]
		heap_keys[at] = heap_keys[up]
		at = up
	heap[at] = i
	heap_keys[at] = key


func pop() -> int:
	var top := heap[0]
	var end := heap.size() - 1
	var i := heap[end]
	var key := heap_keys[end]
	heap.resize(end)
	heap_keys.resize(end)
	if end == 0: return top
	var at := 0
	while true:
		var child := at * 2 + 1
		if child >= end: break
		if child + 1 < end and heap_keys[child + 1] < heap_keys[child]: child += 1
		if heap_keys[child] >= key: break
		heap[at] = heap[child]
		heap_keys[at] = heap_keys[child]
		at = child
	heap[at] = i
	heap_keys[at] = key
	return top


func search(budget: int) -> int:
	# 1 found, 0 still looking, -1 no way, or too far. Eight neighbours, no cut corners.
	var steps := [1, -1, width, -width, 1 + width, 1 - width, -1 + width, -1 - width]
	while heap.size():
		if budget <= 0: return 0
		var i := pop()
		if shut[i]: continue
		shut[i] = 1
		if i == goal_cell: return 1
		budget -= 1
		expansions += 1
		if expansions > limit: return -1
		var x := i % width
		# Nothing on the rim of a grid is walkable, but one from elsewhere could be wrong.
		if x == 0 or x == width - 1 or i < width or i >= width * (height - 1): continue
		var side := [onto(i, i + 1), onto(i, i - 1), onto(i, i + width), onto(i, i - width)]
		for k in 8:
			var j: int = i + steps[k]
			if k < 4:
				if not side[k]: continue
			elif not side[0 if k < 6 else 1] or not side[2 if k % 2 == 0 else 3] or not onto(i, j): continue
			if shut[j]: continue
			# Room to spare costs nothing. Hugging a jamb costs up to twice the distance.
			var cost: float = score[i] + COSTS[k] * (1.0 + maxf(0.0, TIGHT - clearance[j]) / TIGHT)
			if cost < score[j]:
				score[j] = cost
				came[j] = i
				push(j, cost + octile(j))
	return -1


func onto(i: int, j: int) -> bool:
	if not walkable(j) or absf(floor_y[j] - floor_y[i]) > step + Ground.HAIR: return false
	if not tips[i] and not tips[j]: return true
	var from := point_of(i)
	var to := point_of(j)
	for b in turned:
		if Ground.crosses(b, from, to, radius): return false
	if not ignore_live:
		for b in turned_leaves:
			if Ground.crosses(b, from, to, radius): return false
	return true


func trail() -> Array:
	var cells := []
	var i := goal_cell
	while i >= 0:
		cells.append(point_of(i))
		i = came[i]
	cells.reverse()
	return cells


func smooth(from: Vector3, cells: Array) -> Array:
	# Pull the string tight wherever the whole straight way is clear, with some margin if there is
	# room. Neighbouring cells are always a legal step.
	var out := []
	var at := Vector3(from.x, 0, from.z)
	var i := 0
	while i < cells.size():
		var best := i
		# Far ones first, halving, so a long hall costs few tests.
		var far := cells.size() - 1
		while far > i:
			if clear(at, cells[far], radius + MARGIN) or (far - i < 6 and clear(at, cells[far])):
				best = far
				break
			far = i + ((far - i) >> 1)
		while best + 1 < cells.size() and clear(at, cells[best + 1], radius + MARGIN): best += 1
		at = cells[best]
		out.append(at)
		i = best + 1
	return out


# ---------- walking ----------


func cancel() -> void:
	state = IDLE
	path = []
	heap.clear()
	heap_keys.clear()


func active() -> bool:
	return state != IDLE


func think(body: Vector3) -> void:
	# Once per frame, before steer(). The work per frame is bounded, so a tap never stalls the picture.
	if state == SEARCH:
		if refresh():
			# Results against a leaf that has moved since are worthless.
			if not plan(body, goal): fail(body)
			return
		var found := search(per_frame)
		if found < 0: fail(body)
		if found != 1: return
		path = smooth(body, trail())
		index = 0
		stuck = 0.0
		state = WALK
	elif state == ASK:
		var found := search(per_frame)
		if found: over(leaf_on(trail()) if found == 1 else null)
	elif state == WALK and refresh():
		var at := Vector3(body.x, 0, body.z)
		for i in range(index, path.size()):
			if not clear(at, path[i]):
				again(body)
				return
			at = path[i]


func again(body: Vector3) -> void:
	# One new plan per walk, then give up.
	replans += 1
	if replans > 1 or not plan(body, goal): fail(body)


func fail(body: Vector3) -> void:
	# Look for the way again as if every leaf were gone. A closed one on it is the reason.
	ignore_live = true
	start_cell = nearest(body)
	goal_cell = nearest(goal)
	path = []
	if start_cell < 0 or goal_cell < 0 or not leaves.keys().any(shut_now):
		over(null)
		return
	begin()
	state = ASK


func over(door) -> void:
	closed_door = door
	cancel()
	finished.emit("blocked" if door == null else "door")


func shut_now(id) -> bool:
	return ground.blocks.has(id) and leaves[id].call()


func leaf_on(way: Array):
	for i in way.size():
		for id in leaves:
			if shut_now(id) and Ground.crosses(ground.blocks[id], way[maxi(0, i - 1)], way[i], radius): return id
	return null


func steer(body: Vector3) -> Vector3:
	# The direction to walk in now, or zero.
	if state != WALK: return Vector3.ZERO
	var at := Vector3(body.x, 0, body.z)
	while index < path.size() - 1:
		var near := at.distance_to(path[index])
		if near < 0.06 or (near < 0.35 and clear(at, path[index + 1])): index += 1
		else: break
	var d: Vector3 = path[index] - at
	if index == path.size() - 1 and d.length() < 0.05:
		cancel()
		finished.emit("arrived")
		return Vector3.ZERO
	return d.normalized()


func walked(body: Vector3, wanted: float, did: float, dt: float) -> void:
	# The caller tests every step against what stands there now. Held up means plan again.
	if state != WALK: return
	stuck = stuck + dt if did < wanted * 0.25 else 0.0
	if stuck > 0.3:
		stuck = 0.0
		stamp = null
		again(body)


static func yaw_step(yaw: float, direction: Vector3, dt: float) -> float:
	# Turn to face the way at no more than TURN, easing out over the last few degrees.
	var error := angle_difference(yaw, atan2(-direction.x, -direction.z))
	return yaw + clampf(error * (1.0 - exp(-5.0 * dt)), -TURN * dt, TURN * dt)
