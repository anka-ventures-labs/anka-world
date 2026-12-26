extends Node3D
## A whole car from its folder: body, wheels on the ground, springs, lamps, and for the player's own its cabin, mirrors, screen, wipers
## and the rain on its glass. The folder holds body.glb.bin, sheet.json and, for whoever may sit in it, cabin.glb.bin and scans/. A folder may
## build on another car's and bring only what differs: see folder.gd.
##
##   var car := Car.new()
##   add_child(car)
##   car.open("res://assets/cars/model_y", {"inside": true})
##   func _physics_process(dt):
##       car.transform = driver.stand(dt)
##       car.move(dt, driver.speed(), driver.wheel_angle)
##   func _process(dt):
##       car.show_at(dt, camera, {"daylight": rig.day, "rain": rain, "awake": true, "turn": driver.blink()})   # streets/driver.gd
##       car.light(rig)

const Bodywork := preload("../dressing/bodywork.gd")
const Folder := preload("folder.gd")
const Cabin := preload("cabin.gd")
const Threads := preload("../threads.gd")
const Seated := preload("../people/seated.gd")
const Chassis := preload("chassis.gd")
const Lights := preload("lights.gd")
const Mirrors := preload("mirrors.gd")
const GlassRain := preload("glass_rain.gd")
const Surroundings := preload("../surroundings.gd")
const Wipers := preload("wipers.gd")
const Foot := preload("../lighting/foot.gd")
const Wreck := preload("wreck.gd")
const SHADOWLESS := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

var body := Bodywork.new()
var sheet: Dictionary
var springs := Chassis.new()
var lights: Lights
## Only with "inside": the player's own.
var cabin: Cabin
var mirrors: Mirrors
var glass: GlassRain
var probe: ReflectionProbe
## Draw the screen's picture in here, at `screen.size` pixels, and set its render_target_update_mode when it changes.
var screen: SubViewport
var speed := 0.0
var wheel_angle := 0.0
## How far each door stands open, 0 to 1, by the name of the part.
var doors := {}
## How far the side windows are down, 0 to 1, by finish.
var windows := {}
var wiper_mode := 0
## How far a scooter stands on its side stand, 0 folded to 1 out. Lean it by `stand_lean()` and turn its wheel to the left as well, as people leave them.
var stand := 0.0
## Distance between the axles, from the sheet.
var axle := 2.8
## Whoever drives a car of the traffic, a people/seated.gd, or null.
var driver: Seated
## The dark that it leaves on the road in any weather. It lies on the ground and does not ride the springs.
var under: MeshInstance3D
## What blows have done to it, or null: see `wear`.
var wreck: Wreck
var _model: Node3D
var _time := 0.0
var _spin := {}
var _braking := 0.0
var _thrust := 0.0
var _sat := false
var _shades := true
# Parsing a model takes a while, so a second car of the same kind copies the first. Meshes are shared, finishes are not.
static var _read := {}
static var _fetched := {}
static var _lock := Mutex.new()
static var _ahead := {}


## `with`: `inside` for the player's own, `pigment` for its paint, or `paint` with pigment, metal and flake as in a sheet, and `also` {finish: pigment, or "same" for the paint's own}, `front` and `front_size` where the front plate is
## another one, `plates` true or false with `plate` a picture and `plate_size` its metres if not those of the sheet, `kerb` -1 where people
## drive on the left, `throws` false for cars whose lamps need not light the road, `probe` false to mirror only the sky,
## `shows` {"route": picture, "number": picture} for the displays that a bus's sheet lists, lit by themselves if `glows`,
## `driver` a folder of somebody who sits at the wheel. A sheet that does not say where the eyes are stays a car with dark glass and nobody in it. Opened again it is another car.
func open(folder: String, with := {}) -> void:
	if _ahead.has(folder):
		Threads.finish(_ahead[folder])
		_ahead.erase(folder)
	_clear()
	sheet = sheet_of(folder)
	if with.get("paint"):
		var coat: Dictionary = with.paint.duplicate()
		coat.erase("also")
		sheet.finishes.paint.merge(coat, true)
	if with.has("pigment"): sheet.finishes.paint.pigment = with.pigment
	# Some colours come with a roof, a seat or a floor of another colour, or with a roof of the same.
	for finish in with.paint.get("also", {}) if with.get("paint") else {}:
		var colour = with.paint.also[finish]
		if not colour is String or colour != "same": sheet.finishes[finish].pigment = colour
		else:
			for key in ["pigment", "metal", "flake"] if sheet.finishes[finish].kind == "paint" else ["pigment"]:
				if sheet.finishes.paint.has(key): sheet.finishes[finish][key] = sheet.finishes.paint[key]
	var eyes: Array = sheet.get("driver", sheet.get("cabin", {}).get("eye", []))
	var driven: bool = with.get("driver") and not eyes.is_empty()
	if not with.get("inside", false):
		# Behind the glass there is a driver, if any, and nothing else.
		for finish in sheet.finishes.values():
			if finish.kind == "glass" and finish.get("lamp", false): continue
			if finish.kind == "glass" and not driven:
				finish.passes = minf(finish.get("passes", 1.0), 0.08)
				finish.erase("ahead")
			if finish.kind in ["paint", "trim", "glass", "lamp"]: finish.lined = true
	body.scan_folder = Folder.file(folder, "scans")
	body.picture_folder = folder
	var inside: bool = with.get("inside", false)
	_model = _part(kept(folder))
	_model.name = "body"
	add_child(_model)
	body.setup(_model, sheet)
	if with.get("plate") and with.get("plates", true):
		for row in sheet.get("plates", []):
			var ahead: bool = with.get("front") != null and takes_front(row, with.get("front_size"))
			var size = with.get("front_size" if ahead else "plate_size")
			if size: row = row.merged({"size": [size.x, size.y]}, true)
			_model.add_child(plate(row, with.front if ahead else with.plate))
	for row in sheet.get("displays", []):
		if with.get("shows", {}).get(row.show): _model.add_child(display(row, with.shows[row.show]))
	if driven: _drive(with.driver, Cabin.vector(eyes), with.get("kerb", 1))
	Surroundings.adopt(_model)
	axle = axles(sheet)
	_shade_ground()
	lights = Lights.new()
	add_child(lights)
	lights.setup(sheet.get("lights", {"beam": {"at": [0, 0.62, -axle * 0.5 - 0.9], "reach": 26.0, "low": 0.21}}), with.get("kerb", 1), with.get("throws", true))
	if inside: _furnish(folder, with)


## What the dark below a vehicle is made from, by its sheet: numbers for lighting/foot.gd, fitted to light traced under two cars, a bus and a scooter. See tests/ground_shade.gd.
static func shaded(of: Dictionary) -> Dictionary:
	if not of.has("size"): return {}
	var reach := ends(of)
	var tall: float = of.size[2]
	var stands := []
	var out := {"middle": (reach.y - reach.x) * 0.5, "half_size": Vector2(of.size[1] * 0.5, (reach.x + reach.y) * 0.5 - 0.1), "track": 0.0}
	for part in of.get("parts", {}).values():
		if part.role != "wheel": continue
		stands.append(part.pivot[2])
		out.track = maxf(out.track, absf(part.pivot[0]))
		# Tyres are 0.2 to 0.3 wide, and the wheel keeps its light a little beyond.
		out.wheel = Vector2(part.radius, 0.11 + part.radius * 0.12)
	if stands: out.axles = Vector2(stands.min(), stands.max())
	else:
		# A light copy may say its size alone. Nobody knows where its tyres stand, so they have no dark of their own, wherever that would be.
		out.axles = Vector2.ONE * 1e3
		out.track = 0.0 if of.size[1] < 1.0 else of.size[1] * 0.42
	# One sees through two wheels, and they are narrower than their handlebars.
	if out.track == 0.0:
		out.half_size -= Vector2(0.13, 0.04)
		out.merge({"solid": 0.76, "heights": Vector2(0.1, tall * 0.62), "rim": 1.5})
	else: out.merge({"solid": 1.0, "heights": Vector2(0.2, tall * (0.8 if tall > 2.2 else 0.55)), "rim": minf(tall * 1.1, 3.2)})
	return out


func _shade_ground() -> void:
	var numbers := shaded(sheet)
	if numbers.is_empty(): return
	under = Foot.one(numbers)
	under.name = "under"
	add_child(under)


# Their eyes are where the sheet says, on the side that the country drives from. An empty seat stands beside them.
func _drive(folder: String, eyes: Vector3, kerb: int) -> void:
	eyes.x = -absf(eyes.x) * kerb
	driver = Seated.new()
	driver.open(folder)
	driver.position = eyes
	var seats := [Seated.chair(folder), Seated.chair(folder)]
	for i in 2:
		if not seats[i]: continue
		# A bus has its own.
		if i >= int(sheet.get("chairs", 2)):
			seats[i].free()
			seats[i] = null
			continue
		seats[i].position = Vector3(eyes.x * (1 - 2 * i), eyes.y, eyes.z)
	for node in [driver] + seats:
		if not node: continue
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = 80.0
		node.set_instance_shader_parameter("shade", 0.5)
		_model.add_child(node)
	# Not all of them look into the mirror at once.
	_time = float(hash(folder + str(get_instance_id())) % 100)


func _clear() -> void:
	wear(null)
	driver = null
	for node in [_model, lights, mirrors, probe, screen, under]:
		if node:
			remove_child(node)
			node.queue_free()
	_model = null
	under = null
	lights = null
	mirrors = null
	probe = null
	screen = null
	glass = null
	cabin = null
	body = Bodywork.new()
	springs = Chassis.new()
	doors = {}
	windows = {}
	_spin = {}
	speed = 0.0
	wheel_angle = 0.0
	stand = 0.0
	_thrust = 0.0
	_braking = 0.0
	_sat = false
	wiper_mode = 0
	_shades = true


func _furnish(folder: String, with: Dictionary) -> void:
	var room := _part(_first(Folder.file(folder, "cabin.glb.bin")))
	room.name = "cabin"
	_model.add_child(room)
	body.setup(room, sheet)
	var plan: Dictionary = sheet.cabin
	Cabin.seat(body, plan.get("seats", [[0, 0, 0]]))
	cabin = Cabin.new()
	cabin.setup(body, plan)
	if plan.has("rain") and plan.has("windscreen"):
		glass = GlassRain.new()
		_model.add_child(glass)
		glass.setup(body, plan.windscreen, plan.rain)
		Surroundings.adopt(glass)
		# The body may carry wipers at rest, for a car seen from outside. Here moving ones take their place.
		for node in body.parts.get("wiper", []): node.visible = false
	if plan.has("display"):
		screen = SubViewport.new()
		screen.size = Vector2i(768, roundi(768 * plan.display.size[1] / plan.display.size[0]))
		screen.disable_3d = true
		screen.render_target_update_mode = SubViewport.UPDATE_ONCE
		add_child(screen)
		var shown := StandardMaterial3D.new()
		shown.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		shown.albedo_texture = screen.get_texture()
		var pane := MeshInstance3D.new()
		pane.name = "Screen"
		pane.mesh = Cabin.screen_mesh(plan.display)
		pane.material_override = shown
		pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		room.add_child(pane)
	Surroundings.adopt(room, Surroundings.INSIDE)
	if plan.has("mirrors"):
		mirrors = Mirrors.new()
		add_child(mirrors)
		mirrors.setup(body, plan.mirrors)
	if with.get("probe", true):
		probe = Surroundings.new()
		add_child(probe)
		var box := AABB()
		for node: MeshInstance3D in body.parts.get("body", []): box = box.merge(node.get_aabb())
		probe.setup(box.size, Vector3(0, box.get_center().y, box.get_center().z))


## The sheet of the car in that folder, a new copy each time. One that builds on another car comes with all that it takes from there: see folder.gd.
static func sheet_of(folder: String) -> Dictionary: return Folder.sheet(folder)


## Metres between its axles.
static func axles(of: Dictionary) -> float:
	var at: Array = of.parts.values().filter(func(p): return p.role == "wheel").map(func(p): return p.pivot[2])
	return at.max() - at.min()


## How far the body reaches ahead of its origin and behind it. Few cars have their axles in the middle.
static func ends(of: Dictionary) -> Vector2:
	var out: Array = of.get("ends", [of.size[0] * 0.5, of.size[0] * 0.5])
	return Vector2(out[0], out[1])


## From now on it looks and stands as this wreck.gd says, whatever happens to that. Null for a whole car again. The same wreck may be worn by a second car after the first is gone.
func wear(it: Wreck) -> void:
	if it == wreck: return
	if wreck and wreck.changed.is_connected(_bent): wreck.changed.disconnect(_bent)
	wreck = it
	if it: it.changed.connect(_bent)
	_bent()


func _bent() -> void:
	if body.finishes.is_empty(): return
	var it := wreck if wreck else Wreck.new()
	if wreck == null or not wreck.whole():
		# Wheels are pushed about, and stay round.
		for key in sheet.parts:
			if sheet.parts[key].role not in ["wheel", "hub"]: continue
			for node: MeshInstance3D in body.parts.get(key, []):
				if node.material_override in body.finishes.values(): node.material_override = node.material_override.duplicate()
	it.dress(body.finishes)
	lights.out = it.dark()
	_place(0.0)


## Whether it throws a shadow. One far away need not.
func shadows(on: bool) -> void:
	if on == _shades: return
	_shades = on
	for key in body.parts:
		for node: MeshInstance3D in body.parts[key]:
			if node.has_meta("shade") or node.cast_shadow != SHADOWLESS:
				node.set_meta("shade", true)
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on else SHADOWLESS


## Reads the body in that folder, on any thread. That is what takes long.
static func fetch(folder: String, inside := false) -> void:
	for path: String in Array(Folder.files(folder, "body.glb.bin")) + ([Folder.file(folder, "cabin.glb.bin")] if inside else []):
		_lock.lock()
		var known = _read.get(path)
		var there: bool = _fetched.has(path) or (known and known.get_ref())
		_lock.unlock()
		if there: continue
		var node := Bodywork.read(path)
		_lock.lock()
		var other = _fetched.get(path)
		_fetched[path] = node
		_lock.unlock()
		if other: other.free()


## Begins to read the car that somebody will sit in, on another thread, while the town is made ready: call it first of all. `open` waits for it if it has to.
static func ahead(folder: String) -> void:
	if _ahead.has(folder): return
	# Godot does not quit while there is a task that nobody has waited for, and perhaps nobody gets in.
	var root := (Engine.get_main_loop() as SceneTree).root
	if not root.tree_exiting.is_connected(_nobody_came): root.tree_exiting.connect(_nobody_came, CONNECT_ONE_SHOT)
	_ahead[folder] = Threads.loading(func() -> void: fetch(folder, true))


static func _nobody_came() -> void:
	for folder in _ahead: Threads.finish(_ahead[folder])
	_ahead.clear()
	for node in _fetched.values(): node.free()
	_fetched.clear()


## Keeps the shape of the cars in that folder for as long as somebody has what this returns. Then the first opens as fast as the second.
static func kept(folder: String) -> PackedScene:
	var paths := Folder.files(folder, "body.glb.bin")
	var under := _first(paths[0])
	if Folder.base(folder) == "": return under
	var whole := _known(folder)
	if whole: return whole
	var node: Node3D = under.instantiate()
	Folder.fit(node, sheet_of(folder), _first(paths[1]).instantiate() if paths.size() > 1 else null)
	whole = _pack(node)
	# While one of these is there, the next of the base finds its meshes and does not read them again.
	whole.set_meta("base", under)
	_know(folder, whole)
	return whole


static func _pack(node: Node) -> PackedScene:
	for child in node.find_children("*", "", true, false): child.owner = node
	var out := PackedScene.new()
	out.pack(node)
	node.free()
	return out


static func _known(key: String) -> PackedScene:
	_lock.lock()
	var known: WeakRef = _read.get(key)
	var out: PackedScene = known.get_ref() if known else null
	_lock.unlock()
	return out


static func _know(key: String, scene: PackedScene) -> void:
	_lock.lock()
	_read[key] = weakref(scene)
	_lock.unlock()


static func _first(path: String) -> PackedScene:
	var first := _known(path)
	if first: return first
	_lock.lock()
	var node: Node3D = _fetched.get(path)
	_fetched.erase(path)
	_lock.unlock()
	first = _pack(node if node else Bodywork.read(path))
	_know(path, first)
	return first


static func _part(first: PackedScene) -> Node3D:
	var out := first.instantiate()
	out.set_meta("kind", first)          # kept as long as one of them is there
	return out


## Whether the plate for the front goes here: ahead, and also behind where the holder has just its shape, as on cars with a long plate at both ends.
static func takes_front(row: Dictionary, size) -> bool:
	if row.get("short", false): return false     # a bus wears the short one at both ends
	return row.get("front", false) or (size != null and row.has("size") and absf(row.size[0] - size.x) < 0.02 and absf(row.size[1] - size.y) < 0.02)


## A pressed sheet with the place's own picture on it, a Texture2D or an Image. Hundreds of plates would fill the memory of a small graphics card, so
## Fleet.plates() keeps images, and only cars that are drawn whole have theirs there.
static func plate(row: Dictionary, picture) -> MeshInstance3D:
	if picture is Image:
		var fine: Image = picture.duplicate()
		fine.generate_mipmaps()
		picture = ImageTexture.create_from_image(fine)
	var node := MeshInstance3D.new()
	node.name = "plate"
	node.mesh = BoxMesh.new()
	node.mesh.size = Vector3(row.size[0], row.size[1], 0.003)
	var back := StandardMaterial3D.new()
	back.albedo_color = Color("9a9b9d")
	back.metallic = 0.8
	back.roughness = 0.4
	node.material_override = back
	var front := MeshInstance3D.new()
	front.mesh = QuadMesh.new()
	front.mesh.size = Vector2(row.size[0], row.size[1])
	front.position.z = 0.002
	front.material_override = StandardMaterial3D.new()
	front.material_override.albedo_texture = picture
	front.material_override.roughness = 0.35
	node.add_child(front)
	node.position = Vector3(row.center[0], row.center[1], row.center[2])
	node.rotation = Vector3(row.get("tilt", 0.0), PI if row.get("front", false) else 0.0, 0)
	return node


## Which way a display looks, as angles.
static func faces(row: Dictionary) -> Vector3:
	return Vector3(row.get("tilt", 0.0), {"front": PI, "rear": 0.0, "right": PI / 2, "left": -PI / 2}[row.side], 0)


## A sign on the skin of a bus: {"show", "side": front, rear, left or right, "center", "size", "tilt" as on plates, "bow": how far its ends lie behind
## its middle, "glows"}. What is clear in the picture stays clear.
static func display(row: Dictionary, picture) -> MeshInstance3D:
	# Dots and letters fall apart some way off without smaller copies of the picture.
	var fine: Image = picture.duplicate() if picture is Image else picture.get_image()
	if not fine.has_mipmaps(): fine.generate_mipmaps()
	var strip := SurfaceTool.new()
	strip.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bow: float = row.get("bow", 0.0)
	var steps := 12 if bow else 1
	for i in steps + 1:
		var t := float(i) / steps
		for up in [1.0, 0.0]:
			strip.set_uv(Vector2(t, 1.0 - up))
			strip.set_normal(Vector3(4.0 * bow * (2.0 * t - 1.0) / row.size[0], 0, 1).normalized())
			strip.add_vertex(Vector3((t - 0.5) * row.size[0], (up - 0.5) * row.size[1], -bow * (2.0 * t - 1.0) ** 2))
	for i in steps:
		for k in [0, 2, 1, 1, 2, 3]: strip.add_index(2 * i + k)
	var node := MeshInstance3D.new()
	node.name = "display"
	node.mesh = strip.commit()
	var ink := StandardMaterial3D.new()
	ink.albedo_texture = ImageTexture.create_from_image(fine)
	ink.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	ink.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ink.roughness = 0.4
	if row.get("glows", false): ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	node.material_override = ink
	node.position = Vector3(row.center[0], row.center[1], row.center[2])
	node.rotation = faces(row)
	return node


## It is here now and drives this fast, however it came: a new car, one out of a saved game, or one that was moved. Nothing pushed it, so
## its springs rest and no brake lamp lights. Set its transform first.
func put(at_speed: float) -> void:
	speed = at_speed
	_thrust = 0.0
	_braking = 0.0
	springs.reset()
	_place(0.0)


## Once a step of the simulation, after the car has got its place. `lever` is the height of its weight over the axles.
func move(dt: float, to_speed: float, wheels: float, rain := 0.0, lever := 0.56) -> void:
	if dt <= 0.0:
		wheel_angle = wheels
		_place(0.0)
		return
	_thrust = lerpf(_thrust, (to_speed - speed) / dt, 1.0 - exp(-12.0 * dt))
	speed = to_speed
	wheel_angle = wheels
	springs.update(dt, speed, global_rotation.y, lever)
	if glass: glass.step(dt, wiper_mode, rain, speed)
	_place(dt)


func _place(dt: float) -> void:
	var fork := _fork()
	# Two wheels are leant by whoever moves them. Only four roll outwards on their springs.
	if fork: springs.roll = 0.0
	_model.transform = springs.body() if wreck == null else springs.body() * wreck.lean()
	# What leans on two wheels leans over its shade, which stays flat on the road.
	if under: under.rotation.z = -asin(clampf(global_basis.x.normalized().y, -1.0, 1.0)) if fork and is_inside_tree() else 0.0
	# The body rides its springs, and the wheels stay on the ground.
	var planted := _model.transform.affine_inverse()
	var tangent := tan(wheel_angle)
	var steered := Transform3D()
	if fork: steered = about(Cabin.vector(fork.pivot), Cabin.vector(fork.axis), bar_angle(fork))
	for key in sheet.parts:
		var part: Dictionary = sheet.parts[key]
		var at := Cabin.vector(part.pivot) if part.has("pivot") else Vector3.ZERO
		var turned := Basis()
		match part.role:
			"wheel", "hub":
				# Every wheel stands at right angles to the one point that the car turns round, on the line of the rear axle.
				var along: float = 1.0 + at.x * tangent / axle
				var across := tangent if at.z < 0.0 else 0.0
				if not fork: turned = Basis(Vector3.UP, atan2(across, along))
				if part.role == "wheel":
					_spin[key] = fmod(_spin.get(key, 0.0) - speed * dt * Vector2(along, across).length() / part.radius, TAU)
					turned *= Basis(Vector3.RIGHT, _spin[key])
			"steering": turned = Basis(Cabin.vector(part.axis).normalized(), rim_angle(wheel_angle))
			"door": turned = Basis(Vector3.UP, part.angle * doors.get(key, 0.0))
			"stand": turned = Basis(Cabin.vector(part.axis).normalized(), part.angle * stand)
			"fork", "arm": pass
			_: continue
		var there := Transform3D(turned, at - turned * at)
		if part.role == "fork" or part.has("on"): there = steered * there
		if part.role in ["wheel", "hub"] and wreck and not wreck.whole():
			var wheel: String = key.replace("hub", "wheel")
			there.origin += wreck.wheel(wheel)
			if wreck.flat.has(wheel): there.origin.y -= Wreck.SAG
		if part.role in ["wheel", "hub", "arm"] or part.get("planted", false): there = planted * there
		for node in body.parts.get(key, []): node.transform = there


# The steering of two wheels, or nothing: the first part whose role is "fork".
func _fork() -> Dictionary:
	for part in sheet.parts.values():
		if part.role == "fork": return part
	return {}


static func about(at: Vector3, axis: Vector3, angle: float) -> Transform3D:
	var turned := Basis(axis.normalized(), angle)
	return Transform3D(turned, at - turned * at)


## How far the bar is turned, radians to the left, for the bend that `wheel_angle` asks for. A fork slants, so that its wheel turns less on
## the road than the bar does, and a leant wheel turns more.
func bar_angle(fork: Dictionary) -> float:
	var slant := Cabin.vector(fork.axis).normalized().y
	var upright := sqrt(maxf(0.1, 1.0 - pow(global_basis.x.normalized().y, 2))) if is_inside_tree() else 1.0
	return clampf(atan(tan(wheel_angle) * upright / slant), -fork.get("lock", 0.7), fork.get("lock", 0.7))


## Radians that it leans to the left on its side stand. 0 for whatever stands by itself.
func stand_lean() -> float:
	for part in sheet.parts.values():
		if part.role == "stand": return part.get("lean", 0.14)
	return 0.0


## The rim, radians to the left. Hands stay on it, so a quarter turn stands for the whole lock, and small angles at speed still show.
static func rim_angle(wheels: float, lock := 0.54) -> float:
	return signf(wheels) * 0.75 * minf(1.0, log(1.0 + 26.0 * absf(wheels)) / log(1.0 + 26.0 * lock))


## Every drawn frame. `now`: `awake` with somebody at the wheel, `turn` -1 left, 1 right or 2 both, `daylight` and `rain` from 0 to 1,
## `lamps` 0 by itself, 1 on, 2 off, `inside` while the eye is in the car, `reversing` for the lamps and the mirrors, `slowing` if the caller knows better,
## `cut` when the eye has just jumped, `page` for how light the screen's picture is.
func show_at(dt: float, camera: Camera3D, now := {}) -> void:
	var awake: bool = now.get("awake", true)
	var inside: bool = now.get("inside", false) and cabin != null
	var daylight: float = now.get("daylight", 1.0)
	# A car that slows by itself lights its brake lamps too, from about a tenth of g.
	_braking = 0.29 if _thrust * signf(speed) < -1.0 or absf(speed) < 0.1 else maxf(0.0, _braking - dt)
	var slowing: bool = now.get("slowing", _braking > 0.0)
	body.weather(now.get("rain", 0.0))
	lights.back = awake and now.get("reversing", speed < -0.1)
	for finish in windows: body.window(finish, windows[finish])
	lights.sync(body, dt, awake, awake and slowing, now.get("turn", 0), daylight, now.get("rain", 0.0), now.get("lamps", 0), inside)
	if cabin: lights.inside_glow(cabin, awake, daylight, now.get("page", 0.85))
	if glass: glass.show_at(inside, now.get("rain", 0.0))
	if mirrors: mirrors.sync(global_transform, camera, inside, now.get("reversing", speed < -0.1), dt, now.get("cut", false), daylight)
	if probe: probe.sync(daylight, now.get("cut", false))
	_sat = inside
	if driver:
		# Into the bend, and now and then to a mirror for half a second.
		_time += dt
		var glance := fmod(_time, 7.3)
		driver.look(clampf(wheel_angle * 1.3, -0.6, 0.6) + (0.5 * -signf(driver.position.x) * smoothstep(0.0, 0.25, glance) * (1.0 - smoothstep(0.7, 0.95, glance)) if glance < 1.0 else 0.0))


## The cabin's daylight, from the light rig that lights the place. At the wheel the eye opens to it.
func light(rig, ground := Vector3.ONE * 0.2) -> void:
	if rig.has_method("aboard"): rig.aboard(_sat)
	if not cabin: return
	var toward: Vector3 = global_basis.inverse() * rig.sun.global_basis.z
	cabin.daylight(rig.sky_light(), rig.sun_light(), toward, rig.sun.visible, ground)
	var town: Color = rig.environment.ambient_light_color.srgb_to_linear() * rig.environment.ambient_light_energy * (1.0 - rig.environment.ambient_light_sky_contribution) * (1.0 - rig.day)
	# The rig's light by night is that of the open sky. Lit windows, signs and other cars stand level with the panes and add most of what reaches a seat (estimated).
	cabin.nightlight(Vector3(town.r, town.g, town.b) * 5.0)
	# In photographs from the driver's seat the lower half is about half as light as the top of the dashboard, not a quarter.
	cabin.adapt(2.6 if _sat else 1.0, 0.6 if _sat else 0.0)


## What whoever drives sees, in the car's own space: the head turns by `yaw` and `pitch`, leans round to look back between the
## headrests, tips forward to look down, and sways with the body. The seat's eye is the sheet's cabin.eye.
func view(yaw := 0.0, pitch := 0.0) -> Transform3D:
	var at := Cabin.vector(sheet.cabin.eye)
	var side := -signf(at.x)          # towards the middle of the car
	var back := (1.0 - cos(yaw)) * 0.5
	var out := sin(yaw) * side
	var over := smoothstep(0.25, 0.75, back) * smoothstep(0.0, 0.32, out)
	at += Vector3(side * (back * 0.376 - 0.09 * out - 0.58 * over * out * back), 0.115 * over, 0.12 * over - back * 0.061)
	var tilt := pitch - 0.168
	var bow := smoothstep(0.35, 1.1, -tilt)
	at += Vector3(-sin(yaw), 0.0, -cos(yaw)) * 0.13 * bow + Vector3.UP * 0.02 * bow
	# The neck takes half of the pitch.
	return Transform3D(Basis.from_euler(Vector3(tilt + springs.pitch * 0.5, yaw, springs.roll * 0.41 + springs.heave * 0.14)),
		springs.body() * (at + Vector3(springs.sway, 0, springs.surge)))
