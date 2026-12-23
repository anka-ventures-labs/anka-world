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
