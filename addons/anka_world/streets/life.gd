extends Node3D
## Who is in the streets of a town: traffic with riders and drivers, cars and scooters that stand, and people on foot, out of whatever cars, bikes and people
## the place carries. It puts together around.gd, traffic.gd, parked.gd, strollers.gd, fleet.gd and people/crowd.gd, which can all be used without it.
##
##   var life := Life.new()
##   add_child(life)
##   if life.setup(town, {"cars": folders, "bikes": folders, "people": "res://assets/people/walkers", "paths": {"lines": [...]}, "stands": [[x, y, z, turn], ...],
##           "company": {"people": [[clip, x, y, z, turn], ...], "groups": [[x, y, z, turn, wide, deep], ...]}, "camera": camera}):
##       life.fill(eye)
##       life.think(dt, eye, others)                  # every frame: whoever else is in the road, as traffic.gd wants it
##       life.show_at(dt, camera, {"daylight": 1.0})  # and drawn
##
## Nobody turns up where the camera looks. How many and which is a guess until somebody has counted a film: DEFAULTS.

const Around := preload("around.gd")
const Fleet := preload("fleet.gd")
const Parked := preload("parked.gd")
const Underfoot := preload("../underfoot.gd")
const Strollers := preload("strollers.gd")
const Traffic := preload("traffic.gd")
const Crowd := preload("../people/crowd.gd")

const DEFAULTS := {
	"seed": 7, "vehicles": 40, "walkers": 40, "far": 260.0, "strolls": 95.0,
	# Of all that moves, the share on two wheels. How busy one sort of road is against another.
	"bikes": 0.2, "busy": {"primary": 3.0, "secondary": 3.0, "tertiary": 2.2, "residential": 1.0, "service": 0.3, "living_street": 0.5},
	# The share of the kerb with a car at it, by kind of road.
	"parked": {"residential": 0.25, "tertiary": 0.15, "service": 0.1},
	# Which part of those is there at that hour: at night everybody is at home. And a share for a model that differs from what its own sheet says.
	"home": [[0, 1.0], [24, 1.0]], "shares": {},
	# Metres to which a vehicle is drawn whole, and how many at once. A whole scooter has 72,000 triangles and a car up to 170,000, drawn again for each
	# shadow map.
	"whole": 18.0, "most": 4,
	# Metres to which scooters stand before shops. 300 light copies within 170 m, with their shadows, were half of all triangles in a street of Saigon.
	"stands": 100.0,
	# Metres to which people sit, eat, sell and talk before the houses, how many at the most, and what share of them is there at that hour.
	"company": 70.0, "guests": 70, "out": [[0, 0.1], [5, 0.15], [7, 0.9], [9, 0.7], [11.5, 1.0], [13.5, 0.7], [15.5, 0.55], [18, 1.0], [21, 0.9], [23, 0.4], [24, 0.1]],
	"riders": {"two": 0.25, "helmet": 0.95, "helmets": ["#d9d9d6", "#1c1d20", "#b3202a", "#1f4f9e", "#6f7377", "#18a59f"]},
	# The share of those outside who wear a hat of palm leaves, if the people have one: whoever sells most of all.
	"hats": 0.0,
	"clothes": ["#e8e6e0", "#2b2f36", "#8a3f3a", "#46617e", "#7b7f73", "#c7a98a", "#3e4a3b", "#a9b6c2"],
	"car": {"pull": 1.7, "brake": 2.3, "pace": 0.95}, "bike": {"pull": 2.2, "brake": 3.0, "pace": 1.0, "gap": 0.7, "headway": 1.2}}

var how := {}
var traffic := Traffic.new()
var around := Around.new()
var parked := Parked.new()
var strollers := Strollers.new()
var fleet := Fleet.new()
var crowd := Crowd.new()
var town
var _camera: Camera3D
var _drawn := true
var _company := {}
var _guests: Array[Dictionary] = []
var _tables: Array[Dictionary] = []
var _cars_at: Array = []
# Where each of them stands, so that a bus comes past.
var _ways := {}
var _cars: Array = []
## Cars that a photograph shows beside a road, as streets/lot_cars.gd takes them for `beside`. Here every car of the town has one owner: fleet.gd draws them, the
## footing stops whoever walks or drives into them, and the traffic knows how much room they leave.
var stood: Array = []
var _clock := 0.0
var _out := 1.0
var _stands: Array = []
var _scooter := -1
var _bikes := 0
var _shown := Vector3.INF
# The player's own car, which nobody may stand in.
var _keep := func(_at: Vector3) -> bool: return false


# What was never put into the scene goes with it.
func _notification(what: int) -> void:
	if what != NOTIFICATION_PREDELETE: return
	for node in [fleet, crowd]:
		if is_instance_valid(node) and not node.get_parent(): node.free()


## False if this town has no lanes. Without a car or a bike nobody drives, without people nobody walks, and nothing else changes.
func setup(on, what: Dictionary) -> bool:
	town = on
	how = DEFAULTS.merged(what.get("how", {}), true)
	_camera = what.get("camera")
	_drawn = DisplayServer.get_name() != "headless"
	var net = town.network()
	if net.lanes.is_empty(): return false
	traffic.setup(net, int(how.seed))
	traffic.ground = town.footing
	traffic.unseen = unseen
	add_child(crowd)
	add_child(fleet)
	var walkers: String = what.get("people", "")
	if walkers and FileAccess.file_exists(walkers.path_join("crowd.json")): crowd.open(walkers)
	if what.get("still"): crowd.stand_in(what.still)
	var cars: Array = what.get("cars", [])
	var bikes: Array = what.get("bikes", [])
	if crowd.people.is_empty(): bikes = []       # nobody to sit on them
	_bikes = bikes.size()
	var models := []
	var two: float = how.bikes if cars else 1.0
	for folder in bikes: models.append({"folder": folder, "as": "motorcycle", "share": two / bikes.size(), "riders": how.riders.merged({"cast": crowd.people.size()})}.merged(how.bike))
	for folder in cars: models.append({"folder": folder, "as": "car", "share": how.shares.get(folder.get_file(), Fleet.Car.sheet_of(folder).get("share", 1.0)) * (1.0 - (two if bikes else 0.0)) / cars.size()}.merged(how.car))
	for row in models: row.paints = Fleet.paints_of(Fleet.Car.sheet_of(row.folder))
	fleet.near = how.whole
	fleet.most = int(how.most)
	fleet.mirror = what.get("mirror")
	if models:
		fleet.drivers = Fleet.people(what.get("drivers", "res://assets/people"))
		var kinds := Fleet.kinds(models)
		around.busy = how.busy
		around.count = int(how.vehicles)
		around.far = how.far
		around.setup(traffic, kinds, int(how.seed))
		fleet.setup(traffic, models)
		if cars:
			parked.clear = what.get("clear", [])
			_cars_at = what.get("cars_at", [])
			_ways.clear()
			_cars = models.filter(func(m): return m.as == "car")
			parked.unseen = unseen
			parked.on_road = how.get("park", "half") == "road"
			parked.room = 0.5
			# Where all wheels stay on the road most streets would lose their cars for a bus that never comes.
			parked.passes = how.get("passes", 0.0 if parked.on_road else 2.5)
			_beside(what.get("stood", []), models, kinds)
			parked.setup(net, town.footing, int(how.seed), how.parked, kinds.filter(func(k): return k.as == "car"))
		# Scooters stand in rows before shops, where the finish found room.
		if bikes: _stands = what.get("stands", [])
	else: around.count = 0
	if crowd.people: _company = what.get("company", {})
	strollers.count = int(how.walkers) if crowd.people else 0
	strollers.far = how.strolls
	strollers.cast = maxi(1, crowd.people.size())
	strollers.tints = how.clothes.map(func(c): return Color(Color(c), 0.35))
	strollers.travel = func(who): return crowd.travel("walk", who) if who < crowd.people.size() else 1.3
	strollers.unseen = unseen
	strollers.blocked = _taken
	strollers.others = func() -> Array: return _guests + fleet.riders
	strollers.setup(what.get("paths", {"lines": []}), town.footing, int(how.seed))
	return true


## Whose work it is. The game must show it.
func credits(links := true) -> String:
	var out := PackedStringArray()
	for line in [fleet.credits(links) if around.count > 0 else "", crowd.credit]:
		if line: out.append(line)
	return "\n".join(out)


## Whether nobody would see something appear there.
func unseen(at: Vector3) -> bool:
	if not _camera or not _camera.is_inside_tree(): return true
	var far := at.distance_to(_camera.global_position)
	return far > 240.0 or (far > 55.0 and not _camera.is_position_in_frustum(at + Vector3.UP))


## Who is on foot in the road, for a car that somebody else moves.
func on_the_road() -> Array: return strollers.on_the_road()


## Everybody moves on. With `drives` false somebody else steps the traffic, as streets/ride.gd does.
func think(dt: float, eye: Vector3, others := [], drives := true) -> void:
	if dt <= 0.0: return
	if around.count > 0: around.step(dt, eye)
	if drives: traffic.step(dt, others + on_the_road())
	_stand(eye, false)
	if strollers.count > 0: strollers.step(dt, eye, traffic)


# What stands is solid for whoever walks or drives into it.
func _stand(eye: Vector3, at_once: bool) -> void:
	var new: bool = parked.follow(eye, at_once) if parked.net else false
	if not new and _shown.distance_to(eye) < 20.0 and not at_once: return
	_shown = eye
	var blocks: Dictionary = town.footing.blocks
	for key in blocks.keys():
		if key is String and key.begins_with("life "): blocks.erase(key)
	fleet.standing.clear()
	_seat(eye)
	for car in parked.cars: _put({"id": "life " + car.id, "model": car.kind.model, "at": car.at, "awake": false}, Vector3(car.kind.width, 1.6, car.kind.length), eye)
	if parked.net: traffic.stand(parked.news(), true)
	for i in stood.size():
		if stood[i].at.origin.distance_to(eye) < Parked.REACH: _put(stood[i].row, stood[i].size, eye)
	for i in _cars_at.size() if _cars else 0:
		var row: Array = _cars_at[i]
		var at := Vector3(row[0], row[1], row[2])
		if at.distance_to(eye) > 170.0 or not parked.stays("before %d" % i, at): continue
		var kind: Dictionary = _pick(absi(hash([i, how.seed])))
		if not _ways.has(i): _ways[i] = Parked.make_way(traffic.net, town.footing, Transform3D(Basis(Vector3.UP, row[3]), Vector3(at.x, 0, at.z)), Vector2(kind.width, kind.length) * 0.5, parked.passes) if parked.passes > 0.0 else Transform3D(Basis(Vector3.UP, row[3]), Vector3(at.x, 0, at.z))
		var flat: Transform3D = _ways[i]
		if not flat.origin.is_finite(): continue
		_put({"id": "life before %d" % i, "model": kind.model, "at": Underfoot.stand(town.footing, flat, kind), "awake": false}, Vector3(kind.width, 1.6, kind.length), eye)
	for i in _stands.size():
		var row: Array = _stands[i]
		var at := Vector3(row[0], row[1], row[2])
		if at.distance_to(eye) > how.stands: continue
		_put({"id": "life scooter %d" % i, "model": i % _bikes, "at": Transform3D(Basis(Vector3.UP, row[3]), at), "awake": false, "lean": 0.14, "empty": true}, Vector3(0.7, 1.2, 1.85), eye)


## What hour it is, for how many sit outside.
func hour(now: float) -> void:
	for i in how.home.size() - 1:
		if now >= how.home[i][0] and now <= how.home[i + 1][0]: parked.full = remap(now, how.home[i][0], how.home[i + 1][0], how.home[i][1], how.home[i + 1][1])
	for i in how.out.size() - 1:
		if now >= how.out[i][0] and now <= how.out[i + 1][0]: _out = remap(now, how.out[i][0], how.out[i + 1][0], how.out[i][1], how.out[i + 1][1])


# Who sits, sells and talks near `eye`. Each always is the same person, so that nobody changes while one looks away.
func _seat(eye: Vector3) -> void:
	_guests.clear()
	_tables.clear()
	var rows: Array = _company.get("people", [])
	for i in rows.size():
		var row: Array = rows[i]
		var at := Vector3(row[1], row[2], row[3])
		var away := at.distance_to(eye)
		var dice := absi(hash(i * 7919))
		if away > how.company or (dice % 997) / 997.0 > _out: continue
		# Neighbours lie beside each other in the list, and nobody sits with his double.
		var who := (i + i / crowd.people.size() * 3) % crowd.people.size()
		var clips: Dictionary = crowd.people[who].clips
		# People made before these poses were sit as they can, or stay away.
		var clip: String = row[0] if clips.has(row[0]) else ("idle" if row[0] in ["talk", "serve"] and clips.has("idle") else "")
		if clip == "": continue
		var tint: Color = strollers.tints[dice / 7 % strollers.tints.size()] if strollers.tints else Color(1, 1, 1, 0)
		_guests.append({"who": who, "at": Transform3D(Basis(Vector3.UP, row[4]), at), "clip": clip, "seconds": maxf(clips[clip].seconds, 0.1) * (0.85 + dice % 31 / 100.0), "begin": dice % 101 / 101.0, "phase": 0.0, "helmet": false, "hat": (dice % 89) / 89.0 < how.hats * (2.0 if row[0] == "serve" else 1.0), "tint": tint, "away": away})
	_guests.sort_custom(func(a, b): return a.away < b.away)
	if _guests.size() > how.guests: _guests.resize(how.guests)
	for i in _company.get("groups", []).size():
		var g: Array = _company.groups[i]
		var at := Vector3(g[0], g[1], g[2])
		# Those on foot go round the whole of it. What stops the player is each table, which the finish puts in.
		if at.distance_to(eye) < 60.0: _tables.append({"at": at, "size": Vector3(g[4] - 0.5, 1.0, g[5] - 0.3), "rotation": g[3]})


# Where a photograph has cars there are these, at every hour, and the rows by the kerb leave their places free.
func _beside(rows: Array, models: Array, kinds: Array) -> void:
	stood.clear()
	for i in rows.size():
		var row: Dictionary = rows[i]
		var model := models.find_custom(func(m): return m.as == "car" and m.folder.get_file() == row.car)
		if model < 0: continue
		var kind: Dictionary = kinds[model]
		var flat := Transform3D(Basis(Vector3.UP, row.yaw), Vector3(row.at[0], 0.0, row.at[1]))
		var at: Transform3D = town.footing.ride(flat, kind.get("axles", kind.length * 0.6), kind.width)
		stood.append({"at": at, "size": Vector3(kind.width, Fleet.Car.sheet_of(models[model].folder).size[2], kind.length), "row": {"id": "life beside %d" % i, "model": model, "at": at, "awake": false, "paint": row.get("paint", "#dfe1e2")}})
		for along in [-0.4, 0.0, 0.4]: parked.clear.append([at.origin + at.basis.z * kind.length * along, 1.1])
	if stood: traffic.stand(stood.map(func(s): return {"pose": s.at, "half": Vector2(s.size.x, s.size.z) * 0.5}))


# One of the cars, by the shares that they have.
func _pick(dice: int) -> Dictionary:
	var total := 0.0
	for k in parked.kinds: total += k.get("share", 1.0)
	var left := dice % 9973 / 9973.0 * total
	for k in parked.kinds:
		left -= k.get("share", 1.0)
		if left <= 0.0: return k
	return parked.kinds[-1]


func _put(row: Dictionary, size: Vector3, eye: Vector3) -> void:
	if _keep.call(row.at.origin): return
	fleet.standing.append(row)
	if row.at.origin.distance_to(eye) < 95.0: town.footing.blocks[row.id] = {"at": row.at.origin + Vector3.UP * size.y * 0.5, "size": size, "rotation": row.at.basis.get_euler().y}


func _taken(at: Vector3) -> bool:
	if town.footing.taken(at, 0.35): return true
	for b in _tables:
		if town.footing.holds(b, at, 0.35): return true
	return false


## Somewhere nothing may stand, such as where the player's own car is: a function of a point.
func keep_free(where: Callable) -> void:
	_keep = where


func show_at(dt: float, camera: Camera3D, now := {}) -> void:
	if not _drawn: return
	if around.count > 0: fleet.show_at(dt, camera, now)
	if not crowd.people: return
	_clock += dt
	for one in _guests: one.phase = one.begin + _clock / one.seconds
	if how.hats > 0.0:
		for one in strollers.people: one.hat = absi(hash(one.id)) % 89 / 89.0 < how.hats
	crowd.show_people(camera.global_position, strollers.people + fleet.riders + _guests)


## For a picture, after fill(): whole cars where a player sees them. See fleet.gd's complete().
func complete(camera: Camera3D, now := {}) -> void:
	if _drawn and around.count > 0: fleet.complete(camera, now)


## Everybody near, at once, spread out as they would be after a while. For a first picture, behind a curtain.
func fill(eye: Vector3, settle := 12.0) -> void:
	if around.count > 0: around.fill(eye)
	_stand(eye, true)
	if strollers.count > 0: strollers.fill(eye)
	if _drawn and around.count > 0: fleet.prepare()
	for i in int(settle * 20.0):
		traffic.step(1.0 / 20, on_the_road())
		if strollers.count > 0: strollers.step(1.0 / 20, eye, traffic)
