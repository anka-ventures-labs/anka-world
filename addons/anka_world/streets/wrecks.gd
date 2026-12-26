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
var _was := {}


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
	if not all.has(id): return
	all[id].heal()
	if _hulls: _hulls.bend(id, null)


## The player's car and the traffic of a ride.gd.
func join(ride) -> void:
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


## A blow of blow.gd on a car.
func hit(id, folder: String, blow: Dictionary, closing := 0.0) -> Dictionary:
	var it := of(id, folder)
	if blow.kind == "blast" and _ride and _ride.get_ref():
		_shove(id, blow, _ride.get_ref())
	return _done(id, it, it.hit(blow, _place(id)[0]), closing)


func _shove(id, blow: Dictionary, ride) -> void:
	var impulse: Vector3 = blow.way * blow.get("vehicle_push", blow.push)
	if impulse.is_zero_approx(): return
	var turn: float = (blow.at - _place(id)[0].origin).cross(impulse).y
	var mass: float = ride.driver.drive.car.mass
	if id == "own":
		ride.driver.shunt(impulse/mass, turn/(mass*1.69))
		_shock(ride.car, ride.car.global_basis.inverse() * impulse/mass)
	elif id is int:
		for v in ride.traffic.vehicles:
			if v.id != id or v.away: continue
			mass = v.kind.get("mass",mass*.85*v.kind.width/ride.driver.kind.width)
			ride.traffic.shunt(v,impulse/mass,turn/(mass*1.69))
			_shock(ride.fleet.cars.get(id),_place(id)[0].basis.inverse()*impulse/mass)
			break


## So many joules left in a car by something at `at` that goes into it along `way`, both in the world. `patch` as in wreck.gd.
func press(id, folder: String, at: Vector3, way: Vector3, energy: float, patch := {}, closing := 0.0) -> Dictionary:
	var it := of(id, folder)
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
	_shock(car, to.basis * what.get("kick", what.normal * what.closing))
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
	_shock(ride.fleet.cars.get(v.id), to.basis * what.get("other_kick", -what.normal * what.closing))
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
		_shock(ride.fleet.cars.get(v.id), to.basis * (result.kick_a if first else result.kick_b))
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
	if all.has("own") and ride.car.wreck != all.own: ride.car.wear(all.own)
	if all.has("own"): ride.driver.worn = all.own.limits()
	var there := {}
	for v in ride.traffic.vehicles:
		if v.away: continue
		there[v.id] = true
		if not all.has(v.id): continue
		if v.loose and all[v.id].limits().dead:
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


func carry_over(by: Vector3) -> void: crumbs.carry_over(by)
