extends RefCounted
## What happens when a driven car touches something, made for driving rather
## than for crash tests: other cars are shoved aside, walls and rails are slid
## along, posts are rounded, and no pose is a dead end.
##
## A pose is a Transform3D on flat ground with -Z forward. `half` is half the
## body's width and length in metres. `free` asks the game whether a pose is
## clear of whatever cannot be moved.


static func forward(yaw: float) -> Vector3:
	return Vector3(-sin(yaw), 0, -cos(yaw))


## How deep two bodies overlap, negative when apart, and the way out of it from
## `a` towards `b` along the shallowest side.
static func overlap(a: Transform3D, b: Transform3D, half: Vector2, other := Vector2.ZERO) -> Dictionary:
	if other == Vector2.ZERO: other = half
	var gap := b.origin - a.origin
	gap.y = 0
	var depth := INF
	var normal := Vector3.ZERO
	for axis: Vector3 in [a.basis.x, a.basis.z, b.basis.x, b.basis.z]:
		var reach := absf(axis.dot(a.basis.x)) * half.x + absf(axis.dot(a.basis.z)) * half.y
		reach += absf(axis.dot(b.basis.x)) * other.x + absf(axis.dot(b.basis.z)) * other.y
		var along := axis.dot(gap)
		if reach - absf(along) < depth:
			depth = reach - absf(along)
			normal = axis * (1.0 if along >= 0 else -1.0)
	return {"depth": depth, "normal": normal}


## The blow between two cars that touch. The driven car (`a`) loses at most a
## quarter of its speed and is never towed or turned back; the other takes the
## rest as a velocity and a spin. `way` is where the driven car is heading.
static func impact(a: Transform3D, way: Vector3, speed: float, mass: float,
		b: Transform3D, velocity: Vector3, other_mass: float, normal: Vector3) -> Dictionary:
	var closing := maxf(0.0, (way * speed - velocity).dot(normal))
	var impulse := 1.1 * closing / (1.0 / mass + 1.0 / other_mass)
	# It leaves at least as fast as it was met, or it would be hit all over again.
	var kick := minf(40.0, maxf(impulse / other_mass, closing * 1.05))
	var arm := (b.origin - a.origin) * 0.5
	var leverage := arm.x * normal.z - arm.z * normal.x
	var ahead := maxf(0.0, signf(speed) * way.dot(normal))
	# Off to one side as well, or it would ride along on the bonnet for ever.
	var right := way.cross(Vector3.UP) * signf(speed)
	var side := 1.0 if (b.origin - a.origin).dot(right) >= 0 else -1.0
	var aside := right * side * maxf(2.4, kick * 0.25) if ahead > 0.5 and closing > 0.0 else Vector3.ZERO
	var loss := minf(absf(speed) * 0.26, ahead * impulse / mass * 0.48)
	return {
		"closing": closing,
		"speed": speed - signf(speed) * loss,
		"velocity": velocity * minf(0.45, 10.0 / maxf(1.0, velocity.length())) + normal * kick + aside,
		"spin": clampf(leverage * kick * 0.36, -2.4, 2.4),
		"yaw": clampf(leverage * impulse / mass * 0.09, -0.44, 0.44),
	}


## Somewhere beside or ahead of the driven car for a body in its way, and the
## velocity that takes it on from there. Empty when it is pinned.
static func push_aside(car: Transform3D, way: Vector3, speed: float, other: Transform3D,
		half: Vector2, free: Callable, other_half := Vector2.ZERO) -> Dictionary:
	var right := way.cross(Vector3.UP)
	var side := 1.0 if (other.origin - car.origin).dot(right) >= 0 else -1.0
	var impulse := minf(11.0, absf(speed) * 0.56 + 1.8)
	# Beside a kerb there may be room only along it.
	for lane: Vector2 in [Vector2(side, 0.72), Vector2(-side, 0.72), Vector2(0, 0.72), Vector2(side, 0), Vector2(-side, 0)]:
		var line := way * lane.y + right * lane.x
		var pose := other
		for i in 40:
			pose.origin = other.origin + line * (0.2 * i)
			if not free.call(pose): break
			if overlap(car, pose, half, other_half).depth < -0.02:
				return {"pose": pose, "velocity": line * impulse, "spin": -lane.x * 0.37}
	return {}


## A shoved body rolls to a stop, or stops against what it meets. `state` holds
## `velocity` and `spin` and keeps them. Returns the new pose.
static func coast(pose: Transform3D, state: Dictionary, dt: float, free: Callable) -> Transform3D:
	var velocity: Vector3 = state.velocity
	if velocity.length() > 0.035:
		var next := Transform3D(pose.basis.rotated(Vector3.UP, state.spin * dt), pose.origin + velocity * dt)
		if free.call(next):
			var drag := exp(-2.45 * dt)
			state.velocity = velocity * drag
			state.spin *= drag
			return next
	state.velocity = Vector3.ZERO
	state.spin = 0.0
	return pose


## The nearest thing to `motion` that is clear: past a post, along a rail, round
## a corner, or square to a wall while the nose comes round. Held against a wall
## the car turns itself out. `aim` is the yaw it would rather have.
##
## Returns pose, share (of the speed that is kept) and turned (radians), or an
## empty answer when even that is closed.
static func brush(pose: Transform3D, motion: Vector3, aim: float, dt: float, free: Callable) -> Dictionary:
	if motion.is_zero_approx(): return {}
	var yaw := pose.basis.get_euler().y
	var nose := clampf(angle_difference(yaw, aim), -1.9 * dt, 1.9 * dt)
	var size := motion.length()
	var way := motion / size
	# Leave a little faster than a crawl, or a slow car would hang on the wall.
	# A fast one must not jump sideways either.
	var least := clampf(size, 0.7 * dt, 4.0 * dt)
	for turn: float in ([nose, 0.0] if absf(nose) > 0.0001 else [0.0]):
		var basis := Basis(Vector3.UP, yaw + turn)
		for bend: float in [0.0, 0.12, 0.27, 0.46, 0.69, 0.92, 1.2, 1.5, 1.65]:
			for side: float in ([1.0, -1.0] if nose >= 0 else [-1.0, 1.0]):
				var line := way.rotated(Vector3.UP, side * bend)
				var step := line * maxf(size * cos(bend), least * sin(bend))
				if bend == 0.0 and turn == 0.0: continue
				if free.call(Transform3D(basis, pose.origin + step)):
					return {"pose": Transform3D(basis, pose.origin + step), "turned": turn,
						"share": exp(-dt * (0.36 + 5.0 * sin(bend) ** 2)), "bend": bend}
	# Wedged, as a car turning beside a wall can be: turn on the spot, then ease out.
	for turn: float in [nose, -nose]:
		var basis := Basis(Vector3.UP, yaw + turn)
		for out: float in [0.0, 0.02, 0.06, 0.12]:
			for i in 8:
				var step := Vector3.FORWARD.rotated(Vector3.UP, yaw + i * TAU / 8) * out
				if free.call(Transform3D(basis, pose.origin + step)) and (turn or out):
					return {"pose": Transform3D(basis, pose.origin + step), "turned": turn, "share": 0.0, "bend": PI / 2}
				if out == 0.0: break
	return {}


# --- Planar crash response for hard mode. Lengths in metres, velocities in
# m/s and rad/s. Keep the road controller for ordinary driving and lane AI.
# The yaw inertia is that of a uniform rectangle. Actual mass can be put on
# a traffic kind; the width-based estimate is for models without it.
static func inertia(half: Vector2) -> float:
	return half.length_squared() / 3.0


static func advance(at: Transform3D, velocity: Vector3, spin: float, dt: float) -> Transform3D:
	return Transform3D(at.basis.rotated(Vector3.UP, spin * dt), at.origin + velocity * dt)


# Across a contact face, get the span of the leading edge. For an oblique
# hit it is just the leading corner. Allow 4 cm of give before narrowing.
static func _span(at: Transform3D, half: Vector2, n: Vector3, side: Vector3) -> Vector3:
	var tip := at.origin
	var width := 0.0
	for axis: Vector3 in [at.basis.x * half.x, at.basis.z * half.y]:
		var reach := axis.dot(n)
		if absf(reach) < 0.02: width += absf(axis.dot(side))
		else: tip += signf(reach) * axis
	var middle := tip.dot(side)
	return Vector3(middle - width, middle + width, tip.dot(n))


## First contact within an overlapping step. Find the actual patch in world
## space and its time as a fraction of the step. Both boxes can be moving.
static func meet(a: Transform3D, end_a: Transform3D, ha: Vector2,
		b: Transform3D, end_b: Transform3D, hb: Vector2) -> Dictionary:
	var touch := overlap(end_a, end_b, ha, hb)
	if touch.depth <= 0.0: return {}
	var before := overlap(a, b, ha, hb)
	if before.depth > 0.0 and touch.depth <= before.depth: return {}
	var lo := 0.0
	var hi := 1.0
	if before.depth >= 0.0:
		hi = 0.0
		touch = before
	else:
		for i in 10:
			var mid := 0.5 * (lo + hi)
			var there := overlap(a.interpolate_with(end_a, mid), b.interpolate_with(end_b, mid), ha, hb)
			if there.depth <= 0.0: lo = mid
			else:
				hi = mid
				touch = there
	a = a.interpolate_with(end_a, hi)
	b = b.interpolate_with(end_b, hi)
	var n: Vector3 = touch.normal
	var side := Vector3.UP.cross(n)
	var p := _span(a, ha, n, side)
	var q := _span(b, hb, -n, side)
	var left := maxf(p.x, q.x)
	var right := minf(p.y, q.y)
	var at := (n * (p.z - q.z) + side * (left + right)) * 0.5
	return {"a": a, "b": b, "at": at, "n": n, "wide": maxf(0.15, (right - left) * 0.5), "fraction": hi}


# Equal and opposite impulses at the patch. A blow away from the centre
# spends part of its energy on yaw. Solve tangential slip after compression.
static func exchange(hit: Dictionary, va: Vector3, wa: float, ma: float, ha: Vector2,
		vb: Vector3, wb: float, mb: float, hb: Vector2, rebound: float) -> Dictionary:
	var n: Vector3 = hit.n
	var tangent := Vector3.UP.cross(n)
	var arm_a := Vector3.UP.cross(hit.at - hit.a.origin)
	var arm_b := Vector3.UP.cross(hit.at - hit.b.origin)
	var relative := va + wa * arm_a - vb - wb * arm_b
	var closing := relative.dot(n)
	if closing <= 0.0: return {}
	var ia := 1.0 / (ma * inertia(ha))
	var ib := 1.0 / (mb * inertia(hb))
	var inv := 1.0 / ma + 1.0 / mb
	var kn := inv + arm_a.dot(n) ** 2 * ia + arm_b.dot(n) ** 2 * ib
	var kt := inv + arm_a.dot(tangent) ** 2 * ia + arm_b.dot(tangent) ** 2 * ib
	# No bounce at parking speeds. Contact friction is a gameplay estimate.
	var normal := (1.0 + rebound * smoothstep(1.0, 4.0, closing)) * closing / kn
	var impulse := normal * n
	var slip := (relative - arm_a * arm_a.dot(impulse) * ia - arm_b * arm_b.dot(impulse) * ib).dot(tangent)
	var rub := clampf(slip / kt, -0.25 * normal, 0.25 * normal)
	impulse += tangent * rub
	var dissipated := normal * (closing - 0.5 * kn * normal) + rub * (slip - 0.5 * kt * rub)
	return {"va": va - impulse / ma, "vb": vb + impulse / mb,
		"wa": wa - arm_a.dot(impulse) * ia, "wb": wb + arm_b.dot(impulse) * ib,
		"energy": 0.5 * dissipated, "closing": closing, "kick_a": -impulse / ma, "kick_b": impulse / mb}


# Friction-limited side force at each axle. The same tyre force that opposes
# lateral slip damps the spin. 7.8 m/s² dry peak grip is an estimate.
static func scrub(at: Transform3D, v: Vector3, omega: float, axle: float, half: Vector2,
		dt: float, brake: float, grip := 1.0) -> Dictionary:
	var offset := axle * 0.5
	var lateral := v.dot(at.basis.x)
	var along := v.dot(at.basis.z)
	var j := inertia(half)
	var budget := 7.8 * grip * dt
	var drag := clampf(along, -brake * dt, brake * dt)
	drag = clampf(drag, -budget, budget)
	var cap := 0.5 * sqrt(maxf(0.0, budget * budget - drag * drag))
	var gain := (1.0 - exp(-22.0 * dt)) / (2.0 * maxf(1.0, offset * offset / j))
	var front := clampf((lateral - omega * offset) * gain, -cap, cap)
	var rear := clampf((lateral + omega * offset) * gain, -cap, cap)
	v -= at.basis.x * (front + rear) + at.basis.z * drag
	omega -= (rear - front) * offset / j
	return {"velocity": v, "spin": omega}
