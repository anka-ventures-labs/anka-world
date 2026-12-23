extends RefCounted
# Things that fly slowly and go off: thrown by hand, stuck to a wall, or shot from a launcher. Each is a point with a
# size, traced by rays, not a physics body. It bounces, rolls, comes to rest, sticks, or goes off on what it meets.
# Time runs in steps of its own, so the way is the same at every frame rate, and `path` draws the way it will take.
# Metres, seconds, radians, +Y up, forward -Z.

signal bounced(item: Dictionary, at: Vector3, speed: float) # `speed` straight into the surface, for its sound
signal stuck(item: Dictionary, hit: Dictionary) # `hit` as Godot's ray gives it
# `normal` of the surface it lies on or met, or zero in the open air. What it ran into is `item.hit`.
signal went_off(item: Dictionary, at: Vector3, normal: Vector3)
signal lost(item: Dictionary) # fell out of the world, or made room for others (`most`): free its model

const STEP := 1.0 / 120.0
const SETTLE := 0.35 # m/s. A slower bounce than this is rolling. As in cases.gd
const ROLL := 0.35 # what holds back a thing that rolls, as a share of its weight. ESTIMATE: they are not smooth balls
const TUMBLE := Vector3(-9.0, 1.0, 2.0) # rad/s in the hand's axes, end over end. ESTIMATE

var mask := 0xFFFFFFFF
var gravity := Vector3(0, -9.80665, 0)
var wind := Vector3.ZERO # where it blows to
var bottom := -1e3 # below this it is lost
var most := 64 # with more items than this the oldest dud or spent one that lies still is `lost`. Never one that can still go off
var items: Array[Dictionary] = []


# `from` is the thing in the hand or the tube, in the world. `sheet` is a data sheet's `throw`:
#   speed    m/s                                  up      degrees above the aim, 0
#   radius   m, middle to surface                 fuse    seconds until it goes off, or left out for none
#   bounce   share of the speed into a surface that comes back
#   grip     share of the speed along it that is kept in a hard bounce        roll    see ROLL
#   impact   {"arm": m}: goes off on what it meets, once it has flown that far. Met sooner it is a dud
#   sticks   true: stays where it touches, its own +Y out of the surface, until `set_off`
#   thrust   {"push": m/s2, "delay": s, "time": s} along the way it flies     drag    1/m, slowing by drag * speed^2
#   nose     true: flies nose (-Z) first. Else it tumbles by `spin`, [x, y, z] in rad/s
#   axis     [x, y, z] of the model's long side: it comes to lie on it
#   stays    true: it goes off once and goes on rolling and lying there, like something that pours out smoke
# `exclude` holds the thrower's own bodies, `carried` is the thrower's speed. `safe`, a Vector3, is a place that is surely in the
# open, like the eye: when a wall stands between it and `from`, because the hand is in the wall, it starts on this side. A game may write to the returned item:
# `item.fuse -= seconds held`, or another `spin`. It reads `item.place`, a Transform3D for the model, and `item.state`:
# flying, rolling, resting, stuck or gone. `item.at` is where physics has it. On something that moves `velocity` is against that.
func throw(from: Transform3D, way: Vector3, sheet: Dictionary, exclude: Array[RID] = [], carried := Vector3.ZERO, safe = null) -> Dictionary:
	var item := _make(from, way, sheet, exclude, carried, safe)
	items.append(item)
	return item


# Goes off now, wherever it is. False if it already did.
func set_off(item: Dictionary) -> bool:
	if item.state == "gone" or item.off: return false
	_go_off(item, item.normal)
	return true


# Forgets it without a bang: picked up, or its smoke is over.
func drop(item: Dictionary) -> void:
	item.state = "gone"
	items.erase(item)


# Call each physics frame, like `Flight.tick`.
func tick(dt: float, space: PhysicsDirectSpaceState3D) -> void:
	for item in items.duplicate():
		if item.state == "gone": continue # by what another one did in this frame
		if item.holder: _follow(item, dt)
		item.time += dt
		if item.state == "resting" or item.state == "stuck":
			_wait(item, space)
			continue
		while item.state != "gone" and item.steps * STEP < item.time - 1e-9:
			item.before = Transform3D(item.turn, item.at)
			_step(item, space)
		if item.state == "gone": continue
		# The steps run ahead by less than one of them. What is drawn lies between the last two.
		var part := clampf(1.0 - (item.steps * STEP - item.time) / STEP, 0.0, 1.0)
		item.place = item.before.interpolate_with(Transform3D(item.turn, item.at), part)
		if item.state == "flying": item.holder = 0
		else:
			_hold(item)
			if item.holder and item.last != item.drawn: item.place = item.drawn * item.last.affine_inverse() * item.place
	if items.size() > most: _make_room()


# Lies or sticks there: all that can still happen is its fuse. Half a second is soon enough to see that a floor was switched off.
func _wait(item: Dictionary, space: PhysicsDirectSpaceState3D) -> void:
	if not item.off and item.fuse < INF:
		_catch_up(item)
		if item.steps * STEP >= item.fuse - 1e-9:
			_go_off(item, item.normal)
			return
	if item.state == "resting" and item.time >= item.look:
		item.look = item.time + 0.5
		if not _ground(item, space): _let_go(item)


func _catch_up(item: Dictionary) -> void:
	item.steps = maxi(item.steps, ceili((item.time - 1e-9) / STEP))


func _make_room() -> void:
	for item in items.duplicate():
		if items.size() <= most: return
		if item.state in ["resting", "stuck"] and (item.off or (item.dud and item.fuse == INF)):
			drop(item)
			lost.emit(item)


# The way it would take, thirty points a second, for an aiming line. With `space` it bounces, rolls and ends where it
# would go off. Without, it goes through everything. It takes the same steps as the real one.
func path(from: Transform3D, way: Vector3, sheet: Dictionary, seconds := 2.0, space: PhysicsDirectSpaceState3D = null,
		exclude: Array[RID] = [], carried := Vector3.ZERO, safe = null) -> PackedVector3Array:
	var ghost := _make(from, way, sheet, exclude, carried, safe)
	ghost.quiet = true
	_come_back(ghost, space)
	var points := PackedVector3Array([ghost.at])
	for i in ceili(seconds / STEP - 1e-6):
		var turned: int = ghost.touched
		_step(ghost, space)
		if ghost.state in ["gone", "resting", "stuck"]: break
		if i % 4 == 3 or ghost.touched != turned: points.append(ghost.at)
	if points[-1] != ghost.at: points.append(ghost.at)
	return points


func _make(from: Transform3D, way: Vector3, sheet: Dictionary, exclude: Array[RID], carried: Vector3, safe) -> Dictionary:
	var turn := from.basis.orthonormalized()
	var aim := way.normalized() if way.length() > 1e-6 else -turn.z
	var side := aim.cross(Vector3.UP)
	# Never past straight up.
	if side.length() > 1e-4: aim = aim.rotated(side.normalized(), minf(deg_to_rad(sheet.get("up", 0.0)), aim.angle_to(Vector3.UP)))
	var spin: Array = sheet.get("spin", [TUMBLE.x, TUMBLE.y, TUMBLE.z])
	var item := {
		"sheet": sheet, "at": from.origin, "velocity": aim * sheet.speed + carried, "turn": turn, "place": Transform3D(turn, from.origin),
		"spin": Vector3.ZERO if sheet.get("nose", false) else turn * Vector3(spin[0], spin[1], spin[2]),
		"before": Transform3D(turn, from.origin), "time": 0.0, "steps": 0, "travelled": 0.0, "touched": 0, "exclude": exclude,
		"fuse": INF if sheet.get("fuse") == null else float(sheet.fuse), "state": "flying", "off": false, "dud": false,
		"normal": Vector3.ZERO, "hit": {}, "quiet": false, "radius": maxf(sheet.get("radius", 0.0), 0.002), "safe": safe,
		# What it lies on, sticks to or rolls on: its id, its place in physics and as drawn, this item's place on it, its speed.
		"under": {}, "holder": 0, "last": Transform3D.IDENTITY, "drawn": Transform3D.IDENTITY, "local": Transform3D.IDENTITY,
		"ride": Vector3.ZERO, "settled": false, "fixed": false, "raw": Transform3D.IDENTITY, "look": 0.0,
	}
	if sheet.get("nose", false): _point(item)
	return item


func _step(item: Dictionary, space: PhysicsDirectSpaceState3D) -> void:
	item.steps += 1
	if item.safe != null: _come_back(item, space)
	if item.state in ["flying", "rolling"]: _move(item, space)
	if item.state != "gone" and not item.off and item.steps * STEP >= item.fuse - 1e-9:
		if item.normal == Vector3.ZERO and space: # between two hops, a hand above the ground, the ground still counts
			var below := space.intersect_ray(PhysicsRayQueryParameters3D.create(item.at, item.at + Vector3.DOWN * 0.6, mask, item.exclude))
			if below: item.normal = below.normal
		_go_off(item, item.normal)


# A hand that reaches into a wall, or through it, must not let go on the other side.
func _come_back(item: Dictionary, space: PhysicsDirectSpaceState3D) -> void:
	if item.safe == null or space == null: return
	var way: Vector3 = item.at - item.safe
	var long := way.length()
	if long > 1e-4:
		way /= long
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(item.safe, item.at + way * item.radius, mask, item.exclude))
		if hit and hit.normal != Vector3.ZERO:
			var short: float = item.radius / maxf(absf(hit.normal.dot(way)), 0.1)
			item.at = item.safe + way * clampf(item.safe.distance_to(hit.position) - short, 0.0, long)
			item.before = Transform3D(item.turn, item.at)
	item.safe = null


func _move(item: Dictionary, space: PhysicsDirectSpaceState3D) -> void:
	var sheet: Dictionary = item.sheet
	var r: float = item.radius
	var left := STEP
	if item.state == "rolling" and not _ground(item, space): _let_go(item)
	for again in 4: # a corner is met more than once in a step
		var a: Vector3 = item.at
		var v: Vector3 = item.velocity
		var next := v + _pull(item, v + _pull(item, v) * left * 0.5) * left
		if item.state == "rolling":
			var n: Vector3 = item.normal
			next = next.slide(n).move_toward(Vector3.ZERO, sheet.get("roll", ROLL) * gravity.length() * maxf(n.y, 0.0) * left)
		var b := a + (v + next) * 0.5 * left
		var long := a.distance_to(b)
		var part := 1.0
		var hit := {}
		if long > 1e-7 and space:
			var dir := (b - a) / long
			# Looks further than it goes: coming in flat, its skin touches long before its middle would.
			var ray := PhysicsRayQueryParameters3D.create(a, b + dir * r * 12.0, mask, item.exclude)
			ray.hit_from_inside = true
			hit = space.intersect_ray(ray)
			var over := {}
			if hit and hit.normal == Vector3.ZERO: # it is inside something
				over = _overrun(item, hit, space)
				ray.hit_from_inside = false
				hit = over if over else space.intersect_ray(ray)
			# The ground it rolls on is no obstacle, or rounding would stop it again and again.
			if hit and item.state == "rolling" and hit.normal.dot(item.normal) > 0.9999: hit = {}
			if hit:
				if hit.normal.dot(dir) > 0.0 and not over: hit.normal = -hit.normal # the back of a one-sided surface
				# Its middle stops where its skin touches: sooner, the flatter it comes in.
				part = (a.distance_to(hit.position) - r / maxf(-hit.normal.dot(dir), 1e-3)) / long
				if over: part = 0.0
				if part > 1.0: hit = {}
				part = clampf(part, 0.0, 1.0)
		item.at = a.lerp(b, part)
		item.velocity = v.lerp(next, part)
		item.travelled += long * part
		_spin(item, left * part)
		left -= left * part
		if not hit:
			if item.state == "flying": item.normal = Vector3.ZERO
			break
		_touch(item, hit, space)
		if item.state not in ["flying", "rolling"] or left < 1e-7: break
	if item.state == "rolling" and item.velocity.length() < 0.02 and _lies(item):
		item.velocity = Vector3.ZERO
		item.spin = Vector3.ZERO
		item.state = "resting"
	elif item.at.y < bottom:
		drop(item)
		if not item.quiet: lost.emit(item)


func _pull(item: Dictionary, v: Vector3) -> Vector3:
	var through := v - wind
	var pull: Vector3 = gravity - through * through.length() * item.sheet.get("drag", 0.0)
	var thrust = item.sheet.get("thrust")
	if thrust and item.touched == 0: # one that ran into something is spent
		# Only the share of this step in which it burns, or the end of the burn would depend on the step.
		var now: float = (item.steps - 1) * STEP
		var share := clampf((minf(now + STEP, thrust.delay + thrust.time) - maxf(now, thrust.delay)) / STEP, 0.0, 1.0)
		pull += v.normalized() * thrust.push * share
	return pull


func _touch(item: Dictionary, hit: Dictionary, space: PhysicsDirectSpaceState3D) -> void:
	var sheet: Dictionary = item.sheet
	var n: Vector3 = hit.normal
	var its := _speed(item, hit)
	var v: Vector3 = item.velocity + item.ride - its # against what it met
	var into: float = maxf(-v.dot(n), 0.0)
	_lift(item, n, item.radius - (item.at - hit.position).dot(n), space)
	item.touched += 1
	item.hit = hit
	if sheet.get("impact") and not item.dud and not item.off:
		if item.travelled >= sheet.impact.get("arm", 0.0):
			_go_off(item, n)
			return
		item.dud = true
	if sheet.get("sticks", false):
		_stick(item, hit)
		return
	if v.dot(n) > SETTLE: return # it came over it, but not as fast as this flies off
	var along: Vector3 = v + n * into
	# A soft touch, like the seam between two floors, takes little of the speed.
	along *= lerpf(1.0, sheet.get("grip", 0.6), clampf(into, 0.0, 1.0))
	var back: float = into * sheet.get("bounce", 0.3)
	if n.y > 0.2 and back < SETTLE:
		item.state = "rolling"
		item.normal = n
		item.velocity = along
		item.ride = its
		item.under = hit
	else:
		item.velocity = along + n * back + its - item.ride
		if item.state == "rolling": item.velocity = item.velocity.slide(item.normal)
	if not sheet.get("nose", false): item.spin = item.spin.lerp(n.cross(along) / item.radius, 0.5)
	if into > 0.2 and not item.quiet: bounced.emit(item, hit.position, into)


# The speed of what it met, at that place.
func _speed(item: Dictionary, hit: Dictionary) -> Vector3:
	if item.holder and hit.collider_id == item.holder: return item.ride
	if not hit.collider is PhysicsBody3D: return Vector3.ZERO
	var turning: Vector3 = PhysicsServer3D.body_get_state(hit.rid, PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
	var from: Vector3 = PhysicsServer3D.body_get_state(hit.rid, PhysicsServer3D.BODY_STATE_TRANSFORM).origin
	return PhysicsServer3D.body_get_state(hit.rid, PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY) + turning.cross(item.at - from)


# Something that moves, like a lift, came over it between two frames. Returns the face that did, or nothing if it stands still.
func _overrun(item: Dictionary, inside: Dictionary, space: PhysicsDirectSpaceState3D) -> Dictionary:
	var its := _speed(item, inside)
	if its.length() < 0.01: return {}
	var ahead: Vector3 = its * 2.0 / Engine.physics_ticks_per_second + its.normalized() * item.radius * 2.0
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(item.at + ahead, item.at, mask, item.exclude))
	return hit if hit and hit.collider_id == inside.collider_id and hit.normal.dot(its) > 0.0 else {}


# Is there still something under it? Keeps it a radius above while it rolls.
func _ground(item: Dictionary, space: PhysicsDirectSpaceState3D) -> bool:
	if space == null: return false
	var n: Vector3 = item.normal
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(item.at, item.at - n * (item.radius * 1.5 + 0.02), mask, item.exclude))
	if not hit or hit.normal.y < 0.2: return false
	if item.state == "resting": return true # it would creep by rounding
	item.normal = hit.normal
	item.under = hit
	_lift(item, hit.normal, item.radius - (item.at - hit.position).dot(hit.normal), space)
	item.velocity = item.velocity.slide(hit.normal)
	return true


# Puts it a radius off a surface, but never through what stands behind it: in a slot too narrow for it, it lies between.
func _lift(item: Dictionary, n: Vector3, by: float, space: PhysicsDirectSpaceState3D) -> void:
	if by > 0.0:
		var behind := space.intersect_ray(PhysicsRayQueryParameters3D.create(item.at, item.at + n * by, mask, item.exclude))
		if behind:
			item.at = (item.at - n * (item.radius - by)).lerp(behind.position, 0.5)
			return
	item.at += n * by


func _spin(item: Dictionary, h: float) -> void:
	if item.sheet.get("nose", false) and item.touched == 0:
		_point(item)
		return
	if item.state == "rolling": item.spin = item.normal.cross(item.velocity) / item.radius
	var fast: float = item.spin.length()
	if fast > 0.01: item.turn = (Basis(item.spin / fast, fast * h) * item.turn).orthonormalized()
	if item.state == "rolling" and item.sheet.has("axis"):
		var now := _axis(item)
		item.turn = (Basis(Quaternion.IDENTITY.slerp(Quaternion(now, _flat(item, now)), 1.0 - exp(-12.0 * h))) * item.turn).orthonormalized()


func _axis(item: Dictionary) -> Vector3:
	var axis: Array = item.sheet.axis
	return (item.turn * Vector3(axis[0], axis[1], axis[2])).normalized()


# Where the long side wants to be: across the way it rolls, or just down on the ground.
func _flat(item: Dictionary, now: Vector3) -> Vector3:
	var want: Vector3 = item.normal.cross(item.velocity) if item.velocity.length() > 0.3 else now.slide(item.normal)
	if want.length() < 1e-3: want = item.normal.cross(Vector3.RIGHT if absf(item.normal.x) < 0.9 else Vector3.UP)
	want = want.normalized()
	return want if want.dot(now) >= 0.0 else -want


func _lies(item: Dictionary) -> bool:
	return not item.sheet.has("axis") or absf(_axis(item).dot(item.normal)) < 0.02


func _point(item: Dictionary) -> void:
	if item.velocity.length() < 0.1: return
	item.turn = (Basis(Quaternion(-item.turn.z, item.velocity.normalized())) * item.turn).orthonormalized()


func _stick(item: Dictionary, hit: Dictionary) -> void:
	var n: Vector3 = hit.normal
	var ahead: Vector3 = item.turn.z.slide(n)
	if ahead.length() < 0.05: ahead = n.cross(Vector3.RIGHT if absf(n.x) < 0.9 else Vector3.UP)
	ahead = ahead.normalized()
	item.turn = Basis(n.cross(ahead), n, ahead)
	item.at = hit.position + n * item.radius
	item.velocity = Vector3.ZERO
	item.spin = Vector3.ZERO
	item.normal = n
	item.state = "stuck"
	item.before = Transform3D(item.turn, item.at)
	item.place = item.before
	item.under = hit
	_hold(item)
	if not item.quiet: stuck.emit(item, hit)


# Remembers where it is on what carries it.
func _hold(item: Dictionary) -> void:
	var node := item.under.get("collider") as Node3D
	item.holder = node.get_instance_id() if node else 0
	if node == null: return
	item.last = _where(node)
	item.drawn = node.global_transform.orthonormalized()
	item.local = item.last.affine_inverse() * Transform3D(item.turn, item.at)
	item.settled = false
	item.fixed = node is StaticBody3D and not node is AnimatableBody3D


# Physics moves some bodies a frame later than their nodes. Rays meet the one, the player sees the other.
static func _where(node: Node3D) -> Transform3D:
	if node is PhysicsBody3D: return PhysicsServer3D.body_get_state(node.get_rid(), PhysicsServer3D.BODY_STATE_TRANSFORM).orthonormalized()
	return node.global_transform.orthonormalized()


# Goes where its carrier went: up, down, sideways and round.
func _follow(item: Dictionary, dt: float) -> void:
	var node := instance_from_id(item.holder) as Node3D
	if node == null or not node.is_inside_tree(): # what it was on was destroyed
		_let_go(item)
		return
	var raw := node.global_transform
	if item.settled and item.fixed and raw == item.raw: return # a floor, nearly always
	var now := _where(node)
	var drawn := raw.orthonormalized()
	if now == item.last and drawn == item.drawn:
		item.ride = Vector3.ZERO
		if not item.settled and item.state != "rolling": item.place = drawn * item.local
		item.settled = true
		item.raw = raw
		return
	var to: Transform3D = now * item.local
	var ride: Vector3 = (to.origin - item.at) / maxf(dt, 1e-6)
	item.ride = ride if ride.length() < 100.0 else Vector3.ZERO # faster than that it was put somewhere else
	item.before = now * item.last.affine_inverse() * item.before
	item.normal = (now.basis * (item.last.basis.inverse() * item.normal)).normalized()
	item.at = to.origin
	item.turn = to.basis.orthonormalized()
	item.last = now
	item.drawn = drawn
	item.settled = false
	item.place = drawn * item.local
	# A deck that tips throws it off.
	if item.state == "resting" and item.normal.y < cos(atan(item.sheet.get("roll", ROLL))):
		_catch_up(item)
		item.state = "rolling"


# It flies on with the speed of what carried it.
func _let_go(item: Dictionary) -> void:
	if item.state in ["resting", "stuck"]: _catch_up(item)
	item.velocity += item.ride
	item.ride = Vector3.ZERO
	item.normal = Vector3.ZERO
	item.holder = 0
	item.under = {}
	item.state = "flying"


func _go_off(item: Dictionary, normal: Vector3) -> void:
	item.off = true
	item.place = Transform3D(item.turn, item.at)
	if not item.sheet.get("stays", false):
		item.state = "gone"
		items.erase(item)
	if not item.quiet: went_off.emit(item, item.at, normal)
