extends Node3D
## Draws the vehicles of traffic.gd as whole cars from their folders (vehicles/car.gd): wheels that roll and steer, brake lamps, indicators
## and headlamps at night.
##
##   var models := [{"folder": "res://assets/cars/model_y", "paints": ["#dfe1e2", "#1b1c1e"], "share": 2.0}]
##   traffic.fill(30, Fleet.kinds(models))
##   add_child(fleet)
##   fleet.setup(traffic, models)
##   func _process(dt):
##       fleet.show_at(dt, camera, {"daylight": rig.day, "rain": rain})
##
## A vehicle whose kind has no `model`, such as a tram, is not drawn here. `plate` in a model is the picture on its number plates,
## and `plates` are several, of which each car gets one: see `plates()`. `shows` are the signs of a bus, as in car.gd.
##
## In a street with more than some thirty of them set `near` before setup: past it, all cars of a folder with a far.glb.bin are one draw.
##
## More that a model may say: `paints` with {pigment, metal, flake, also} instead of colours, `size` [long, wide, high] for one whose shape is
## borrowed from another car, and for a folder whose sheet has a `rider`, `riders` {cast, two, helmet, helmets}: how many characters
## people/crowd.gd has, the share with somebody behind, with a helmet, and the helmets' colours, and `clips`, the names of its poses if one of
## them was made for a scooter: ride-ID and pillion-ID, with ID from the sheet. Give `riders` to the crowd each frame.

const Car := preload("../vehicles/car.gd")
const Distant := preload("../vehicles/distant.gd")
const Lights := preload("../vehicles/lights.gd")
const Threads := preload("../threads.gd")
const Traffic := preload("traffic.gd")
const NOT_KIND := ["folder", "paints", "plate", "plates", "plate_size", "front", "fronts", "front_size", "size", "riders", "shows"]
# Where the hips are in the pose of people/crowd.gd.
const HIP := Vector3(0, 0.90, 0.17)
const HIP_BEHIND := Vector3(0, 0.95, 0.62)
# How far to the left people turn the bar of a scooter that they leave.
const LEFT := 0.5

## For a car whose sheet names no `paints` of its own.
const ORDINARY := ["#dfe1e2", "#1b1c1e", "#6d7174", "#20304a", "#7a1418"]

## Metres within which cars are drawn, and within which they throw shadows.
var reach := 260.0
var shade := 90.0
## The same for light copies, which cost a thirtieth. From above or through a long lens one sees at 120 m that a car without a shadow floats.
var far_shade := 400.0
## Metres past which it is the shadow of a plain hull.
var plain_shade := 45.0
## Metres to which a vehicle that is not whole is its richer copy, mid.glb.bin, if its folder has one. It goes a little farther out before it changes, so that none flickers.
var mid_reach := 40.0
var _mid := {}
## A whole vehicle throws the shadow of its light copy, if its folder has one and `near` is set: a whole scooter has some 80,000 triangles and its copy 2,500, and
## each is drawn again for every shadow map that it reaches into. False: its own, to compare. A car that somebody drives is not in here and throws its own.
var light_shadows := true
## What paint near the eye mirrors, vehicles/surroundings.gd with share(): one for the whole town. Without one it mirrors the sky alone, as if all stood in an open field.
var mirror: ReflectionProbe
## Metres past which a car is one of many in a single draw, if its folder has a far copy. Whole ones go back a little farther out, so
## that none flickers. INF, and all are whole, as far as `reach`.
var near := INF
## Whole cars at once where `near` is set: those that are largest in the picture. Behind the eye a light copy does.
var most := 8
## Cameras besides the player's whose pictures he sees, such as those of the mirrors in his car: mirrors.gd's eyes().
var eyes := []
## How rough the clear coat of light copies is, see vehicles/distant.gd. Set it before setup() or dress().
var coat_rough := 0.35
## How many frames lie between one car that is made whole and the next. Until its turn comes, its copy stands there.
var pause := 5
# Seconds for which one that has gone out of sight still counts as seen, and when each was last.
const LINGER := 1.0
var _seen := {}
var _rests := 0
## Whole ones that are still to come: their bodies are being read, or their turn has not come. A picture waits until there are none, or it shows what a player sees for a moment only.
var waits := 0
## Metres past which far ones are not drawn, and past which they have no number.
var far_reach := 900.0
var sign_reach := 60.0
## Rows as for show_rows() that show_at() draws besides the traffic, such as cars at the kerb. Whoever stands without a driver, `awake` false, is written once and looked at again only when the
## eye has come near enough to change something. So give a new row for one that has moved.
var standing := []
## After show_at() or show_rows(): whoever sits on two wheels, as people/crowd.gd wants them.
var riders := []
## Folders of people, one of whom sits at the wheel of each car: see `people()`. Set it before `setup` or `dress`. Empty for dark glass.
var drivers := []
## -1 where people drive on the left and sit on the right. `setup` asks the traffic.
var kerb := 1
var cars := {}
## Draws those past `near`. Only there if that is set.
var distant: Distant
var _traffic: Traffic
var _models: Array
var _was := {}
# Cars whose own row says how they are painted.
var _painted := {}
# The colours of light copies: [paint, also].
var _worn := {}
var _bend := {}
var _model_of := {}
var _plate_of := {}
var _yaw := {}
var _lean := {}
var _crew := {}
var _known := {}
# Those that stand, by id: { row, form }, in the order of `standing` as it was, how far the eye must have gone before each is looked at again, and those near enough to be treated like the traffic.
var _stood := {}
var _order := []
var _due := PackedFloat64Array()
var _close := {}
var _gone := 0.0
var _eye := Vector3.INF
var _rules := []
# What does not change about each model: sheet, size, how far its middle lies off.
var _sorts := []
const CLOSE := -1
const AWAY := -2
var _clock := 0.0
var _beat := 0.0
# By folder: sheets, bodies that are read, and those that another thread reads now.
var _sheets := {}
var _ready := {}
var _tasks := {}
var _shelf := Shelf.new()
# Folders whose richer light copy is not there yet: nothing, or the task that makes it.
var _richer := {}


# Where the other thread puts what it has made.
class Shelf extends RefCounted:
	var _lock := Mutex.new()
	var _there := {}
	func put(name: String, what: PackedScene) -> void:
		_lock.lock()
		_there[name] = what
		_lock.unlock()
	func take(name: String) -> PackedScene:
		_lock.lock()
		var out: PackedScene = _there.get(name)
		_there.erase(name)
		_lock.unlock()
		return out


func _exit_tree() -> void:
	_drop_richer()
	for folder in _tasks:
		Threads.finish(_tasks[folder])
		_shelf.take(folder)
	_tasks.clear()


## Everybody who lies in this folder, or in the collections in it, ready to drive.
static func people(shelf: String) -> Array:
	if FileAccess.file_exists(shelf.path_join("person.glb.bin")): return [shelf]
	var out := []
	if DirAccess.dir_exists_absolute(shelf):
		for name in DirAccess.get_directories_at(shelf): out += people(shelf.path_join(name))
	return out


## What traffic.fill wants: one kind for each model, as long and wide as its sheet says. `share`, `pace` and so on may be added.
static func kinds(models: Array) -> Array:
	var out := []
	for i in models.size():
		var row: Dictionary = models[i]
		var sheet: Dictionary = Car.sheet_of(row.folder)
		var size: Array = row.get("size", sheet.get("size", [4.5, 1.85, 1.5]))
		var kind := {"model": i, "length": size[0], "width": size[1], "axles": row.axles if row.has("axles") else Car.axles(sheet) * size[0] / sheet.size[0]}
		# A scooter that stands half over a kerb has both wheels on one side of it.
		kind.two_wheels = sheet.get("parts", {}).values().all(func(p): return p.get("role") != "wheel" or absf(p.pivot[0]) < 0.05) if sheet.get("parts") else false
		for key in row:
			if key not in NOT_KIND: kind[key] = row[key]
		out.append(kind)
	return out


## The car of this folder and every other one that lies beside it, each as often and in the colours that its sheet says. A place that is
## given another car then has it in its traffic.
static func beside(own: String) -> Array:
	var out := [{"folder": own}]
	var shelf := own.get_base_dir()
	for name in DirAccess.get_directories_at(shelf):
		var folder := shelf.path_join(name)
		if folder == own or not FileAccess.file_exists(folder.path_join("sheet.json")): continue
		# One that builds on a car which this place has not got.
		var wrong := Car.Folder.wrong(folder)
		if wrong == "": out.append({"folder": folder})
		else: push_warning(wrong)
	for row in out:
		var sheet: Dictionary = Car.sheet_of(row.folder)
		row.paints = paints_of(sheet)
		row.share = sheet.get("share", 1.0)
	# A share of 0 is what only its place can send out, such as a bus on its round.
	return out.filter(func(row): return row.share > 0.0 or row.folder == own)


static func paints_of(sheet: Dictionary) -> Array:
	var all = sheet.get("paints", ORDINARY)
	return all.values() if all is Dictionary else all


## What the licences of these cars ask a game to show, a line for each. Empty if none asks. Without `links` where there is little room: then
## the addresses must stand in a file that comes with the game, such as the CREDITS.md of each car, and the game says where.
func credits(links := true) -> String:
	return thanks(folders(), links)


## The folder of each of its models.
func folders() -> Array:
	return _models.map(func(row): return row.folder)


## The same for any car folders, such as those of parked cars.
static func thanks(folders: Array, links := true) -> String:
	var address := RegEx.create_from_string(", [^ ,/]+/[^ ,]+| \\([^ )/]+/[^ )]+\\)")
	var out := PackedStringArray()
	for folder in folders:
		var line: String = Car.sheet_of(folder).get("credit", "")
		if not links: line = address.sub(line, "", true)
		if line != "" and line not in out: out.append(line)
	return "\n".join(out)


## What tools/vehicles/plates.py made, to be merged into a model: the number plates of this country, all different. Where the front one is
## of another shape, both show the same number.
static func plates(folder: String) -> Dictionary:
	var about: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("plates.json")))
	var out := {"plates": _cut(folder.path_join("plates.png.bin"), about), "plate_size": Vector2(about.size[0], about.size[1])}
	if about.has("front"): out.merge({"fronts": _cut(folder.path_join("front.png.bin"), about), "front_size": Vector2(about.front[0], about.front[1])})
	return out


static func _cut(path: String, about: Dictionary) -> Array:
	var sheet := Image.new()
	sheet.load_png_from_buffer(FileAccess.get_file_as_bytes(path))
	sheet.convert(Image.FORMAT_RGB8)
	var high := sheet.get_height() / int(about.count)
	var out := []
	for i in int(about.count):
		out.append(sheet.get_region(Rect2i(0, i * high, sheet.get_width(), high)))
	return out


func setup(traffic: Traffic, models: Array) -> void:
	kerb = -1 if traffic.net.side == "left" else 1
	dress(models)
	_traffic = traffic
	_clock = traffic.clock
	if not traffic.vehicles.is_empty() and not traffic.vehicles.any(func(v): return v.kind.has("model")):
		push_warning("No vehicle has a model, so none is drawn. Fill the traffic with Fleet.kinds(models)")
	# All at once behind the first picture, and one a frame later on.
	for v in traffic.vehicles:
		if v.kind.has("model") and not _has_far(v.kind.model): _car(v.id, v.kind.model)


## Without traffic.gd: a game that moves its cars by its own rules gives the models here, and rows to `show_rows`. The cars of `rows`, if
## any, are made at once, behind the first picture.
func dress(models: Array, rows := []) -> void:
	for id in cars: cars[id].queue_free()
	_drop_richer()
	for id in _stood: distant.let(id)
	for kept in [cars, _was, _bend, _model_of, _plate_of, _yaw, _lean, _crew, _known, _sheets, _stood, _order, _close, _sorts, _worn]: kept.clear()
	_due.clear()
	_models = models
	if near < INF and not distant:
		distant = Distant.new()
		distant.coat_rough = coat_rough
		add_child(distant)
	var signs := []
	for model in models:
		_sheets[model.folder] = Car.sheet_of(model.folder)
		if distant and distant.add(model.folder, true) and Distant.richer(model.folder): _richer[model.folder] = null
		for key in ["plates", "fronts"]:
			for one in model.get(key, []):
				if one not in signs: signs.append(one)
		for one in model.get("shows", {}).values():
			if one not in signs: signs.append(one)
	if distant: distant.plates(signs)
	for one in drivers: Car.Seated.know(one)
	for model in models:
		var sheet: Dictionary = _sheets[model.folder]
		var size := _scale(model)
		var ends := Car.ends(sheet) if sheet.has("size") else Vector2.ZERO
		_sorts.append({"sheet": sheet, "size": size, "off": Vector3(0, 0, (ends.x - ends.y) * 0.5 * size.z), "far": distant != null and distant.models.has(model.folder), "rider": sheet.has("rider"), "day": sheet.get("lights", {}).get("day", true)})
	for row in rows:
		if not _has_far(row.model): _car(row.id, row.model)


# Whether that model is one of many in a single draw where it is far.
func _has_far(model: int) -> bool: return distant != null and distant.models.has(_models[model].folder)


## Waits until the bodies of all models are read, for a picture. Otherwise that happens one by one on another thread, and nothing waits.
func prepare() -> void:
	while distant and _bring_richer(true): pass
	if distant: distant._wait()
	while distant and _read_on():
		for folder in _tasks:
			Threads.finish(_tasks[folder])
			_ready[folder] = _shelf.take(folder)
		_tasks.clear()


# One of the richer light copies after the other, on another thread: ten milliseconds each, at the start of a game. Until then the light one stands there. False if there are no more. `now` waits for it.
func _bring_richer(now := false) -> bool:
	for folder: String in _richer.keys():
		if _richer[folder] == null:
			var made: Array[ArrayMesh] = [null]
			var path := Distant.richer(folder)
			var sheet: Dictionary = Car.sheet_of(folder)
			var slots: Array = distant.models[folder].slots
			_richer[folder] = [Threads.loading(func() -> void: made[0] = Distant.whole(PackedStringArray([path]), sheet, slots)), made]
			if not now: return true
		if not now and not WorkerThreadPool.is_task_completed(_richer[folder][0]): return true
		Threads.finish(_richer[folder][0])
		distant.give(folder, _richer[folder][1][0])
		_richer.erase(folder)
		# Those that stand are looked at again.
		for one in _stood.values():
			if _models[one.row.model].folder == folder and one.form != CLOSE: one.form = AWAY
		_due.fill(0.0)
		return true
	return false


func _drop_richer() -> void:
	for folder in _richer:
		if _richer[folder]: Threads.finish(_richer[folder][0])
	_richer.clear()


# True while there is something to read.
func _read_on() -> bool:
	if _bring_richer(): return true
	for folder in _tasks.keys():
		if not WorkerThreadPool.is_task_completed(_tasks[folder]): return true
		Threads.finish(_tasks[folder])
		_ready[folder] = _shelf.take(folder)
		_tasks.erase(folder)
	for model in _models:
		var folder: String = model.folder
		if _ready.has(folder) or not distant.models.has(folder) or not FileAccess.file_exists(Car.Folder.files(folder, "body.glb.bin")[0]): continue
		_ready[folder] = null
		# Putting together what was read took 3 to 18 ms in the frame that got it.
		var shelf := _shelf
		_tasks[folder] = Threads.loading(func():
			Car.fetch(folder)
			shelf.put(folder, Car.kept(folder)))
		return true
	return false


func _drop(id) -> void:
	_free_car(id)
	for kept in [_plate_of, _yaw, _lean, _crew, _known, _painted, _mid, _worn]: kept.erase(id)


func _free_car(id) -> void:
	if cars.has(id): cars[id].queue_free()
	for kept in [cars, _was, _bend, _model_of]: kept.erase(id)


## Its own number, and no other's for as long as there are enough. The same cars get the same ones again.
func _plate(id, plates: Array) -> Variant:
	if _plate_of.has(id) and _plate_of[id] in plates: return _plate_of[id]
	_plate_of.erase(id)
	var first := posmod(id if id is int else hash(id), plates.size())
	var worn := {}
	for one in _plate_of.values(): worn[one] = true
	var chosen = plates[first]
	for i in plates.size():
		var one = plates[(first + i) % plates.size()]
		if not worn.has(one):
			chosen = one
			break
	_plate_of[id] = chosen
	return chosen


# The same number has the same colour every time.
func _paint(id, row: Dictionary) -> Dictionary:
	if _painted.has(id): return _painted[id] if _painted[id] is Dictionary else {"pigment": _painted[id]}
	if not row.get("paints"): return {"pigment": _sheets[row.folder].finishes.get("paint", {}).get("pigment", "#c9cacb")}
	var one = row.paints[hash(id) % row.paints.size()]
	return one if one is Dictionary else {"pigment": one}


# How much a shape is stretched that stands for another car.
func _scale(row: Dictionary) -> Vector3:
	if not row.has("size"): return Vector3.ONE
	var own: Array = _sheets[row.folder].size
	return Vector3(row.size[1] / own[1], row.size[2] / own[2], row.size[0] / own[0])


func _car(id, model: int) -> Car:
	if cars.has(id):
		if _model_of[id] == model: return cars[id]
		_drop(id)
	var row: Dictionary = _models[model]
	var with := {"throws": false, "kerb": kerb, "plate": row.get("plate"), "plate_size": row.get("plate_size"), "paint": _paint(id, row)}
	if row.get("plates"):
		var own = _plate(id, row.plates)
		with.plate = own
		if row.get("fronts"): with.merge({"front": row.fronts[row.plates.find(own)], "front_size": row.front_size})
	if row.has("shows"): with.shows = row.shows
	if row.has("driver"): with.driver = row.driver
	elif drivers: with.driver = drivers[hash([id, "who"]) % drivers.size()]
	var car := Car.new()
	add_child(car)
	car.open(row.folder, with)
	Car.Surroundings.adopt(car, Car.Surroundings.LAYER | Car.Surroundings.OTHERS)
	cars[id] = car
	_model_of[id] = model
	_known[id] = true
	return car


## Every drawn frame, after the traffic has moved. `now` as in car.gd: `daylight`, `rain`, `lamps`.
func show_at(dt: float, camera: Camera3D, now := {}) -> void:
	# Pictures and steps of the traffic need not come at the same rate. Wheels and springs go with the steps.
	var step := maxf(0.0, _traffic.clock - _clock)
	_clock = _traffic.clock
	var eye := camera.global_position
	if distant: _traffic.eye = eye
	var rows := []
	# Without number and sign, so nothing but place and lamps is of interest.
	var light := []
	var light_from := maxf(sign_reach * 2.0, near * 1.25)
	for v in _traffic.vehicles:
		if not v.kind.has("model"): continue
		# A whole one waits out of sight, for it takes long to make.
		if v.away and _sorts[v.kind.model].far: continue
		var at := Transform3D() if v.away else _traffic.pose(v)
		if _sorts[v.kind.model].far:
			var away := at.origin.distance_to(eye)
			if away > light_from:
				light.append([v, at, away])
				continue
		var row := {"id": v.id, "model": v.kind.model, "away": v.away, "at": at, "v": v.v, "turn": v.blink, "slowing": v.brake}
		if v.has("doors"): row.doors = v.doors
		rows.append(row)
	if distant: _stand(rows, camera.global_position, now)
	else: rows.append_array(standing)
	_show(rows, step, dt, camera, now, light)


## For a picture: every body is read and everybody who should be whole is, before it returns. In play their copies stand there until their turn comes.
func complete(camera: Camera3D, now := {}) -> void:
	prepare()
	# Nobody has been looked at from here before.
	_seen.clear()
	for i in most * 2 + 2:
		_rests = 0
		show_at(0.0, camera, now)
		if waits == 0: return


## After a saved game was read: every car stands where it is put next, and drives on from there. A jump that is too far to drive is told by
## itself, a short one is not.
func settle() -> void:
	_was.clear()
	_bend.clear()


## The whole world moves by that much, with all cars in it.
func carry_over(by: Vector3) -> void:
	for id in cars: cars[id].position += by
	for id in _was: _was[id].origin += by


## One row for each car: `id`, `model` (which of the models), `at` (on the ground under the middle of its length, as traffic keeps room
## for it), `v` in m/s,
## `turn` -1 left, 1 right or 2 both. `away` hides it, and `slowing` lights its brake lamps if the car should not tell by itself.
## `step` is how many seconds the cars have moved on since the last call. One that is farther on than it can have driven was put there. After
## reading a saved game call `settle()`. A car without a row goes away.
func show_rows(rows: Array, step: float, dt: float, camera: Camera3D, now := {}) -> void:
	# These are all there are.
	if _stood:
		for id in _stood:
			distant.let(id)
			if not _known.has(id): _drop(id)
		for kept in [_stood, _order, _close]: kept.clear()
		_due.clear()
	_show(rows, step, dt, camera, now)


func _show(rows: Array, step: float, dt: float, camera: Camera3D, now: Dictionary, light := []) -> void:
	var there := {}
	var made := false
	var eye := camera.global_position
	for row in rows:
		there[row.id] = true
		if row.has("paint") and not is_same(_painted.get(row.id), row.paint):
			_painted[row.id] = row.paint
			_worn.erase(row.id)
	for one in light: there[one[0].id] = true
	# First those that leave: whoever comes may want their number.
	for id in _known.keys():
		if there.has(id): continue
		if _stood.has(id):
			# It stands on, without us.
			_free_car(id)
			_known.erase(id)
		else: _drop(id)
	var whole := {}
	if distant:
		_read_on()
		_rests = maxi(_rests - 1, 0)
		waits = int(not _tasks.is_empty()) + int(not _richer.is_empty())
		whole = _chosen(rows, camera)
		distant.begin()
	_beat += dt
	riders.clear()
	var dark: bool = now.get("daylight", 1.0) < 0.95 and now.get("lamps", 0) != 2
	for one in light: _put_light(one[0], one[1], one[2], dark)
	for row in rows:
		var id = row.id
		var sort: Dictionary = _sorts[row.model]
		var far: bool = sort.far
		var away: float = row.at.origin.distance_to(eye)
		if row.get("away", false) or away > (far_reach if far else reach):
			if far: _free_car(id)
			elif cars.has(id): cars[id].visible = false
			_was.erase(id)
			_bend.erase(id)
			continue
		_known[id] = true
		var model: Dictionary = _models[row.model]
		var sheet: Dictionary = sort.sheet
		var size: Vector3 = sort.size
		var at: Transform3D = row.at.translated_local(sort.off)
		if sort.rider:
			at.basis = at.basis * Basis(Vector3.BACK, _leans(row, step, sheet))
			if away < far_reach * 0.25 and not row.get("empty", false): _mount(row.id, model, sheet, at)
		if far and not whole.has(id):
			_free_car(id)
			_put_far(row, model, sheet, at, size, away, now)
			continue
		if _model_of.get(id, -1) != row.model:
			# Only whoever has a copy that stands there meanwhile can wait for the others.
			if made or far and _rests > 0:
				waits += 1
				if cars.has(id): cars[id].visible = false
				if far: _put_far(row, model, sheet, at, size, away, now)
				continue
			made = true
			_rests = pause
		var car := _car(id, row.model)
		var speed: float = row.get("v", 0.0)
		var drove: bool = _was.has(id) and at.origin.distance_to(_was[id].origin) < (absf(speed) + 15.0) * step + 0.3
		if drove and step > 0.0:
			var from: Transform3D = _was[id]
			var went := (at.origin - from.origin).dot(-at.basis.z)
			speed = went / step
			# Wheels stand as the bend asks that it has just driven.
			if absf(went) > 0.002:
				var turned := angle_difference(from.basis.get_euler().y, at.basis.get_euler().y)
				_bend[id] = lerpf(_bend.get(id, 0.0), clampf(atan(turned * car.axle / went), -0.6, 0.6), 1.0 - exp(-8.0 * step))
		_was[id] = at
		car.visible = true
		if mirror: mirror.offer(at.origin + at.basis.y * (sheet.get("size", [0, 0, 1.6])[2] + 0.15))
		car.transform = at.scaled_local(size) if size != Vector3.ONE else at
		if not drove:
			_bend.erase(id)
			car.put(speed)
		if row.get("empty", false) and sheet.has("rider"):
			car.stand = 1.0
			car.move(step, speed, row.get("steer", LEFT), now.get("rain", 0.0))
		else:
			car.stand = 0.0
			car.move(step, speed, _bend.get(id, 0.0), now.get("rain", 0.0))
		var lent: bool = light_shadows and far
		if lent and away < shade: distant.throw(model.folder, car.transform)
		car.shadows(away < shade and not lent)
		if row.has("doors"):
			for part in sheet.parts:
				if sheet.parts[part].role == "door": car.doors[part] = row.doors
		var its := {"turn": row.get("turn", 0)}
		for key in ["slowing", "awake"]:
			if row.has(key): its[key] = row[key]
		car.show_at(dt, camera, now.merged(its, true))
	if distant:
		distant.for_paint = mirror != null
		distant.finish()


# Of 330 light copies in a street 250 stood, and were worked out and written again in each frame.
func _stand(rows: Array, eye: Vector3, now: Dictionary) -> void:
	var rules := [near, far_reach, far_shade, plain_shade, mid_reach, sign_reach]
	if _eye.is_finite(): _gone += eye.distance_to(_eye)
	_eye = eye
	var same := standing.size() == _order.size()
	if same:
		for i in standing.size():
			if is_same(standing[i], _order[i]): continue
			same = false
			break
	if not same: _sort_out()
	if rules != _rules:
		_rules = rules
		_due.fill(0.0)
	for i in _order.size():
		if _due[i] <= _gone: _due[i] = _gone + _look(_order[i], eye, now)
	rows.append_array(_close.values())


# Somebody came, went or was moved. Rows are made anew by whoever parks them, so the same one is known by its number and its place.
func _sort_out() -> void:
	var before := {}
	for i in _order.size(): before[_order[i].id] = _due[i]
	var there := {}
	_order = standing.duplicate()
	_due.resize(_order.size())
	for i in _order.size():
		var row: Dictionary = _order[i]
		var was: Dictionary = _stood.get(row.id, {})
		there[row.id] = true
		if was and was.row.at == row.at and was.row.model == row.model and was.row.get("paint") == row.get("paint") and _quiet(row) == _quiet(was.row):
			was.row = row
			if _close.has(row.id): _close[row.id] = row
			_due[i] = before[row.id]
			continue
		_due[i] = 0.0
		_stood[row.id] = {"row": row, "form": AWAY}
		if row.has("paint"): _painted[row.id] = row.paint
		_worn.erase(row.id)
		_close.erase(row.id)
		distant.let(row.id)
	for id in _stood.keys():
		if there.has(id): continue
		_stood.erase(id)
		_close.erase(id)
		distant.let(id)
		_drop(id)


# Nothing about it moves or shines by itself.
func _quiet(row: Dictionary) -> bool:
	var sort: Dictionary = _sorts[row.model]
	return sort.far and not row.get("awake", true) and not row.has("doors") and not row.get("away", false) and (not sort.rider or row.get("empty", false))


# Draws it as it is seen from here. Returns how many metres the eye may go before anything about that can be another.
func _look(row: Dictionary, eye: Vector3, now: Dictionary) -> float:
	var one: Dictionary = _stood[row.id]
	if not _quiet(row):
		one.form = CLOSE
		_close[row.id] = row
		return INF
	var away: float = row.at.origin.distance_to(eye)
	var room := INF
	for at in [near * 1.25, far_reach, far_shade, plain_shade, mid_reach, mid_reach * 1.15, sign_reach, sign_reach * 2.0]: room = minf(room, absf(away - at))
	var form := CLOSE
	if away > far_reach: form = AWAY
	elif away > near * 1.25:
		form = int(away < far_shade) + 2 * int(away > plain_shade) + 4 * int(away <= sign_reach) + 8 * int(away < sign_reach * 2.0) + 16 * int(away < mid_reach * (1.15 if _mid.has(row.id) else 1.0))
	if form != one.form:
		one.form = form
		_close.erase(row.id)
		distant.let(row.id)
		if form == CLOSE: _close[row.id] = row
		elif form != AWAY:
			var sort: Dictionary = _sorts[row.model]
			var at: Transform3D = row.at.translated_local(sort.off)
			if sort.rider: at.basis = at.basis * Basis(Vector3.BACK, _leans(row, 0.0, sort.sheet))
			distant.hold(_models[row.model].folder, row.id)
			_put_far(row, _models[row.model], sort.sheet, at, sort.size, away, now)
			distant.done()
	return maxf(room, 0.05)


# Which of those that have a far copy are drawn whole: whoever is largest in the picture. What nobody sees stays whole only while there is room to spare, and is never made so. Turning the head and back
# again swaps none, and one that has just gone out of sight still counts as seen for a while.
func _chosen(rows: Array, camera: Camera3D) -> Dictionary:
	var eye := camera.global_position
	var views := [_sight(camera)]
	for other: Camera3D in eyes: views.append(_sight(other))
	var some := []
	for row in rows:
		if row.get("away", false) or _ready.get(_models[row.model].folder) == null: continue
		var have := cars.has(row.id)
		var away: float = row.at.origin.distance_to(eye)
		if away > near * (1.25 if have else 1.0): continue
		var long: float = 4.5 if not _sorts[row.model].sheet.has("size") else _sorts[row.model].sheet.size[0] * _sorts[row.model].size.z
		var middle: Vector3 = row.at.origin + Vector3.UP * 0.7
		var now_: bool = views.any(func(view): return _in_sight(view, middle, long * 0.5))
		if now_: _seen[row.id] = _beat
		if not now_ and not have: continue
		var seen: bool = now_ or _beat - _seen.get(row.id, -INF) < LINGER
		# A whole one that has just gone out of sight keeps its place against all others: a glance over the shoulder costs nothing.
		some.append([long / maxf(away, 1.0) * (1.4 if have else 1.0) + (2000.0 if seen and have and not now_ else 1000.0 if seen else 0.0), row.id])
	some.sort_custom(func(a, b): return a[0] > b[0])
	var out := {}
	for i in mini(most, some.size()): out[some[i][1]] = true
	for id in _seen.keys(): if _beat - _seen[id] > LINGER: _seen.erase(id)
	return out


# Where a camera looks and how far to the side of that it sees, corners and a little more.
static func _sight(camera: Camera3D) -> Array:
	var size := camera.get_viewport().get_visible_rect().size if camera.is_inside_tree() else Vector2(16, 9)
	var up := tan(deg_to_rad(camera.fov) * 0.5)
	return [camera.global_position, -camera.global_basis.z, atan(up * Vector2(size.x / maxf(size.y, 1.0), 1.0).length()) + 0.1]


static func _in_sight(view: Array, at: Vector3, half: float) -> bool:
	var to: Vector3 = at - view[0]
	var away := to.length()
	return away < half * 1.5 or to.angle_to(view[1]) < view[2] + asin(minf(half / away, 1.0))


# One of the traffic so far off that it has neither number nor lean.
func _put_light(v: Dictionary, at: Transform3D, away: float, dark: bool) -> void:
	var id = v.id
	if cars.has(id): _free_car(id)
	if away > far_reach: return
	_known[id] = true
	_plate_of.erase(id)
	var sort: Dictionary = _sorts[v.kind.model]
	var model: Dictionary = _models[v.kind.model]
	at = at.translated_local(sort.off)
	if sort.rider and away < far_reach * 0.25: _mount(id, model, sort.sheet, at)
	var worn := _wears(id, model)
	distant.put(model.folder, at.scaled_local(sort.size) if sort.size != Vector3.ONE else at, worn[0], _lamps(id, sort.day, dark, v.brake, v.blink), worn[1], away < far_shade, away > plain_shade)


func _lamps(id, day: bool, dark: bool, slowing: bool, turn: int) -> int:
	var lamps := 0
	if dark: lamps = 17       # LIT.on and LIT.beam
	elif day: lamps = 1
	if slowing: lamps |= 2
	if turn and fposmod(_beat + hash(id) % 64 / 64.0, Lights.BEAT) < Lights.LIT:
		if turn != 1: lamps |= 4
		if turn != -1: lamps |= 8
	return lamps


# Paint of a light copy, and the other colours that come with it.
func _wears(id, model: Dictionary) -> Array:
	if not _worn.has(id):
		var coat := _paint(id, model)
		_worn[id] = [coat.pigment if coat.pigment is Color else Color(coat.pigment), coat.get("also", {})]
	return _worn[id]


func _put_far(row: Dictionary, model: Dictionary, sheet: Dictionary, at: Transform3D, size: Vector3, away: float, now: Dictionary) -> void:
	var lamps := 0
	if row.get("awake", true): lamps = _lamps(row.id, _sorts[row.model].day, now.get("daylight", 1.0) < 0.95 and now.get("lamps", 0) != 2, row.get("slowing", false), row.get("turn", 0))
	var worn := _wears(row.id, model)
	var stands := at.scaled_local(size) if size != Vector3.ONE else at
	var mid := away < mid_reach * (1.15 if _mid.has(row.id) else 1.0)
	if mid: _mid[row.id] = true
	else: _mid.erase(row.id)
	distant.put(model.folder, stands, worn[0], lamps, worn[1], away < far_shade, away > plain_shade, mid)
	if model.has("shows") and away < sign_reach * 2.0:
		for spot in sheet.get("displays", []):
			if not model.shows.get(spot.show): continue
			var where := Transform3D(Basis.from_euler(Car.faces(spot)), Vector3(spot.center[0], spot.center[1], spot.center[2]) * size)
			distant.sign_(at * where.translated_local(Vector3(0, 0, 0.03)), Vector2(spot.size[0], spot.size[1]), model.shows[spot.show], spot.get("glows", false))
	if not model.get("plates") or away > sign_reach:
		_plate_of.erase(row.id)
		return
	var own = _plate(row.id, model.plates)
	for spot in sheet.get("plates", []):
		var ahead: bool = spot.get("front", false)
		var long: bool = model.get("fronts") and Car.takes_front(spot, model.get("front_size"))
		var picture = model.fronts[model.plates.find(own)] if long else own
		var there := Transform3D(Basis.from_euler(Vector3(spot.get("tilt", 0.0), PI if ahead else 0.0, 0)), Vector3(spot.center[0], spot.center[1], spot.center[2]) * size)
		distant.sign_(at * there.translated_local(Vector3(0, 0, 0.012)), model.front_size if long else model.plate_size, picture)


# Two wheels lean into a bend by as much as the bend pushes.
func _leans(row: Dictionary, step: float, sheet: Dictionary) -> float:
	# One that nobody holds leans as far as its own stand is long.
	if row.get("empty", false):
		for part in sheet.get("parts", {}).values():
			if part.role == "stand": return part.get("lean", 0.14)
	if row.has("lean"): return row.lean
	var yaw: float = row.at.basis.get_euler().y
	var turned := angle_difference(_yaw.get(row.id, yaw), yaw)
	_yaw[row.id] = yaw
	if step > 0.0 and absf(turned) < 0.5:
		_lean[row.id] = lerpf(_lean.get(row.id, 0.0), clampf(atan(turned / step * row.get("v", 0.0) / 9.81), -0.6, 0.6), 1.0 - exp(-6.0 * step))
	return _lean.get(row.id, 0.0)


func _mount(id, model: Dictionary, sheet: Dictionary, at: Transform3D) -> void:
	if not model.has("riders"): return
	if not _crew.has(id):
		var random := RandomNumberGenerator.new()
		random.seed = hash(id)
		var plan: Dictionary = model.riders
		_crew[id] = []
		for i in 1 + int(random.randf() < plan.get("two", 0.0)):
			var hat: Color = Color(plan.helmets[random.randi() % plan.helmets.size()]).srgb_to_linear() if plan.has("helmets") else Color.WHITE
			_crew[id].append({"who": random.randi() % int(plan.cast), "helmet": random.randf() < plan.get("helmet", 1.0), "tint": Color(hat, 0.0), "phase": 0.0, "clip": "pillion" if i else "ride"})
	var hip := _three(sheet.rider.get("hip", [HIP.x, HIP.y, HIP.z]))
	# Whoever sits behind moves as the rider does if the sheet knows no place of their own.
	var behind := _three(sheet.pillion.hip) - HIP_BEHIND if sheet.get("pillion", {}).has("hip") else hip - HIP
	for one in _crew[id]:
		var second: bool = one.clip.begins_with("pillion")
		var own := "%s-%s" % ["pillion" if second else "ride", sheet.get("id", "")]
		if own in model.riders.get("clips", []):
			# This pose holds the bar and stands on the board of this very scooter.
			one.clip = own
			one.at = at
		else: one.at = at * Transform3D(Basis(), behind if second else hip - HIP)
		riders.append(one)


static func _three(of: Array) -> Vector3: return Vector3(of[0], of[1], of[2])
