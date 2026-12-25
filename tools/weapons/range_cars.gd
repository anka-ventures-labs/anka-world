extends Node3D
# Cars on the range: one stands there to be shot at, and one is sent through whatever is in its way: people, a wall, crates, and last into a block of concrete.
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Hulls := preload("res://addons/anka_world/streets/hulls.gd")
const Bumps := preload("res://addons/anka_world/streets/bumps.gd")
const Wrecks := preload("res://addons/anka_world/streets/wrecks.gd")
const Driver := preload("res://addons/anka_world/streets/driver.gd")
const Blow := preload("res://addons/anka_world/blow.gd")
const FOLDER := "res://assets/cars/model_y"
const STANDS := Vector3(-7.0, 0, -9.0)
const LANES := [6.2, 17.6, 13.4, 22.0] # metres to the right: along the people, through the wall, through the crates, into a block of concrete
const BLOCK := Vector3(22.0, 0.75, -16.0)
const STAYS := 8.0 # seconds that a wrecked one stands there to be looked at
const FROM := 14.0 # metres behind the shooter
const TO := -45.0
const MASS := 1980.0

var hulls := Hulls.new()
var bumps := Bumps.new()
var wrecks := Wrecks.new()
var speed := 50.0 / 3.6
var comes: Car
var stands: Car
var going := 0.0
var lane := -1
var told := {"hit": 0, "broke": 0, "stopped": 0, "shot": {}, "crush": 0.0, "broken": {}, "flat": 0}
var _rests := 0.0


# It feels blows and never gives.
class Hard:
	func struck(_blow: Dictionary) -> Dictionary: return {}
var _hard := Hard.new()


func build() -> void:
	add_child(hulls)
	add_child(wrecks)
	wrecks.feel(hulls)
	wrecks.struck.connect(func(_id, came, _closing):
		told.crush = snappedf(maxf(told.crush, came.crush), 0.01)
		for what in came.broke: told.broken[what] = told.broken.get(what, 0) + 1
		told.flat += came.flat.size())
	var block := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(4, 1.5, 1.5)
	block.add_child(shape)
	var seen := MeshInstance3D.new()
	seen.mesh = BoxMesh.new()
	seen.mesh.size = shape.shape.size
	seen.material_override = StandardMaterial3D.new()
	seen.material_override.albedo_color = Color("8d8a84")
	seen.material_override.roughness = 0.95
	block.add_child(seen)
	block.position = BLOCK
	block.set_meta("surface", "concrete")
	add_child(block)
	Blow.feel(block, _hard)
	stands = Car.new()
	add_child(stands)
	stands.open(FOLDER, {"throws": false, "pigment": "#20304a"})
	stands.transform = Transform3D(Basis(Vector3.UP, 2.2), STANDS)
	stands.wear(wrecks.of("stands", FOLDER))
	hulls.struck.connect(func(_id, _blow, surface): told.shot[surface] = told.shot.get(surface, 0) + 1)
	bumps.bumped.connect(func(_id, blow, came):
		wrecks.place("comes", comes.transform, Vector3(0, 0, -going))
		wrecks.run_into("comes", FOLDER, blow, came)
		told.hit += 1 if came.has("part") else 0
		told.broke += 1 if came.get("broke", false) else 0)


func send() -> void:
	# The one before makes room.
	if comes: comes.queue_free()
	lane = (lane + 1) % LANES.size()
	comes = Car.new()
	add_child(comes)
	comes.open(FOLDER, {"throws": false, "pigment": "#7a1418"})
	comes.position = Vector3(LANES[lane], 0, FROM)
	going = speed
	_rests = 0.0
	wrecks.heal("comes")
	comes.wear(wrecks.of("comes", FOLDER))


func all_broken() -> bool: return wrecks.of("comes", FOLDER).limits().dead


func tick(dt: float) -> void:
	var rows := [{"id": "stands", "folder": FOLDER, "at": stands.transform}]
	if comes:
		bumps.space = get_world_3d().direct_space_state
		var before := comes.transform
		var now := before.translated(Vector3(0, 0, -going * dt))
		var came := bumps.run("comes", before, now, Vector2(comes.sheet.size[1], comes.sheet.size[0]) * 0.5, comes.sheet.size[2], Vector3(0, 0, -going), MASS)
		if came.held: told.stopped += 1
		if came.held and going > 2.0: going *= -Driver.BACK
		else:
			going = came.speed * signf(going)
			if going < 0.0 or all_broken(): going = move_toward(going, 0.0, 3.0 * dt)
		comes.transform = came.pose
		comes.move(dt, going, 0.0)
		# What cannot drive on is left to be looked at.
		_rests = _rests + dt if absf(going) < 0.3 else 0.0
		if comes.position.z < TO or _rests > STAYS:
			comes.queue_free()
			comes = null
		else: rows.append({"id": "comes", "folder": FOLDER, "at": comes.transform})
	hulls.sync(rows, STANDS)
