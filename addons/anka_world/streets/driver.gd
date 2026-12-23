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

const Contact := preload("../vehicles/contact.gd")
const Drive := preload("../vehicles/drive.gd")
const Traffic := preload("traffic.gd")
# Seconds without getting anywhere, with the pedal down.
const HELD := 2.6

var ground
var traffic: Traffic
## The same while it drives itself. Longer than the longest queue of the place, or it will be lifted out of an honest one.
var queued := 45.0
var drive: Drive
var kind := {}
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
	drive.stop(yaw)
	_fresh = true
	_calm()


func speed() -> float:
	return drive.speed


## What its indicators say while it drives itself: -1 left, 1 right.
func blink() -> int:
	return me.blink if driving_itself() else 0


func driving_itself() -> bool:
	return not me.is_empty() and not me.has("gone")


## Self-driving to the lane nearest to a point. False if no lane leads there.
func go(to: Vector3) -> bool:
	release()
	var end := _end(to)
	if end.is_empty(): return false
	goal = to
	me = traffic.add_loose(kind, pose, maxf(drive.speed, 0.0), end.lane, end.s)
	# Whether any lane near it leads there is known at once.
	if traffic._lane_for(me) < 0:
		release()
		return false
	_calm()
	_rescues = 0
	return true


# Where to stop for a point: {lane, s} on the nearest lane that it fits.
func _end(to: Vector3) -> Dictionary:
	var lane := -1
	var best := INF
	for id in traffic.net.lanes.size():
		if traffic.net.is_turn(id) or not traffic.fits(id, kind): continue
		var away: float = traffic.net.project(id, to).away
		if away < best:
			best = away
			lane = id
	if lane < 0: return {}
	# Nobody stops with the nose over the end of a lane.
	var long: float = traffic.net.length(lane)
	var last: float = long - _half.y - kind.gap - 0.4
	return {"lane": lane, "s": clampf(traffic.net.project(lane, to).s, minf(_half.y, last), last) if last > 0.0 else long * 0.5}


func release() -> void:
	if me: traffic.remove(me)
	me = {}


func _on_ground() -> Transform3D:
	var at := pose
	if ground.has_method("base"): at.origin.y = ground.base(at.origin.x, at.origin.z)
	return at


## What the traffic must know of it.
func seen() -> Array:
	return [] if driving_itself() else [{"pose": _on_ground(), "half": _half, "velocity": Drive.forward(drive.heading) * drive.speed}]


func step(dt: float, pedal := 0.0, wheel := 0.0, hand := false, wet := 0.0) -> void:
	if dt <= 0.0: return
	if me and me.has("gone"): me = {}
	if me:
		if pedal == 0.0 and wheel == 0.0 and not hand:
			_ride_along(dt)
			return
		release()
		_calm()
	var next := drive.step(pose, pedal, wheel, hand, dt, wet)
	if not _make_way(next) or not ground.body_clear(next, _half): next = _past(next, dt)
	else: _rubs = false
	pose = next
	wheel_angle = drive.wheel_angle
	_watch(dt, pedal != 0.0, HELD)


func _ride_along(dt: float) -> void:
	var was := pose
	pose = Traffic.flat(traffic.pose(me))
	drive.speed = me.v
	drive.heading = pose.basis.get_euler().y
	drive.slide = 0.0
	drive.steer = 0.0
	var turned := angle_difference(was.basis.get_euler().y, drive.heading)
	var went := (pose.origin - was.origin).length()
	if went > 0.001: wheel_angle = lerpf(wheel_angle, atan(clampf(turned / went, -0.25, 0.25) * drive.car.axle) * (1.0 if went * me.v >= 0.0 else -1.0), 1.0 - exp(-10.0 * dt))
	if me.loose: return
	# Somebody may be standing where it wanted to stop.
	_waits = _waits + dt if me.lane == me.to and me.v < 0.05 else 0.0
	if _waits > 0.0 and me.to_s - me.s < (2.5 if _waits < 6.0 else 8.0):
		release()
		drive.stop()
		arrived.emit()
		return
	_watch(dt, true, queued)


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
		var going: Vector3 = v.loose.velocity if v.loose else -body.basis.z * v.v
		var mass: float = drive.car.mass
		var blow := Contact.impact(next, way, drive.speed, mass, body, going, mass * 0.85 * v.kind.width / kind.width, touch.normal)
		if not traffic.shove(v, next, _half, way * signf(drive.speed), absf(drive.speed), blow): return false
		still[v.id] = true
		# Only the first blow costs speed. Pushing on is a steady drag.
		if _hit.has(v.id): drive.speed *= 0.99
		else:
			drive.speed = blow.speed
			bumped.emit(blow.closing, touch.normal)
	_hit = still
	return true


# Along, round or off what it has met.
func _past(next: Transform3D, dt: float) -> Transform3D:
	var yaw := pose.basis.get_euler().y
	var aim := yaw
	var at := pose.origin
	if ground.has_method("base"): at.y = ground.base(at.x, at.z)
	var near := traffic.net.nearest(at, -pose.basis.z, 14.0)
	if near:
		var way := traffic.net.way(near.lane, near.s)
		aim = atan2(-way.x, -way.z)
	var rubs := _rubs
	_rubs = true
	var past := Contact.brush(pose, next.origin - pose.origin, aim, dt, func(p): return ground.body_clear(p, _half) and traffic.touched(p, _half).is_empty())
	if past.is_empty():
		drive.stop(yaw)
		return pose
	if not rubs and past.bend > 0.5 and absf(drive.speed) > 1.0: bumped.emit(absf(drive.speed) * sin(past.bend) * 0.5, -pose.basis.z * signf(drive.speed))
	drive.speed *= past.share
	drive.heading = past.pose.basis.get_euler().y
	drive.slide = 0.0
	return past.pose


func _calm() -> void:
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


## Onto the nearest free place in a lane that goes its way. Do it while nobody sees, for others may have to vanish. With `to` onto one that
## leads there, and off: for when go() said that no lane near it does.
func rescue(to := Vector3.INF) -> void:
	if to == Vector3.INF and driving_itself(): to = goal
	var tries := _rescues + 1
	release()
	var net := traffic.net
	var at := pose.origin
	# Twice it may try again from where it stands. After that it is set down where it wanted to go, or it could go on for ever.
	if to != Vector3.INF and tries > 2: at = to
	elif ground.has_method("base"): at.y = ground.base(at.x, at.z)
	var asks := {"kind": kind}
	if to != Vector3.INF:
		var end := _end(to)
		if end: asks.merge({"to": end.lane, "to_s": end.s})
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
	var now: Transform3D = ground.ride(pose, kind.axles, kind.width) if ground.has_method("ride") else pose
	var share := 1.0 if _fresh else 1.0 - exp(-18.0 * dt)
	_fresh = false
	var up := _drawn.basis.y.lerp(now.basis.y, share).normalized()
	var y := lerpf(_drawn.origin.y, now.origin.y, share)
	var right := (-now.basis.z).cross(up).normalized()
	_drawn = Transform3D(Basis(right, up, right.cross(up)), Vector3(now.origin.x, y, now.origin.z))
	return _drawn
