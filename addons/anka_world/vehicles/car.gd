extends Node3D
## A whole car from its folder: body, wheels on the ground, springs, lamps, and for the player's own its cabin, mirrors, screen, wipers
## and the rain on its glass. The folder holds body.glb.bin, sheet.json and, for whoever may sit in it, cabin.glb.bin and scans/.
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
const Cabin := preload("cabin.gd")
const Seated := preload("../people/seated.gd")
const Chassis := preload("chassis.gd")
const Lights := preload("lights.gd")
const Mirrors := preload("mirrors.gd")
const GlassRain := preload("glass_rain.gd")
const Surroundings := preload("surroundings.gd")
const Wipers := preload("wipers.gd")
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
## Distance between the axles, from the sheet.
var axle := 2.8
## Whoever drives a car of the traffic, a people/seated.gd, or null.
var driver: Seated
## What blows have done to it, or null: see `wear`.
var wreck: Wreck
var _model: Node3D
var _time := 0.0
var _spin := {}
var _braking := 0.0
var _thrust := 0.0
var _sat := false
var _shades := true
# Visual estimate. The physical damage, hit hull and drive limits update now.
const CRUMPLE_SECONDS := .115
var _crumple := 1.
var _last_grid: Texture3D
var _last_depth := PackedFloat32Array()
var _repairs := {}
var _lost_mirrors := {}

# Parsing a model takes a while, so a second car of the same kind copies the first. Meshes are shared, finishes are not.
static var _read := {}


## `with`: `inside` for the player's own, `pigment` for its paint, `plates` true or false with `plate` a picture and `plate_size` its metres if not those of the sheet, `kerb` -1 where people
## drive on the left, `throws` false for cars whose lamps need not light the road, `probe` false to mirror only the sky, `driver` a folder of somebody who sits at the wheel. A sheet that does
## not say where the eyes are stays a car with dark glass and nobody in it. Opened again it is another car.
func open(folder: String, with := {}) -> void:
	_clear()
	sheet = sheet_of(folder)
	if with.has("pigment"): sheet.finishes.paint.pigment = with.pigment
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
	body.scan_folder = folder.path_join("scans")
	var inside: bool = with.get("inside", false)
	_model = _part(folder.path_join("body.glb.bin"))
	_model.name = "body"
	add_child(_model)
	body.setup(_model, sheet)
	if with.get("plate") and with.get("plates", true):
		for row in sheet.get("plates", []):
			if with.get("plate_size"): row = row.merged({"size": [with.plate_size.x, with.plate_size.y]}, true)
			_model.add_child(plate(row, with.plate))
	if driven: _drive(with.driver, Cabin.vector(eyes), with.get("kerb", 1))
	Surroundings.adopt(_model)
	axle = axles(sheet)
	lights = Lights.new()
	add_child(lights)
	lights.setup(sheet.get("lights", {"beam": {"at": [0, 0.62, -axle * 0.5 - 0.9], "reach": 26.0, "low": 0.21}}), with.get("kerb", 1), with.get("throws", true))
	if inside: _furnish(folder, with)


# Their eyes are where the sheet says, on the side that the country drives from. An empty seat stands beside them.
func _drive(folder: String, eyes: Vector3, kerb: int) -> void:
	eyes.x = -absf(eyes.x) * kerb
	driver = Seated.new()
	driver.open(folder)
	driver.position = eyes
	var seats := [Seated.chair(folder), Seated.chair(folder)]
	for i in 2:
		if not seats[i]: continue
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
	for node in [_model, lights, mirrors, probe, screen]:
		if node:
			remove_child(node)
			node.queue_free()
	_model = null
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
	_thrust = 0.0
	_braking = 0.0
	_sat = false
	wiper_mode = 0
	_shades = true


func _furnish(folder: String, with: Dictionary) -> void:
	var room := _part(folder.path_join("cabin.glb.bin"))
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


## The sheet of the car in that folder, a new copy each time.
static func sheet_of(folder: String) -> Dictionary:
	var read = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	assert(read is Dictionary, folder)
	return read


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
	_repair_doors()
	_last_grid = null
	_last_depth.clear()
	_bent(false)


# A flying door leaves a hidden duplicate under the same hinge. This keeps
# the car repairable even after the physical panel has left the scene.
func _repair_doors() -> void:
	for key in _repairs:
		var item: Dictionary = _repairs[key]
		if is_instance_valid(item.panel): item.panel.queue_free()
		body.parts[key] = item.pieces
		for mesh in item.pieces: mesh.visible = true
	_repairs.clear()
	# A door may have left after its mirror. Restore its meshes last.
	for key in _lost_mirrors:
		var mirror: Dictionary = _lost_mirrors[key]
		if is_instance_valid(mirror.panel): mirror.panel.queue_free()
		for finish in mirror.originals:
			var node := body.node(key, finish)
			if not node: continue
			node.mesh = mirror.originals[finish]
			node.visible = true
	_lost_mirrors.clear()


func _bent(live := true) -> void:
	if body.finishes.is_empty(): return
	var it := wreck if wreck else Wreck.new()
	if wreck == null or not wreck.whole():
		# Wheels are pushed about, and stay round.
		for key in sheet.parts:
			if sheet.parts[key].role not in ["wheel", "hub"]: continue
			for node: MeshInstance3D in body.parts.get(key, []):
				if node.material_override in body.finishes.values(): node.material_override = node.material_override.duplicate()
	var dent := live and not it._field.is_empty() and it.depth != _last_depth
	var clear := it._field.is_empty() or not live
	if it.whole(): _repair_doors()
	if it.whole() or not live:
		# Reset private tyre materials when changing between saved wrecks.
		for key in sheet.parts:
			if sheet.parts[key].role != "wheel": continue
			for finish in ["rubber", "whitewall"]:
				var tyre := body.node(key, finish)
				if tyre: tyre.material_override.set_shader_parameter("tyre_plane", Vector4.ZERO)
	it.dress(body.finishes)
	if dent or clear:
		_crumple = 0. if dent else 1.
		for mat in body.finishes.values():
			mat.set_shader_parameter("bent_fraction", _crumple)
			mat.set_shader_parameter("bent_prior", dent and _last_grid != null)
			mat.set_shader_parameter("bent_before", _last_grid if dent else null)
		_last_grid = it._picture if not it._field.is_empty() else null
		_last_depth = it.depth.duplicate()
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


static func _part(path: String) -> Node3D:
	var first := _whole(path)
	var out := first.instantiate()
	out.set_meta("kind", first)          # kept as long as one of them is there
	return out


## Whoever holds on to this has the next car of the folder at once, though no other is there. Reading one takes some hundredths of a second.
static func kept(folder: String) -> PackedScene:
	return _whole(folder.path_join("body.glb.bin"))


static func _whole(path: String) -> PackedScene:
	if not _read.has(path): _read[path] = weakref(null)
	var first: PackedScene = _read[path].get_ref()
	if first == null:
		var node := Bodywork.read(path)
		for child in node.find_children("*", "", true, false): child.owner = node
		first = PackedScene.new()
		first.pack(node)
		node.free()
		_read[path] = weakref(first)
	return first


## A pressed sheet with the place's own picture on it.
static func plate(row: Dictionary, picture: Texture2D) -> MeshInstance3D:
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


func _place(dt: float, sprung := true) -> void:
	if _crumple < 1. and dt > 0.:
		_crumple = minf(1., _crumple + dt / CRUMPLE_SECONDS)
		var progress := 1. - (1. - _crumple) * (1. - _crumple)
		for mat in body.finishes.values():
			mat.set_shader_parameter("bent_fraction", progress)
			if _crumple == 1.: mat.set_shader_parameter("bent_before", null)
	# On a free chassis the tyre and suspension already change the pose.
	_model.transform = springs.body() if sprung else Transform3D.IDENTITY
	if sprung and wreck: _model.transform *= wreck.lean()
	# The body rides its springs, and the wheels stay on the ground.
	var planted := _model.transform.affine_inverse()
	var tangent := tan(wheel_angle)
	for key in sheet.parts:
		var part: Dictionary = sheet.parts[key]
		var at := Cabin.vector(part.pivot) if part.has("pivot") else Vector3.ZERO
		var turned := Basis()
		var shift := Vector3.ZERO
		match part.role:
			"wheel", "hub":
				# Every wheel stands at right angles to the one point that the car turns round, on the line of the rear axle.
				var along: float = 1.0 + at.x * tangent / axle
				var across := tangent if at.z < 0.0 else 0.0
				var angle := Vector2.ZERO
				if wreck:
					var wheel: String = key.replace("hub", "wheel")
					shift = wreck.wheel(wheel)
					angle = Wreck.alignment(shift, at.x)
					if wreck.flat.has(wheel): shift.y -= Wreck.SAG
				var steer := atan2(across, along) * (1. - .75 * absf(angle.y) / .25)
				turned = Basis(Vector3.UP, steer + angle.x) * Basis(Vector3.BACK, angle.y)
				if part.role == "wheel":
					_spin[key] = fmod(_spin.get(key, 0.0) - speed * dt * Vector2(along, across).length() / part.radius, TAU)
					turned *= Basis(Vector3.RIGHT, _spin[key])
					if wreck and wreck.flat.has(key):
						# Move the contact plane into the rotating wheel's space.
						# Keep the rigid hub and rim round.
						var down := turned.transposed() * Vector3.DOWN
						var plane := Vector4(down.x, down.y, down.z, down.dot(at) + part.radius - Wreck.SAG)
						for finish in ["rubber", "whitewall"]:
							var tyre := body.node(key, finish)
							if tyre: tyre.material_override.set_shader_parameter("tyre_plane", plane)
			"steering": turned = Basis(Cabin.vector(part.axis).normalized(), rim_angle(wheel_angle))
			"door":
				var open_angle: float = part.angle * doors.get(key, 0.0)
				turned = Basis(Vector3.UP, open_angle)
				if open_angle != 0. and wreck:
					# A loose door swings about the displaced hinge.
					var bend := wreck.at(at)
					at += bend
					turned *= Basis(Vector3.RIGHT, minf(bend.length(), .18) * absf(open_angle))
			_: continue
		var there := Transform3D(turned, at - turned * at)
		if part.role in ["wheel", "hub"]:
			there.origin += shift
			there = planted * there
		for node in body.parts.get(key, []): node.transform = there


## The rim, radians to the left. Hands stay on it, so a quarter turn stands for the whole lock, and small angles at speed still show.
static func rim_angle(wheels: float, lock := 0.54) -> float:
	return signf(wheels) * 0.75 * minf(1.0, log(1.0 + 26.0 * absf(wheels)) / log(1.0 + 26.0 * lock))


## Every drawn frame. `now`: `awake` with somebody at the wheel, `turn` -1 left, 1 right or 2 both, `daylight` and `rain` from 0 to 1,
## `lamps` 0 by itself, 1 on, 2 off, `inside` while the eye is in the car, `reversing`, `slowing` if the caller knows better,
## `cut` when the eye has just jumped, `page` for how light the screen's picture is.
func show_at(dt: float, camera: Camera3D, now := {}) -> void:
	var awake: bool = now.get("awake", true)
	var inside: bool = now.get("inside", false) and cabin != null
	var daylight: float = now.get("daylight", 1.0)
	# A car that slows by itself lights its brake lamps too, from about a tenth of g.
	_braking = 0.29 if _thrust * signf(speed) < -1.0 or absf(speed) < 0.1 else maxf(0.0, _braking - dt)
	var slowing: bool = now.get("slowing", _braking > 0.0)
	body.weather(now.get("rain", 0.0))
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
	if not cabin: return
	var toward: Vector3 = global_basis.inverse() * rig.sun.global_basis.z
	cabin.daylight(rig.sky_light(), rig.sun_light(), toward, rig.sun.visible, ground)
	cabin.adapt(2.0 if _sat else 1.0, 0.35 if _sat else 0.0)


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
