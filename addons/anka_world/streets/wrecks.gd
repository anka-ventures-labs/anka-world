extends Node3D
## What blows do to the cars of a place: the player's own, those of the traffic and those that stand about. Each gets a vehicles/wreck.gd when it is first struck, and wears it from then on.
##
##   var wrecks := Wrecks.new()
##   add_child(wrecks)
##   wrecks.join(ride)                          # its own car and the traffic. After ride.bumps, if there is one
##   wrecks.feel(hulls)                         # what shots, blades and blasts do to them
##   wrecks.impact = impact; wrecks.report = report        # weapons/, for glass that is seen and heard to break. Without them it only falls
##   func _physics_process(dt): ride.step(dt, wish); wrecks.sync(ride)
##   wrecks.struck.connect(func(id, came, closing): ...)
##
## A joined ride drives as a real car does when it hits something hard: what goes into a wall is gone at once, and it bounces back a little. ride.rescue() makes the player's car whole again.
## Cars of the traffic that drive no more stand with their hazard lights on for `wait` seconds and until nobody looks. Whoever comes into the town for them is whole.

const Blow := preload("../blow.gd")
const Car := preload("../vehicles/car.gd")
const Crumbs := preload("../vehicles/crumbs.gd")
const Fleet := preload("fleet.gd")
const Hulls := preload("hulls.gd")
const Wreck := preload("../vehicles/wreck.gd")
const OF_WALL := 0.35 # share of the energy that stays in the car when a wall breaks. ESTIMATE
const OF_BODY := 0.3 # and when somebody or something loose is thrown. ESTIMATE
const GRAZES := 0.9 # metres, half of what a wall touches that a car slides along. ESTIMATE
const SEEN := 4.0 # times that long it stands if somebody always looks. Then it drives off after all, or it would close the street for good
const HEADS := 9.0 # m/s from which somebody who is run over cracks the windscreen. ESTIMATE

## came: {crush, broke, flat} as wreck.gd has it.
signal struck(id: Variant, came: Dictionary, closing: float)

var impact
var report
## The ground under a place, for what falls. Set by join().
var ground := func(_at: Vector3) -> float: return 0.0
## Seconds that one of the traffic stands after it was wrecked, before it is gone as soon as nobody looks.
var wait := 60.0
## id -> wreck.gd
var all := {}
var crumbs := Crumbs.new()
var _places := {} # id -> its transform, and how it moves
var _hulls: Hulls
var _ride: WeakRef
## Follow the town's Solid by default. Zero disables handoff, a positive
## mask permits an independently built static road on the specified layers.
var flight_mask: int = -1:
	get:
		if flight_mask >= 0: return flight_mask
		var ride = _ride.get_ref() if _ride else null
		if not ride or not is_instance_valid(ride.town): return 0
		var ground_body = ride.town.solid_roads
		return ground_body.layer if is_instance_valid(ground_body) else 0
var breakable_mask := 0
var flying := {} # id -> Flight
var _pending := {}
const LAUNCH := 5.0 # m/s impulse per unit mass, estimated
const SEVERE := 17.0 # m/s normal closing speed, estimated

class Flight extends "../vehicles/free_chassis.gd":
	var vehicle := {}
	var quiet := 0.0
	var told := false


func _init() -> void:
	add_child(crumbs)


func _process(dt: float) -> void: crumbs.tick(dt)


## The wreck of a car, made when it is first asked for.
func of(id, folder: String) -> Wreck:
	if all.has(id) and all[id].folder == folder: return all[id]
	var it := Wreck.new(folder)
	all[id] = it
	it.broke.connect(_broke.bind(id))
	return it


func heal(id) -> void:
	ground_car(id)
	if not all.has(id): return
	all[id].heal()
	if _hulls: _hulls.bend(id, null)


## The player's car and the traffic of a ride.gd.
func join(ride) -> void:
	# The player's model is already loaded. Build its panel index buffers
	# and deformation lookup during setup, before a collision needs them.
	# Traffic sharing this model reuses the same meshes.
	if is_instance_valid(ride.car) and not ride.car.body.parts.is_empty():
		Flight.prepare_panels(ride.car)
		if FileAccess.file_exists(ride.folder.path_join("far.glb.bin")):
			Wreck.shape_of(ride.folder)
	_ride = weakref(ride)
	ride.wrecks = self
	ride.driver.hard = true
	ride.driver.crashed.connect(_crashed.bind(ride))
	ride.traffic.secondary.connect(_secondary.bind(ride))
	ride.traffic.turned_up.connect(func(v): _forget(v.id, ride))
	if ride.bumps: ride.bumps.bumped.connect(_bumped.bind(ride))
	ground = func(at: Vector3) -> float: return ride.town.footing.floor_height_at(at)


func feel(hulls: Hulls) -> void:
	_hulls = hulls
	hulls.made.connect(func(id): if all.has(id) and all[id].folder == hulls.folder(id) and not all[id].whole(): hulls.bend(id, all[id]))
	hulls.struck.connect(func(id, blow, _surface):
		if not hulls.bodies.has(id): return
		place(id, hulls.bodies[id].transform)
		hit(id, hulls.folder(id), blow))


## Where a car of your own stands and how it moves, before hit() or press() on it.
func place(id, at: Transform3D, velocity := Vector3.ZERO) -> void: _places[id] = [at, velocity]


func _place(id) -> Array: return _places.get(id, [Transform3D(), Vector3.ZERO])


# Attach before the first live dent so even an initial roadside impact can
# play the crush. A loaded wreck is already bent when the view first sees it.
func _live(id, folder: String) -> Wreck:
	var it := of(id, folder)
	var ride = _ride.get_ref() if _ride else null
	if ride:
		var view: Car = ride.car if id is String and id == "own" else ride.fleet.cars.get(id)
		if view and not view.wreck: view.wear(it)
	return it


## A blow of blow.gd on a car.
func hit(id, folder: String, blow: Dictionary, closing := 0.0) -> Dictionary:
	var it := _live(id, folder)
	if flying.has(id): return _done(id, it, flying[id].struck(blow), closing)
	if blow.kind == "blast" and _ride and _ride.get_ref():
		_shove(id, blow, _ride.get_ref())
	return _done(id, it, it.hit(blow, _place(id)[0]), closing)


func _shove(id, blow: Dictionary, ride) -> void:
	var impulse: Vector3 = blow.way * blow.get("vehicle_push", blow.push)
	if impulse.is_zero_approx(): return
	var turn: float = (blow.at - _place(id)[0].origin).cross(impulse).y
	var mass: float = ride.driver.drive.car.mass
	if id is String and id == "own":
		if impulse.length() >= mass * LAUNCH and _launch(ride, id, {}, mass, impulse, blow.at): return
		ride.driver.shunt(impulse/mass, turn/(mass*1.69))
		_shock(ride.car, ride.car.global_basis.inverse() * impulse/mass)
	elif id is int:
		for v in ride.traffic.vehicles:
			if v.id != id or v.away: continue
			mass = v.kind.get("mass",mass*.85*v.kind.width/ride.driver.kind.width)
			if impulse.length() >= mass * LAUNCH and _launch(ride, id, v, mass, impulse, blow.at): return
			ride.traffic.shunt(v,impulse/mass,turn/(mass*1.69))
			_shock(ride.fleet.cars.get(id),_place(id)[0].basis.inverse()*impulse/mass)
			break


## So many joules left in a car by something at `at` that goes into it along `way`, both in the world. `patch` as in wreck.gd.
func press(id, folder: String, at: Vector3, way: Vector3, energy: float, patch := {}, closing := 0.0) -> Dictionary:
	var it := _live(id, folder)
	var to: Transform3D = _place(id)[0].affine_inverse()
	var came := {"crush": 0.0, "broke": [], "flat": []}
	if patch.has("normal"): patch = patch.merged({"normal": to.basis * patch.normal}, true)
	came.crush = it.press(to * at, (to.basis * way).normalized(), energy, patch, came)
	return _done(id, it, came, closing)


func _done(id, it: Wreck, came: Dictionary, closing: float) -> Dictionary:
	if came.crush > 0.03 and _hulls: _hulls.bend(id, it)
	if came.crush > 0.0 or came.broke or came.flat: struck.emit(id, came, closing)
	return came


func _broke(what: String, box: AABB, id) -> void:
	var at: Transform3D = _place(id)[0]
	var moved: Vector3 = all[id].at(box.get_center())
	var middle := at * (box.get_center() + moved)
	if what == "tempered": crumbs.fall(box, at, _place(id)[1], ground.call(middle))
	elif impact and what != "tyre": impact.strike(middle, at.basis * Vector3(0, 0, signf(box.get_center().z)), at.basis * Vector3(0, 0, -signf(box.get_center().z)), 700.0, "glass", null, "blunt")
	if report: report.strike("rubber" if what == "tyre" else "glass", middle, 900.0 if what == "tempered" else 250.0)


# --- the player's car

# With a car of the traffic or with what never gives.
func _crashed(what: Dictionary, ride) -> void:
	var car: Car = ride.car
	place("own", car.transform, ride.driver.velocity())
	var own: String = ride.folder
	# What it drives into meets its front, though it stands askew. Only what it grazes meets its side.
	var low := {"low": 0.25, "high": 0.75} if what.has("id") else {}
	# The driver knows a flat world. The car stands on a hill, so all of it goes through the car's own space.
	var to: Transform3D = what.from.affine_inverse()
	var hill := car.transform.basis * to.basis
	var at: Vector3 = to * what.at
	var kick: Vector3 = what.get("kick", what.normal * what.closing)
	_shock(car, to.basis * kick)
	_consider("own", {}, what.closing, kick)
	if what.has("kick"):
		# A car can be struck from behind while travelling forward.
		press("own", own, car.transform * at, hill * what.normal, what.energy,
			low.merged({"wide": what.wide, "normal": hill * what.normal}), what.closing)
	elif what.normal.dot(-what.way) > 0.4: press("own", own, car.transform * at, hill * -what.way, what.energy, low.merged({"wide": what.wide, "normal": hill * what.normal}), what.closing)
	else:
		# All along it, from the corner on: it comes to lie flat against it.
		at.z = move_toward(at.z, 0.0, GRAZES)
		press("own", own, car.transform * at, car.transform.basis.x * signf((to.basis * what.normal).x), what.energy, low.merged({"wide": GRAZES}), what.closing)
	if not what.has("id"): return
	var v: Dictionary = what.vehicle
	if not v.kind.has("model"): return
	var folder: String = ride.models[v.kind.model].folder
	var stands: Transform3D = ride.traffic.pose(v)
	to = what.other.affine_inverse()
	var other_kick: Vector3 = what.get("other_kick", -what.normal * what.closing)
	_shock(ride.fleet.cars.get(v.id), to.basis * other_kick)
	_consider(v.id, v, what.closing, other_kick)
	hill = stands.basis * to.basis
	place(v.id, Hulls.axles_of(folder, stands), what.velocity)
	press(v.id, folder, stands * (to * what.at), hill * -what.normal, what.energy, {"wide": what.wide, "low": 0.25, "high": 0.75, "normal": hill * -what.normal}, what.closing)


# A collision farther down a line of traffic uses the very same contact
# patch as its yaw response. Keep the contact in each car's own coordinates
# until the transform on the road has been recovered.
func _secondary(a: Dictionary, b: Dictionary, contact: Dictionary, result: Dictionary, ride) -> void:
	for first in [true, false]:
		var v: Dictionary = a if first else b
		if not v.kind.has("model"): continue
		var folder: String = ride.models[v.kind.model].folder
		var stands: Transform3D = ride.traffic.pose(v)
		var to: Transform3D = (contact.a if first else contact.b).affine_inverse()
		var normal: Vector3 = stands.basis * (to.basis * (-contact.n if first else contact.n))
		var spot: Vector3 = stands * (to * (contact.at + 0.5 * Vector3.UP))
		place(v.id, Hulls.axles_of(folder, stands), v.loose.velocity)
		var kick: Vector3 = result.kick_a if first else result.kick_b
		_shock(ride.fleet.cars.get(v.id), to.basis * kick)
		_consider(v.id, v, result.closing, kick)
		press(v.id, folder, spot, normal, result.energy, {"wide": contact.wide,
			"low": 0.25, "high": 0.75, "normal": normal}, result.closing)


# A car beyond the draw distance may have a wreck but no chassis yet.
func _shock(car: Car, local_kick: Vector3) -> void:
	if car: car.springs.shock(local_kick)


# With what breaks, flies or falls: bumps.gd.
func _bumped(id, blow: Dictionary, came: Dictionary, ride) -> void:
	var folder: String = ride.folder
	var at: Transform3D = ride.car.transform
	var speed: Vector3 = ride.driver.velocity()
	if not id is String:
		var found: Array = ride.traffic.vehicles.filter(func(v): return v.id == id)
		if found.is_empty() or not found[0].kind.has("model"): return
		folder = ride.models[found[0].kind.model].folder
		at = Hulls.axles_of(folder, ride.traffic.pose(found[0]))
		speed = found[0].loose.velocity if found[0].loose else Vector3.ZERO
	var car: Car = ride.car if id is String else ride.fleet.cars.get(id)
	var mass: float = ride.driver.drive.car.mass if id is String else 1650.0
	_shock(car, at.basis.inverse() * (-blow.way * blow.push / mass))
	place(id, at, speed)
	run_into(id, folder, blow, came)


## The same for a car of your own that bumps.gd told of. Its place comes first.
func run_into(id, folder: String, blow: Dictionary, came: Dictionary) -> void:
	var closing: float = 2.0 * blow.energy / maxf(blow.push, 1.0)
	var alive: bool = came.has("part") or blow.on is PhysicalBone3D
	var share := 1.0
	var patch := {"wide": blow.get("broad", INF)}
	if alive or blow.on is RigidBody3D and not blow.on.freeze:
		share = OF_BODY
		patch = {"wide": 0.25, "low": 0.2, "high": 1.0}
	elif came.get("broke", false): share = OF_WALL
	if blow.normal != Vector3.ZERO: patch.normal = blow.normal
	press(id, folder, blow.at, -blow.way, blow.energy * share, patch, closing)
	if not alive or closing < HEADS: return
	# Their head meets the glass above where their legs met the bumper.
	var it := of(id, folder)
	var p: Vector3 = _place(id)[0].affine_inverse() * (blow.at as Vector3)
	if p.z > 0.0: return
	for pane in it.form.panes:
		if pane.what != "laminated" or absf(pane.normal.z) < 0.15: continue
		var box: AABB = pane.box
		var spot := Vector3(clampf(p.x, box.position.x + 0.15, box.end.x - 0.15), box.position.y + box.size.y * 0.35, box.position.z + box.size.z * 0.35)
		it.crack(spot, 0.35)
		it.changed.emit()
		struck.emit(id, {"crush": 0.0, "broke": ["laminated"], "flat": []}, closing)
		return


## Every physics frame after ride.step(): whoever was struck wears it, and those that left the town leave it behind.
func sync(ride) -> void:
	for id in _pending:
		var job: Dictionary = _pending[id]
		var v: Dictionary = job.vehicle
		if v and (v.away or not v.loose or v.has("gone")): continue
		var mass: float = v.loose.get("mass", v.kind.get("mass", 1650.)) if v else ride.driver.drive.car.mass
		_launch(ride, id, v, mass, Vector3.ZERO, Vector3.ZERO, job.kick)
	_pending.clear()
	for id in flying.keys(): _follow(ride, id)
	if all.has("own") and ride.car.wreck != all.own: ride.car.wear(all.own)
	if all.has("own"): ride.driver.worn = all.own.limits()
	var there := {}
	for v in ride.traffic.vehicles:
		if v.away: continue
		there[v.id] = true
		if not all.has(v.id): continue
		if not flying.has(v.id) and v.loose and all[v.id].limits().dead:
			# It stands, and once nobody looks somebody has towed it away.
			if not v.loose.has("wait"): v.loose.wait = wait * SEEN
			elif v.loose.rest > wait and ride.traffic.unseen.call(ride.traffic.pose(v).origin): ride.traffic.send_off(v)
		var car: Car = ride.fleet.cars.get(v.id)
		if car and car.wreck != all[v.id] and all[v.id].folder == ride.models[v.kind.model].folder: car.wear(all[v.id])
	for id in all.keys():
		if id is String or id is Array or there.has(id): continue
		_forget(id, ride)


# It left, and whoever comes under its number is another one.
func _forget(id, ride) -> void:
	ground_car(id)
	if not all.has(id): return
	all.erase(id)
	_places.erase(id)
	if _hulls: _hulls.bend(id, null)
	var car: Car = ride.fleet.cars.get(id)
	if car: car.wear(null)


## For a saved game, and back. The traffic is made anew by a place, so only the player's own is kept.
func state() -> Dictionary: return all.own.state() if all.has("own") else {}


func restore(from: Dictionary, folder: String) -> void:
	heal("own")
	if from:
		of("own", folder).restore(from)
		if _hulls: _hulls.bend("own", all.own)


func carry_over(by: Vector3) -> void:
	crumbs.carry_over(by)
	for body in flying.values(): body.position += by


# The driver's callback precedes the end of the collision tick. Take over
# during sync(), after both vehicles have their post-impact velocities.
func _consider(id, v: Dictionary, closing: float, kick: Vector3) -> void:
	if flight_mask and closing >= SEVERE and kick.length() >= LAUNCH:
		_pending[id] = {"vehicle": v, "kick": kick}


func _launch(ride, id, v: Dictionary, mass: float, impulse: Vector3, at: Vector3, kick := Vector3.ZERO) -> bool:
	if not flight_mask or flying.has(id) or not is_inside_tree(): return false
	var car: Car = ride.fleet.cars.get(id) if v else ride.car
	if not is_instance_valid(car) or not car.is_inside_tree(): return false
	var t: Transform3D = Hulls.axles_of(all[id].folder, ride.traffic.pose(v)) if v else car.transform
	var exclude: Array[RID] = []
	if _hulls and _hulls.bodies.has(id): exclude.append(_hulls.bodies[id].get_rid())
	var query := PhysicsRayQueryParameters3D.create(t.origin + Vector3.UP * .35, t.origin + Vector3.DOWN * .6, flight_mask, exclude)
	var road := get_world_3d().direct_space_state.intersect_ray(query)
	if not road or not road.collider is StaticBody3D or road.normal.y < .6: return false
	var speed: Vector3 = ride.driver.velocity()
	var yaw: float = ride.driver.drive.spin
	if v:
		speed = v.loose.velocity if v.loose else -t.basis.z * v.v
		yaw = v.loose.spin if v.loose else 0.
		ride.traffic.struck_car(v, ride.traffic.flat(t), speed, yaw, -1., mass)
		v.loose.flying = true
		v.loose.erase("wait")
	else:
		ride.driver.release()
		ride.driver.drive.stop(ride.driver.pose.basis.get_euler().y)
	if _hulls: _hulls.suspend(id, true)
	if car.wreck != all[id]: car.wear(all[id])
	car.transform = t
	var body := Flight.new()
	body.vehicle = v
	body.collision_layer = _hulls.layer if _hulls else 1
	body.collision_mask = flight_mask | breakable_mask | body.collision_layer
	body.road_mask = flight_mask
	body.breakable_mask = breakable_mask
	body.brake = .6
	add_child(body)
	body.latch_failure = true
	body.take(car, speed, mass)
	body.set_meta("car", id)
	body.angular_velocity = Vector3.UP * yaw
	if not impulse.is_zero_approx():
		body.apply_impulse(impulse, at - body.global_position)
		body.load_panels(at, impulse)
	elif not kick.is_zero_approx():
		# The road solver already transferred linear and yaw momentum.
		# Add the missing pitch/roll from the estimated bumper height.
		body.apply_torque_impulse((-.15 * Vector3.UP).cross(kick * mass))
	flying[id] = body
	return true


func _follow(ride, id) -> void:
	var body: Flight = flying[id]
	var v := body.vehicle
	if not is_instance_valid(body.car) or v and (v.away or v.has("gone")):
		ground_car(id)
		return
	var t := body.global_transform
	var speed := body.linear_velocity
	var where: Transform3D = ride.traffic.flat(t)
	place(id, t, speed)
	if v:
		var ends := Car.ends(body.car.sheet)
		where = ride.traffic.flat(t.translated_local(Vector3(0, 0, (ends.y - ends.x) * .5)))
		v.loose.pose = where
		v.loose.velocity = speed * Vector3(1,0,1)
	else:
		ride.driver.pose = where
		ride.driver._take_velocity(speed * Vector3(1,0,1))
	var quiet := speed.length() < .42 and body.angular_velocity.length() < .24
	body.quiet = body.quiet + get_physics_process_delta_time() if quiet else 0.
	if body.quiet >= .35 and t.basis.y.y > .93 and body.grounded >= 3 and absf(t.origin.y - ride.town.footing.base(t.origin.x, t.origin.z)) < .5:
		ground_car(id)
		return
	if t.origin.y < ride.town.footing.base(t.origin.x,t.origin.z) - 8.:
		# A streamed road can vanish while the car is airborne.
		if v: ride.traffic.send_off(v)
		else: ride.rescue()
		ground_car(id)
	elif v and body.quiet > wait and (ride.traffic.unseen.call(t.origin) or body.quiet > wait * SEEN):
		ride.traffic.send_off(v)
		ground_car(id)
	elif not v and body.quiet > 2.5 and not body.told:
		body.told = true
		ride.stuck.emit()


## Give back control on landing, rescue or load. Release the dynamic body
## before restoring the bullet hull so that neither sees its own vehicle.
func ground_car(id) -> void:
	_pending.erase(id)
	if not flying.has(id): return
	var body: Flight = flying[id]
	flying.erase(id)
	if is_instance_valid(_hulls): _hulls.suspend(id, false)
	body.collision_layer = 0
	body.collision_mask = 0
	body.set_physics_process(false)
	body.queue_free()
	var ride = _ride.get_ref()
	if body.vehicle:
		var out: Dictionary = body.vehicle.loose
		if out.has("flying"):
			out.erase("flying")
			out.velocity = Vector3.ZERO
			out.spin = 0.
	elif ride and is_instance_valid(ride.car):
		ride.driver.place(body.position, ride.driver.pose.basis.get_euler().y)
		ride.car.transform = ride.driver.stand(0.)
		ride.car.put(0.)


func _exit_tree() -> void:
	for id in flying.keys(): ground_car(id)
