extends Node3D
## The player's car in a town and all that drives round it, as one thing: walk up to it, get in, drive or be driven, look about, get out. The game says
## which keys mean what, and owns the camera.
##
##   ride.setup(town, {"own": "res://assets/cars/model_y", "cars": 24})        # after add_child
##   ride.park(walker.body)
##   func _process(dt):
##       ride.step(dt, wish, handbrake, rain, walker.body)     # wish: right and forward, -1 to 1
##       if ride.seated: camera.global_transform = ride.eye(dt, yaw, pitch)
##       ride.show_at(dt, camera, {"daylight": rig.day, "rain": rain})
##       ride.car.light(rig)
##   if ride.near(walker.body): ride.enter(camera)
##   var at := ride.leave()                                    # INF while it moves
##   ride.stuck.connect(func(): curtain.across(ride.rescue))   # interface/curtain.gd

signal stuck
signal arrived
signal bumped(closing: float)

const Car := preload("../vehicles/car.gd")
const Driver := preload("driver.gd")
const Fleet := preload("fleet.gd")
const Town := preload("town.gd")
const Traffic := preload("traffic.gd")
const Footing := preload("footing.gd")
const Boom := preload("../camera/boom.gd")
# Metres round somebody on foot within which cars are solid.
const NEAR := 9.0

var town: Town
var car := Car.new()
## One picture for the paint of all vehicles, as fleet.gd has it: finish.gd keeps one. Without it the player's car has its own.
var mirror: ReflectionProbe
var driver := Driver.new()
var traffic := Traffic.new()
var fleet := Fleet.new()
var seated := false
## What the car runs into that can feel it: a bumps.gd with its `space`, or null. Call step() in the physics frame then.
var bumps: RefCounted
## A wrecks.gd that joined it, or null.
var wrecks: Node
## The folder of its own car, and the models of the traffic as fleet.gd has them.
var folder := ""
var models: Array = []
## The view from behind instead of from the seat.
var outside := false
## From over the bonnet, without the cabin. `outside` goes first.
var bonnet := false
## What the hand has set: -1 left, 1 right, 2 both, 0 none. It goes off after a turn. See indicate().
var signals := 0
## Whoever drives has chosen to go back. Only gear() and the screen heed it.
var backing := false
## How fast keys turn the wheel, in 1/s from the middle to the end. 0 is at once, for a stick.
var hands := 0.0
## Metres from the car at which one can get in.
var arm := 1.1
var _half := Vector2.ONE
var _side := -1.0
var _camera: Camera3D
var _from := Transform3D()
var _since := 1.0
var _boom := Boom.new()
var _trail := 0.0
var _was := 0.0
var _cut := true
var _rests := true
var _bent := false
var _hand := 0.0
var _out := 1.0
var _door := 9.0
var _handle := ""


## `own` is the player's car folder. The rest may be left out: `with` for its car.gd, `drive` for its drive.gd, `models` as in fleet.gd (every
## car that lies beside its own), `plates` a folder by tools/vehicles/plates.py, `drivers` as in fleet.gd (everybody in assets/people), `kinds` of traffic besides, `cars` how many, `number` the seed. A game that has its own `traffic`, set up already, gives it,
## and `models` [] if it draws the others itself. `parked` is what reaches into the lanes, as traffic.stand() takes it. False if nothing drives in this town.
func setup(on: Town, what: Dictionary) -> bool:
	town = on
	var net := town.network()
	if net.lanes.is_empty(): return false
	if what.has("traffic"): traffic = what.traffic
	else: traffic.setup(net, what.get("number", 1))
	traffic.ground = town.footing
	# Traffic that a game has set up itself knows already what stands beside its lanes.
	if what.has("parked") or not what.has("traffic"): traffic.stand(what.get("parked", []))
	if not what.has("traffic"): traffic.unseen = func(at: Vector3) -> bool:
		return not _camera or at.distance_to(_camera.global_position) > 160.0 or (at.distance_to(_camera.global_position) > 25.0 and not _camera.is_position_in_frustum(at + Vector3.UP))
	folder = what.own
	models = what.get("models", Fleet.beside(what.own))
	if what.has("plates"):
		var plates := Fleet.plates(what.plates)
		models = models.map(func(row): return row.merged(plates))
	add_child(car)
	mirror = what.get("mirror")
	fleet.mirror = mirror
	car.open(what.own, {"inside": true, "probe": mirror == null, "kerb": -1 if net.side == "left" else 1}.merged(what.get("with", {}), true))
	_half = Vector2(car.sheet.size[1], car.sheet.size[0]) * 0.5
	_side = signf(car.sheet.cabin.eye[0])
	for key in car.sheet.parts:
		var part: Dictionary = car.sheet.parts[key]
		if part.role == "door" and signf(part.pivot[0]) == _side:
			_handle = key
			break
	driver.setup(town.footing, traffic, what.get("drive", {}), {"length": car.sheet.size[0], "width": car.sheet.size[1], "axles": car.axle})
	driver.stuck.connect(stuck.emit)
	driver.arrived.connect(arrived.emit)
	driver.bumped.connect(func(closing, _normal): bumped.emit(closing))
	fleet.drivers = what.get("drivers", Fleet.people("res://assets/people"))
	add_child(fleet)
	if what.get("cars", 0) > 0: traffic.fill(what.cars, Fleet.kinds(models) + what.get("kinds", []))
	if models: fleet.setup(traffic, models)
	driver.arrived.connect(func(): _rests = true)
	return true


# Nothing of it stays behind in the town.
func _notification(what: int) -> void:
	if what != NOTIFICATION_PREDELETE: return
	if is_instance_valid(town) and town.footing: town.footing.bodies = {}
	for node in [car, fleet]:
		if is_instance_valid(node) and not node.get_parent(): node.free()


## Beside the lane nearest to somebody, not on top of them, out of the way of others if there is room, and facing as they do. False if there is no
## place within 150 m.
func park(near_: Vector3) -> bool:
	var net := traffic.net
	var kerb := 1.0 if net.side == "right" else -1.0
	var places := []
	for id in net.lanes.size():
		if net.is_turn(id) or not traffic.fits(id, driver.kind): continue
		var s := _half.y + 3.0
		while s < net.length(id) - _half.y - 3.0:
			var p := net.point(id, s)
			if p.distance_to(near_) < 150.0: places.append([p.distance_to(near_), id, s])
			s += 4.0
	places.sort()
	# Clear of the lane, then half in it, then in it.
	for off in [1.0, 0.5, 0.0]:
		for place in places:
			if off > 0.0 and place[0] > 60.0: break
			var way := net.way(place[1], place[2])
			var right := way.cross(Vector3.UP).normalized() * kerb
			var out: float = off * (net.lanes[place[1]].width * 0.5 + _half.x)
			var there := Traffic.flat(Transform3D(Basis.looking_at(way), net.point(place[1], place[2]) + right * out))
			if off > 0.0 and _in_a_lane(there, off): continue
			if _gap(there, near_) < 0.5: continue
			if not town.footing.body_clear(there, _half + Vector2(0.15, 0.3)) or traffic.touched(there, _half + Vector2.ONE * 0.5): continue
			set_down(there)
			return true
	return false


# Whether it would stand in the way of a lane, or with `off` of one half as wide.
func _in_a_lane(at: Transform3D, off: float) -> bool:
	for z in [-1.0, 0.0, 1.0]:
		var p := at * Vector3(0, 0, z * _half.y)
		p.y = town.footing.base(p.x, p.z)
		var found := traffic.net.nearest(p, Vector3.ZERO, 12.0)
		if found and absf(found.off) < (traffic.net.lanes[found.lane].width * 0.5 + _half.x) * off - 0.15: return true
	return false


## Exactly there, as from a saved game.
func set_down(at: Transform3D) -> void:
	driver.place(at.origin, at.basis.get_euler().y)
	for v in traffic.touched(driver.pose, _half + Vector2.ONE * 0.3): traffic.send_off(v)
	car.transform = driver.stand(0.0)
	_cut = true
	_solid(Vector3.INF)


## Metres from the side of the car to somebody.
func away(from: Vector3) -> float: return _gap(driver.pose, from)


func _gap(at: Transform3D, from: Vector3) -> float:
	var p := Traffic.flat(at).affine_inverse() * Vector3(from.x, 0, from.z)
	return Vector2(maxf(absf(p.x) - _half.x, 0.0), maxf(absf(p.z) - _half.y, 0.0)).length()


func near(from: Vector3) -> bool: return not seated and away(from) < arm and absf(from.y - car.position.y) < 2.5


## The eye goes over from where the camera is.
func enter(camera: Camera3D = null) -> void:
	seated = true
	_rests = true
	driver.entered()
	_begin(camera)


## Out, to the place that it returns: at the driver's door, or wherever else one can stand. INF while the car moves, or if there is no such place.
func leave() -> Vector3:
	if absf(driver.speed()) > 0.6: return Vector3.INF
	var at := Vector3.INF
	# On a bridge there is ground below as well, so it matters how high the car stands.
	var stands := Transform3D(driver.pose.basis, Vector3(driver.pose.origin.x, car.position.y, driver.pose.origin.z))
	for p in [Vector2(_side, 0.1), Vector2(-_side, 0.1), Vector2(_side, 0.8), Vector2(-_side, 0.8), Vector2(0, 1.0), Vector2(0, -1.0)]:
		var side := Vector3(p.x * _half.x, 0, p.y * _half.y)
		var beside: Vector3 = stands * (side + Vector3(p.x, 0, p.y if p.x == 0.0 else 0.0) * 0.5)
		# Not through a wall either.
		if not _free(beside) or town.footing.hit(stands * side, beside, 0.05) >= 0: continue
		at = beside
		break
	if at == Vector3.INF: at = _somewhere()
	if at == Vector3.INF: return at
	at.y = town.footing.floor_height_at(at)
	driver.release()
	driver.drive.stop()
	seated = false
	signals = 0
	backing = false
	_begin(null)
	_out = 0.0
	_solid(at)
	return at


## The eye of whoever has just got out goes over to `to`, where it is on foot. `from` is where the camera was in the car.
func walk_out(dt: float, from: Transform3D, to: Transform3D) -> Transform3D:
	_out += dt
	return from.interpolate_with(to, smoothstep(0.0, 0.75, _out)) if _out < 0.75 else to


## An indicator, or with 2 both, on, and off with the same call again.
func indicate(side: int) -> void:
	signals = 0 if signals == side else side
	_bent = false


## What its indicators say, whoever drives: -1 left, 1 right, 2 both.
func blink() -> int:
	return signals if signals == 2 or not driver.driving_itself() else driver.blink()


## P, R or D.
func gear() -> String:
	if not seated: return "P"
	if driver.speed() < -0.1: return "R"
	if absf(driver.speed()) < 0.5 and backing: return "R"
	return "P" if _rests else "D"


func _free(at: Vector3) -> bool:
	# Beside the road on a bridge there is ground as well, far below. A hill may be steep, but no door opens onto a drop.
	var foot := town.footing.floor_height_at(at)
	if is_nan(foot) or absf(foot - at.y) > 1.5 + _gap(driver.pose, at): return false
	return _gap(driver.pose, at) > 0.25 and town.footing.room(at) and traffic.touched(Transform3D(Basis(), Vector3(at.x, 0, at.z)), Vector2.ONE * 0.3).is_empty()


# Shut in on all sides: the nearest free place from which one gets to a street.
func _somewhere() -> Vector3:
	var shut := {}
	var middle := Vector3(driver.pose.origin.x, car.position.y, driver.pose.origin.z)
	for ring in range(2, 60):
		for i in ring * 6:
			var p := middle + Vector3(ring * 0.5, 0, 0).rotated(Vector3.UP, i * TAU / (ring * 6))
			if _free(p) and not shut.has(Vector2i(roundi(p.x), roundi(p.z))) and town.footing.gets_out(p, 0.184, 0.2, shut): return p
	return Vector3.INF


func _begin(camera: Camera3D) -> void:
	_since = 1.0 if camera == null else 0.0
	if camera: _from = camera.global_transform
	_door = 0.0
	_cut = true


## Drives there by itself until a key is pressed. False if no way leads there.
func go(to: Vector3) -> bool:
	if not seated or not driver.go(to): return false
	_rests = false
	return true


## Drives to some place far off, for whoever only wants to look out of the window. False if no way leads anywhere.
func wander() -> bool:
	var net := traffic.net
	var places := []
	for i in 24:
		var id := randi() % net.lanes.size()
		if net.is_turn(id) or not traffic.fits(id, driver.kind): continue
		var p := net.point(id, net.length(id) * 0.5)
		places.append([-p.distance_to(car.position), p])
	places.sort()
	return places.any(func(place): return go(place[1]))


## Out of any trouble. Do it in the dark. Whoever has got out by then has no more trouble, and may stand where it would go. With `to` onto a
## lane that leads there, and off: for when go() found none, as in a yard.
func rescue(to := Vector3.INF) -> void:
	if not seated: return
	if wrecks:
		wrecks.heal("own")
		driver.worn = {}
	driver.rescue(to)
	_rests = not driver.driving_itself()
	car.transform = driver.stand(0.0)
	_cut = true


## Once a frame, for the car, the others and whoever walks at `walker`. `people` are more of them, as in traffic.gd.
func step(dt: float, wish := Vector2.ZERO, hand := false, rain := 0.0, walker := Vector3.INF, people := []) -> void:
	var left := minf(dt, 0.1)
	if left <= 0.0: return
	var all := people.duplicate()
	# Nobody brakes for whoever walks under a bridge.
	if not seated and walker != Vector3.INF and not town.footing.below(walker): all.append({"at": walker, "radius": 0.4})
	# Hands that still ease back to the middle are no wish to take over.
	if hands > 0.0:
		_hand = move_toward(_hand, wish.x, left * hands * (2.0 if wish.x == 0.0 or wish.x * _hand < 0.0 else 1.0))
		if wish.x == 0.0 and (driver.driving_itself() or absf(_hand) < 0.02): _hand = 0.0
		wish.x = _hand
	if seated and (wish.y != 0.0 or absf(driver.speed()) > 0.5):
		_rests = false
		if driver.speed() > 0.5: backing = false
	var parts := ceili(left * 30.0 - 0.01)
	for i in parts:
		var part := left / parts
		if seated: driver.step(part, clampf(wish.y, -1, 1), clampf(-wish.x, -1, 1), hand, rain)
		traffic.step(part, all + driver.seen())
	car.transform = driver.stand(left)
	if bumps: bumps.drive(self, left)
	car.move(left, driver.speed(), driver.wheel_angle, rain)
	if absf(signals) == 1:
		# A finished turn puts the stalk back.
		var turned := -driver.wheel_angle * signals
		if turned > 0.12: _bent = true
		elif _bent and turned < 0.03: signals = 0
	_door += left
	# Open, and shut again, while somebody gets in or out.
	var open := smoothstep(0.0, 0.35, _door) * (1.0 - smoothstep(0.55, 0.95, _door))
	if _handle: car.doors[_handle] = open
	_solid(walker)


# Cars are in the way of whoever walks, but not of each other's drivers, who look for themselves.
func _solid(walker: Vector3) -> void:
	var bodies := {}
	if not seated and walker != Vector3.INF:
		if away(walker) < NEAR: bodies.own = {"at": driver.pose.origin, "size": Vector3(_half.x * 2.0, 1.6, _half.y * 2.0), "rotation": driver.pose.basis.get_euler().y}
		for v in traffic.vehicles:
			if v.away: continue
			var at := traffic.pose(v)
			if at.origin.distance_to(walker) < NEAR: bodies[v.id] = {"at": at.origin, "size": Vector3(v.kind.width, 1.6, v.kind.length), "rotation": at.basis.get_euler().y}
	town.footing.bodies = bodies


## Where whoever sits in it looks from.
func eye(dt: float, yaw := 0.0, pitch := 0.0) -> Transform3D:
	var to := _behind(dt, yaw, pitch) if outside else _over(yaw, pitch) if bonnet else car.global_transform * car.view(yaw, pitch)
	_since += dt
	return _from.interpolate_with(to, smoothstep(0.0, 0.75, _since)) if _since < 0.75 else to


# The foot of the windscreen, or where a sheet has its cabin.bonnet.
func _over(yaw: float, pitch: float) -> Transform3D:
	var at: Array = car.sheet.cabin.get("bonnet", [0, 1.22, -car.axle * 0.33])
	return car.global_transform * car.springs.body() * Transform3D(Basis.from_euler(Vector3(pitch - 0.05, yaw, 0)), Vector3(at[0], at[1], at[2]))


func _behind(dt: float, yaw: float, pitch: float) -> Transform3D:
	var points := car.global_rotation.y
	if _cut:
		_boom.reset()
		_trail = 0.0
		_was = points
	# It swings round a little later than the car.
	_trail = lerp_angle(_trail, 0.0, 1.0 - exp(-4.5 * dt)) + clampf(angle_difference(_was, points), -0.2, 0.2) * 0.85
	_was = points
	var turn := points + yaw - _trail
	var tilt := clampf(pitch - 0.2, -1.3, 0.12)
	var side := Vector3.RIGHT.rotated(Vector3.UP, turn)
	var ray := Vector3.BACK.rotated(Vector3.RIGHT, tilt).rotated(Vector3.UP, turn)
	var clear := func(p: Vector3) -> bool: return _open(p + side * 0.3) and _open(p - side * 0.3)
	var at := _boom.place(clear, car.global_position + Vector3.UP * 1.25, ray, 6.4 + minf(1.0, absf(driver.speed()) * 0.03), side, 0.0, dt)
	at.y = maxf(at.y, town.footing.base(at.x, at.z) + 0.35)
	return Transform3D(Basis.from_euler(Vector3(tilt, turn, 0)), at)


func _open(p: Vector3) -> bool: return town.footing.kind(p.x, p.z) != Footing.HOUSE


## Every drawn frame, after the camera has got its place. `now` as in car.gd.
func show_at(dt: float, camera: Camera3D, now := {}) -> void:
	_camera = camera
	if fleet._models: fleet.show_at(dt, camera, now)
	if mirror: mirror.offer(car.position + Vector3.UP * (car.sheet.size[2] + 0.15))
	car.show_at(dt, camera, {"awake": seated or signals == 2, "inside": seated and not outside and not bonnet and _since > 0.4, "turn": blink(), "cut": _cut, "reversing": seated and gear() == "R"}.merged(now))
	_cut = false


## On into the next place of a long road, whose zero lies elsewhere: see onward/road.gd. Everybody drives on, and nobody in the car notices. `what`: `parked` as for setup(), `net` if another
## thread has read its lanes already, and `to` where the car is going there while it drives itself.
func carry_over(on: Town, by: Vector3, what := {}) -> void:
	town.footing.bodies = {}
	town = on
	traffic.ground = on.footing
	var net: Traffic.Network = what.net if what.get("net") else on.network()
	# What stands there narrows its lanes before anybody is put into one.
	net.narrow(what.get("parked", []))
	traffic.carry_over(net, by)
	driver.carry_over(on.footing, by, what.get("to", Vector3.INF))
	fleet.carry_over(by)
	if wrecks: wrecks.carry_over(by)
	car.position += by
	_from.origin += by


## For a saved game, and back.
func state() -> Dictionary: return {"pose": Transform3D(driver.pose.basis, car.position), "seated": seated, "outside": outside, "bonnet": bonnet}


## `walker` is where whoever got out of it stands. `clear` says whether a car has room in a pose, given that and half its size, for a road where it may stand in another place than its driver:
## onward/road.gd has one.
func restore(from: Dictionary, walker := Vector3.INF, clear := Callable()) -> void:
	if not from.get("pose") is Transform3D: return
	set_down(from.pose)
	seated = from.get("seated", false)
	outside = from.get("outside", false)
	bonnet = from.get("bonnet", false)
	# The town may have changed since.
	var room: bool = clear.call(driver.pose, _half) if clear.is_valid() and not seated else town.footing.body_clear(driver.pose, _half)
	if not room and (seated or not park(walker if walker.is_finite() else driver.pose.origin)):
		driver.rescue()
		car.transform = driver.stand(0.0)
	_solid(walker)
