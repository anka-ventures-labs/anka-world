extends Node3D
## One car from its folder of files: body, cabin, wheels that roll and steer, springs, lamps, doors and the driver's eye.
## It knows no car by name. What a sheet leaves out is left out here.
##
##   var car := Motorcar.new()
##   add_child(car)
##   car.open("res://assets/cars/model_y")          # sheet.json, body.glb.bin and, if it is there, cabin.glb.bin
##   func _process(dt):
##       car.transform = driver.stand(dt)
##       car.roll(dt, driver.speed(), driver.wheel_angle, yaw)
##       car.lamps({"on": true, "night": 0.0, "slow": braking, "turn": -1})
##       car.daylight(rig)
##   camera.global_transform = car.seat(Vector2(look_yaw, look_pitch))

const Bodywork := preload("bodywork.gd")
const Cabin := preload("cabin.gd")
const Chassis := preload("chassis.gd")
const Surroundings := preload("surroundings.gd")
const AMBER := Color(1.0, 0.36, 0.02)
const WHITE := Color(0.96, 0.98, 1.0)
const RED := Color(1.0, 0.07, 0.03)
# How hard the low beam shines on a night that the light rig has exposed for, from Malibu's car.
const LOW_BEAM := 161.0

var sheet := {}
var body := Bodywork.new()
var cabin: Cabin
var chassis := Chassis.new()
var shell := Node3D.new()
## Of the driver, in car metres. From the sheet's cabin.eye, or over the first seat.
var eye := Vector3(-0.39, 1.34, 0.2)
var axle := 2.8
var track := 1.6
## Where its nose is, along Z, and where its tail.
var ends := Vector2(-2.3, 2.3)
var lever := 0.56
## 0 shut to 1 open, by part.
var doors := {}
var beam: SpotLight3D
var probe: ReflectionProbe
var spin := {}
var _planted := Transform3D()


static var _read := {}
static var _lock := Mutex.new()


## A model file, read once however many cars are made of it. May be called on another thread beforehand.
static func fetch(path: String) -> Node3D:
	_lock.lock()
	var known: Node3D = _read.get(path)
	_lock.unlock()
	if known: return known
	var made := Bodywork.read(path)
	_lock.lock()
	_read[path] = made
	_lock.unlock()
	return made


## Lets go of the files read. Cars that stand keep theirs.
static func forget() -> void:
	for path in _read: _read[path].free()
	_read.clear()


## Without `inside` it leaves out the cabin, for a car that nobody will sit in. False if there is no car in the folder.
func open(folder: String, inside := true) -> bool:
	var read = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json"))) if FileAccess.file_exists(folder.path_join("sheet.json")) else null
	if not read is Dictionary or not FileAccess.file_exists(folder.path_join("body.glb.bin")): return false
	sheet = read
	add_child(shell)
	body.scan_folder = folder.path_join("scans")
	var outside: Node3D = fetch(folder.path_join("body.glb.bin")).duplicate()
	shell.add_child(outside)
	body.setup(outside, sheet)
	Surroundings.adopt(outside)
	if inside and sheet.has("cabin") and FileAccess.file_exists(folder.path_join("cabin.glb.bin")):
		var within := Bodywork.read(folder.path_join("cabin.glb.bin"))
		shell.add_child(within)
		body.setup(within, sheet)
		Cabin.seat(body, sheet.cabin.get("seats", []))
		cabin = Cabin.new()
		cabin.setup(body, sheet.cabin)
		Surroundings.adopt(within, Surroundings.INSIDE)
		if sheet.cabin.get("seats", []): eye = Cabin.vector(sheet.cabin.seats[0]) + Vector3(0, 1.34, -0.13)
		if sheet.cabin.has("eye"): eye = Cabin.vector(sheet.cabin.eye)
	_measure()
	return true


func _measure() -> void:
	var front := []
	var rear := []
	for name in sheet.get("parts", {}):
		var part: Dictionary = sheet.parts[name]
		if part.role == "wheel": (front if part.pivot[2] < 0.0 else rear).append(part.pivot)
	if front and rear:
		axle = absf(front[0][2] - rear[0][2])
		track = absf(front[0][0] - front[-1][0]) if front.size() > 1 else 0.0
	for node: MeshInstance3D in body.parts.get("body", []):
		var box := node.mesh.get_aabb()
		ends = Vector2(minf(ends.x, box.position.z), maxf(ends.y, box.end.z)) if node != body.parts.body[0] else Vector2(box.position.z, box.end.z)


## Paint of another colour: a name from the sheet's `paints`, or {pigment, metal, flake}.
func paint(what) -> void:
	var row = sheet.get("paints", {}).get(what) if what is String else what
	if not row or not body.finishes.has("paint"): return
	for key in row:
		var value = row[key]
		body.finishes.paint.set_shader_parameter(key, Color(value) if value is String else value)


## What its paint mirrors. One picture of the street for this car alone: only for the player's.
func mirror_street() -> void:
	probe = Surroundings.new()
	add_child(probe)
	probe.setup(Vector3(2.0, 1.6, 4.8), Vector3(0, 0.8, 0))


## Wheels, steering wheel and springs. `angle` of the front wheels, 1 is left, `rim` what the steering wheel is turned by.
func roll(dt: float, speed: float, angle: float, yaw: float, parked := false, rim := NAN) -> void:
	chassis.update(dt, speed, yaw, lever, parked)
	shell.transform = chassis.body()
	_planted = shell.transform.affine_inverse()
	for name in sheet.get("parts", {}):
		var part: Dictionary = sheet.parts[name]
		var pivot := Cabin.vector(part.get("pivot", [0, 0, 0]))
		var turn := Basis.IDENTITY
		match part.role:
			"wheel", "hub":
				# Every wheel turns about one point on the line of the rear axle, so the inner one steers more.
				var tangent := tan(angle)
				var along: float = 1.0 + pivot.x * tangent / axle
				var across := tangent if pivot.z < 0.0 else 0.0
				turn = Basis(Vector3.UP, atan2(across, along))
				if part.role == "wheel":
					spin[name] = fmod(spin.get(name, 0.0) - speed * dt * Vector2(along, across).length() / part.radius, TAU)
					turn *= Basis(Vector3.RIGHT, spin[name])
				_put(name, _planted * Transform3D(turn, pivot - turn * pivot))
			"steering": _put(name, Cabin.turned(part, angle * 13.0 if is_nan(rim) else rim))
			"door":
				turn = Basis(Vector3.UP, part.angle * smoothstep(0.0, 1.0, doors.get(name, 0.0)))
				_put(name, Transform3D(turn, pivot - turn * pivot))


func _put(part: String, to: Transform3D) -> void:
	for node in body.parts.get(part, []): node.transform = to


## `on`: it is driven. `night` 0 by day to 1. `slow`: brake lamps. `turn`: -1 left, 1 right, 2 both, timed by the caller.
## `back`: reversing. `throw`: false for a car whose lamps glow and light nothing, which costs far less.
func lamps(now: Dictionary) -> void:
	var on: bool = now.get("on", false)
	var night: float = now.get("night", 0.0) if on else 0.0
	var turn: int = now.get("turn", 0)
	var slow: bool = now.get("slow", false)
	var tail: float = 0.8 if on else 0.0
	var brakes := body.finishes.has("brake")
	body.light("drl", 2.2 if on else 0.0, WHITE)
	body.light("beam", 5.0 * smoothstep(0.1, 0.4, night), WHITE)
	body.light("tail", 2.4 if slow and not brakes else tail, RED)
	body.light("brake", 2.6 if slow else 0.0, RED)
	body.light("reverse", 2.4 if now.get("back", false) else 0.0, WHITE)
	body.light("turn", 3.0 if turn else 0.0, AMBER)
	for side in ["l", "r"]:
		var lit := turn == 2 or turn == (-1 if side == "l" else 1)
		body.light("turn-" + side, 3.0 if lit else 0.0, AMBER)
		body.light("turn-f" + side, 3.0 if lit else (2.2 if on else 0.0), AMBER if lit else WHITE)
		body.light("turn-r" + side, 3.0 if lit else (2.4 if slow else tail), AMBER if lit else RED)
	if night > 0.05 and beam == null and now.get("throw", true): _headlight()
	if beam:
		beam.visible = night > 0.05
		beam.light_energy = LOW_BEAM * night


func _headlight() -> void:
	beam = SpotLight3D.new()
	# In front of everything of its own, or its bumper would stand in the light.
	var nose := ends.x - 0.06
	beam.position = Vector3(0, 0.62, nose)
	beam.rotation.x = atan2(0.21 - 0.62, 26.0 + nose)
	beam.spot_angle = 33.8
	beam.spot_range = 84.0
	beam.spot_attenuation = 1.24
	beam.spot_angle_attenuation = 2.0
	beam.light_color = Color("f4f8ff")
	beam.light_projector = ImageTexture.create_from_image(pattern())
	beam.shadow_enabled = true
	# Its own nose is not in its way.
	beam.light_cull_mask = 0xFFFFF & ~(Surroundings.LAYER | Surroundings.INSIDE)
	add_child(beam)


## What a low beam throws: bright below a line that rises on the side of the pavement, for driving on the right.
static func pattern() -> Image:
	var image := Image.create(256, 256, false, Image.FORMAT_RGB8)
	for j in 256:
		var y := j / 128.0 - 1.0
		for i in 256:
			var x := i / 128.0 - 1.0
			var cut := smoothstep(-0.033, 0.052, y + 0.058 + 0.05 * x)
			var value := sqrt((0.045 + 0.955 * cut) * (0.47 + 0.53 * exp(-4.0 * x * x - 7.0 * y * y)))
			image.set_pixel(i, j, Color(value, value, value))
	image.generate_mipmaps()
	return image


## Light from lighting/light_rig.gd for the cabin. `within`: the eye is inside and has opened to it.
func daylight(rig, within := false, picture := 0.3) -> void:
	if not cabin: return
	var level: float = rig.profile.sun_gain * rig.gain
	var to: Vector3 = rig.sun_direction
	var sky: Vector3 = rig.skylight * level + rig.direct * (rig.cover * rig.profile.overcast_transmission * maxf(to.y, 0.0) * level)
	var sun: Vector3 = rig.direct * (level * (1.0 - rig.cover) * (1.0 - rig.cover) * rig.sun_access)
	cabin.daylight(sky, sun, global_basis.inverse() * to, to.y > 0.0)
	cabin.adapt(2.0 if within else 1.0, 0.35 if within else 0.0)
	var night := 1.0 - smoothstep(-0.05, 0.2, to.y)
	cabin.glow(Vector3(1.0, 0.42, 0.16) * lerpf(0.25, 1.3, night), Vector3(0.93, 0.97, 1.0) * picture)
	body.light("in-strip", 0.9, Color(1.0, 0.42, 0.16))
	if probe: probe.sync(level, false)


## Where the driver looks from. `look` is yaw and pitch in the car. Whoever looks back leans past the headrest.
func seat(look := Vector2.ZERO) -> Transform3D:
	var back := (1.0 - cos(look.x)) * 0.5
	var left := sin(look.x)
	var at := eye + Vector3((-eye.x) * back * 0.96 - 0.09 * left, 0, -back * 0.061)
	at = chassis.body() * (at + Vector3(chassis.sway, 0, chassis.surge))
	var angles := Vector3(look.y + chassis.pitch * 0.5, look.x, chassis.roll * 0.41 + chassis.heave * 0.14)
	return global_transform * Transform3D(Basis.from_euler(angles), at)


## In front of the driver's door, on the ground: where somebody gets in and out.
func door() -> Vector3:
	return global_transform * Vector3(signf(eye.x) * (track * 0.5 + 0.75), 0, eye.z - 0.35)
