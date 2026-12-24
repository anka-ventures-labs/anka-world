extends SceneTree
# Draws hands on built weapons, for eyes: each weapon from the player at the hip and aimed, and each hand close by. With --film what the hands do:
#
#   godot --path . --audio-driver Dummy --script tests/anka_hands_views.gd -- MODELS OUT field ak pistol9 ...
#   godot --path . --audio-driver Dummy --script tests/anka_hands_views.gd -- MODELS OUT field --film bolt_300wm:bolt pistol9:reload dao:light grenade_frag:throw
#
# MODELS is the folder that tools/weapons/build.py filled, `field` a person of assets/hands. One picture for each weapon, a row of views. Needs a graphics device.
const Hands := preload("res://addons/anka_world/weapons/hands.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Blade := preload("res://addons/anka_world/weapons/blade.gd")
const SHEETS := "res://addons/anka_world/weapons/sheets/"
const SIZE := Vector2i(480, 320)
const FRAMES := 9 # of a film
const DT := 1.0 / 120.0
var stage := SubViewport.new()
var camera := Camera3D.new()
var hands: Hands
var model: Node3D
var other: Node3D
var sheet: Dictionary
var id := ""


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 4 or DirAccess.make_dir_recursive_absolute(args[1]) != OK:
		push_error("Give the models, a folder for the pictures, a person and weapons.")
		quit(1)
		return
	build()
	if not hands.wear("res://assets/hands/" + args[2]):
		quit(1)
		return
	for name in args.slice(3):
		if name == "--film": continue
		id = name.get_slice(":", 0)
		if not take(args[0]):
			push_error("Cannot read " + id)
			quit(1)
			return
		if ":" in name: await film(name.get_slice(":", 1), args[1])
		else: await still(args[1])
		hands.take(null)
		model.free()
		if other: other.free()
		other = null
	quit()


func build() -> void:
	stage.size = SIZE
	stage.own_world_3d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.msaa_3d = Viewport.MSAA_4X
	root.add_child(stage)
	var rig := Rig.new()
	stage.add_child(rig)
	rig.setup()
	rig.sun_direction = Vector3(-0.35, 0.72, 0.55).normalized()
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 5.0
	rig.update_light()
	rig.update_sky()
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	stage.add_child(world)
	camera.near = 0.01
	stage.add_child(camera)
	hands = Hands.new()
	stage.add_child(hands)


func take(folder: String) -> bool:
	if not FileAccess.file_exists(SHEETS + id + ".json"): return false
	sheet = JSON.parse_string(FileAccess.get_file_as_string(SHEETS + id + ".json"))
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(folder.path_join(id + ".gltf"), state) != OK: return false
	model = doc.generate_scene(state)
	stage.add_child(model)
	if sheet.get("set", "") == "twin":
		other = doc.generate_scene(state)
		stage.add_child(other)
	for name in ["Scabbard", "Suppressor"]:
		var part := model.find_child(name, true, false) as Node3D
		if part and (name == "Scabbard" or sheet.get("load", {}).get("gas", 1.75) != 0.0): part.hide()
	hands.take(model, sheet, id, other)
	return true


func put(place: Transform3D) -> void:
	model.global_transform = place
	if other: other.global_transform = Hands._mirrored(place)


func shot(from := Vector3.INF, to := Vector3.ZERO, fov := 72.0) -> Image:
	camera.fov = fov
	if from == Vector3.INF: camera.transform = Transform3D.IDENTITY
	else: camera.look_at_from_position(from, to)
	for i in 2: await process_frame
	RenderingServer.force_draw(false)
	var image := stage.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	return image


func row(images: Array, path: String) -> void:
	var sheet_ := Image.create(SIZE.x * images.size(), SIZE.y, false, Image.FORMAT_RGB8)
	for i in images.size(): sheet_.blit_rect(images[i], Rect2i(Vector2i.ZERO, SIZE), Vector2i(SIZE.x * i, 0))
	sheet_.save_png(path)


# At the hip, aimed with the finger on the trigger, and each hand from both sides.
func still(out: String) -> void:
	var places := hands.thing.places
	var images := []
	for place in ([places[0], places[1]] if sheet.has("feed") else [places[0]]):
		put(place)
		hands.eager = images.size() == 1
		for i in 40: hands.tick(0.02, Transform3D.IDENTITY)
		images.append(await shot(Vector3.INF, Vector3.ZERO, 72.0 if images.is_empty() else 50.0))
	put(places[0])
	for i in 40: hands.tick(0.02, Transform3D.IDENTITY)
	for side in 2:
		var hold: Hands.Hold = hands.thing.holds[side].get("rest")
		if not hold: continue
		var at: Vector3 = (other.global_transform if hold.second else model.global_transform) * hold.at * Vector3(0, 0.09, 0.02)
		for view in [Vector3(-0.5, 0.1, -0.15), Vector3(0.5, 0.05, -0.15)]: images.append(await shot(at + view, at, 27.0))
	row(images, out.path_join(id + ".png"))


# Nine moments, from the eye and from the side.
func film(what: String, out: String) -> void:
	var action: Action = null
	var moves: Moves = null
	var blade: Blade = null
	var place: Transform3D = hands.thing.places[0]
	var long := 1.1
	if sheet.has("feed"):
		action = Action.new(sheet)
		moves = Moves.new(model, sheet.get("moves", {}))
		var tube: bool = sheet.feed.get("tube", false)
		long = 0.3 + (sheet.feed.reload_time * (2.0 if tube else 1.0) if what == "reload" else sheet.feed.bolt_time)
		if what == "reload": action.magazine = 0 if sheet.feed.get("chambers", false) or tube else 1
	elif sheet.has("set"):
		blade = Blade.new(sheet, JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json")))
		place = blade.pose()
	var step := func(dt: float) -> void:
		if action:
			action.tick(dt)
			moves.follow(action)
			put(place * hands.present(dt, action))
		elif blade:
			blade.tick(dt, Transform3D.IDENTITY)
			model.global_transform = blade.pose()
			if other: other.global_transform = blade.pose(1)
		hands.tick(dt, Transform3D.IDENTITY, action)
	for i in 60: step.call(DT)
	if what == "reload": action.reload(90)
	elif what == "throw": hands.hurl()
	elif blade:
		blade.attack(what)
		long = blade._length() + 0.1
	else:
		action.trigger()
		action.release()
		if not sheet.feed.get("self_loading", false) and not sheet.feed.get("chambers", false):
			for i in 26: step.call(DT)
			action.work()
	var side := 1.0 if what == "bolt" and sheet.has("feed") and not hands.thing.plans.bolt[0].is_empty() else -1.0
	var middle: Vector3 = place * ((hands.thing.points.get("Grip", Vector3.ZERO) + hands.thing.points.get("Fore", hands.thing.points.get("Grip", Vector3.ZERO))) / 2.0)
	var images := [[], []]
	var time := 0.0
	for i in FRAMES:
		while time < long * i / (FRAMES - 1):
			step.call(DT)
			time += DT
		images[0].append(await shot())
		images[1].append(await shot(middle + Vector3(0.75 * side, 0.15, 0.0), middle + Vector3(0, -0.08, 0), 55.0))
	row(images[0], out.path_join("%s_%s_eye.png" % [id, what]))
	row(images[1], out.path_join("%s_%s_side.png" % [id, what]))
