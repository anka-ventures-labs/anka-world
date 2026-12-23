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
## A vehicle whose kind has no `model`, such as a rider, is not drawn here.

const Car := preload("../vehicles/car.gd")
const Traffic := preload("traffic.gd")

## Metres within which cars are drawn, and within which they throw shadows.
var reach := 260.0
var shade := 90.0
var cars := {}
var _traffic: Traffic
var _models: Array
var _was := {}
var _bend := {}
var _clock := 0.0


## What traffic.fill wants: one kind for each model, as long and wide as its sheet says. `share`, `pace` and so on may be added.
static func kinds(models: Array) -> Array:
	var out := []
	for i in models.size():
		var row: Dictionary = models[i]
		var sheet: Dictionary = Car.sheet_of(row.folder)
		var kind := {"model": i, "length": sheet.size[0], "width": sheet.size[1], "axles": Car.axles(sheet)}
		for key in row:
			if key != "folder" and key != "paints": kind[key] = row[key]
		out.append(kind)
	return out


func setup(traffic: Traffic, models: Array) -> void:
	for id in cars: cars[id].queue_free()
	cars.clear()
	_was.clear()
	_bend.clear()
	_traffic = traffic
	_clock = traffic.clock
	_models = models
	if not traffic.vehicles.is_empty() and not traffic.vehicles.any(func(v): return v.kind.has("model")):
		push_warning("No vehicle has a model, so none is drawn. Fill the traffic with Fleet.kinds(models)")
	# All at once behind the first picture, and one a frame later on.
	for v in traffic.vehicles: _car(v)


func _car(v: Dictionary) -> Car:
	if cars.has(v.id): return cars[v.id]
	if not v.kind.has("model"): return null
	var row: Dictionary = _models[v.kind.model]
	var with := {"throws": false}
	# The same number has the same colour every time.
	if row.get("paints"): with.pigment = row.paints[hash(v.id) % row.paints.size()]
	var car := Car.new()
	add_child(car)
	car.open(row.folder, with)
	cars[v.id] = car
	return car


## Every drawn frame, after the traffic has moved. `now` as in car.gd: `daylight`, `rain`, `lamps`.
func show_at(dt: float, camera: Camera3D, now := {}) -> void:
	var there := {}
	# Pictures and steps of the traffic need not come at the same rate. Wheels and springs go with the steps.
	var step := maxf(0.0, _traffic.clock - _clock)
	_clock = _traffic.clock
	var made := false
	for v in _traffic.vehicles:
		there[v.id] = true
		if v.away or not v.kind.has("model"):
			if cars.has(v.id): cars[v.id].visible = false
			_was.erase(v.id)
			_bend.erase(v.id)
			continue
		var at := _traffic.pose(v)
		var away := at.origin.distance_to(camera.global_position)
		if away > reach:
			if cars.has(v.id): cars[v.id].visible = false
			_was.erase(v.id)
			_bend.erase(v.id)
			continue
		if not cars.has(v.id):
			if made: continue
			made = true
		var car := _car(v)
		var speed: float = v.v
		if _was.has(v.id) and step > 0.0:
			var from: Transform3D = _was[v.id]
			var went := (at.origin - from.origin).dot(-at.basis.z)
			speed = went / step
			# Wheels stand as the bend asks that it has just driven.
			if absf(went) > 0.002:
				var turned := angle_difference(from.basis.get_euler().y, at.basis.get_euler().y)
				_bend[v.id] = lerpf(_bend.get(v.id, 0.0), clampf(atan(turned * car.axle / went), -0.6, 0.6), 1.0 - exp(-8.0 * step))
		_was[v.id] = at
		car.visible = true
		car.transform = at
		car.move(step, speed, _bend.get(v.id, 0.0), now.get("rain", 0.0))
		car.shadows(away < shade)
		car.show_at(dt, camera, now.merged({"turn": v.blink, "slowing": v.brake}, true))
	for id in cars.keys():
		if there.has(id): continue
		cars[id].queue_free()
		for kept in [cars, _was, _bend]: kept.erase(id)
