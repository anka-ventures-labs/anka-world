extends SceneTree
# Somebody walks to a car in the invented towns of tests/streets.py, gets in, drives, is driven, and gets out:
# godot --headless --script tests/anka_ride.gd -- WORK

const Town := preload("res://addons/anka_world/streets/town.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const Dash := preload("res://addons/anka_world/streets/dash.gd")
const Curtain := preload("res://addons/anka_world/interface/curtain.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Voices := preload("res://addons/anka_world/audio/voices.gd")
const CarSound := preload("res://addons/anka_world/audio/car_sound.gd")
const AirSound := preload("res://addons/anka_world/audio/air_sound.gd")

var failed := 0
var eye := Camera3D.new()


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	printerr("FAIL ", what)


func _initialize() -> void: run.call_deferred(OS.get_cmdline_user_args()[0])


func run(work: String) -> void:
	seed(4)
	root.add_child(eye)
	for name in ["town_right", "town_left"]: trip(work.path_join(name), name + ": ")
	await curtain()
	if failed == 0: print("ANKA RIDE OK")
	quit(mini(failed, 1))


func trip(folder: String, name: String) -> void:
	var town := Town.new()
	root.add_child(town)
	town.open(folder)
	var ground := town.footing
	var ride := Ride.new()
	root.add_child(ride)
	check(ride.setup(town, {"own": "res://assets/cars/model_y", "cars": 12, "number": 3, "with": {"probe": false}, "kinds": [{"length": 1.9, "width": 0.7, "axles": 1.3}]}), name + "somebody drives here")
	var net := ride.traffic.net
	var walker := Walker.new()
	walker.setup(ground)
	walker.place(ground.standing(net.point(0, 10.0)))
	check(ride.park(walker.body), name + "a place to park")
	check(ground.body_clear(ride.driver.pose, ride._half) and ride.traffic.touched(ride.driver.pose, ride._half).is_empty(), name + "that is free")
	var lane := net.nearest(ride.car.position, -ride.car.basis.z)
	check(lane and net.way(lane.lane, lane.s).dot(-ride.car.basis.z) > 0.99 and (lane.off > 0) == (net.side == "right"), name + "at the kerb and the right way round, %s" % [lane])
	var gone: float = ride.car.position.distance_to(walker.body)
	check(gone < 80.0, name + "not far, %.0f m" % gone)

	# On foot against its side: nobody walks through a car, and whoever stands beside it can get in.
	var out: Vector3 = ride.car.global_transform * Vector3(-3.0, 0, 0)
	walker.place(ground.standing(out))
	var yaw: float = ride.car.rotation.y - PI * 0.5
	for i in 300:
		ride.step(1 / 60.0, Vector2.ZERO, false, 0.0, walker.body)
		walker.step(1 / 60.0, Vector2(0, 1), yaw, 1.4)
	var side: Vector3 = ride.car.global_transform.affine_inverse() * walker.body
	check(absf(side.x) > ride._half.x + 0.1 or absf(side.z) > ride._half.y + 0.1, name + "the car stops whoever walks into it, %s" % side)
	check(ride.near(walker.body) and not ride.near(walker.body + ride.car.basis.x * -3.0), name + "near enough to get in")

	eye.position = walker.eye(0)
	ride.enter(eye)
	check(ride.seated and not ride.near(walker.body), name + "in")
	var first := ride.eye(1 / 60.0)
	check(first.origin.distance_to(eye.position) < 0.1, name + "the eye starts where it was")
	var wide := 0.0
	for i in 60:
		ride.step(1 / 60.0)
		wide = maxf(wide, ride.car.doors["door-fl"])
		ride.eye(1 / 60.0)
	check(wide > 0.9 and ride.car.doors["door-fl"] == 0.0, name + "the door opens, and shuts")
	var seat := ride.eye(1 / 60.0, 0.3)
	check((ride.car.global_transform.affine_inverse() * seat.origin).distance_to(Vector3(-0.394, 1.34, 0.132)) < 0.2, name + "and ends in the seat")
	check(ground.bodies.is_empty(), name + "from there nothing stops anybody on foot")

	var from: Vector3 = ride.car.position
	for i in 60: ride.step(1 / 60.0, Vector2(0, 1))
	check(ride.car.position.distance_to(from) > 1.0 and ride.driver.speed() > 2.0, name + "it drives, %.1f m" % ride.car.position.distance_to(from))
	check(ride.leave() == Vector3.INF and ride.seated, name + "nobody gets out of a moving car")
	ride.outside = true
	for i in 60:
		ride.step(1 / 60.0)
		var at := ride.eye(1 / 60.0)
		eye.transform = at
		check(ground.hit(ride.car.position + Vector3.UP, at.origin, 0.2) < 0, name + "the eye behind it is in no house")
		ride.show_at(1 / 60.0, eye, {})
	check(eye.position.distance_to(ride.car.position) > 2.0 and not ride.car._sat, name + "seen from behind")
	ride.outside = false

	# By itself to a far place, whatever it takes.
	var there := {"arrived": false, "stuck": 0}
	ride.arrived.connect(func(): there.arrived = true)
	ride.stuck.connect(func(): there.stuck += 1; ride.rescue())
	check(ride.wander(), name + "somewhere to go")
	var goal: Vector3 = ride.driver.goal
	var dash := Dash.new()
	dash.setup(ride)
	dash.show_now({"hour": 9.0})
	var shown := dash._said
	dash.show_now({"hour": 9.0})
	check(dash.get_viewport() == ride.car.screen and dash.gear() == "D" and shown[0] >= 0 and is_same(dash._said, shown), name + "the screen shows it, and is only drawn again when something has changed")
	dash.show_now({"hour": 22.0})
	check(dash._said != shown and dash.page() < 0.3, name + "dark at night")
	var blinked := false
	for i in 60 * 240:
		ride.step(1 / 30.0)
		blinked = blinked or ride.driver.blink() != 0
		if there.arrived: break
	check(there.arrived and ride.car.position.distance_to(goal) < 40.0, name + "it gets there, %s, %.0f m away" % [there, ride.car.position.distance_to(goal)])
	check(blinked, name + "and says where it turns")

	var kept := ride.state()
	var stand := ride.leave()
	check(stand.is_finite() and not ride.seated and ride.away(stand) > 0.2 and ride.away(stand) < 3.0 and ground.hit(stand, stand, 0.18) < 0 and not is_nan(ground.floor_height_at(stand)), name + "out, beside it, %.2f" % ride.away(stand))
	walker.place(stand)
	var walked := 0.0
	for turn in 8:
		walker.place(stand)
		for i in 60:
			ride.step(1 / 60.0, Vector2.ZERO, false, 0.0, walker.body)
			walker.step(1 / 60.0, Vector2(0, 1), turn * PI / 4, 1.4)
		walked = maxf(walked, walker.body.distance_to(stand))
	check(walked > 0.8, name + "and free to go, %.1f" % walked)

	# Kept, and put back in another town that has a house there by now.
	ride.restore(kept)
	check(ride.seated and ride.driver.pose.is_equal_approx(kept.pose), name + "as it was saved")
	ride.restore(bytes_to_var(var_to_bytes(kept)))
	check(ride.seated, name + "from a file too")
	var w := ground.wall(0)
	ride.restore({"pose": Transform3D(Basis(), Vector3(w[0].x, 0, w[0].y))})
	check(ground.body_clear(ride.driver.pose, ride._half) and not ride.seated, name + "never in a house")

	if name.begins_with("town_right"): hear(ride)
	ride.free()
	town.free()


# Which sounds are to be heard, and how loud they are beside each other.
func hear(ride: Ride) -> void:
	var folder := "res://assets/sounds/everyday/sounds."
	var bank := Bank.open(folder + "json", folder + "bin")
	var voices := Voices.new()
	root.add_child(voices)
	voices.setup(bank, 4)
	var played := []
	var sound := CarSound.new()
	root.add_child(sound)
	sound.setup(bank, voices, ride.car)
	var air := AirSound.new()
	root.add_child(air)
	air.setup(bank)
	var listen := func(seconds: float, now: Dictionary, speed: float):
		for i in int(seconds * 60):
			ride.car.move(1 / 60.0, speed, 0.0, now.get("rain", 0.0))
			ride.car.show_at(1 / 60.0, eye, now)
			sound.sync(1 / 60.0, eye.position, now)
			air.sync(1 / 60.0, now.merged({"loss": sound.loss}))
			for player in voices._near + voices._placed:
				if player.playing and not played.has(player.stream): played.append(player.stream)
	eye.position = ride.car.position + Vector3(0, 1.3, 0)
	listen.call(1.0, {"inside": true}, 0.0)
	check(sound.beds.values().all(func(b): return b.level == 0.0) and air.beds.wind.level > 0.0, "standing still only the wind is heard")
	var shut: float = air.beds.wind.level
	listen.call(1.0, {}, 0.0)
	check(air.beds.wind.level > shut * 2.0, "and more of it outside")
	listen.call(1.5, {"inside": true}, 10.0)
	var slow: float = sound.beds.cabin_road.level
	listen.call(1.5, {"inside": true}, 30.0)
	check(slow > 0.0 and sound.beds.cabin_road.level > slow * 1.5 and sound.beds.cabin_wind.level > 0.0, "faster is louder")
	var closed: float = sound.beds.tyres.level
	ride.car.windows["pane-l"] = 1.0
	listen.call(1.5, {"inside": true}, 30.0)
	check(sound.beds.tyres.level > closed * 3.0, "an open window lets the road in")
	ride.car.windows["pane-l"] = 0.0
	played.clear()
	listen.call(1.5, {"inside": true, "rain": 0.8}, 10.0)
	check(sound.beds.rain_roof.level > 0.0 and sound.beds.tyres_wet.level > 0.0 and played.any(func(s): return bank.clips.wiper.size() > 0 and range(bank.clips.wiper.size()).any(func(i): return bank.stream("wiper", i) == s)), "rain on the roof, wet tyres and wipers")
	played.clear()
	ride.car.doors["door-fl"] = 1.0
	listen.call(0.1, {}, 0.0)
	ride.car.doors["door-fl"] = 0.0
	listen.call(0.1, {}, 0.0)
	var said := func(name): return range(bank.clips[name].size()).any(func(i): return played.has(bank.stream(name, i)))
	check(said.call("door_open") and said.call("door_shut"), "a door")
	played.clear()
	listen.call(1.0, {"turn": 2, "awake": true, "inside": true}, 0.0)
	check(said.call("indicator"), "an indicator")
	sound.stop()
	air.stop()
	for node in [sound, air, voices]: node.free()


func curtain() -> void:
	var c := Curtain.new()
	root.add_child(c)
	c.seconds = 0.05
	var seen := []
	c.across(func(): seen.append(c.color.a))
	c.across(func(): seen.append("twice"))
	for i in 200:
		if not c.busy: break
		await process_frame
	check(seen == [1.0] and not c.visible, "the world changes once, in the dark, and it is light again, %s" % [seen])
	c.free()
