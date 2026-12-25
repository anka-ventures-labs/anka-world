extends "range_place.gd"
# A street of houses instead of the range, whose walls, storeys and houses break: range.gd --street TOWN [FRONTS]. One walks about in it, into rooms too, and a car stands there to drive.
# TOWN is a folder by tools/streets, FRONTS one by tools/fronts/bake.py for it, with the styles as `styles.json` in it.
const Town := preload("res://addons/anka_world/streets/town.gd")
const Solid := preload("res://addons/anka_world/streets/solid.gd")
const Ruins := preload("res://addons/anka_world/streets/ruins.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Wrecks := preload("res://addons/anka_world/streets/wrecks.gd")
const Hulls := preload("res://addons/anka_world/streets/hulls.gd")
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const OWN := "res://assets/cars/model_y"

var town := Town.new()
var solid_ := Solid.new()
var ruins := Ruins.new()
var ride := Ride.new()
var wrecks := Wrecks.new()
var hulls := Hulls.new()
var fronts: Fronts
var walker := Walker.new()
var from := ""
var look := ""
# What `--film` drives with, or INF for the keys.
var wish := Vector2.INF
var told := {"broke": 0, "fell": 0}


func open(folder: String, of_fronts := "") -> void:
	from = folder
	look = of_fronts


func build(root: Window) -> void:
	world = root
	light()
	root.add_child(town)
	if not town.open(from): return push_error("No town in " + from)
	if look:
		fronts = Fronts.new()
		fronts.breaks = true
		root.add_child(fronts)
		if not fronts.setup(JSON.parse_string(FileAccess.get_file_as_string(look.path_join("styles.json"))), look): return push_error("No fronts in " + look)
		fronts.light(Vector3.ONE * 0.9, Vector3(0.62, 0.42, 0.35).normalized(), 0.3)
		town.materials = {"wall": Ruins.nothing(), "roof": Ruins.nothing()}
	else:
		town.materials = {"wall": noise_look(Color(0.62, 0.56, 0.47), Color(0.74, 0.69, 0.6), 3.0)}
		ruins.looks.wall = town.materials.wall
	town.fill(Vector3.ZERO)
	solid_.of.wall = "brick"
	root.add_child(solid_)
	solid_.take(town)
	root.add_child(ruins)
	ruins.take(town, solid_)
	ruins.fronts = fronts
	ruins.broke.connect(func(_house, _storey, _at): told.broke += 1)
	ruins.fell.connect(func(house, _at):
		told.fell += 1
		if not ride.seated and ruins.inside(walker.body) == house: walker.place(town.footing.standing(walker.body)))
	root.add_child(ride)
	root.add_child(hulls)
	root.add_child(wrecks)
	if not ride.setup(town, {"own": OWN, "cars": 0}): return push_error("Nothing drives in this town.")
	ruins.join(ride)
	wrecks.join(ride)
	wrecks.feel(hulls)
	ride.outside = true
	ride.park(Vector3.ZERO)
	walker.setup(town.footing)
	walker.place(town.footing.standing(ride.driver.pose * Vector3(2.5, 0, 3.0)))


# The feet: right and forward, with walls, kerbs and rooms.
func walk(dt: float, way: Vector2, yaw: float, pace: float) -> void: walker.step(dt, way, yaw, pace)


# In, if it is near, or out.
func seat(camera: Camera3D) -> void:
	if not ride.seated:
		if ride.near(walker.body): ride.enter(camera)
		return
	var at := ride.leave()
	if at != Vector3.INF: walker.place(at)


# Every physics frame, for what drives.
func drive(dt: float) -> void:
	var want := wish
	if want == Vector2.INF: want = Vector2(float(Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_A)), float(Input.is_key_pressed(KEY_W)) - float(Input.is_key_pressed(KEY_S)))
	ride.step(dt, want if ride.seated else Vector2.ZERO, ride.seated and Input.is_key_pressed(KEY_SPACE), 0.0, walker.body)
	hulls.sync([{"id": "own", "folder": OWN, "at": ride.car.transform}], ride.car.position)
	wrecks.sync(ride)


func tick(dt: float) -> void:
	var at := ride.car.position if ride.seated else walker.body
	town.follow(at)
	if fronts: fronts.follow(at)
	super(dt)


# Something to shoot at for whoever plays by itself: a wall whose foot can be seen from as far as that. {wall, house, at, out, from}
func target(far: float) -> Dictionary:
	var ground := town.footing
	for i in ruins._walls:
		var one: Dictionary = ruins._walls[i]
		if one.long < 9.0 or ruins.is_framed(one.house): continue
		var at: Vector3 = one.at * Vector3(one.long * 0.5, 1.2, 0)
		var out: Vector3 = one.at.basis.z
		for turn in [0.0, 0.4, -0.4, 0.8, -0.8, 1.1, -1.1]:
			var stand := ground.standing(at - Vector3.UP * 1.2 + out.rotated(Vector3.UP, turn) * far)
			if stand == Vector3.INF or absf(stand.distance_to(at) - far) > 2.0 or ground.hit(Vector3(stand.x, 0, stand.z), Vector3(at.x, 0, at.z) + out * 0.5, 0.2) >= 0: continue
			if ground.body_clear(_before(one), ride.driver._half): return {"wall": i, "house": one.house, "at": at, "out": out, "from": stand}
	return {}


func _before(one: Dictionary) -> Transform3D:
	var at: Transform3D = one.at * Transform3D(Basis(), Vector3(one.long * 0.5 - 2.5, 0, 5.0))
	at.origin.y = 0.0
	return at


# The car before a wall, with a run-up that a street has no room for.
func start_at(wall: int) -> bool:
	var at := _before(ruins._walls[wall])
	if not town.footing.body_clear(at, ride.driver._half): return false
	ride.set_down(at)
	ride.driver.drive.speed = 12.0
	return true
