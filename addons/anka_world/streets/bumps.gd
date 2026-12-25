extends RefCounted
## What a car runs into that can feel it: people, crates, walls that break, whatever lies loose. blow.gd says how they are told. Houses, posts and other cars are the driver's own affair, vehicles/contact.gd.
##
##   bumps.space = get_world_3d().direct_space_state
##   var came := bumps.run("own", before, now, half, high, velocity, mass)       # every physics frame, for each car that moves: poses on the ground
##   came.speed is what is left of its speed. came.held: something stands in the way and did not give, so it stays where it was
##   ride.bumps = bumps                                                          # all of that for the player's own car and those that it shoves
##
## Who hits what: both push each other with what two bodies have that go on together, so a car of 1.9 t loses a twentieth of its speed to a man and nearly nothing to a crate. A wall that breaks
## costs the weight of what was set in motion. ESTIMATE: nothing springs back, and nothing is lost in the metal of the car.

const Blow := preload("../blow.gd")
const UNDER := 0.16 # metres of air below a car
const SLOW := 0.6 # m/s below which nobody is hurt and nothing told: one is pushed along
const BUMPER := 1.1 # m/s that a bumper swallows whole: 2.5 miles an hour into a wall without harm is what the rule for cars asks in the United States, 49 CFR 581, from memory
const APART := 30 # physics frames without a touch after which it is another blow
const AGAIN := 3 # frames until a wall that is still in the way is struck again: it takes one or two to come apart

signal bumped(id: Variant, blow: Dictionary, came: Dictionary)

var space: PhysicsDirectSpaceState3D
var mask := 0xFFFFFFFF
## Hulls of cars and whatever else is not met here.
var exclude: Array[RID] = []
# car -> who it touched -> when that was struck and when it was last touched: one blow, until they part.
var _met := {}


func run(id, before: Transform3D, now: Transform3D, half: Vector2, high: float, velocity: Vector3, mass: float) -> Dictionary:
	var frame := Engine.get_physics_frames()
	var out := {"speed": velocity.length(), "held": false}
	var met: Dictionary = _met.get(id, {})
	var touches := {}
	for key in met.keys(): if not is_instance_valid(key) or frame - met[key][1] > APART: met.erase(key)
	_met[id] = met
	if space == null: return out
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
	if velocity.length() > 0.0:
		var way := velocity.normalized()
		for found in Blow.around(space, query):
			var body: Object = found.collider
			var who := Blow.feeler(body)
			var loose: bool = body is RigidBody3D and not body.freeze
			if not who and not loose or body.has_meta("car"): continue
			# A wall is many bodies, somebody only one, however many limbs.
			var key: Object = body if who == null or who is Node and who.is_in_group(Blow.BLASTS) else who
			if touches.has(key): continue
			touches[key] = true
			if met.has(key): met[key][1] = frame
			var at := _where(body, query.transform, box.size)
			# Whoever backs away from it, or has it beside them, does not run into it.
			if way.dot(at - now.origin) <= 0.0: continue
			var theirs: Vector3 = body.linear_velocity if body is RigidBody3D else body.velocity if body is CharacterBody3D else Vector3.ZERO
			var closing := way.dot(velocity - theirs)
			var weight := INF
			if who and who.has_method("mass"): weight = who.mass()
			elif loose: weight = body.mass
			if met.has(key) and (weight < INF or frame - met[key][0] < AGAIN):
				if who and who.has_method("carried"): who.carried(way, velocity.length(), box.size, query.transform)
				continue
			if closing < SLOW:
				if weight == INF: out.held = true
				continue
			met[key] = [frame, frame]
			var both := mass if weight == INF else mass * weight / (mass + weight)
			var hard := closing * closing - (BUMPER * BUMPER if weight == INF else 0.0)
			var blow := Blow.of(at, way, 0.5 * both * maxf(hard, 0.0), both * closing, "car", {"on": body, "shape": found.shape, "wide": half.x, "normal": -way, "by": id})
			var came := Blow.land(blow)
			if who and who.has_method("carried"): who.carried(way, velocity.length(), box.size, query.transform)
			bumped.emit(id, blow, came)
			if weight == INF:
				# What did not give stops it, and what gave takes along what it weighs.
				if not came.get("broke", false):
					out.speed = 0.0
					out.held = true
				else: out.speed *= mass / (mass + came.get("mass", 0.0))
			else: out.speed = maxf(out.speed - blow.push / mass, 0.0)
	return out


# The nearest place of a body to the middle of the car's front, or thereabouts.
func _where(body: Object, place: Transform3D, size: Vector3) -> Vector3:
	var front := place * Vector3(0, 0, -size.z * 0.5)
	var at: Vector3 = body.nearest(front) if body.has_method("nearest") else body.global_position
	if at.distance_to(place.origin) > size.length(): at = front
	return Vector3(at.x, clampf(at.y, place.origin.y - size.y * 0.5, place.origin.y + size.y * 0.5), at.z)


## The player's own car, and those of the traffic that were shoved and roll. ride.gd does it by itself once it has `bumps`.
var _last := Transform3D()
func drive(ride) -> Dictionary:
	var driver = ride.driver
	var now: Transform3D = ride.car.transform
	var speed: float = driver.drive.speed
	var jumped: bool = _last.origin.distance_to(now.origin) > absf(speed) * 0.2 + 1.0
	var before := now if jumped else _last
	_last = now
	for v in ride.traffic.vehicles:
		if v.away or not v.loose or v.loose.velocity.length() < SLOW: continue
		var there: Transform3D = ride.traffic.pose(v)
		var left := run(v.id, there, there, Vector2(v.kind.width, v.kind.length) * 0.5, 1.5, v.loose.velocity, driver.drive.car.mass * 0.85 * v.kind.width / driver.kind.width)
		v.loose.velocity = v.loose.velocity.normalized() * (0.0 if left.held else left.speed)
	if not ride.seated or absf(speed) < 0.01: return {}
	var came := run("own", before, now, driver._half, ride.car.sheet.size[2], -now.basis.z * speed, driver.drive.car.mass)
	if came.held:
		_last = before
		ride.car.transform = before
		driver.pose.origin = Vector3(before.origin.x, driver.pose.origin.y, before.origin.z)
		driver.drive.stop(driver.pose.basis.get_euler().y)
	elif came.speed < absf(speed): driver.drive.speed = came.speed * signf(speed)
	return came
