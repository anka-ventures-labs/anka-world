extends SceneTree
# A careless player at the wheel in the invented towns of tests/streets.py: godot --script tests/anka_driver.gd -- WORK [SEEDS]

const Town := preload("res://addons/anka_world/streets/town.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Driver := preload("res://addons/anka_world/streets/driver.gd")
const Drive := preload("res://addons/anka_world/vehicles/drive.gd")
const Contact := preload("res://addons/anka_world/vehicles/contact.gd")
const BIKE := {"length": 1.9, "width": 0.7, "axles": 1.3, "pull": 2.5, "gap": 0.8, "headway": 0.9}

var failed := 0
var hits := 0


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	print("FAIL ", what)


func _initialize() -> void:
	run.call_deferred(OS.get_cmdline_user_args())


func run(args: PackedStringArray) -> void:
	wheels()
	for name in ["town_right", "town_left"]:
		var town := Town.new()
		root.add_child(town)
		town.open(args[0].path_join(name) if DirAccess.dir_exists_absolute(args[0].path_join(name)) else args[0])
		for seed_ in range(1, int(args[1]) + 1 if args.size() > 1 else 4): careless(town, name, seed_)
		town.free()
	check(hits > 0, "nobody was hit, so nothing was tried")
	if failed == 0: print("ANKA DRIVER OK")
	quit(mini(failed, 1))


# What a car does on an empty square.
func wheels() -> void:
	for rate in [30, 60, 144]:
		var drive := Drive.new()
		var pose := Transform3D()
		var t := 0.0
		while drive.speed < 100 / 3.6:
			pose = drive.step(pose, 1, 0, false, 1.0 / rate)
			t += 1.0 / rate
		check(t > 3.2 and t < 4.2, "100 km/h in %.2f s at %d Hz, the maker says 3.5" % [t, rate])
		var from := pose.origin
		while drive.speed > 0.05: pose = drive.step(pose, -1, 0, false, 1.0 / rate)
		check(absf(from.distance_to(pose.origin) - 37.0) < 4.0, "stops from there in %.1f m" % from.distance_to(pose.origin))
		drive.stop(0)
		pose = Transform3D()
		var wide := 0.0
		for i in rate * 40:
			pose = drive.step(pose, 0.25 if drive.speed < 2.5 else 0.0, 1, false, 1.0 / rate)
			wide = maxf(wide, pose.origin.length())
		check(wide > 9.0 and wide < 13.0, "a full circle is %.1f m wide" % wide)
		for i in rate * 4: pose = drive.step(pose, 1, 0, false, 1.0 / rate)
		var yaw := pose.basis.get_euler().y
		for i in rate: pose = drive.step(pose, 0, 1, true, 1.0 / rate)
		check(absf(angle_difference(drive.heading, pose.basis.get_euler().y)) > 0.15, "the handbrake lets it slide")
		check(is_finite(yaw) and drive.speed >= 0.0, "and it stays sane")


func careless(town: Town, name: String, seed_: int) -> void:
	var said := "%s %d: " % [name, seed_]
	var random := RandomNumberGenerator.new()
	random.seed = seed_
	var traffic := Traffic.new()
	traffic.setup(town.network(), seed_)
	var net := traffic.net
	var driver := Driver.new()
	driver.setup(town.footing, traffic)
	var lanes := range(net.lanes.size()).filter(func(id): return not net.is_turn(id) and net.length(id) > 15.0 and traffic.fits(id, driver.kind) and not net.lanes[id].next.is_empty())
	var lane: int = lanes[random.randi() % lanes.size()]
	driver.place(net.point(lane, 8), atan2(-net.way(lane, 8).x, -net.way(lane, 8).z))
	if not town.footing.body_clear(driver.pose, driver._half): driver.rescue()
	traffic.fill(14, [{}, BIKE])
	var state := {"stuck": 0, "there": 0, "bumps": 0}
	driver.stuck.connect(func(): state.stuck += 1)
	driver.arrived.connect(func(): state.there += 1)
	driver.bumped.connect(func(_c, _n): state.bumps += 1)
	var pedal := 0.0
	var wheel := 0.0
	var hand := false
	var asked := 0
	var rescued := 0
	var worst := 0.0
	var metres := 0.0
	var inside := 0
	var knocked := 0
	for round_ in 6:
		# Half a minute of nonsense, then "take me there".
		for i in 60 * 30:
			if i % 45 == 0:
				pedal = [1.0, 1.0, 1.0, 0.0, -1.0][random.randi() % 5]
				wheel = [0.0, 0.0, 1.0, -1.0, 0.4][random.randi() % 5]
				hand = random.randf() < 0.1
			var was := driver.pose
			driver.step(1 / 60.0, pedal, wheel, hand)
			traffic.step(1 / 60.0, driver.seen())
			worst = maxf(worst, driver.pose.origin.distance_to(was.origin))
			metres += driver.pose.origin.distance_to(was.origin)
			inside += int(not town.footing.body_clear(driver.pose, driver._half))
			if state.stuck > rescued:
				rescued = state.stuck
				driver.rescue()
			if i % 10 == 0: knocked += traffic.vehicles.filter(func(v): return not v.loose.is_empty()).size()
		hits += knocked
		check(inside == 0, said + "%d frames inside a house" % inside)
		# Not every street of a town that ends at the edge of a map leads to every other.
		var goal := Vector3.INF
		for go in 30:
			goal = net.point(lanes[random.randi() % lanes.size()], 10.0)
			if driver.go(goal): break
			if go % 5 == 4: driver.rescue()
		if not driver.driving_itself(): continue
		asked += 1
		var before: int = state.there
		var t := 0.0
		while state.there == before and t < 240.0:
			var was := driver.pose
			driver.step(1 / 60.0)
			traffic.step(1 / 60.0, driver.seen())
			t += 1 / 60.0
			worst = maxf(worst, driver.pose.origin.distance_to(was.origin))
			if driver.pose.origin.distance_to(was.origin) > 1.3: print("LEAP ", was.origin, driver.pose.origin, driver.me)
			if state.stuck > rescued:
				rescued = state.stuck
				driver.rescue()
		if state.there == before: print(driver.pose.origin, " ", goal, " ", driver.me)
		check(state.there > before, said + "self-driving did not arrive in 4 minutes")
		if state.there > before: check(driver.pose.origin.distance_to(Vector3(goal.x, 0, goal.z)) < 6.0, said + "arrived %.1f m away" % driver.pose.origin.distance_to(Vector3(goal.x, 0, goal.z)))
	# Left alone, the town sorts itself out.
	driver.place(Vector3(9999, 0, 9999), 0)
	for i in 60 * 60: traffic.step(1 / 60.0)
	var off := traffic.vehicles.filter(func(v): return not v.loose.is_empty() and not v.away)
	check(asked > 0 and metres > 200, said + "went only %.0f m" % metres)
	check(worst < 1.3, said + "a leap of %.2f m" % worst)
	check(off.size() <= 1, said + "%d of the others are still astray" % off.size())
	print(said, "%.0f m, %d bumps, %d rescues, %d of %d arrivals" % [metres, state.bumps, rescued, state.there, asked])
