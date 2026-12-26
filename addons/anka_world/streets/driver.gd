extends RefCounted
## The player's car in a town. By hand it goes where it can: others are shoved aside, walls slid along. By itself it is one
## more vehicle in the traffic, on its way to a point. Nothing leaves it stuck.
##
##   driver.setup(town.footing, traffic)
##   driver.place(net.point(lane, 20), yaw)
##   func _physics_process(dt):
##       driver.step(dt, pedal, wheel, handbrake)
##       traffic.step(dt, people + driver.seen())
##       car.transform = driver.stand(dt)
##   driver.go(point)              # self-driving, until a key is pressed
##   driver.stuck.connect(func(): await dark(); driver.rescue(); await light())

signal arrived
signal stuck
## How hard something was touched, in metres a second, and from which side.
signal bumped(closing: float, normal: Vector3)
## The same in full, for what it leaves in the metal: {at, normal: from what was met to this car, way: where this car went, closing, energy: joules for this car, wide: half the width that touches} and, if it was one of the
## traffic, {id, vehicle, velocity: how that moved, other: how it stood}. All on flat ground, `from` is how this car stood: see wrecks.gd for a hill.
signal crashed(what: Dictionary)

const Underfoot := preload("../underfoot.gd")
const Contact := preload("../vehicles/contact.gd")
const Drive := preload("../vehicles/drive.gd")
const Traffic := preload("traffic.gd")
# Seconds without getting anywhere, with the pedal down and by itself.
const HELD := 2.6
# How much farther from a place than the nearest lane the other side of the street may be, in metres.
const ACROSS := 6.0
const QUEUED := 45.0

## footing.gd, or whatever answers to WHEELS in underfoot.gd.
var ground:
	set(on):
		ground = on
		Underfoot.check(on, Underfoot.WHEELS)
var traffic: Traffic
var drive: Drive
var kind := {}
## True: what goes into a wall or a car is gone at once, by the weights of both, and it bounces back a little. False: it is made for driving on, and loses a quarter at most.
var hard := false
## Whoever knows walls that break: is given what `crashed` tells, with `mass` and `half` of the car's width, and says which share of its speed is left behind one, or -1 if it holds. ruins.gd.
var wall_gives := Callable()
## What a wreck.gd leaves of it, from its limits(), or empty.
var worn := {}
## On flat ground. For the drawing, stand().
var pose := Transform3D()
## Its vehicle in the traffic while it drives itself, or empty.
var me := {}
## Where the front wheels turn, 1 for left. Same for both kinds of driving.
var wheel_angle := 0.0
var goal := Vector3.INF
var _half := Vector2.ONE
var _hit := {}
var _rubs := false
var _anchor := Vector3.INF
var _still := 0.0
var _waits := 0.0
# How often it had to be rescued on its way to one goal.
var _rescues := 0
var _told := false
var _drawn := Transform3D()
var _fresh := true
# Seconds since somebody wanted a car to go that does not, and TOLD once it was said.
var _dead := 0.0
const TOLD := 1e9
const APART := 0.25 # s between two blows of walls, or a corner that rattles along one would tell of each frame. ESTIMATE
var _struck := 1.0
const AFTER := 1.0 # s without a touch of the same car after which it is another crash
var _met := {}
var _clock := 0.0
const OF_WALL := 0.15 # share of a crash that stays in the car when the wall breaks. By the weights of both a quarter is lost, and the blocks take the most of that. ESTIMATE
const STRIDE := 0.5 # metres along a wall that show which way it runs
# Share of the speed with which metal springs back: 56.6 km/h into a wall and 12.8 out of it (NHTSA test 11288).
const BACK := 0.22


## `sheet` is for drive.gd, `size` for the traffic: length, width, axles.
func setup(on, among: Traffic, sheet := {}, size := {}) -> void:
	release()
	if traffic and traffic.lost.is_connected(_lost): traffic.lost.disconnect(_lost)
	ground = on
	traffic = among
	traffic.ground = on
	drive = Drive.new(sheet)
	kind = Traffic.kind(size.merged({"length": 4.75, "width": 1.92, "axles": drive.car.axle}))
	_half = Vector2(kind.width, kind.length) * 0.5
	if not traffic.lost.is_connected(_lost): traffic.lost.connect(_lost)


func place(at: Vector3, yaw: float) -> void:
	release()
	pose = Transform3D(Basis(Vector3.UP, yaw), Vector3(at.x, 0, at.z))
	_drawn = Transform3D(pose.basis, at)
	drive.stop(yaw)
	_fresh = true
	_calm()


## Into the streets of the next place, as traffic.carry_over() says, after the traffic. `to` is where it is going there, while it drives itself.
func carry_over(on, by: Vector3, to := Vector3.INF) -> void:
	ground = on
	pose.origin += by
	_drawn.origin += by
	if _anchor.is_finite(): _anchor += by
	if goal.is_finite(): goal += by
	if to.is_finite(): goal = to
	if driving_itself() and not _aim(): release()


# Its place in the traffic gets the way to its goal, without stopping for it.
func _aim() -> bool:
	for end in _ends(goal):
		me.to = end.lane
		me.to_s = end.s
		if _finds(): return true
	return false


func _finds() -> bool:
	if me.loose: return traffic._lane_for(me) >= 0
	# Past the place on the same lane it cannot.
	if me.lane == me.to and me.s > me.to_s: return false
	me.route = traffic.net.route(me.lane, me.to, kind.width, kind.as)
	if me.route.is_empty(): return false
	me.stop = me.to_s if me.lane == me.to else INF
	me.plan = PackedInt32Array()
	traffic.choose(me)
	# What it was let into and does not take now is free for others.
	for id in me.holds.duplicate():
		if id != me.lane and not me.plan.has(id) and not me.tail.has(id): traffic._release(me, id)
	return true


# The lanes beside a point, the nearest first, and where on each to stop. Nobody stops with the nose over the end of a lane. Where only the other side of the street can be reached, that will do.
func _ends(to: Vector3) -> Array:
	var found := []
	# Close by first, for there is nearly always a lane.
	for within in [30.0, INF]:
		for id in traffic.net.about(to, within):
			if not traffic.net.is_turn(id) and traffic.fits(id, kind): found.append([traffic.net.project(id, to).away, id])
		found.sort()
		if found and found[0][0] < within - ACROSS: break
		if within == INF: break
		found.clear()
	var out := []
	for row in found:
		if row[0] > found[0][0] + ACROSS: break
		var last: float = traffic.net.length(row[1]) - _half.y - kind.gap - 0.4
		out.append({"lane": row[1], "s": clampf(traffic.net.project(row[1], to).s, minf(_half.y, last), last) if last > 0.0 else traffic.net.length(row[1]) * 0.5})
	return out


func speed() -> float:
	return drive.speed


## What its indicators say while it drives itself: -1 left, 1 right.
func blink() -> int:
	return me.blink if driving_itself() else 0


## Metres a second, over the ground.
func velocity() -> Vector3: return Drive.forward(drive.heading) * drive.speed


func driving_itself() -> bool:
	return not me.is_empty() and not me.has("gone")


## Self-driving to the lane nearest to a point. False if no lane leads there.
func go(to: Vector3) -> bool:
	release()
	var ends := _ends(to)
	if ends.is_empty(): return false
	goal = to
	me = traffic.add_loose(kind, pose, maxf(drive.speed, 0.0), ends[0].lane, ends[0].s)
	# Whether any lane near it leads there is known at once.
	if not _aim():
		release()
		return false
	_calm()
	_rescues = 0
	return true


## Somebody gets in: a car that is dead says so again.
func entered() -> void: _dead = 0.0


func release() -> void:
	if me: traffic.remove(me)
	me = {}


func _on_ground() -> Transform3D:
	var at := pose
	at.origin = Underfoot.set_down(ground, at.origin)
	return at


## What the traffic must know of it.
func seen() -> Array:
	return [] if driving_itself() else [{"pose": _on_ground(), "half": _half, "velocity": Drive.forward(drive.heading) * drive.speed}]


func step(dt: float, pedal := 0.0, wheel := 0.0, hand := false, wet := 0.0) -> void:
	if dt <= 0.0: return
	if me and me.has("gone"): me = {}
	_struck += dt
	_clock += dt
	if worn.is_empty() or not worn.dead: _dead = 0.0
	if worn:
		if worn.dead:
			# It rolls out, and somebody has to help.
			if me or pedal != 0.0 or _dead > 0.0: _dead += dt
			if me: release()
			pedal = 0.0
			if _dead > HELD + 1.0 and _dead < TOLD:
				_dead = TOLD
				stuck.emit()
		wheel = clampf(wheel + worn.pull * clampf(absf(drive.speed) * 0.2, 0.0, 1.0), -1.0, 1.0) if not me else wheel
		drive.speed = move_toward(drive.speed, 0.0, worn.drag * dt)
	if me:
		if pedal == 0.0 and wheel == 0.0 and not hand:
			_ride_along(dt)
			return
		release()
		_calm()
	var next := _skid(dt, pedal, hand, wet) if hard and drive.skidding else drive.step(pose, pedal, wheel, hand, dt, wet, worn.get("top", INF))
	if hard: next = _collide(next, dt)
	if (not hard and not _make_way(next)) or not ground.body_clear(next, _half):
		drive.skidding = false
		drive.spin = 0.0
		next = _past(next, dt)
	else: _rubs = false
	pose = next
	wheel_angle = drive.wheel_angle
	_watch(dt, pedal != 0.0, HELD)


func _ride_along(dt: float) -> void:
	var was := pose
	pose = Traffic.flat(traffic.pose(me))
	if worn: me.v = minf(me.v, worn.top)
	drive.speed = me.v
	drive.heading = pose.basis.get_euler().y
	drive.slide = 0.0
	drive.steer = 0.0
	var turned := angle_difference(was.basis.get_euler().y, drive.heading)
	var went := (pose.origin - was.origin).length()
	if went > 0.001: wheel_angle = lerpf(wheel_angle, atan(clampf(turned / went, -0.25, 0.25) * drive.car.axle) * (1.0 if went * me.v >= 0.0 else -1.0), 1.0 - exp(-10.0 * dt))
	if me.loose:
		_watch(dt, true, QUEUED)
		return
	# Somebody may be standing where it wanted to stop.
	_waits = _waits + dt if me.lane == me.to and me.v < 0.05 else 0.0
	if _waits > 0.0 and me.to_s - me.s < (2.5 if _waits < 6.0 else 8.0):
		release()
		drive.stop()
		arrived.emit()
		return
	_watch(dt, true, QUEUED)


## Apply an external change in velocity in world space and a yaw kick.
func shunt(delta_velocity: Vector3, delta_spin: float) -> void:
	if me: release()
	var v := velocity() + delta_velocity * Vector3(1, 0, 1)
	drive.spin += delta_spin
	drive.skidding = hard
	_take_velocity(v)


func _take_velocity(v: Vector3) -> void:
	var gear := 1.0 if v.dot(-pose.basis.z) >= 0.0 else -1.0
	drive.speed = gear * v.length()
	drive.heading = atan2(-v.x * gear, -v.z * gear) if absf(drive.speed) > 0.001 else pose.basis.get_euler().y


# Keep drift independent of chassis heading until the tyres have caught up.
func _skid(dt: float, pedal: float, hand: bool, wet: float) -> Transform3D:
	var braking := hand or pedal * drive.speed < 0.0
	var drag := 7.0 if braking else (2.1 if pedal == 0.0 else 0.2)
	var slide := Contact.scrub(pose, velocity(), drive.spin, kind.axles, _half, dt, drag, 1.0 - wet * 0.24)
	drive.spin = slide.spin
	_take_velocity(slide.velocity)
	if absf(drive.spin) < 0.025 and absf(pose.basis.x.dot(slide.velocity)) < 0.04:
		drive.spin = 0.0
		drive.skidding = false
	return Contact.advance(pose, slide.velocity, drive.spin, dt)


func _collide(next: Transform3D, dt: float) -> Transform3D:
	var first := {}
	var target := {}
	var going := Vector3.ZERO
	var spin := 0.0
	var other := Vector2.ZERO
	for v in traffic.vehicles:
		if v.away or v.loose.has("flying"): continue
		var body := Traffic.flat(traffic.pose(v))
		var half := Traffic._half(v)
		var speed: Vector3 = v.loose.velocity if v.loose else -body.basis.z * v.v
		var reach := _half.length() + half.length() + speed.length() * dt
		if next.origin.distance_squared_to(body.origin) > reach * reach: continue
		var rate: float = v.loose.spin if v.loose else 0.0
		var hit := Contact.meet(pose, next, _half, body, Contact.advance(body, speed, rate, dt), half)
		if not hit or first and first.fraction <= hit.fraction: continue
		first = hit
		target = v
		going = speed
		spin = rate
		other = half
	if not first: return next
	var mass: float = drive.car.mass
	var weight: float = target.kind.get("mass", mass * 0.85 * target.kind.width / kind.width)
	var incoming := velocity()
	var result := Contact.exchange(first, incoming, drive.spin, mass, _half, going, spin, weight, other, BACK)
	if not result: return next
	# Time before contact has already been integrated for both vehicles.
	var left: float = dt * (1.0 - first.fraction)
	traffic.struck_car(target, first.b, result.vb, result.wb, left, weight)
	drive.skidding = true
	drive.spin = result.wa
	_take_velocity(result.va)
	var again: bool = _clock - _met.get(target.id, -INF) < AFTER
	_met[target.id] = _clock
	if not again and result.closing > 0.6:
		bumped.emit(result.closing, first.n)
		crashed.emit({"from": first.a, "other": first.b, "at": first.at + 0.5 * Vector3.UP,
			"normal": -first.n, "way": incoming.normalized() if incoming.length() > 0.1 else first.n,
			"closing": result.closing, "energy": result.energy, "wide": first.wide,
			"id": target.id, "vehicle": target, "velocity": going, "kick": result.kick_a, "other_kick": result.kick_b})
	return Contact.advance(first.a, result.va, result.wa, left)


# Whoever is in the way goes out of it. False if somebody is pinned.
func _make_way(next: Transform3D) -> bool:
	var still := {}
	for v in traffic.touched(next, _half):
		var body := Traffic.flat(traffic.pose(v))
		var other := Vector2(v.kind.width, v.kind.length) * 0.5
		var touch := Contact.overlap(next, body, _half, other)
		# Coming out of a touch is always allowed.
		if touch.depth <= Contact.overlap(pose, body, _half, other).depth: continue
		var way := Drive.forward(drive.heading)
		var heads := signf(drive.speed)
		var going: Vector3 = v.loose.velocity if v.loose else -body.basis.z * v.v
		var mass: float = drive.car.mass
		var blow := Contact.impact(next, way, drive.speed, mass, body, going, mass * 0.85 * v.kind.width / kind.width, touch.normal)
		var weight: float = mass * 0.85 * v.kind.width / kind.width
		if not traffic.shove(v, next, _half, way * signf(drive.speed), absf(drive.speed), blow): return false
		still[v.id] = true
		# Only the first blow costs speed. Pushing on is a steady drag.
		if _hit.has(v.id): drive.speed *= 0.99
		else:
			drive.speed = blow.speed
			bumped.emit(blow.closing, touch.normal)
			var lands := _touching(next, _half, body, other)
			# Both give way alike, so each keeps half.
			var mine := mass * _bears(next, lands.at, touch.normal)
			var theirs := weight * _bears(body, lands.at, touch.normal)
			crashed.emit({"from": next, "other": body, "at": lands.at, "normal": -touch.normal, "way": way * heads, "closing": blow.closing, "energy": 0.25 * mine * theirs / (mine + theirs) * blow.closing * blow.closing * (1.0 - BACK * BACK), "wide": lands.wide,
				"id": v.id, "vehicle": v, "velocity": going})
	_hit = still
	return true


# Along, round or off what it has met.
func _past(next: Transform3D, dt: float) -> Transform3D:
	var yaw := pose.basis.get_euler().y
	var aim := yaw
	var at := Underfoot.set_down(ground, pose.origin)
	var near := traffic.net.nearest(at, -pose.basis.z, 14.0)
	if near:
		var way := traffic.net.way(near.lane, near.s)
		aim = atan2(-way.x, -way.z)
	var rubs := _rubs
	var came := absf(drive.speed)
	_rubs = true
	var past := Contact.brush(pose, next.origin - pose.origin, aim, dt, func(p): return ground.body_clear(p, _half) and traffic.touched(p, _half).is_empty())
	if not rubs and came > 1.0: next = _into(next, came)
	if _bounced:
		_bounced = false
		return next
	if past.is_empty():
		drive.stop(yaw)
		return pose
	if not rubs and past.bend > 0.5 and absf(drive.speed) > 1.0: bumped.emit(absf(drive.speed) * sin(past.bend) * 0.5, -pose.basis.z * signf(drive.speed))
	drive.speed *= past.share
	drive.heading = past.pose.basis.get_euler().y
	drive.slide = 0.0
	return past.pose


# What a wall does to it. Returns how far it gets: up to the wall.
var _bounced := false
func _into(next: Transform3D, came: float) -> Transform3D:
	var motion := next.origin - pose.origin
	if motion.length() < 1e-4: return pose
	var way := motion.normalized()
	# As near as it gets.
	var least := 0.0
	var most := 1.0
	for i in 5:
		var mid := (least + most) * 0.5
		if ground.body_clear(Transform3D(pose.basis, pose.origin + motion * mid), _half): least = mid
		else: most = mid
	var at := Transform3D(pose.basis, pose.origin + motion * least)
	# How square it stands to the wall: the least turn from its way that is open for a good step.
	var bend := PI * 0.5
	var line := Vector3.ZERO
	for turn: float in [0.12, 0.27, 0.46, 0.69, 0.92, 1.2, 1.4]:
		for side in [1.0, -1.0]:
			var off := way.rotated(Vector3.UP, side * turn)
			if line == Vector3.ZERO and ground.body_clear(Transform3D(at.basis, at.origin + off * STRIDE), _half):
				bend = turn
				line = off
		if line != Vector3.ZERO: break
	var into := came * sin(bend)
	if into < 1.0: return pose
	var normal := -way
	if bend < 1.2: normal = -(way - line * way.dot(line)).normalized()
	# Which half of its front it met.
	var further := Transform3D(pose.basis, pose.origin + motion * minf(least + 0.35 / maxf(motion.length(), 0.01), 1.0 + 0.35 / maxf(motion.length(), 0.01)))
	var side := at.basis.x * _half.x * 0.5
	var half := Vector2(_half.x * 0.5, _half.y)
	var left: bool = not ground.body_clear(Transform3D(at.basis, further.origin - side), half)
	var right: bool = not ground.body_clear(Transform3D(at.basis, further.origin + side), half)
	var off := Vector3.ZERO if left == right else side if right else -side
	var place := at.origin + way * _half.y + off
	if normal.dot(way) > -0.94:
		# Askew it is the corner that goes in, whichever is nearest to the wall.
		var ahead := signf(way.dot(-at.basis.z))
		place = at.origin - at.basis.z * _half.y * ahead + at.basis.x * _half.x * (1.0 if at.basis.x.dot(normal) < 0.0 else -1.0)
	if _struck < APART: return pose
	_struck = 0.0
	var what := {"from": at, "at": place + Vector3.UP * 0.5, "mass": drive.car.mass, "half": _half.x, "normal": normal, "way": way, "closing": into, "energy": 0.5 * drive.car.mass * _bears(at, place, normal) * into * into * (1.0 - BACK * BACK), "wide": INF if left == right else half.x}
	var keeps: float = wall_gives.call(what) if wall_gives.is_valid() else -1.0
	if keeps >= 0.0:
		# What the wall takes the metal does not.
		what.energy *= OF_WALL
		what.broke = true
	crashed.emit(what)
	if keeps >= 0.0:
		drive.speed *= keeps
		_bounced = true
		return at
	if not hard: return pose
	_bounced = bend >= 1.2
	drive.speed = (-BACK * into if _bounced else came * cos(bend)) * signf(drive.speed)
	return at if _bounced else pose


# Share of a car's mass that stands behind a blow which does not go through its middle: the rest turns it. Its weight lies about 1.3 m from its middle. From memory, for cars of 1.5 to 2 t.
static func _bears(car: Transform3D, at: Vector3, normal: Vector3) -> float:
	var arm := at - car.origin
	var off := arm.x * normal.z - arm.z * normal.x
	return 1.69 / (1.69 + off * off)


# The middle of where two cars touch and half the width of it, from this one.
static func _touching(a: Transform3D, half: Vector2, b: Transform3D, other: Vector2) -> Dictionary:
	var to := a.affine_inverse()
	var least := Vector2.ONE * INF
	var most := -least
	for x in [-1.0, 1.0]:
		for z in [-1.0, 1.0]:
			var p := to * (b * Vector3(x * other.x, 0, z * other.y))
			least = least.min(Vector2(p.x, p.z))
			most = most.max(Vector2(p.x, p.z))
	least = least.clamp(-half, half)
	most = most.clamp(-half, half)
	var middle := (least + most) * 0.5
	return {"at": a * Vector3(middle.x, 0.5, middle.y), "wide": maxf(minf(most.x - least.x, most.y - least.y) if absf(middle.x) > half.x * 0.98 else most.x - least.x, 0.3) * 0.5}


func _calm() -> void:
	_dead = 0.0
	_still = 0.0
	_anchor = Vector3.INF
	_told = false


func _watch(dt: float, wants: bool, patience: float) -> void:
	if _anchor.distance_to(pose.origin) > 1.2 or not wants:
		_anchor = pose.origin
		_still = 0.0
		_told = false
		return
	_still += dt
	if _still > patience and not _told:
		_told = true
		stuck.emit()


func _lost(v: Dictionary) -> void:
	if me and is_same(v, me) and not _told:
		_told = true
		stuck.emit()


## Onto the nearest free place in a lane that goes its way. Do it while nobody sees, for others may have to vanish.
func rescue() -> void:
	var to := goal if driving_itself() else Vector3.INF
	var asks := {"kind": kind}
	if driving_itself(): asks.merge({"to": me.to, "to_s": me.to_s})
	var tries := _rescues + 1
	release()
	var net := traffic.net
	var at := pose.origin
	# Twice it may try again from where it stands. After that it is set down where it wanted to go, or it could go on for ever.
	if to != Vector3.INF and tries > 2: at = to
	else: at = Underfoot.set_down(ground, at)
	var places := []
	for id in net.lanes.size():
		if net.is_turn(id) or not traffic.fits(id, kind): continue
		var s := _half.y + 0.5
		while s < net.length(id) - _half.y and traffic._leads(asks, id, s):
			var p := net.point(id, s)
			places.append([p.distance_to(at) + 8.0 * (1.0 + pose.basis.z.dot(net.way(id, s))), id, s])
			s += 7.0
	places.sort()
	for pass_ in 3:
		for place_ in places:
			var there := Traffic.flat(Transform3D(Basis.looking_at(net.way(place_[1], place_[2])), net.point(place_[1], place_[2])))
			if not ground.body_clear(there, _half): continue
			var room := _half + (Vector2(0, 5) if pass_ == 0 else Vector2.ZERO)
			var others := traffic.touched(there, room)
			if pass_ < 2 and others: continue
			for v in others: traffic.send_off(v)
			place(there.origin, there.basis.get_euler().y)
			if to != Vector3.INF:
				go(to)
				_rescues = tries
			return


## The pose to draw: on the ground, tilted by slopes, and eased over kerbs.
func stand(dt: float) -> Transform3D:
	# Left behind where nobody knows the ground now, it stands as it stood.
	if not Underfoot.knows(ground, pose.origin.x, pose.origin.z):
		var high := Underfoot.elsewhere(ground, pose.origin.x, pose.origin.z)
		_drawn = Transform3D(_drawn.basis, Vector3(pose.origin.x, _drawn.origin.y if is_nan(high) else high, pose.origin.z))
		return _drawn
	var now: Transform3D = Underfoot.ride(ground, pose, kind.axles, kind.width)
	var share := 1.0 if _fresh else 1.0 - exp(-18.0 * dt)
	_fresh = false
	var up := _drawn.basis.y.lerp(now.basis.y, share).normalized()
	var y := lerpf(_drawn.origin.y, now.origin.y, share)
	var right := (-now.basis.z).cross(up).normalized()
	_drawn = Transform3D(Basis(right, up, right.cross(up)), Vector3(now.origin.x, y, now.origin.z))
	return _drawn
