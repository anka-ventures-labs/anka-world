extends Node3D
# Cars on the range: one stands there to be shot at, and one is sent through whatever is in its way: people, a wall, crates.
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Hulls := preload("res://addons/anka_world/streets/hulls.gd")
const Bumps := preload("res://addons/anka_world/streets/bumps.gd")
const FOLDER := "res://assets/cars/model_y"
const STANDS := Vector3(-7.0, 0, -9.0)
const LANES := [6.2, 17.6, 13.4] # metres to the right: along the people, through the wall, through the crates
const FROM := 14.0 # metres behind the shooter
const TO := -45.0
const MASS := 1980.0

var hulls := Hulls.new()
var bumps := Bumps.new()
var speed := 50.0 / 3.6
var comes: Car
var stands: Car
var going := 0.0
var lane := -1
var told := {"hit": 0, "broke": 0, "stopped": 0, "shot": {}}


func build() -> void:
	add_child(hulls)
	stands = Car.new()
	add_child(stands)
	stands.open(FOLDER, {"throws": false, "pigment": "#20304a"})
	stands.transform = Transform3D(Basis(Vector3.UP, 2.2), STANDS)
	hulls.struck.connect(func(_id, _blow, surface): told.shot[surface] = told.shot.get(surface, 0) + 1)
	bumps.bumped.connect(func(_id, _blow, came):
		told.hit += 1 if came.has("part") else 0
		told.broke += 1 if came.get("broke", false) else 0)


func send() -> void:
	if comes: return
	lane = (lane + 1) % LANES.size()
	comes = Car.new()
	add_child(comes)
	comes.open(FOLDER, {"throws": false, "pigment": "#7a1418"})
	comes.position = Vector3(LANES[lane], 0, FROM)
	going = speed


func tick(dt: float) -> void:
	var rows := [{"id": "stands", "folder": FOLDER, "at": stands.transform}]
	if comes:
		bumps.space = get_world_3d().direct_space_state
		var before := comes.transform
		var now := before.translated(Vector3(0, 0, -going * dt))
		var came := bumps.run("comes", before, now, Vector2(comes.sheet.size[1], comes.sheet.size[0]) * 0.5, comes.sheet.size[2], Vector3(0, 0, -going), MASS)
		if came.held: told.stopped += 1
		going = came.speed
		comes.transform = before if came.held else now
		comes.move(dt, going, 0.0)
		if comes.position.z < TO or going < 0.3:
			comes.queue_free()
			comes = null
		else: rows.append({"id": "comes", "folder": FOLDER, "at": comes.transform})
	hulls.sync(rows, STANDS)
