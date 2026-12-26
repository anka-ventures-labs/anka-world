extends Node3D
# The smallest place that has everything: light from its latitude, a ground, walls, somebody to walk, a clock and rain, keys with their hints, photographs
# and saves. With a town from atum/tools/streets in data/town it stands in the real streets, with traffic, and with assets/cars/model_y there is a car
# to get into. With assets/sounds/everyday it can be heard. Take out what this place does not want.
# How the town looks comes from a finish pack until somebody has measured it: data/place.json, `finish`.
#   -- --capture FOLDER [--only ID,ID] [--size 640x360] [--views FILE]   draws data/views.json, or some of it, or another list, into FOLDER and leaves

const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Clock := preload("res://addons/anka_world/lighting/clock.gd")
const Rain := preload("res://addons/anka_world/weather/rain.gd")
const Wet := preload("res://addons/anka_world/weather/wet.gd")
const Ground := preload("res://addons/anka_world/walking/ground.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Parked := preload("res://addons/anka_world/streets/lot_cars.gd")
const Visitors := preload("res://addons/anka_world/people/visitors.gd")
const Gathering := preload("res://addons/anka_world/people/gathering.gd")
const Dash := preload("res://addons/anka_world/streets/dash.gd")
const Finish := preload("res://addons/anka_world/finish/finish.gd")
const Threads := preload("res://addons/anka_world/threads.gd")
const Life := preload("res://addons/anka_world/streets/life.gd")
const Hud := preload("hud.gd")
const Ears := preload("ears.gd")
const Keep := preload("res://addons/anka_world/interface/keep.gd")
const Panel_ := preload("res://addons/anka_world/display/panel.gd")
const Frame := preload("res://addons/anka_world/lab/frame.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const WALK := 1.35      # metres a second, a usual walking speed
const RUN := 3.2
const TOWN := "res://data/town"
const FINISH := "res://data/finish"
const CAR := "res://assets/cars/model_y"

var place: Dictionary
var yaw := 0.0
var pitch := 0.0
var rain := 0.0
var rig := Rig.new()
var clock: Clock
var drops := Rain.new()
var wet := Wet.new()
var walker := Walker.new()
var camera := Camera3D.new()
var town: Town
## What the streets are dressed in, or null.
var finish: Finish
## Everybody else in the streets, or null.
var life: Life
var ride: Ride
var dash: Dash
var parked: Parked
var visitors: Visitors
var beside: Array = []
var gathering: Gathering
var hud: Hud
var ears: Ears
var keep: Keep
var saves := "user://game"
# The last save as it was read, with what this place has no use for today.
var kept := {}
var _sky := 0.0
var _sight := 0


func _ready() -> void:
	# On another thread, while the town is made ready.
	if DirAccess.dir_exists_absolute(CAR): Ride.Car.ahead(CAR)
	place = JSON.parse_string(FileAccess.get_file_as_string("res://data/place.json"))
	facts()
	clock = Clock.new(place.latitude.value, place.declination.value, place.hour)
	add_child(rig)
	rig.setup({"distance": 1.0, "even_sky": true, "atmosphere": {"aerosol_depth": place.aerosol_depth.value}})
	rig.sun.shadow_enabled = true
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	add_child(world)
	add_child(drops)
	drops.setup()
	build()
	camera.fov = 62.0
	camera.near = 0.05
	camera.far = 4000.0
	add_child(camera)
	light(true)
	var args := OS.get_cmdline_user_args()
	if args.has("--capture"):
		# A picture stands still. Nothing else may stop the game: it can also be played where no window draws it.
		set_process(false)
		capture.call_deferred(args[args.find("--capture") + 1])
		return
	Panel_.fit(get_window(), Vector2i(1280, 720))
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	ears = Ears.new()
	add_child(ears)
	ears.setup(self)
	hud = Hud.new()
	add_child(hud)
	hud.setup(self)
	keep = Keep.new(saves)
	restore(keep.read("auto", snapshot()))
	if keep.trouble: hud.say(keep.trouble)
	# The first frame is drawn before the first _process.
	camera.position = walker.eye(yaw)
	camera.rotation = Vector3(pitch, yaw, 0)


# Whoever closes the game right after something new came into view would wait for ever.
func _exit_tree() -> void: Threads.settle()


# What the town and its finish know better than a stand-in.
func facts() -> void:
	if not FileAccess.file_exists(TOWN + "/town.json"): return
	if place.latitude.from.begins_with("stand-in"):
		place.latitude = {"value": JSON.parse_string(FileAccess.get_file_as_string(TOWN + "/town.json")).latitude, "from": "the map"}
	finish = Finish.new()
	add_child(finish)
	# For weak hardware: -- --cheap, and -- --middle between both.
	finish.cheap = OS.get_cmdline_user_args().has("--cheap")
	finish.middle = OS.get_cmdline_user_args().has("--middle")
	if not finish.open(FINISH, "res://assets/finish"):
		push_warning("The town is undressed: flat colours, an empty sky, no trees, dark at night. atum/PLAYBOOK.md, 'Finished by default'")
		finish.free()
		finish = null
		return
	print("Dressed with stand-ins: ", finish.stand_ins())
	if place.aerosol_depth.from.begins_with("stand-in"): place.aerosol_depth.value = finish.how.sky.aerosol_depth


func build() -> void:
	# One definition draws a thing and stops the walker.
	var ground := Ground.new()
	if FileAccess.file_exists(TOWN + "/town.json"):
		town = Town.new()
		add_child(town)
		# Your own surfaces go here, by finish, each through wet.over() so that rain wets it.
		if finish: finish.dress(town)
		else: town.materials = {"road": plain(Color(0.2, 0.2, 0.21), {"level": true}), "pavement": plain(Color(0.42, 0.41, 0.39), {"level": true}), "wall": plain(Color(0.66, 0.6, 0.5), {"puddles": 0.0})}
		town.open(TOWN)
		ground = town.footing
		if finish:
			finish.furnish(ground)
			finish.sky(rig)
			rig.profile.land = finish.land()
		# Real streets need no stand-ins.
		place.floors = place.floors.filter(func(f): return f.from != "stand-in")
		for name in place.blocks.keys():
			if place.blocks[name].from == "stand-in": place.blocks.erase(name)
	ground.floors = place.floors
	for f in place.floors:
		box(Vector3((f.min_x + f.max_x) * 0.5, f.y - 0.1, (f.min_z + f.max_z) * 0.5),
			Vector3(f.max_x - f.min_x, 0.2, f.max_z - f.min_z), Color(0.32, 0.31, 0.29))
	for name in place.blocks:
		var b: Dictionary = place.blocks[name]
		ground.blocks[name] = {"at": vector(b.at), "size": vector(b.size)}
		box(vector(b.at), vector(b.size), Color(0.62, 0.55, 0.42))
	# Cars that a photograph shows beside the road: atum/tools/measuring/along.py.
	if town and FileAccess.file_exists("res://data/parked.json"): beside = JSON.parse_string(FileAccess.get_file_as_string("res://data/parked.json"))
	if beside and not finish: stand_beside()
	# People who look round, talk or take pictures there: addons/anka_world/people/visitors.gd.
	if FileAccess.file_exists("res://data/people.json"):
		visitors = Visitors.new()
		add_child(visitors)
		visitors.set_down(JSON.parse_string(FileAccess.get_file_as_string("res://data/people.json")), "res://assets/people/lookout", ground)
	# A beach or a market that fills and empties with the hours: addons/anka_world/people/gathering.gd.
	if FileAccess.file_exists("res://data/gathering.json"):
		gathering = Gathering.new()
		add_child(gathering)
		gathering.set_down(JSON.parse_string(FileAccess.get_file_as_string("res://data/gathering.json")), "res://assets/people", ground)
	walker.setup(ground)
	var start := vector(place.start.at)
	if town: start = town.footing.standing(start)
	if not start.is_finite():
		push_error("Nobody can stand anywhere near the start")
		start = Vector3.ZERO
	walker.place(start)
	yaw = place.start.yaw
	# Read on another thread while everybody comes alive.
	if town: town.ahead(start)
	if finish: come_alive(start)
	# Where traffic and people live, they look after these cars too.
	if beside and not parked and not (life and life.stood): stand_beside()
	if town and FileAccess.file_exists(CAR + "/sheet.json"): drive_in(start)
	if town: town.fill(start)
	if finish: finish.fill(start)


# People, scooters and traffic, out of whatever cars, bikes and people lie in assets/. How many is the pack's guess until somebody has counted.
func come_alive(start: Vector3) -> void:
	life = Life.new()
	add_child(life)
	if not life.setup(town, finish.life(camera, "res://assets", CAR).merged({"stood": beside})):
		life.free()
		life = null
		return
	life.fill(start)


func stand_beside() -> void:
	parked = Parked.new()
	add_child(parked)
	parked.beside(beside, "res://assets/cars", town.footing)


func drive_in(start: Vector3) -> void:
	ride = Ride.new()
	add_child(ride)
	# Count a film of the real street for how many, which and how they drive: addons/anka_world/streets/README.md.
	var what := {"own": CAR, "cars": int(place.get("cars", 20))}
	if parked: what.parked = parked.bodies()
	if finish: what.mirror = finish.mirror
	if life: what.merge({"traffic": life.traffic, "models": [], "cars": 0}, true)
	if not ride.setup(town, what):
		ride.free()
		ride = null
		return
	if not ride.park(start):
		push_warning("No room for a car within 150 m of the start")
		ride.free()
		ride = null
		return
	# Whoever begins in sight of the car begins at its door.
	var door := ride.leave()
	if door.distance_to(start) < 15.0: walker.place(door)
	dash = Dash.new()
	dash.setup(ride)


# The car drives by itself to the next of the places worth seeing, `sights` in data/place.json, and without any to somewhere far off.
func show_round() -> bool:
	for i in place.get("sights", []).size():
		var to := vector(place.sights[(_sight + i) % place.sights.size()])
		if to.distance_to(ride.car.position) < 60.0 or not ride.go(to): continue
		_sight += i + 1
		return true
	return ride.wander()


static func vector(v: Array) -> Vector3:
	return Vector3(v[0], v[1], v[2])


func plain(colour: Color, how := {}) -> Material:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = colour
	mat.roughness = 0.9
	return wet.over(mat, how)


func box(at: Vector3, size: Vector3, colour: Color) -> void:
	var node := MeshInstance3D.new()
	node.mesh = BoxMesh.new()
	node.mesh.size = size
	node.position = at
	node.material_override = plain(colour)
	add_child(node)


# The sky is drawn anew when somebody could tell the difference.
func light(sky := false) -> void:
	rig.sun_direction = clock.sun()
	rig.cover = minf(rain * 2.0, 1.0)
	rig.update_light()
	if sky:
		rig.update_sky()
		if finish: finish.light(rig, clock.hour)


func state() -> String:
	return "car" if ride and ride.seated else "foot"


# What a key does, by its name in hud.gd.
func act(id: String) -> void:
	match id:
		"enter":
			if ride and ride.near(walker.body):
				ride.enter(camera)
				look(0.0)
		"leave":
			var at := ride.leave()
			if at == Vector3.INF:
				hud.say("Stop first" if absf(ride.driver.speed()) > 0.6 else "No room to get out")
				return
			walker.place(at)
			look(ride.car.rotation.y)
		"self":
			if ride.driver.driving_itself(): ride.driver.release()
			elif not show_round(): hud.say("No way leads there")
		"view": ride.outside = not ride.outside
		"rescue": hud.curtain.across(ride.rescue)
		"time":
			clock.next()
			light(true)


func look(at: float) -> void:
	yaw = at
	pitch = 0.0


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= event.relative.x * 0.0025
		pitch = clampf(pitch - event.relative.y * 0.0025, -1.4, 1.4)
		if state() == "car": yaw = clampf(yaw, -2.6, 2.6)
	elif event is InputEventMouseButton and not hud.dial.visible: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("ui_cancel"): Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _process(dt: float) -> void:
	clock.step(dt)
	_sky += dt
	rig.time += dt
	rig.toward = -camera.global_basis.z
	light(_sky > 0.25)
	if _sky > 0.25: _sky = 0.0
	wet.step(dt, rain)
	var wish: Vector2 = hud.keys.way("move", state())
	var seated := state() == "car"
	if life:
		life.hour(clock.hour)
		life.think(dt, camera.position, [{"at": walker.body, "radius": 0.4, "velocity": walker.stride.velocity}], ride == null)
	if ride: ride.step(dt, wish if seated else Vector2.ZERO, seated and hud.keys.held("brake", "car"), rain, walker.body, life.on_the_road() if life else [])
	if seated:
		camera.global_transform = ride.eye(dt, yaw, pitch)
		walker.body = ride.car.position
	else:
		walker.step(dt, wish, yaw, RUN if hud.keys.held("run", "foot") else WALK)
		camera.position = walker.eye(yaw)
		camera.rotation = Vector3(pitch, yaw, 0)
	if town: town.follow(camera.position)
	if finish:
		finish.follow(camera.position)
		finish.weather(wet)
	if life:
		life.fleet.eyes = ride.car.mirrors.eyes() if ride and ride.car.mirrors else []
		life.show_at(dt, camera, {"daylight": rig.day, "rain": rain})
	if parked: parked.sync(camera.global_position)
	if visitors: visitors.step(dt, camera.global_position)
	if gathering: gathering.step(dt, camera, Gathering.full(clock.hour, rain))
	if ride:
		dash.show_now({"hour": clock.hour, "music": ears.radio.line()})
		ride.show_at(dt, camera, {"daylight": rig.day, "rain": rain, "page": dash.page()})
		ride.car.light(rig)
	drops.sync(dt, camera.global_position, rain, rig.day)
	ears.hear(dt)
	hud.show_now(dt)
	if not keep.tick(dt, snapshot): hud.say(keep.trouble)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and keep: keep.write("auto", snapshot())


func snapshot() -> Dictionary:
	# A car that is not there today, because its files are not, is still in the save tomorrow.
	return kept.merged({"hour": clock.hour, "held": clock.held, "rain": rain, "at": walker.body, "yaw": yaw, "ride": ride.state() if ride else kept.get("ride", {})}, true)


func restore(from: Dictionary) -> void:
	if from.is_empty(): return
	kept = from
	clock.hour = from.hour
	clock.held = from.held
	rain = from.rain
	yaw = from.yaw
	if ride: ride.restore(from.ride, from.at)
	# Streets may have changed since, or be gone.
	var at: Vector3 = town.footing.standing(from.at) if town else from.at
	if at.is_finite() and not is_nan(walker.ground.floor_height_at(at)): walker.place(at)
	if town: town.fill(walker.body)
	if finish: finish.fill(walker.body)
	light(true)


# A row of data/views.json or data/drive.json, and the game goes on from there: on foot with `at` and `look`, or at the wheel with `car` and `way`, each [x, z],
# seen from behind, or with "seat": "inside" from the seat. False if it wants a car and there is none. atum/tools/play/numbers.gd and cpu.gd measure by it.
func show_view(view: Dictionary) -> bool:
	if view.has("car") and not ride: return false
	clock.hour = view.hour
	rain = view.get("rain", 0.0)
	wet.step(1.0, rain, true)
	if ride: ride.seated = view.has("car")
	if view.has("car"):
		var there := Vector3(view.car[0], 0, view.car[1])
		there.y = town.footing.floor_height_at(there)
		ride.set_down(Transform3D(Basis.looking_at(Vector3(view.way[0], 0, view.way[1])), there))
		ride.outside = view.get("seat", "behind") == "behind"
		look(0.0)
		walker.body = ride.car.position
		camera.global_transform = ride.eye(1.0)
	else:
		# Exactly there for a picture. Whoever goes on from it stands on the ground below.
		camera.look_at_from_position(vector(view.at), vector(view.look), vector(view.up) if view.has("up") else Vector3.UP)
		walker.place(camera.position)
		yaw = camera.rotation.y
		pitch = camera.rotation.x
	camera.fov = view.get("fov", 62.0)
	if town: town.fill(camera.position)
	if finish:
		finish.fill(camera.position)
		finish.weather(wet)
	if life:
		life.hour(view.hour)
		life.fill(camera.position)
	return true


func capture(folder: String) -> void:
	if DisplayServer.get_name() == "headless" or not DirAccess.dir_exists_absolute(folder):
		push_error("Capture needs a graphics device and a folder that exists")
		get_tree().quit(1)
		return
	set_process(false)
	var target := Capture.attach(get_window())
	remove_child(camera)
	var args := OS.get_cmdline_user_args()
	var only := args[args.find("--only") + 1].split(",") if args.has("--only") else PackedStringArray()
	if args.has("--size"): target.size = Vector2i(int(args[args.find("--size") + 1].get_slice("x", 0)), int(args[args.find("--size") + 1].get_slice("x", 1)))
	target.add_child(camera)
	camera.current = true
	var records := {}
	var list = JSON.parse_string(FileAccess.get_file_as_string(args[args.find("--views") + 1] if args.has("--views") else "res://data/views.json"))
	for view in list.views if list is Dictionary else list:
		if only and not only.has(view.id): continue
		if not show_view(view):
			print("Left out, there is no car: ", view.id)
			continue
		rig.toward = -camera.global_basis.z
		# The sky's light on surfaces and the shadows need a few frames after a jump in time. The first of them need no town, which takes long to draw.
		# What paint mirrors takes a face a frame, and then its blurred copies.
		var mirror: ReflectionProbe = finish.mirror if finish else null
		if life: life.complete(camera, {"daylight": rig.day, "rain": rain})
		var i := -1
		while i < 11 or mirror and i < 60 and (i < 13 or not mirror.whole()):
			i += 1
			if i == 12: mirror.about(camera.position, rig.day, true)
			for node in [town, finish, life]:
				if node: node.visible = i > 8
			light(true)
			drops.sync(1 / 60.0, camera.position, rain, rig.day)
			if life: life.show_at(1 / 60.0, camera, {"daylight": rig.day, "rain": rain})
			if parked: parked.sync(camera.position)
			if visitors: visitors.step(1 / 60.0, camera.position)
			if gathering: gathering.step(1 / 60.0, camera, Gathering.full(clock.hour, rain), true)
			if ride:
				ride.step(1 / 60.0)
				ride.show_at(1 / 60.0, camera, {"daylight": rig.day, "rain": rain})
				ride.car.light(rig)
			await Capture.draw(get_tree())
		var image := target.get_texture().get_image()
		image.convert(Image.FORMAT_RGB8)
		image.save_png(folder.path_join(view.id + ".png"))
		records[view.id] = {"hour": view.hour, "rain": rain, "plain": town.bare() if town else [],
			"calls": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), "triangles": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "lab": Frame.camera_record(camera, image)}
	FileAccess.open(folder.path_join("metrics.json"), FileAccess.WRITE).store_string(JSON.stringify(records, "  "))
	print("%d views in %s" % [records.size(), folder])
	get_tree().quit()
