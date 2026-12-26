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
	var noon: Vector3 = scene.rig.sun_direction
	scene.clock.hour = 0.0
	scene.light()
	# Near the poles it may be up at midnight, or down at noon.
	check(noon.distance_to(scene.rig.sun_direction) > 0.2 and scene.rig.sun_direction.is_equal_approx(scene.clock.sun()), "The sun does not follow the clock")

	press(scene, "time")
	check(scene.clock.hour != 0.0, "The clock does not go on to the next light")
	press(scene, "guide")
	press(scene, "dial")
	scene.hud.dial.rain_changed.emit(0.7)
	for i in 5: await process_frame
	check(scene.hud.guide.visible and scene.hud.dial.visible and scene.drops.visible and scene.wet.amount > 0.0, "Keys, guide, rain")
	var makers: Array = scene.place.get("credits", []) + ([scene.ride.fleet.credits()] if scene.ride else [])
	if scene.parked: makers += Array(scene.hud.Fleet.thanks(scene.parked.folders()).split("\n"))
	for maker in makers: check(maker == "" or scene.hud.credit.text.contains(maker), "Not beside the guide: " + maker)
	if scene.parked:
		# The makers of parked cars are named without a car of one's own as well.
		var ride = scene.ride
		scene.ride = null
		check(scene.parked.cars.is_empty() or scene.hud.thanks().contains(scene.hud.Fleet.thanks(scene.parked.folders())), "Nobody thanks the makers of the parked cars")
		scene.ride = ride
	if FileAccess.file_exists("res://data/people.json"):
		check(scene.visitors != null, "Nobody reads data/people.json")
	if FileAccess.file_exists("res://data/gathering.json"):
		check(scene.gathering != null and not scene.gathering.parties.is_empty(), "Nobody comes by data/gathering.json")
	if scene.visitors:
		var one = scene.visitors.people[0] if scene.visitors.people else null
		var row: float = one.get_instance_shader_parameter("row") if one else 0.0
		for i in 5: await process_frame
		check(one != null and one.get_instance_shader_parameter("row") != row, "Nobody of data/people.json stands there, or nobody moves")
	var thanked: Rect2 = scene.hud.credit.get_rect()
	check(not thanked.intersects(scene.hud.hint.get_rect()) and Rect2(Vector2.ZERO, root.get_visible_rect().size).encloses(thanked), "The credits cover the hint, or leave the window: %s" % thanked)
	press(scene, "guide")
	press(scene, "dial")
	press(scene, "radio")
	check(scene.hud.notice.text != "", "It says so if there is no music")
	if not scene.town:
		# Saved in streets that are gone by now, below their sea.
		scene.restore(scene.snapshot().merged({"at": Vector3(-1000, -6, -520)}, true))
		check(not is_nan(scene.walker.ground.floor_height_at(scene.walker.body)), "Whoever was in a town that is gone stands on this floor")
	var drives: bool = scene.ride != null
	if drives: await drive(scene)
	elif scene.town and FileAccess.file_exists(scene.CAR + "/sheet.json"): check(false, "There is a town and a car, and nobody drives")
	await process_frame
	var kept: Dictionary = scene.snapshot()
	check(scene.keep.write("auto", kept), "A game is saved")
	scene.free()
	scene = open(saves)
	await process_frame
	var now: Dictionary = scene.snapshot()
	check(scene.keep.trouble == "", scene.keep.trouble)
	check(now.at.distance_to(kept.at) < 1.0 and is_equal_approx(now.hour, kept.hour) and now.rain == kept.rain and now.ride.get("seated") == kept.ride.get("seated"), "And comes back, %s for %s" % [now, kept])
	if drives: await without(scene, saves)
	else: scene.free()
	for file in DirAccess.get_files_at(saves.get_base_dir()): DirAccess.remove_absolute(saves.get_base_dir().path_join(file))
	DirAccess.remove_absolute(saves.get_base_dir())
	# Sounds that were just stopped let go of their streams a moment later.
	await create_timer(0.2).timeout
	if ok: print("START OK, on foot%s" % (" and at the wheel" if drives else ""))
	quit(0 if ok else 1)


func drive(scene) -> void:
	var ride = scene.ride
	if scene.place.get("destruction", true):
		check(ride.wrecks != null and ride.wrecks.flight_mask == 1 and scene.ruins != null, "No physical street or damage receiver")
		await physics_frame
		await physics_frame
		check(scene.hulls.bodies.has("own"), "The player has no collision hull")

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


# A save outlives a day without its car, and one that lacks something still opens.
func without(scene, saves: String) -> void:
	var there: Transform3D = scene.ride.driver.pose
	scene.ride.free()
	scene.ride = null
	for i in 2: check(scene.keep.write("auto", scene.snapshot()), "It is saved without a car")
	scene.free()
	scene = open(saves)
	await process_frame
	check(scene.ride.driver.pose.origin.distance_to(there.origin) < 1.0, "The car is where it was before it was gone")
	var less: Dictionary = scene.snapshot()
	less.erase("held")
	less.rain = "wet"
	less.hour = 9.5
	scene.keep.write("auto", less)
	scene.free()
	scene = open(saves)
	await process_frame
	check(absf(scene.clock.hour - 9.5) < 0.1 and scene.ride.driver.pose.origin.distance_to(there.origin) < 1.0 and scene.keep.trouble != "", "What a save lacks costs nothing else")
	# Asked back on the road and out of the car before it is dark: nobody is run over.
	if scene.state() == "foot":
		scene.ride.arm = 50.0
		press(scene, "enter")
	press(scene, "rescue")
	press(scene, "leave")
	check(scene.state() == "foot", "Out")
	for i in 90: await process_frame
	check(scene.ride.away(scene.walker.body) > 0.2, "The car stays off whoever has just got out, %.2f" % scene.ride.away(scene.walker.body))
	scene.free()
