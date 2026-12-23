extends SceneTree
# The starter scene: the sun comes from the place, what is drawn also stops the walker, every key does what it says, and a saved game comes back.
# With a town and a car it also drives.

var ok := true


func check(good: bool, what: String) -> void:
	if good: return
	ok = false
	push_error(what)


func _initialize() -> void:
	run.call_deferred()


func open(saves: String) -> Node3D:
	var scene: Node3D = load("res://main.tscn").instantiate()
	# Never the player's own.
	scene.saves = saves
	root.add_child(scene)
	return scene


func press(scene, id: String) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = scene.hud.keys._row(id)["keys"][0]
	e.pressed = true
	scene.hud._unhandled_key_input(e)


func run() -> void:
	var saves := OS.get_cache_dir().path_join("atum-start-%d/game" % OS.get_process_id())
	var scene := open(saves)
	await process_frame
	for name in scene.place.blocks:
		var b: Dictionary = scene.place.blocks[name]
		var middle := Vector3(b.at[0], 0, b.at[2])
		scene.walker.place(middle + Vector3(b.size[0] * 0.5 + 1.0, 0, 0))
		for i in 240: scene.walker.step(1.0 / 60, Vector2(0, 1), PI / 2, 1.35)
		var gap: float = scene.walker.body.x - middle.x - b.size[0] * 0.5
		check(gap > 0.15 and gap < 0.4, "%s was left at %.2f m" % [name, gap])
	scene.clock.held = true
	scene.clock.hour = 12.0
	scene.light()
	var noon: float = scene.rig.sun_direction.y
	scene.clock.hour = 0.0
	scene.light()
	check(noon > 0.2 and scene.rig.sun_direction.y < -0.2, "The sun does not follow the clock")

	press(scene, "time")
	check(scene.clock.hour != 0.0, "The clock does not go on to the next light")
	press(scene, "guide")
	press(scene, "dial")
	scene.hud.dial.rain_changed.emit(0.7)
	for i in 5: await process_frame
	check(scene.hud.guide.visible and scene.hud.dial.visible and scene.drops.visible and scene.wet.amount > 0.0, "Keys, guide, rain")
	press(scene, "guide")
	press(scene, "dial")
	press(scene, "radio")
	check(scene.hud.notice.text != "", "It says so if there is no music")
	if scene.ride: await drive(scene)
	await process_frame
	var kept: Dictionary = scene.snapshot()
	check(scene.keep.write("auto", kept), "A game is saved")
	scene.free()
	scene = open(saves)
	await process_frame
	var now: Dictionary = scene.snapshot()
	check(now.at.distance_to(kept.at) < 1.0 and is_equal_approx(now.hour, kept.hour) and now.rain == kept.rain and now.ride.get("seated") == kept.ride.get("seated"), "And comes back, %s for %s" % [now, kept])
	scene.free()
	for file in DirAccess.get_files_at(saves.get_base_dir()): DirAccess.remove_absolute(saves.get_base_dir().path_join(file))
	DirAccess.remove_absolute(saves.get_base_dir())
	# Sounds that were just stopped let go of their streams a moment later.
	await create_timer(0.2).timeout
	if ok: print("START OK")
	quit(0 if ok else 1)


func drive(scene) -> void:
	var ride = scene.ride
	var stand: Vector3 = scene.town.footing.standing(ride.car.global_transform * Vector3(-1.7, 0, 0.3))
	scene.walker.place(stand)
	await process_frame
	check(scene.hud.hint.text.contains("Get in") == ride.near(stand), "The hint tells when one can get in")
	ride.arm = 5.0
	press(scene, "enter")
	check(scene.state() == "car", "In the car")
	press(scene, "view")
	press(scene, "self")
	check(ride.driver.driving_itself() or scene.hud.notice.text == "No way leads there", "It drives by itself")
	for i in 60: await process_frame
	press(scene, "self")
	press(scene, "view")
	ride.driver.drive.stop()
	press(scene, "leave")
	check(scene.state() == "foot" and scene.walker.body.distance_to(ride.car.position) < 8.0, "And out again")
	press(scene, "enter")
	check(scene.state() == "car", "And in, for the saved game")
