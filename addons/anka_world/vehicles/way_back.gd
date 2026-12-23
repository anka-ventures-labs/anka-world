extends RefCounted
## Finds the short manoeuvre that brings a stranded car back into its lane:
## arcs ahead and astern, as a driver would shuffle out of a corner. A search
## over constant-curvature steps (hybrid A*), spread over frames by `think`.
##
##     var back := WayBack.new()
##     back.start(car, lane, 1.4, free, blocked)
##     back.think(12)            # each frame until back.ready
##     var now := back.drive(car, speed, dt)
##
## `lane` is a pose on the lane's middle, -Z along the traffic. `free` is asked
## about what never moves, `blocked` about what may drive off.

const STEP := 1.88
const CURVES := [0.0, 0.222, -0.222, 0.111, -0.111]

var ready := false
## Pieces of {gear, curve, left}; empty and ready means there is no way.
var plan: Array[Dictionary] = []
var lane: Transform3D
var open: Array[Dictionary] = []
var seen := {}
var free: Callable
var blocked: Callable
var near := 0.5
var left := 0


## A pose after driving a number of metres, backwards when negative, on a curve.
static func arc(pose: Transform3D, curve: float, metres: float) -> Transform3D:
	var turn := metres * curve
	var chord := metres if curve == 0.0 else 2.0 * sin(0.5 * turn) / curve
	var half := pose.basis.rotated(Vector3.UP, turn * 0.5)
	return Transform3D(pose.basis.rotated(Vector3.UP, turn), pose.origin - half.z * chord)


## `reach`: how close to the lane's middle is good enough. `tries`: steps looked at.
func start(car: Transform3D, to: Transform3D, reach: float, is_free: Callable, is_blocked: Callable, tries := 330):
	lane = to
	near = reach
	free = is_free
	blocked = is_blocked
	left = tries
	ready = false
	plan.clear()
	open.clear()
	seen.clear()
	_offer(car, {}, 0.0, 0, 0.0)


func _offer(pose: Transform3D, from: Dictionary, curve: float, gear: int, cost: float):
	var at := pose.origin * lane
	var yaw := angle_difference(lane.basis.get_euler().y, pose.basis.get_euler().y)
	if absf(at.z) > 26 or absf(at.x) > 32: return
	var key := Vector4i(roundi(at.x * 1.5), roundi(at.z), roundi(yaw * 7), gear)
	if seen.get(key, INF) <= cost: return
	seen[key] = cost
	var miss := absf(at.x)
	open.append({"pose": pose, "from": from, "curve": curve, "gear": gear, "cost": cost, "miss": miss,
		"yaw": yaw, "score": cost + (miss + absf(yaw) * 5) * 1.65})


## Look at some more steps. True once there is an answer, good or bad.
func think(steps := 12) -> bool:
	for i in steps:
		if ready: return true
		if open.is_empty() or left <= 0:
			ready = true
			return true
		left -= 1
		var best := 0
		for j in range(1, open.size()):
			if open[j].score < open[best].score: best = j
		var now := open[best]
		open[best] = open[-1]
		open.pop_back()
		if now.from and now.miss < near and absf(now.yaw) < 0.25 and _runs_out(now.pose):
			while now.from:
				plan.push_front({"gear": now.gear, "curve": now.curve, "left": STEP})
				now = now.from
			ready = true
			return true
		for gear in [1, -1]:
			for curve: float in CURVES:
				var pose := now.pose as Transform3D
				var clear := true
				for j in range(1, 6):
					pose = arc(now.pose, curve, gear * STEP * j / 5.0)
					if not free.call(pose) or blocked.call(pose):
						clear = false
						break
				if clear:
					var shift := 3.7 if now.gear and gear != now.gear else 0.0
					_offer(pose, now, curve, gear, now.cost + STEP + (0.52 if gear < 0 else 0.0) + shift
						+ absf(now.curve - curve) * 1.6)
	return ready


func _runs_out(pose: Transform3D) -> bool:
	for metres in [2, 4, 6, 8, 10]:
		if blocked.call(arc(pose, 0.0, metres)): return false
	return true


## Drive the plan. Returns pose, speed, curve and gear; `plan` empties at the end.
func drive(car: Transform3D, speed: float, dt: float) -> Dictionary:
	var piece := plan[0]
	var gear: int = piece.gear
	var ahead := 0.0
	for next in plan:
		if next.gear != gear: break
		ahead += next.left
	var now := absf(speed)
	var target := minf(4.3 if gear > 0 else 2.6, sqrt(5.6 * ahead))
	var then := clampf(target, now - 3.1 * dt, now + 2.4 * dt)
	var metres := minf((now + then) * dt / 2, piece.left)
	var pose := arc(car, piece.curve, metres * gear)
	piece.left -= metres
	if piece.left < 0.00001: plan.pop_front()
	var going: bool = not plan.is_empty() and plan[0].gear == gear
	return {"pose": pose, "speed": then * gear if going else 0.0, "curve": piece.curve, "gear": gear}
