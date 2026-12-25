extends Node3D
## Cars that stand in a car park or beside a road: whole ones near the eye, light copies beyond, and all of them solid.
##
##   standing.setup(lot.parked(7, 0.4, kinds), kinds, {"plates": pictures, "plate_size": Vector2(0.3, 0.15)})
##   standing.sync(eye)                                  # every drawn frame
##   if standing.blocked(at, 0.25, before): ...          # a circle, for walkers and cars
##
## Beside a road, each at a place of its own, such as tools/measuring/along.py reads off a photograph:
##
##   standing.beside(rows, "res://assets/cars", town.footing)        # rows: {"at": [x, z], "yaw", "car": "model_y", "paint": "#dfe1e2"}
##
## `setup` is `place`, after which they are solid, and `draw`: a game that knows its road before it shows one calls them apart. Hundreds along a road are no more
## work than the few that are near: give `reach`, and those further off are not drawn.
##
## `kinds` are the models that lot.parked chose among: {"folder": of the car, "paint": Color or name, "share": how common}. A folder needs body and far copy.

const Underfoot := preload("../underfoot.gd")
const Car := preload("../vehicles/car.gd")
const Distant := preload("../vehicles/distant.gd")

const SOLID := "parked beside the road "
# How one is drawn, HULL more with the shadow of its hull.
enum {NOWHERE, WHOLE, NEAR, MID, FAR, HULL = 10}

## Up close a light copy looks crumpled. Whole cars have up to 600 000 triangles and cost some tenths of a millisecond each on an M2 Mac mini, so this many are whole at once, and none
## further off than `near`. Whoever drives by does not see the difference beyond a few metres: make it less then.
var near := 26.0
var whole := 10
## How far off they are drawn at all, and from where on without their numbers.
var reach := INF
var plain := 90.0
## {"body": the middle of what it takes up, "half": of that, across and along, "at": the middle of its axles, "folder", "paint", "plate", "plate_size", "sheet"}
var cars: Array = []
var distant: Distant
var shown := {}
var _drawn: Array = [null]
var _mid := {}
# How each was last put out. Those that stay as they are are not written again.
var _form := []
# From where the light copies were last put out, and who stands in which square of the ground.
var _seen := Vector3.INF
var _squares := {}
const SQUARE := 16.0
var _plates := {}
# One of each model, so that nobody waits when the next one comes near.
var _kept := []
# The ground that knows them as blocks, and under which names.
var _footing
var _solid := []


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE: _lift()


# Whoever is not there any more stops nobody. Others may have cars on the same ground.
func _lift() -> void:
	if is_instance_valid(_footing):
		for name in _solid: _footing.blocks.erase(name)
	_solid.clear()
	_footing = null


func setup(rows: Array, kinds: Array, plates := {}) -> void:
	place(rows, kinds, plates)
	draw()


## Who stands where, without a picture. Nobody gets through them from now on.
func place(rows: Array, kinds: Array, plates := {}) -> void:
	_lift()
	for child in get_children(): child.queue_free()
	distant = null
	cars.clear()
	_squares.clear()
	shown.clear()
	_mid.clear()
	_form.clear()
	_kept.clear()
	_plates = plates
	for i in rows.size():
		var row: Dictionary = rows[i]
		var kind: Dictionary = kinds[row.model]
		if Car.Folder.wrong(kind.folder) != "" or not FileAccess.file_exists(Car.Folder.files(kind.folder, "far.glb.bin")[0]):
			push_error("No light copy of " + kind.folder)
			continue
		var sheet: Dictionary = Car.sheet_of(kind.folder)
		var ends := Car.ends(sheet)
		cars.append({
			"body": row.at, "half": Vector2(sheet.size[1], ends.x + ends.y) * 0.5, "at": row.at.translated_local(Vector3(0, 0, (ends.x - ends.y) * 0.5)), "folder": kind.folder, "paint": kind.paint, "sheet": sheet,
			"stall": int(row.get("stall", i)),
		})
		var last: Dictionary = cars[-1]
		var wide: float = last.half.length()
		var low := _square(last.body.origin - Vector3.ONE * wide)
		var high := _square(last.body.origin + Vector3.ONE * wide)
		for x in range(low.x, high.x + 1):
			for z in range(low.y, high.y + 1):
				var here := Vector2i(x, z)
				if not _squares.has(here): _squares[here] = []
				_squares[here].append(last)


static func _square(at: Vector3) -> Vector2i:
	return Vector2i(floori(at.x / SQUARE), floori(at.z / SQUARE))


## The picture of those that `place` put there. `plates`, if they came later than the places.
func draw(plates := _plates) -> void:
	for child in get_children(): child.queue_free()
	shown.clear()
	_mid.clear()
	_form = cars.map(func(_car): return -1)
	_drawn = [null]
	distant = Distant.new()
	add_child(distant)
	var pictures: Array = plates.get("plates", [])
	distant.plates(pictures)
	for car in cars:
		distant.add(car.folder)
		car.plate = pictures[(car.stall * 7 + 3) % pictures.size()] if pictures else null
		car.plate_size = plates.get("plate_size", Vector2(0.3, 0.15))
	_kept = folders().map(Car.kept)
	# They stay where they are, so they need not be drawn while nobody looks this way.
	if cars.is_empty(): return
	var room := AABB(cars[0].body.origin, Vector3.ZERO)
	for car in cars: room = room.expand(car.body.origin)
	for node in distant.get_children(): node.custom_aabb = room.grow(4.0)


## Cars at places of their own on the ground of `footing`, which knows them from then on as blocks: they stop whoever walks, whoever drives and whoever
## looks for room to park. `shelf` is the folder that the cars lie in. One that is not there is left out. Traffic has to be told: give `bodies()` to ride.gd as `parked`, or to `traffic.stand()`.
func beside(rows: Array, shelf: String, footing, plates := {}) -> void:
	var stand := []
	var kinds := []
	for i in rows.size():
		var row: Dictionary = rows[i]
		var folder: String = shelf.path_join(row.car)
		if not FileAccess.file_exists(folder.path_join("sheet.json")): continue
		var sheet: Dictionary = Car.sheet_of(folder)
		var size: Array = sheet.size
		var flat := Transform3D(Basis(Vector3.UP, row.yaw), Vector3(row.at[0], 0.0, row.at[1]))
		stand.append({"at": Underfoot.ride(footing, flat, Car.axles(sheet), size[1] * 0.84), "model": kinds.size(), "stall": i})
		kinds.append({"folder": folder, "paint": row.get("paint", "#dfe1e2")})
	setup(stand, kinds, plates)
	_footing = footing
	for i in cars.size():
		var car: Dictionary = cars[i]
		_solid.append(SOLID + "%d.%d" % [get_instance_id(), i])
		footing.blocks[_solid[-1]] = {"at": car.body.origin + Vector3.UP * car.sheet.size[2] * 0.5, "size": Vector3(car.half.x * 2.0, car.sheet.size[2], car.half.y * 2.0), "rotation": car.body.basis.get_euler().y}


## What traffic.gd's stand() wants to know of them.
func bodies() -> Array:
	return cars.map(func(car): return {"pose": car.body, "half": car.half})


## The folder of each model that stands here, for Fleet.thanks().
func folders() -> Array:
	var out := {}
	for car in cars: out[car.folder] = true
	return out.keys()


## `eye` in this node's own frame, as everything here. Whole cars come one at a time, so that no frame waits for many.
func sync(eye: Vector3) -> void:
	if distant == null: return
	var close := []
	var by := minf(near, reach)
	for i in cars.size():
		var away: float = cars[i].body.origin.distance_to(eye)
		# Those a few steps away are their richer copy, where there is one.
		if away < near * (1.8 if _mid.has(i) else 1.6): _mid[i] = true
		else: _mid.erase(i)
		if away > minf(by * 1.2, reach): continue
		# One that is whole stays so a little longer, or it would flicker at the edge.
		if away < by * (1.2 if shown.has(i) else 1.0): close.append([away * (0.85 if shown.has(i) else 1.0), i])
	close.sort()
	close = close.slice(0, whole).map(func(row): return row[1])
	for i in shown.keys():
		if i in close: continue
		shown[i].queue_free()
		shown.erase(i)
	for i in close:
		if shown.has(i): continue
		shown[i] = _bring(cars[i])
		break
	var now := [shown.keys(), _mid.keys()]
	# What is far off changes little on the way.
	if now == _drawn and _seen.distance_to(eye) < 12.0: return
	_drawn = now
	_seen = eye
	distant.begin()
	for i in cars.size():
		var away: float = cars[i].body.origin.distance_to(eye)
		var form := WHOLE if shown.has(i) else NOWHERE if away > reach else FAR if away > plain else MID if _mid.has(i) else NEAR
		# Past some steps nobody can tell the shadow of its hull from its own.
		if form in [NEAR, MID] and away > 45.0: form += HULL
		if form == _form[i]: continue
		_form[i] = form
		if form == NOWHERE: distant.let(i)
		else:
			distant.hold(cars[i].folder, i)
			_put(cars[i], form)
			distant.done()
	distant.finish()


func _put(row: Dictionary, form: int) -> void:
	# The shadow of a whole one is that of its copy, which has a tenth of the triangles or fewer.
	if form == WHOLE:
		distant.throw(row.folder, row.at)
		return
	if form == FAR:
		distant.put(row.folder, row.at, Color(row.paint), 0, Distant.PLAIN)
		return
	distant.put(row.folder, row.at, Color(row.paint), 0, {}, true, form >= HULL, form % HULL == MID)
	if row.plate == null: return
	for plate in row.sheet.get("plates", []):
		var there := Transform3D(Basis.from_euler(Vector3(plate.get("tilt", 0.0), PI if plate.get("front", false) else 0.0, 0)), Vector3(plate.center[0], plate.center[1], plate.center[2]))
		distant.sign_(row.at * there.translated_local(Vector3(0, 0, 0.012)), row.plate_size, row.plate)


## Whether a circle of `r` runs into one of them. Who is too near already may go away, but nobody comes nearer: `before` is where it was.
func blocked(at: Vector3, r: float, before := Vector3.INF) -> bool:
	var low := _square(at - Vector3.ONE * r)
	var high := _square(at + Vector3.ONE * r)
	for x in range(low.x, high.x + 1):
		for z in range(low.y, high.y + 1):
			for car in _squares.get(Vector2i(x, z), []):
				if hits(car.body, car.half, at, r, before): return true
	return false


## The same for any box: `box` its middle, `half_of` its half across and along.
static func hits(box: Transform3D, half_of: Vector2, at: Vector3, r: float, before := Vector3.INF) -> bool:
	if Vector2(box.origin.x - at.x, box.origin.z - at.z).length() > half_of.length() + r: return false
	var room := _room(box, half_of, at)
	if room >= r: return false
	if not before.is_finite(): return true
	var had := _room(box, half_of, before)
	# Along its side is no nearer, though the numbers may differ in the fifth place.
	return had >= r or room < had - 0.0002


## Metres between a point and a box, less than nothing inside.
static func _room(box: Transform3D, half_of: Vector2, at: Vector3) -> float:
	var q := box.affine_inverse() * at
	var off := Vector2(absf(q.x), absf(q.z)) - half_of
	return off.max(Vector2.ZERO).length() + minf(maxf(off.x, off.y), 0.0)


func _bring(row: Dictionary) -> Car:
	var car := Car.new()
	add_child(car)
	var how := {"pigment": row.paint, "throws": false, "probe": false}
	if row.plate != null: how.merge({"plate": row.plate, "plate_size": row.plate_size})
	car.open(row.folder, how)
	Car.Surroundings.adopt(car, Car.Surroundings.LAYER | Car.Surroundings.OTHERS)
	car.shadows(false)
	car.transform = row.at
	car.put(0.0)
	return car
