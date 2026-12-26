extends RefCounted
## What a car runs into that can feel it: people, crates, walls that break, whatever lies loose. blow.gd says how they are told. Houses, posts and other cars are the driver's own affair, vehicles/contact.gd.
##
##   bumps.space = get_world_3d().direct_space_state
##   ride.bumps = bumps                        # all of it for the player's own car and those that it shoves. Call ride.step() in the physics frame then
##
##   var came := bumps.run("own", before, now, half, high, velocity, mass, dt)       # or for a car of your own, every physics frame that it moves: poses on the ground
##   car = came.pose; speed = came.speed       # came.held: it stands before something that did not give
##
## Who hits what: both push each other with what two bodies have that go on together, so a car of 1.9 t loses 4 % of its speed to a man and nearly nothing to a crate, which it then shoves along. Only what goes into a wall
## hurts it and is stopped by it, along it one slides. A wall that breaks costs the weight of what was set in motion. ESTIMATE: nothing springs back, and beyond the bumper nothing is lost in the metal.
##
## Limits: a wall of triangles needs the metadata `box` of blow.gd, or a car drives through it. One that has mass() and one that has not are told apart by that alone. A thing with a corner is met as the box round those of its pieces that are in the way.

const Blow := preload("../blow.gd")
const Contact := preload("../vehicles/contact.gd")
const UNDER := 0.16 # metres of air below a car
const SLOW := 0.6 # m/s below which nobody is hurt: one is pushed along
const LIGHT := 5.0 # kg below which a loose piece is pushed and not struck: hundreds of bricks fly from a wall
const BUMPER := 1.1 # m/s that a bumper swallows whole: 2.5 miles an hour into a wall without harm is what the rule for cars asks in the United States, 49 CFR 581, from memory
const APART := 0.5 # s without a touch after which it is another blow
const PATIENCE := 0.2 # s at most that a car waits for a wall that is being cut in another thread, with all its speed
const AGAIN := 0.05 # s until a wall that gave and is still in the way is struck again: it takes a frame or two to come apart

signal bumped(id: Variant, blow: Dictionary, came: Dictionary)

var space: PhysicsDirectSpaceState3D
var mask := 0xFFFFFFFF
## Whatever is not met. Hulls of cars never are, but somebody who feels blows and sits in the car would be struck by it: name their bodies here.
var exclude: Array[RID] = []
# car -> {time, met: {who: {struck, touched, gave, waited}}}
var _of := {}


func run(id, before: Transform3D, now: Transform3D, half: Vector2, high: float, velocity: Vector3, mass: float, dt := 1.0 / Engine.physics_ticks_per_second, free := Callable()) -> Dictionary:
	var out := {"speed": velocity.length(), "held": false, "waits": false, "pose": now}
	if not _of.has(id): _of[id] = {"time": 0.0, "met": {}}
	var time: float = _of[id].time + dt
	var met: Dictionary = _of[id].met
	_of[id].time = time
	for key in met.keys(): if time - met[key].touched > APART: met.erase(key)
	if space == null or velocity.length() < 1e-3: return out
	var way := velocity.normalized()
	var box := BoxShape3D.new()
	# As long as the way it came, so that nobody is jumped over.
	var went := (now.origin - before.origin).length()
	box.size = Vector3(half.x * 2.0, maxf(high - UNDER, 0.1), half.y * 2.0 + went)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = box
	query.transform = now.translated_local(Vector3(0, UNDER + box.size.y * 0.5, 0))
	query.transform.origin -= (now.origin - before.origin) * 0.5
	query.collision_mask = mask
	query.exclude = exclude
	var seen := {}
	var stands := {} # what does not move -> its bodies
	for found in Blow.around(space, query):
		var body: Object = found.collider
		if seen.has(found.rid) or body.has_meta("car"): continue
		seen[found.rid] = true
		var who := Blow.feeler(body)
		var many: bool = who is Node and who.is_in_group(Blow.BLASTS)
		if body is RigidBody3D and not body.freeze: _loose(id, body, who, met, time, way, velocity, mass, half, query.transform, box.size, out)
		elif who and who.has_method("mass"): _somebody(id, body, who, met, time, way, velocity, mass, half, query.transform, box.size, out)
		elif who:
			if not stands.has(who): stands[who] = []
			stands[who].append(body)
	var blocks := []
	var left: Vector3 = way * out.speed
	for who in stands:
		for body in stands[who]:
			var part := _part(body, query.transform, box.size)
			if part.is_empty(): continue
			var touch := Contact.overlap(now, part.place, half, part.half)
			if touch.depth <= 0.0: continue
			# A fast car's nose is in deeper than its side after one frame. What it came through first is the side that it met.
			var was := Contact.overlap(before, part.place, half, part.half)
			if was.depth < 0.0: touch.normal = was.normal
			var into: float = left.dot(touch.normal)
			if into <= 0.0: continue
			var last: Dictionary = met.get(who.get_instance_id(), {"struck": -INF, "gave": false, "waited": 0.0})
			last.touched = time
			met[who.get_instance_id()] = last
			if time - last.struck >= AGAIN and into > SLOW:
				var at := _near(body, query.transform, box.size)
				var blow := Blow.of(at, way, 0.5 * mass * maxf(into * into - BUMPER * BUMPER, 0.0), mass * into, "car", {"on": body, "wide": half.x, "normal": -touch.normal, "by": id, "broad": _broad(part, now)})
				var came := Blow.land(blow)
				if came.get("busy", false) and last.waited < PATIENCE:
					last.waited += dt
					last.gave = true
					out.waits = true
					continue
				if not came.get("busy", false): last.waited = 0.0
				last.struck = time
				bumped.emit(id, blow, came)
				last.gave = came.get("broke", false)
				if last.gave: left -= touch.normal * into * (1.0 - mass / (mass + came.get("mass", 0.0)))
			elif into <= SLOW: last.gave = false
			if not last.gave: blocks.append([part, touch.normal])
	out.speed = left.length()
	if blocks: _slide(out, before, now, half, left, blocks, dt, free)
	elif out.waits: out.pose = before
	return out


# Along what did not give, as along the wall of a house, or not at all.
func _slide(out: Dictionary, before: Transform3D, now: Transform3D, half: Vector2, velocity: Vector3, blocks: Array, dt: float, free: Callable) -> void:
	var along := velocity
	for block in blocks: along -= block[1] * maxf(along.dot(block[1]), 0.0)
	along.y = 0.0
	var yaw := before.basis.get_euler().y
	var backwards := velocity.dot(-now.basis.z) < 0.0
	var stops := along.length() < 0.3
	# Straight into it: past its nearer end, as past a post or a house.
	var aim := yaw + (0.001 if (blocks[0][0].place.origin - before.origin).dot(before.basis.x) * (-1.0 if backwards else 1.0) > 0.0 else -0.001) if stops else atan2(-along.x, -along.z) + (PI if backwards else 0.0)
	var from := Transform3D(Basis(Vector3.UP, yaw), Vector3(before.origin.x, 0, before.origin.z))
	var motion := Vector3(now.origin.x - before.origin.x, 0, now.origin.z - before.origin.z)
	var deep := blocks.map(func(block): return Contact.overlap(from, block[0].place, half, block[0].half).depth)
	var past := Contact.brush(from, motion, aim, dt, func(p):
		# Coming out of a touch is always allowed.
		for i in blocks.size(): if Contact.overlap(p, blocks[i][0].place, half, blocks[i][0].half).depth > maxf(deep[i], 0.0): return false
		return not free.is_valid() or free.call(p))
	if past.is_empty():
		out.pose = before
		out.speed = 0.0
		out.held = true
		return
	out.held = stops
	out.speed = 0.0 if stops else along.length() * past.share
	out.pose = Transform3D(Basis(Vector3.UP, past.pose.basis.get_euler().y - now.basis.get_euler().y) * now.basis, Vector3(past.pose.origin.x, now.origin.y, past.pose.origin.z))


func _loose(id, body: RigidBody3D, who: Object, met: Dictionary, time: float, way: Vector3, velocity: Vector3, mass: float, half: Vector2, place: Transform3D, size: Vector3, out: Dictionary) -> void:
	var key := body.get_instance_id()
	var at := _near(body, place, size)
	var closing := way.dot(velocity - body.linear_velocity)
	var fresh := not met.has(key)
	if not fresh and body.mass >= LIGHT:
		# The road holds it back, so it would sink into the car.
		var part := _part(body, place, size)
		if part: closing += clampf(Contact.overlap(place, part.place, Vector2(size.x, size.z) * 0.5, part.half).depth, 0.0, 0.2) * 10.0
	if closing <= 0.0 or way.dot(at - place.origin) <= 0.0:
		if not fresh: met[key].touched = time
		return
	met[key] = {"struck": time, "touched": time, "gave": true}
	var both := mass * body.mass / (mass + body.mass)
	out.speed = maxf(out.speed - both * closing / mass, 0.0)
	# It is struck once, and from then on goes along before the car.
	if who == null or body.mass < LIGHT or not fresh or closing < SLOW:
		body.apply_impulse(way * both * closing, at - body.global_position)
		return
	var blow := Blow.of(at, way, 0.5 * both * closing * closing, both * closing, "car", {"on": body, "wide": half.x, "normal": -way, "by": id})
	bumped.emit(id, blow, Blow.land(blow))


func _somebody(id, body: Object, who: Object, met: Dictionary, time: float, way: Vector3, velocity: Vector3, mass: float, half: Vector2, place: Transform3D, size: Vector3, out: Dictionary) -> void:
	var key := who.get_instance_id()
	var fresh := not met.has(key)
	if fresh:
		var at := _near(body, place, size)
		# Whoever is backed away from, or stands beside it, is not run into.
		if way.dot(at - place.origin) <= 0.0: return
		var weight: float = who.mass()
		var theirs: Vector3 = body.velocity if body is CharacterBody3D else body.linear_velocity if body is PhysicalBone3D else Vector3.ZERO
		var closing := way.dot(velocity - theirs)
		if closing >= SLOW:
			var both := mass * weight / (mass + weight)
			var blow := Blow.of(at, way, 0.5 * both * closing * closing, both * closing, "car", {"on": body, "wide": half.x, "normal": -way, "by": id})
			bumped.emit(id, blow, Blow.land(blow))
			out.speed = maxf(out.speed - both * closing / mass, 0.0)
			met[key] = {"struck": time, "touched": time, "gave": true}
	else: met[key].touched = time
	if who.has_method("carried"): who.carried(way, velocity.length(), size, place)


# What of a body lies in the way, from above: {place, half}, or {} for nothing.
static func _part(body: Object, place: Transform3D, size: Vector3) -> Dictionary:
	var box := AABB()
	if body.has_method("within"): box = body.within(place, size)
	elif body.has_meta("box"): box = body.get_meta("box")
	else:
		for owner in body.get_shape_owners():
			for i in body.shape_owner_get_shape_count(owner):
				var shape: Shape3D = body.shape_owner_get_shape(owner, i)
				var one := Blow.bounds(shape.get_rid())
				if one.size == Vector3.ZERO: continue
				one = body.shape_owner_get_transform(owner) * one
				box = one if box.size == Vector3.ZERO else box.merge(one)
	if box.size == Vector3.ZERO: return {}
	return {"place": body.global_transform * Transform3D(Basis(), box.get_center()), "half": Vector2(box.size.x, box.size.z) * 0.5}


# Half of its width, seen from the car.
static func _broad(part: Dictionary, car: Transform3D) -> float:
	return absf(part.place.basis.x.dot(car.basis.x)) * part.half.x + absf(part.place.basis.z.dot(car.basis.x)) * part.half.y


# The nearest place of a body to the middle of the car's front, or thereabouts.
static func _near(body: Object, place: Transform3D, size: Vector3) -> Vector3:
	var front := place * Vector3(0, 0, -size.z * 0.5)
	var at: Vector3 = body.nearest(front) if body.has_method("nearest") else body.global_position
	if at.distance_to(place.origin) > size.length(): at = front
	return Vector3(at.x, clampf(at.y, place.origin.y - size.y * 0.5, place.origin.y + size.y * 0.5), at.z)


# The player's own car, by hand or by itself, and those of the traffic that were shoved and roll. ride.gd calls it.
var _last := Transform3D()
func drive(ride, dt: float) -> Dictionary:
	var driver = ride.driver
	for v in ride.traffic.vehicles:
		if v.away or not v.loose or v.loose.has("flying") or v.loose.velocity.length() < SLOW: continue
		var there: Transform3D = ride.traffic.pose(v)
		var left := run(v.id, there, there, Vector2(v.kind.width, v.kind.length) * 0.5, 1.5, v.loose.velocity, driver.drive.car.mass * 0.85 * v.kind.width / driver.kind.width, dt)
		v.loose.velocity = v.loose.velocity.normalized() * left.speed
	if ride.in_flight(): return {}
	var now: Transform3D = ride.car.transform
	var speed: float = driver.drive.speed
	var velocity := -now.basis.z * speed
	var before := _last if _last.origin.distance_to(now.origin) < absf(speed) * dt * 2.0 + 0.5 else now
	_last = now
	# The traffic moves it before it says how fast, so what counts is how far it came.
	if driver.driving_itself(): velocity = ((now.origin - before.origin) * Vector3(1, 0, 1) / dt).limit_length(absf(speed) + 1.0)
	var fast := velocity.length()
	if not ride.seated or fast < 0.001: return {}
	var ground = driver.ground
	var came := run("own", before, now, driver._half, ride.car.sheet.size[2], velocity, driver.drive.car.mass, dt, func(p): return not driver.driving_itself() and ground.body_clear(p, driver._half))
	if came.pose != now:
		_last = came.pose
		ride.car.transform = came.pose
		driver.pose = Transform3D(Basis(Vector3.UP, came.pose.basis.get_euler().y), Vector3(came.pose.origin.x, driver.pose.origin.y, came.pose.origin.z))
		driver.drive.heading = driver.pose.basis.get_euler().y
		driver.drive.slide = 0.0
	if driver.hard and came.held and fast > 2.0 and came.speed == 0.0 and not driver.driving_itself():
		driver.drive.speed = -driver.BACK * fast * signf(speed)
		return came
	driver.drive.speed = minf(came.speed, absf(speed)) * signf(speed) if driver.driving_itself() else came.speed * signf(speed)
	if driver.driving_itself():
		# The traffic has gone on since, so only the share that was lost is taken away.
		driver.me.v *= came.speed / fast
		# It keeps to its lane, so it can only stop there. If that lasts, driver.gd is `stuck` and somebody helps.
		if came.pose != now:
			if not came.waits: driver.me.v = 0.0
			if driver.me.loose: driver.me.loose.pose.origin -= (now.origin - before.origin) * Vector3(1, 0, 1)
			else: driver.me.s = maxf(driver.me.s - (now.origin - before.origin).length(), 0.0)
	return came
