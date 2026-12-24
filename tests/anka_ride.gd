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
	check(ride.seated and ride.state().pose.basis.is_equal_approx(kept.pose.basis) and ride.state().pose.origin.distance_to(kept.pose.origin) < 0.05, name + "as it was saved")
	ride.restore(bytes_to_var(var_to_bytes(kept)))
	check(ride.seated, name + "from a file too")
	var w := ground.wall(0)
	ride.restore({"pose": Transform3D(Basis(), Vector3(w[0].x, 0, w[0].y))})
	check(ground.body_clear(ride.driver.pose, ride._half) and not ride.seated, name + "never in a house")

	if name.begins_with("town_right"): hear(ride)
	wheel(ride, name)
	furnished(ride, walker, name)
	tight(ride, name)
	ride.free()
	check(ground.bodies.is_empty(), name + "nothing of it is left behind")
	plain(town, folder.get_base_dir().path_join("plain"), name)
	town.free()


# What whoever drives sets by hand, and where they look from.
func wheel(ride: Ride, name: String) -> void:
	var net := ride.traffic.net
	var lane := range(net.lanes.size()).filter(func(id): return not net.is_turn(id) and net.length(id) > 60.0 and ride.traffic.fits(id, ride.driver.kind))
	if lane.is_empty(): return
	for v in ride.traffic.vehicles.duplicate(): ride.traffic.remove(v)
	ride.set_down(Transform3D(Basis.looking_at(net.way(lane[0], 5.0)), net.point(lane[0], 5.0)))
	ride.enter()
	check(ride.gear() == "P" and ride.blink() == 0, name + "in, and not yet off")
	ride.backing = true
	check(ride.gear() == "R", name + "backwards, by choice")
	ride.backing = false
	ride.hands = 2.6
	ride.step(1 / 60.0, Vector2(1, 1))
	check(ride._hand > 0.02 and ride._hand < 0.1 and ride.gear() == "D", name + "a key does not turn the wheel at once, %.2f" % ride._hand)
	for i in 30: ride.step(1 / 60.0, Vector2(0, 1))
	check(ride._hand == 0.0, name + "and lets it go")
	ride.hands = 0.0
	ride.indicate(1)
	check(ride.blink() == 1, name + "it signals")
	for i in 40: ride.step(1 / 60.0, Vector2(0.6, 0))
	check(ride.blink() == 1, name + "all through the bend")
	for i in 60: ride.step(1 / 60.0)
	check(ride.blink() == 0, name + "and no longer after it")
	ride.indicate(2)
	ride.show_at(1 / 60.0, eye, {})
	check(ride.blink() == 2 and ride.car.lights.lit["turn-fl"][1] == ride.car.lights.lit["turn-fr"][1], name + "both sides")
	ride.indicate(2)
	check(ride.blink() == 0, name + "and off")
	ride.bonnet = true
	var over: Vector3 = ride.car.global_transform.affine_inverse() * ride.eye(1.0).origin
	check(over.z < -0.6 and over.y > 1.0 and absf(over.x) < 0.1, name + "over the bonnet, %s" % over)
	check(ride.state().bonnet, name + "and kept so")
	ride.bonnet = false
	for i in 120: ride.step(1 / 60.0, Vector2.ZERO, true)
	var was := ride.eye(1 / 60.0)
	var at := ride.leave()
	if at.is_finite():
		var feet := Transform3D(Basis(), at + Vector3.UP * 1.6)
		check(ride.walk_out(0.0, was, feet).origin.distance_to(was.origin) < 0.01 and ride.walk_out(1.0, was, feet).is_equal_approx(feet), name + "the eye climbs out as well")
	ride.enter()
	ride.rescue(net.point(lane[-1], 20.0))
	check(ride.driver.driving_itself() and ride.gear() == "D", name + "set down in a lane that leads there, and off")
	ride.driver.release()


# A post and a bench that stand askew: nobody walks or drives through them, or sticks to them.
func furnished(ride: Ride, walker: Walker, name: String) -> void:
	var ground := ride.town.footing
	var net := ride.traffic.net
	var id: int = range(net.lanes.size()).filter(func(i): return not net.is_turn(i) and net.length(i) > 40.0)[0]
	var middle := net.point(id, 20.0)
	var way := net.way(id, 20.0)
	ride.set_down(Transform3D(Basis.looking_at(way), net.point(id, 6.0)))
	ground.furnish([[middle.x, middle.z, 0.75, 0.3, atan2(way.x, way.z) + 0.5]], [[middle.x + way.x * 6.0, middle.z + way.z * 6.0, 0.12]])
	check(not ground.room(middle) and not ground.room(middle + way * 6.0) and ground.room(middle + way * 3.0), name + "what stands there takes its room")
	check(not ground.body_clear(Transform3D(Basis.looking_at(way), middle), ride._half) and ground.body_clear(Transform3D(Basis.looking_at(way), middle - way * 5.0), ride._half), name + "for cars too")
	ride.seated = false
	for v in ride.traffic.vehicles.duplicate(): ride.traffic.remove(v)
	walker.place(middle - way * 1.6)
	var yaw := atan2(-way.x, -way.z)
	var least := INF
	for i in 240:
		walker.step(1 / 60.0, Vector2(0, 1), yaw, 1.4)
		least = minf(least, 0.0 if not ground.room(walker.body) else 1.0)
	check(least == 1.0 and (walker.body - middle).dot(way) > 1.0, name + "along the bench and on, %.1f m" % (walker.body - middle).dot(way))
	ride.enter()
	for i in 90: ride.step(1 / 60.0, Vector2(0, 1))
	check((ride.car.position - middle).dot(way) < 0.0 or ground.body_clear(ride.driver.pose, ride._half), name + "it stops at the bench or goes round it")
	ground._things.clear()


# Out of the car where there is hardly any room, and nobody in anybody's way.
func tight(ride: Ride, name: String) -> void:
	var ground := ride.town.footing
	var traffic := ride.traffic
	for v in traffic.vehicles.duplicate(): traffic.remove(v)
	var size := Vector2(1.9, 4.7)
	var out := func(what: String) -> Vector3:
		ride.seated = true
		var at := ride.leave()
		check(at.is_finite() and ride.away(at) > 0.2 and ground.room(at) and traffic.touched(Transform3D(Basis(), Vector3(at.x, 0, at.z)), Vector2.ONE * 0.18).is_empty(), name + what + ", %s" % [ride.car.global_transform.affine_inverse() * at])
		return at
	# In the middle of a street.
	var middle := Transform3D()
	var net := traffic.net
	for id in net.lanes.size():
		if net.is_turn(id) or net.length(id) < 40.0: continue
		middle = Ride.Traffic.flat(Transform3D(Basis.looking_at(net.way(id, 20.0)), net.point(id, 20.0)))
		if ground.body_clear(middle, Vector2(3.2, 8.0)): break
	ride.set_down(middle)
	out.call("out in an empty street")
	var shut := []
	for p in [Vector3(-1, 0, 0), Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 0, 1)]:
		var gap: Vector3 = p * Vector3(ride._half.x + size.x * 0.5 + 0.1, 0, ride._half.y + size.y * 0.5 + 0.1)
		shut.append(traffic.add_loose({"length": size.y, "width": size.x, "axles": 2.8}, middle * Transform3D(Basis(), gap)))
	out.call("out from between four others")
	for v in shut: traffic.remove(v)
	var door: Vector3 = middle * Vector3(ride._side * (ride._half.x + 0.5), 0, 0.23)
	ground.blocks.post = {"at": door, "size": Vector3(0.2, 1, 0.2)}
	check(out.call("out past a post at the door").distance_to(door) > 0.28, name + "not into it")
	ground.blocks.erase("post")
	# Shut into a yard, before anybody has asked where the streets are.
	ground._streets = {}
	for i in 4:
		var turn := i * PI * 0.5
		var off: float = (ride._half.y if i % 2 == 0 else ride._half.x) + 1.0
		ground.blocks["yard%d" % i] = {"at": middle * Vector3(0, 0, off).rotated(Vector3.UP, turn), "size": Vector3(8, 1, 0.12), "rotation": middle.basis.get_euler().y + turn}
	for p in [Vector2(1, 0.1), Vector2(-1, 0.1), Vector2(1, 0.8), Vector2(-1, 0.8), Vector2(0, 1), Vector2(0, -1)]:
		ground.blocks["post%s" % p] = {"at": middle * Vector3(p.x * (ride._half.x + 0.5), 0, p.y * ride._half.y + (p.y * 0.5 if p.x == 0 else 0.0)), "size": Vector3(0.05, 1, 0.05)}
	var outside: Vector3 = out.call("out of a yard")
	ground._find_streets()
	check(ground.gets_out(outside, 0.184, 0.2, {}), name + "and free to go from there")
	ground.blocks.clear()
	# As near to a wall as a car can stand.
	var tried := 0
	for i in ground._walls.size() / 5:
		var w := ground.wall(i)
		if w[0].distance_to(w[1]) < 8.0: continue
		var along: Vector2 = (w[1] - w[0]).normalized()
		for side in [-1, 1]:
			var at: Vector2 = (w[0] + w[1]) * 0.5 + along.orthogonal() * side * (ride._half.x + 0.14)
			var pose := Transform3D(Basis(Vector3.UP, atan2(-along.x, -along.y)), Vector3(at.x, 0, at.y))
			if not ground.body_clear(pose, ride._half): continue
			ride.set_down(pose)
			var spot: Vector3 = out.call("out beside a wall")
			check(ground.hit(pose.origin, spot, 0.01) < 0, name + "and not through it")
			tried += 1
		if tried > 5: break
	check(tried > 0, name + "beside a wall")
	# Got out while it goes dark: the car stays where it is.
	ride.set_down(middle)
	ride.enter()
	out.call("out")
	ride.rescue()
	check(ride.driver.pose.is_equal_approx(middle), name + "nobody is run over in the dark")
	var other := traffic.add_loose({"length": size.y, "width": size.x, "axles": 2.8}, middle)
	ride.set_down(middle)
	check(other.away and traffic.touched(middle, ride._half).is_empty(), name + "nobody stands where a saved car comes back")
	# A door of the town, with a car parked in it that nobody may drive out of.
	for id in net.lanes.size():
		if not net.lanes[id].get("enter", false) or not traffic.fits(id, other.kind): continue
		var gate := Ride.Traffic.flat(Transform3D(Basis.looking_at(net.way(id, 0.0)), net.point(id, 3.4)))
		ride.set_down(gate)
		var others := []
		for i in 6: others.append(traffic.add_loose({"length": size.y, "width": size.x, "axles": 2.8}, gate))
		ride.set_down(gate)
		for i in 240: ride.step(1 / 60.0, Vector2.ZERO, false, 0.0, gate * Vector3(5, 0, 0))
		check(traffic.touched(gate, ride._half).is_empty(), name + "nobody drives into town where it is parked")
		for v in others: traffic.remove(v)
	ride.set_down(middle)
	check(ride.park(middle.origin) and ride.away(middle.origin) >= 0.5, name + "nobody is parked on")


# A car without doors that open and without a screen.
func plain(town: Town, folder: String, name: String) -> void:
	DirAccess.make_dir_recursive_absolute(folder.path_join("scans"))
	var own := "res://assets/cars/model_y/"
	for file in DirAccess.get_files_at(own + "scans"): DirAccess.copy_absolute(own + "scans/" + file, folder.path_join("scans").path_join(file))
	for file in ["body.glb.bin", "cabin.glb.bin"]: DirAccess.copy_absolute(own + file, folder.path_join(file))
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(own + "sheet.json"))
	for key in sheet.parts:
		if sheet.parts[key].role == "door": sheet.parts[key].role = "fixed"
	sheet.cabin.erase("display")
	FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE).store_string(JSON.stringify(sheet))
	var ride := Ride.new()
	root.add_child(ride)
	check(ride.setup(town, {"own": folder, "with": {"probe": false}, "models": [{"folder": folder}]}) and ride.park(Vector3.ZERO), name + "a plain car")
	var dash := Dash.new()
	dash.setup(ride)
	ride.enter()
	for i in 60: ride.step(1 / 60.0)
	dash.show_now({"hour": 9.0})
	check(ride.car.doors.is_empty(), name + "no doors")
	var parts := [ride.car, ride.fleet, dash]
	ride.free()
	check(not parts.any(func(n): return is_instance_valid(n)), name + "gone with all it had")
	var unused := Ride.new()
	parts = [unused.car, unused.fleet]
	unused.free()
	check(not parts.any(func(n): return is_instance_valid(n)), name + "and so is one that nobody could drive")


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
