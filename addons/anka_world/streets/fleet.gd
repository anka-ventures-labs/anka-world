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
## A vehicle whose kind has no `model`, such as a rider, is not drawn here. `plate` in a model is the picture on its number plates,
## and `plates` are several, of which each car gets one: see `plates()`.

const Car := preload("../vehicles/car.gd")
const Traffic := preload("traffic.gd")

## For a car whose sheet names no `paints` of its own.
const ORDINARY := ["#dfe1e2", "#1b1c1e", "#6d7174", "#20304a", "#7a1418"]

## Metres within which cars are drawn, and within which they throw shadows.
var reach := 260.0
var shade := 90.0
## Folders of people, one of whom sits at the wheel of each car: see `people()`. Set it before `setup` or `dress`. Empty for dark glass.
var drivers := []
## -1 where people drive on the left and sit on the right. `setup` asks the traffic.
var kerb := 1
var cars := {}
var _traffic: Traffic
var _models: Array
var _was := {}
var _bend := {}
var _model_of := {}
var _plate_of := {}
var _clock := 0.0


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
		var kind := {"model": i, "length": sheet.size[0], "width": sheet.size[1], "axles": Car.axles(sheet)}
		for key in row:
			if key not in ["folder", "paints", "plate", "plates", "plate_size"]: kind[key] = row[key]
		out.append(kind)
	return out


## The car of this folder and every other one that lies beside it, each as often and in the colours that its sheet says. A place that is
## given another car then has it in its traffic.
static func beside(own: String) -> Array:
	var out := [{"folder": own}]
	var shelf := own.get_base_dir()
	for name in DirAccess.get_directories_at(shelf):
		var folder := shelf.path_join(name)
		if folder != own and FileAccess.file_exists(folder.path_join("sheet.json")): out.append({"folder": folder})
	for row in out:
		var sheet: Dictionary = Car.sheet_of(row.folder)
		row.paints = sheet.get("paints", ORDINARY)
		row.share = sheet.get("share", 1.0)
	return out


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


## What tools/vehicles/plates.py made, to be merged into a model: the number plates of this country, all different.
static func plates(folder: String) -> Dictionary:
	var about: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("plates.json")))
	var sheet := Image.new()
	sheet.load_png_from_buffer(FileAccess.get_file_as_bytes(folder.path_join("plates.png.bin")))
	sheet.convert(Image.FORMAT_RGB8)
	var high := sheet.get_height() / int(about.count)
	var out := []
	for i in int(about.count):
		var one := sheet.get_region(Rect2i(0, i * high, sheet.get_width(), high))
		one.generate_mipmaps()
		out.append(ImageTexture.create_from_image(one))
	return {"plates": out, "plate_size": Vector2(about.size[0], about.size[1])}


func setup(traffic: Traffic, models: Array) -> void:
	kerb = -1 if traffic.net.side == "left" else 1
	dress(models)
	_traffic = traffic
	_clock = traffic.clock
	if not traffic.vehicles.is_empty() and not traffic.vehicles.any(func(v): return v.kind.has("model")):
		push_warning("No vehicle has a model, so none is drawn. Fill the traffic with Fleet.kinds(models)")
	# All at once behind the first picture, and one a frame later on.
	for v in traffic.vehicles:
		if v.kind.has("model"): _car(v.id, v.kind.model)


## Without traffic.gd: a game that moves its cars by its own rules gives the models here, and rows to `show_rows`. The cars of `rows`, if
## any, are made at once, behind the first picture.
func dress(models: Array, rows := []) -> void:
	for id in cars: cars[id].queue_free()
	for kept in [cars, _was, _bend, _model_of, _plate_of]: kept.clear()
	_models = models
	for row in rows: _car(row.id, row.model)


func _drop(id) -> void:
	cars[id].queue_free()
	for kept in [cars, _was, _bend, _model_of, _plate_of]: kept.erase(id)


## Its own number, and no other's for as long as there are enough. The same cars get the same ones again.
func _plate(id, plates: Array) -> Texture2D:
	var first := posmod(id if id is int else hash(id), plates.size())
	var worn := _plate_of.values()
	for i in plates.size():
		var one: Texture2D = plates[(first + i) % plates.size()]
		if one not in worn: return one
	return plates[first]


func _car(id, model: int) -> Car:
	if cars.has(id):
		if _model_of[id] == model: return cars[id]
		_drop(id)
	var row: Dictionary = _models[model]
	var with := {"throws": false, "kerb": kerb, "plate": row.get("plate"), "plate_size": row.get("plate_size")}
	if row.get("plates"):
		with.plate = _plate(id, row.plates)
		_plate_of[id] = with.plate
	if row.has("driver"): with.driver = row.driver
	elif drivers: with.driver = drivers[hash([id, "who"]) % drivers.size()]
	# The same number has the same colour every time.
	if row.get("paints"): with.pigment = row.paints[hash(id) % row.paints.size()]
	var car := Car.new()
	add_child(car)
	car.open(row.folder, with)
	cars[id] = car
	_model_of[id] = model
	return car


## Every drawn frame, after the traffic has moved. `now` as in car.gd: `daylight`, `rain`, `lamps`.
func show_at(dt: float, camera: Camera3D, now := {}) -> void:
	# Pictures and steps of the traffic need not come at the same rate. Wheels and springs go with the steps.
	var step := maxf(0.0, _traffic.clock - _clock)
	_clock = _traffic.clock
	var rows := []
	for v in _traffic.vehicles:
		if v.kind.has("model"): rows.append({"id": v.id, "model": v.kind.model, "away": v.away, "at": Transform3D() if v.away else _traffic.pose(v), "v": v.v, "turn": v.blink, "slowing": v.brake, "flying": v.loose.has("flying")})
	show_rows(rows, step, dt, camera, now)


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
	var there := {}
	var made := false
	for row in rows: there[row.id] = true
	# First those that leave: whoever comes may want their number.
	for id in cars.keys():
		if not there.has(id): _drop(id)
	for row in rows:
		var id = row.id
		if row.get("away", false) or row.at.origin.distance_to(camera.global_position) > reach:
			if cars.has(id): cars[id].visible = false
			_was.erase(id)
			_bend.erase(id)
			continue
		if _model_of.get(id, -1) != row.model:
			if made:
				if cars.has(id): cars[id].visible = false
				continue
			made = true
		var car := _car(id, row.model)
		if row.get("flying", false):
			# FreeChassis owns the transform, suspension and wheel speed.
			_was.erase(id)
			car.visible = true
			car.show_at(dt, camera, now.merged({"turn": 2, "slowing": true}, true))
			continue
		var ends := Car.ends(car.sheet)
		var at: Transform3D = row.at.translated_local(Vector3(0, 0, (ends.x - ends.y) * 0.5))
		var speed: float = row.v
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
		car.transform = at
		if not drove:
			_bend.erase(id)
			car.put(speed)
		car.move(step, speed, _bend.get(id, 0.0), now.get("rain", 0.0))
		car.shadows(at.origin.distance_to(camera.global_position) < shade)
		var its := {"turn": row.get("turn", 0)}
		if row.has("slowing"): its.slowing = row.slowing
		car.show_at(dt, camera, now.merged(its, true))
