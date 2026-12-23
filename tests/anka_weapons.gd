extends SceneTree
# Bullets, actions, recoil and moving parts in two unlike cases: a long rifle in cool sea-level air, and a
# small pistol round in hot thin air in a place that is turned and raised. Headless.
# Trajectories are held to py-ballisticcalc 3.1.1, run apart from this code, and to a published
# supersonic range.
const Flight := preload("res://addons/anka_world/weapons/flight.gd")
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Recoil := preload("res://addons/anka_world/weapons/recoil.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Cases := preload("res://addons/anka_world/weapons/cases.gd")
const Flash := preload("res://addons/anka_world/weapons/flash.gd")
const SMALL := {"mass": 0.00804, "speed": 360.0, "bc": 0.150, "drag": "G1", "powder": 0.0004, "gas": 1.5}
var failed := false
var sheet: Dictionary


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.5f, not %.5f" % [label, a, b])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	sheet = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/bolt_300wm.json"))
	air()
	trajectories()
	sights()
	groups()
	for place in [Transform3D.IDENTITY, Transform3D(Basis(Vector3.UP, 2.1), Vector3(300, 1500, -80))]:
		await walls(place)
		await cracks(place)
	await frames()
	await last_step()
	bolt()
	self_loading()
	automatic()
	stays_open()
	one_by_one()
	chambers()
	barrels()
	call_back()
	selector()
	kept()
	volleys()
	recoil()
	moves()
	tracks()
	await cases()
	await flash()
	if not failed: print("ANKA WEAPONS OK")
	quit(int(failed))


func air() -> void:
	var sea := Flight.air_at()
	near(sea.density, 1.225, 0.001, "standard density")
	near(sea.sound, 340.29, 0.05, "standard speed of sound")
	var high := Flight.air_at(35, 850, 0.4)
	near(high.density, 0.9515, 0.002, "hot, high and humid density")
	near(Flight.air_at(35, 850).sound, 351.905, 0.05, "hot and dry sound")
	near(Flight.air_at(20, 1013.25, 1.0).sound - Flight.air_at(20).sound, 1.26, 0.05, "what damp adds")
	near(Flight.drag_at("G7", 1.0), 0.3803, 1e-6, "table point")
	near(Flight.drag_at("G7", 0.9875), 0.3398, 1e-4, "between table points")
	near(Flight.drag_at("G1", 9.0), Flight.DRAG.G1[1][-1], 1e-9, "past the table")


func trajectories() -> void:
	var f := Flight.new()
	# distance, time, speed, drop, drift in 4 m/s
	for row in [[100, 0.11857, 818.564, -0.06758, NAN], [300, 0.37866, 722.478, -0.66169, 0.13373],
			[500, 0.67440, 633.224, -2.01236, NAN], [800, 1.20176, 511.027, -5.98213, 1.12467],
			[1200, 2.12590, 366.907, -16.99059, 2.98005]]:
		var r := f.solve(sheet.load, row[0], 0.0, 4.0 if not is_nan(row[4]) else 0.0)
		near(r.time, row[1], row[1] * 0.003, "rifle time at %d" % row[0])
		near(r.speed, row[2], row[2] * 0.003, "rifle speed at %d" % row[0])
		near(r.height, row[3], absf(row[3]) * 0.005 + 0.0005, "rifle drop at %d" % row[0])
		if not is_nan(row[4]): near(r.drift, row[4], row[4] * 0.01, "rifle drift at %d" % row[0])
	# JBM and Litz: supersonic for 1286 to 1289 m in standard air.
	near(f.solve(sheet.load, 1287.5).speed, f.air.sound, 1.0, "end of the supersonic range")
	f.air = Flight.air_at(35, 850, 0.4)
	for row in [[100, 0.30047, 311.668, -0.42239], [200, 0.63876, 281.817, -1.85212]]:
		var r := f.solve(SMALL, row[0])
		near(r.time, row[1], row[1] * 0.004, "pistol time at %d" % row[0])
		near(r.speed, row[2], row[2] * 0.004, "pistol speed at %d" % row[0])
		near(r.height, row[3], absf(row[3]) * 0.008, "pistol drop at %d" % row[0])
	check(f.solve(SMALL, 50000.0).is_empty(), "a pistol does not reach 50 km")


func sights() -> void:
	var f := Flight.new()
	for case in [[sheet.load, 100.0, 0.06], [sheet.load, 900.0, 0.06], [SMALL, 25.0, 0.015]]:
		var up: float = f.zero(case[0], case[1], case[2])
		near(f.solve(case[0], case[1], up).height, case[2], 0.0005, "zero at %d" % case[1])
	check(is_nan(f.zero(SMALL, 50000.0)), "no zero out of reach")


func groups() -> void:
	var rng := RandomNumberGenerator.new()
	for aim in [Vector3.FORWARD, Vector3(0.1, 1, 0).normalized()]:
		rng.seed = 7
		var total := 0.0
		for g in 2000:
			var five := []
			for i in 5: five.append(Flight.scatter(aim, 2.0, rng))
			var widest := 0.0
			for a in five:
				for b in five: widest = maxf(widest, a.distance_to(b))
			total += rad_to_deg(widest) * 60.0
		near(total / 2000.0, 2.0, 0.05, "five-shot group")


func wall(place: Transform3D, at: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.add_child(shape)
	root.add_child(body)
	body.global_transform = place * Transform3D(Basis.IDENTITY, at)
	return body


func shoot(f: RefCounted, dt: float, limit := 6.0) -> void:
	var t := 0.0
	while f.shots.size() > 0 and t < limit:
		f.tick(dt, root.world_3d.direct_space_state)
		t += dt


func walls(place: Transform3D) -> void:
	# 5 mm of board, far off and struck late: found, at the right time, height and energy.
	var board := wall(place, Vector3(0, 0, -400.0025), Vector3(8, 8, 0.005))
	await physics_frame
	await physics_frame
	var f := Flight.new()
	var hits := []
	var gone := []
	f.struck.connect(func(_s, h): hits.append(h))
	f.spent.connect(func(s): gone.append(s))
	var ahead := place.basis * Vector3.FORWARD
	f.fire(place.origin, ahead, sheet.load)
	shoot(f, 1.0 / 60.0)
	check(hits.size() == 1 and gone.is_empty(), "one hit on a thin board")
	if hits:
		var want := f.solve(sheet.load, 400.0)
		var local: Vector3 = place.affine_inverse() * hits[0].position
		near(local.y, want.height, 0.002, "height of the hole")
		near(hits[0].time, want.time, 0.0005, "time of the hit")
		near(hits[0].distance, 400.0, 0.02, "distance of the hit")
		near(hits[0].speed, want.speed, 0.3, "speed at the hit")
		near(hits[0].energy, 0.5 * 0.01426 * want.speed ** 2, 3.0, "energy at the hit")
		check(hits[0].collider == board and hits[0].direction.dot(ahead) > 0.999, "what was hit, and from where")
	# Not its own gun, and not what the mask leaves out.
	hits.clear()
	f.fire(place.origin, ahead, sheet.load, 0xFFFFFFFF, [board.get_rid()])
	f.fire(place.origin, ahead, sheet.load, 2)
	f.reach = 700.0
	shoot(f, 1.0 / 60.0)
	# From a moving gun.
	var moving := f.fire(place.origin, ahead, sheet.load, 0, [], place.basis * Vector3(6, 0, 0))
	near((place.basis.inverse() * moving.velocity).x, 6.0, 1e-3, "the gun's own speed")
	f.shots.clear()
	check(hits.is_empty() and gone.size() == 2 and f.shots.is_empty(), "passed over and spent")
	board.free()


func cracks(place: Transform3D) -> void:
	var f := Flight.new()
	var heard := []
	f.cracked.connect(func(s, at, wait): heard.append([s.time + wait, place.affine_inverse() * at]))
	var ahead := place.basis * Vector3.FORWARD
	# Beside the way, 300 m on and 40 m off. The cone's angle at that speed says where it left.
	f.ear = place * Vector3(40, 0, -300)
	f.fire(place.origin, ahead, sheet.load, 0)
	shoot(f, 1.0 / 60.0, 1.5)
	check(heard.size() == 1, "one crack")
	if heard:
		var left: float = -heard[0][1].z
		var there := f.solve(sheet.load, left)
		near(left, 300.0 - 40.0 / sqrt((there.speed / f.air.sound) ** 2 - 1.0), 1.0, "where the crack left")
		near(heard[0][0], there.time + Vector2(40, 300.0 - left).length() / f.air.sound, 0.002, "when it was heard")
		check(heard[0][0] < f.lag(place.origin, f.ear), "the crack comes before the muzzle")
	heard.clear()
	f.shots.clear()
	# Behind the gun, past a wall it never reached, and from a slow bullet there is none.
	f.ear = place * Vector3(3, 0, 30)
	f.fire(place.origin, ahead, sheet.load, 0)
	shoot(f, 1.0 / 60.0, 1.5)
	f.shots.clear()
	var stop := wall(place, Vector3(0, 0, -100), Vector3(8, 8, 1))
	await physics_frame
	await physics_frame
	f.ear = place * Vector3(5, 0, -300)
	f.fire(place.origin, ahead, sheet.load)
	shoot(f, 1.0 / 60.0, 1.5)
	stop.free()
	var slow: Dictionary = sheet.load.duplicate()
	slow.speed = 310.0
	f.ear = place * Vector3(5, 0, -100)
	f.fire(place.origin, ahead, slow, 0)
	shoot(f, 1.0 / 60.0, 1.5)
	# Nor past the point where a fast one has slowed below sound.
	f.reach = 1600.0
	f.ear = place * Vector3(5, -20, -1500)
	f.fire(place.origin, ahead, sheet.load, 0)
	shoot(f, 1.0 / 60.0)
	check(heard.is_empty(), "no crack where there is none")


func frames() -> void:
	# The same shot at 24, 60 and 144 frames, and in one long stall.
	var board := wall(Transform3D.IDENTITY, Vector3(0, 0, -700.5), Vector3(40, 40, 1))
	await physics_frame
	await physics_frame
	var ends := []
	for dt in [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 2.0]:
		var f := Flight.new()
		f.struck.connect(func(_s, h): ends.append(h))
		f.wind = Vector3(5, 0, 0)
		f.fire(Vector3.ZERO, Vector3.FORWARD, sheet.load)
		shoot(f, dt)
	check(ends.size() == 4, "hit at every frame rate")
	near(ends[1].position.x, Flight.new().solve(sheet.load, 700.0, 0.0, 5.0).drift, 0.005, "blown sideways")
	for e in ends:
		check(e.position.distance_to(ends[1].position) < 0.003, "same hole at every frame rate")
		near(e.time, ends[1].time, 0.0003, "same time at every frame rate")
	board.free()


func last_step() -> void:
	var board := wall(Transform3D.IDENTITY, Vector3(0, 0, -11.5), Vector3(4, 4, 1))
	await physics_frame
	await physics_frame
	for dt in [1.0 / 60.0, 1.0 / 240.0, 0.5]:
		var f := Flight.new()
		var hits := []
		var gone := []
		var heard := []
		f.struck.connect(func(_s, h): hits.append(h))
		f.spent.connect(func(s): gone.append(s))
		f.cracked.connect(func(_s, at, _wait): heard.append(at))
		f.reach = 10.0
		f.fire(Vector3.ZERO, Vector3.FORWARD, sheet.load)
		shoot(f, dt)
		check(hits.is_empty() and gone.size() == 1 and absf(gone[0].travelled - 10.0) < 0.001, "no hit past reach")
		gone.clear()
		hits.clear()
		f.reach = 100.0
		f.life = 0.01
		f.fire(Vector3.ZERO, Vector3.FORWARD, sheet.load)
		shoot(f, dt)
		check(hits.is_empty() and gone.size() == 1 and is_equal_approx(gone[0].time, f.life), "no hit past life")
		f.life = 1.0
		f.ear = Vector3(1, 0, -10)
		f.fire(Vector3.ZERO, Vector3.FORWARD, sheet.load)
		shoot(f, dt)
		check(heard.size() == 1 and absf(heard[0].z + 9.57) < 0.05, "crack just before impact")
		hits.clear()
		f.fire(board.position, Vector3.FORWARD, sheet.load)
		f.fire(board.position, Vector3.FORWARD, sheet.load, 0xFFFFFFFF, [board.get_rid()])
		shoot(f, dt)
		check(hits.size() == 1 and hits[0].distance == 0.0, "starting inside hits immediately unless excluded")
	board.free()


func bolt() -> void:
	var a := Action.new(sheet)
	var log := []
	a.fired.connect(func(): log.append("fired"))
	a.clicked.connect(func(): log.append("click"))
	a.ejected.connect(func(live): log.append("live" if live else "case"))
	a.fed.connect(func(): log.append("fed"))
	a.loaded.connect(func(n): log.append(n))
	check(a.count() == 5 and a.ready(), "five to begin with")
	check(a.trigger() and not a.trigger() and log == ["fired", "click"], "one pull, one shot")
	check(a.work() and not a.work() and not a.trigger(), "busy with the bolt")
	a.tick(0.3)
	check(log.size() == 2 and a.phase() > 0.2, "case still in")
	a.tick(0.3)
	check(log[-1] == "case" and not a.ready(), "case out")
	a.tick(0.6)
	check(log[-1] == "fed" and a.ready() and a.count() == 4 and a.phase() == 0.0, "next round in")
	# A round is kept in the chamber, and none is lost or made.
	var reserve := a.reload(12)
	check(reserve == 10 and a.reload(reserve) == reserve and not a.trigger(), "magazine change")
	check(a.count() == 6, "nothing lost half way")
	a.tick(5.0)
	check(a.count() == 6 and a.ready() and a.reload(9) == 9, "full, with one in the chamber")
	var before := log.size()
	a.work()
	a.tick(0.3)
	check(log.size() == before, "every stroke takes its time")
	a.tick(5.0)
	check(log[-2] == "live" and a.count() == 5, "a live round thrown away")
	while a.count() > 0:
		a.trigger()
		a.work()
		a.tick(5.0)
	check(a.chamber == Action.Chamber.EMPTY and not a.trigger() and a.reload(0) == 0 and a.doing == "", "empty")
	check(a.reload(3) == 0, "a short magazine")
	a.tick(10.0)
	check(a.count() == 3 and a.ready(), "a long frame loads and closes the bolt")
	check(log.slice(-2) == [3, "fed"], "magazine, then round, and nothing thrown from an empty chamber")


func self_loading() -> void:
	var a := Action.new({"feed": {"rounds": 15, "bolt_time": 0.06, "reload_time": 1.8, "self_loading": true}})
	var shots := 0
	for i in 60 * 5:
		shots += int(a.trigger())
		a.tick(1.0 / 60.0)
	check(shots == 15 and a.count() == 0, "fires itself empty")


func automatic() -> void:
	# Two unlike guns: a carbine with single, burst and automatic, and a slow one that only runs.
	var carbine := {"feed": {"rounds": 30, "bolt_time": 0.075, "reload_time": 2.0, "self_loading": true, "modes": [1, 3, 0]}}
	var slow := {"feed": {"rounds": 100, "bolt_time": 0.12, "reload_time": 5.0, "self_loading": true, "modes": [0]}}
	for case in [[carbine, 2, 14], [slow, 0, 9]]: # rounds in the first second: one at once, then one each bolt_time
		for dt in [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 0.5]:
			var a := Action.new(case[0])
			var shots := [0]
			a.fired.connect(func(): shots[0] += 1)
			a.mode = case[1]
			check(a.trigger(), "the first round at once")
			for i in roundi(1.0 / dt): a.tick(dt)
			check(shots[0] == case[2], "%d rounds a second at any frame rate, not %d" % [case[2], shots[0]])
			a.release()
			a.tick(1.0)
			check(shots[0] == case[2] and a.ready(), "stops when let go, the next round in")
			check(a.count() == case[0].feed.rounds - case[2], "each round counted once")
	var gun := Action.new(carbine)
	var log := []
	gun.fired.connect(func(): log.append("fired"))
	gun.clicked.connect(func(): log.append("click"))
	# One a pull however long it is held, then three a pull, let go or not.
	gun.trigger()
	gun.tick(1.0)
	check(log.size() == 1, "single fire is single")
	gun.mode = 1
	gun.trigger()
	gun.release()
	gun.tick(1.0)
	check(log.size() == 4, "a burst finishes")
	gun.trigger()
	gun.tick(0.01)
	check(not gun.trigger() and log.size() == 5, "a pull during a burst adds nothing")
	gun.tick(1.0)
	check(log.size() == 7, "three again")
	# Held until empty: no clicking by itself. A fresh magazine does not fire until pulled again.
	gun.mode = 2
	gun.trigger()
	gun.tick(5.0)
	check(gun.count() == 0 and log.size() == 30 and not log.has("click"), "runs dry quietly")
	gun.reload(60)
	gun.tick(5.0)
	check(gun.count() == 30 and log.size() == 30, "does not go off on reloading")
	# Held again while the bolt still runs: goes off as soon as the round is in, and not after letting go.
	for held in [true, false]:
		log.clear()
		gun.trigger()
		gun.release()
		gun.tick(0.02)
		check(not gun.trigger() and log.size() == 1, "not yet")
		if not held: gun.release()
		gun.tick(0.06)
		check(log.size() == 1 + int(held), "as soon as the round is in")
		gun.release()
		gun.tick(1.0)
		check(log.size() == 1 + int(held), "and no more")


func heard(a: RefCounted) -> Array:
	var log := []
	a.fired.connect(func(): log.append("fired"))
	a.clicked.connect(func(): log.append("click"))
	a.ejected.connect(func(live): log.append("live" if live else "case"))
	a.fed.connect(func(): log.append("fed"))
	a.loaded.connect(func(n): log.append(n))
	a.spare.connect(func(n): log.append("spare %d" % n))
	return log


func stays_open() -> void:
	var a := Action.new({"feed": {"rounds": 3, "bolt_time": 0.06, "reload_time": 1.0, "self_loading": true, "holds_open": true}})
	for i in 3:
		check(a.trigger() and not a.open, "closed while there is something to feed")
		a.tick(0.2)
	check(a.count() == 0 and a.open, "open on the last one")
	a.reload(3)
	a.tick(0.5)
	check(a.open, "and until the magazine is in")
	a.tick(0.51)
	check(a.doing == "bolt" and a.open, "goes forward from the back")
	a.tick(0.2)
	check(not a.open and a.ready() and a.count() == 3, "closed on a new round")


func one_by_one() -> void:
	# A pump gun and a lever rifle: worked by hand, loaded round by round.
	for feed in [{"rounds": 7, "bolt_time": 0.5, "reload_time": 0.6, "tube": true}, {"rounds": 6, "bolt_time": 0.7, "reload_time": 0.9, "tube": true}]:
		for dt in [1.0 / 24.0, 1.0 / 144.0, 9.0]:
			var a := Action.new({"feed": feed}, 3)
			var log := heard(a)
			check(a.reload(20) == 20 - (feed.rounds - 2) and a.coming == feed.rounds - 2, "takes what it needs")
			for i in ceili(9.0 / dt): a.tick(dt)
			check(a.magazine == feed.rounds and a.ready() and log.size() == feed.rounds - 2 and log[-1] == feed.rounds, "full, one after the other")
		var b := Action.new({"feed": feed}, 3)
		var said := heard(b)
		b.reload(20)
		b.tick(feed.reload_time * 1.5)
		check(b.trigger() and said == [3, "spare %d" % (feed.rounds - 3), "fired"] and b.doing == "", "a pull ends the loading and fires")
		check(b.count() == 3, "and loses no round")
		# Empty, then a pull as soon as one is in: it comes up, and the next pull fires.
		var c := Action.new({"feed": feed}, 0, false)
		c.reload(20)
		c.tick(feed.reload_time * 1.1)
		check(not c.trigger() and c.doing == "bolt", "brings the first one up")
		c.tick(feed.bolt_time)
		check(c.trigger() and c.count() == 0, "and fires it")
		var d := Action.new({"feed": feed}, 0, false)
		d.reload(2)
		d.tick(feed.reload_time * 2.0 + feed.bolt_time + 0.01)
		check(d.ready() and d.count() == 2, "closes by itself when full or out")


func chambers() -> void:
	var revolver := {"feed": {"rounds": 6, "bolt_time": 0.25, "reload_time": 2.0, "throw": 0.3, "chambers": true}}
	var double := {"feed": {"rounds": 2, "bolt_time": 0.05, "reload_time": 1.5, "throw": 0.3, "chambers": true, "modes": [1, 2]}}
	var a := Action.new(revolver)
	var log := heard(a)
	check(a.count() == 6 and a.ready() and not a.work(), "six ready, and no bolt to work")
	check(a.trigger() and not a.trigger(), "one a pull")
	a.tick(0.3)
	a.trigger()
	a.tick(0.3)
	check(log == ["fired", "fired"] and a.count() == 4 and a.shots == 2, "the cases stay in")
	check(a.reload(10) == 8, "live ones go back to the reserve")
	a.tick(0.5)
	check(log.size() == 2, "still in")
	a.tick(0.2)
	check(log.slice(2) == ["case", "case"], "all out together")
	a.tick(2.0)
	check(a.count() == 6 and log.slice(4) == [6] and a.ready() and a.doing == "", "six again, ready at once")
	for i in 6:
		a.trigger()
		a.tick(0.3)
	check(not a.trigger() and log[-1] == "click" and not a.open, "then it clicks")
	var b := Action.new(double)
	log = heard(b)
	b.mode = 1
	b.trigger()
	b.release()
	b.tick(1.0)
	check(log == ["fired", "fired"] and b.count() == 0, "both barrels on one pull")
	b.reload(1)
	b.tick(5.0)
	check(log.slice(2) == ["case", "case", 1] and b.count() == 1, "one in, two out, in one long frame")
	b.trigger()
	b.tick(1.0)
	check(b.count() == 0 and log[-1] == "fired" and b.owed == 0, "a second barrel that is empty does not fire")
	var bow := Action.new({"feed": {"rounds": 1, "bolt_time": 0.1, "reload_time": 1.0, "chambers": true, "caseless": true}})
	log = heard(bow)
	bow.trigger()
	bow.reload(1)
	bow.tick(0.2)
	bow.reload(1)
	bow.tick(2.0)
	check(log == ["fired", 1], "nothing to throw out")


func barrels() -> void:
	var feed := {"rounds": 500, "bolt_time": 0.02, "reload_time": 5.0, "self_loading": true, "modes": [0], "spin_up": 0.6, "barrels": 6}
	for dt in [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 1.6]:
		var a := Action.new({"feed": feed})
		var log := heard(a)
		check(not a.trigger(), "not before they run")
		var t := 0.0
		while t < 1.599:
			a.tick(dt)
			t += dt
		near(log.count("fired"), 51, 1, "one second's rounds after the start, at any frame rate")
		a.release()
		var before: float = a.turned
		a.tick(0.1)
		check(a.spin < 1.0 and a.turned > before, "they run down")
		var many := log.count("fired")
		a.tick(3.0)
		check(a.spin == 0.0 and log.count("fired") == many, "to a stop, without firing")
	var ready := Action.new({"feed": feed})
	ready.ready_up = true
	ready.tick(1.0)
	check(ready.spin == 1.0 and ready.count() == 500 and ready.trigger(), "kept running, it fires at once")


# Games call back into the gun from its own signals. No round is made or lost by it.
func call_back() -> void:
	var auto := {"feed": {"rounds": 30, "bolt_time": 0.075, "reload_time": 1.0, "self_loading": true, "modes": [0, 3], "holds_open": true}}
	for mode in [0, 1]:
		var a := Action.new(auto)
		a.mode = mode
		var log := heard(a)
		var at := [a] # a gun whose own handler holds it would never be freed
		a.fed.connect(func(): at[0].trigger()) # the trigger is still held
		a.trigger()
		for i in 600: a.tick(1.0 / 60.0)
		check(log.count("fired") == 30 and log.count("case") == 30, "one bullet a round when pulled from `fed`: %d" % log.count("fired"))
		at.clear()
	# A reload asked for as the last round goes off is refused alike by every gun; `ran_dry` is the place for it.
	for feed in [auto.feed, {"rounds": 5, "bolt_time": 0.2, "reload_time": 0.5, "self_loading": true, "tube": true},
			{"rounds": 6, "bolt_time": 0.25, "reload_time": 1.0, "chambers": true}, {"rounds": 5, "bolt_time": 0.8, "reload_time": 1.0}]:
		for dt in [1.0 / 60.0, 3.0]:
			var a := Action.new({"feed": feed})
			var log := heard(a)
			var reserve := [40]
			var dry := [0]
			a.spare.connect(func(n): reserve[0] += n)
			var at := [a]
			a.fired.connect(func(): if at[0].count() == 0: check(not feed.has("self_loading") and not feed.has("chambers") or at[0].reload(40) == 40, "too early"))
			a.ran_dry.connect(func():
				dry[0] += 1
				reserve[0] = at[0].reload(reserve[0]))
			for i in 4000:
				if a.ready(): a.trigger()
				elif not feed.get("self_loading", false) and a.doing == "": a.work()
				a.release()
				a.tick(dt)
				if dry[0] > 0 and a.ready(): break
			check(dry[0] == 1 and a.ready(), "says once that it is empty, and is loaded from there")
			check(a.count() + reserve[0] == 40 and log.count("click") == 0, "%d and %d left of 40" % [a.count(), reserve[0]])
			check(not a.open, "closed again")
			at.clear()
	# Round by round: asking again or breaking off from `loaded`, and what `spare` finds.
	var tube := {"feed": {"rounds": 7, "bolt_time": 0.5, "reload_time": 0.6, "tube": true}}
	var b := Action.new(tube, 1)
	var left := [20]
	var at_b := [b]
	b.loaded.connect(func(_n): left[0] = at_b[0].reload(left[0]))
	left[0] = b.reload(left[0])
	b.tick(20.0)
	check(b.magazine == 7 and b.count() + left[0] == 1 + 20, "asked again at each round")
	at_b.clear()
	var c := Action.new(tube, 3)
	var seen := []
	var at_c := [c]
	c.loaded.connect(func(n): if n == 3: at_c[0].work())
	c.spare.connect(func(n): seen.append(at_c[0].count() + n))
	c.reload(20)
	c.tick(0.61)
	check(c.doing == "bolt" and c.coming == 0 and seen == [2 + 1 + 5 + 0], "broken off by a stroke: %s" % [seen])
	c.tick(5.0)
	check(c.ready() and c.count() == 3, "and the next round is up")
	at_c.clear()


func selector() -> void:
	var a := Action.new({"feed": {"rounds": 30, "bolt_time": 0.075, "reload_time": 1.0, "self_loading": true, "modes": [1, 0]}})
	var log := heard(a)
	a.mode = 1
	a.trigger()
	a.tick(0.2)
	var many := log.count("fired")
	a.mode = 0
	a.tick(2.0)
	check(log.count("fired") == many, "single is single at once, the trigger still held")
	a.mode = 7
	check(a.mode == 1, "no further than its last place")
	var plain := Action.new({"feed": {"rounds": 5, "bolt_time": 0.06, "reload_time": 1.0, "self_loading": true}})
	plain.mode = 1
	check(plain.mode == 0 and plain.trigger(), "a gun without a selector has one place")
	# Turning barrels that stand still do not fire because a round comes in.
	var mini := Action.new({"feed": {"rounds": 100, "bolt_time": 0.02, "reload_time": 1.0, "self_loading": true, "modes": [0], "spin_up": 0.6}}, 0, false)
	log = heard(mini)
	mini.reload(100)
	while mini.doing != "bolt": mini.tick(0.005)
	mini.trigger()
	mini.tick(0.1)
	check(log.count("fired") == 0 and mini.spin > 0.0, "not before the barrels run")
	mini.tick(0.6)
	check(log.count("fired") > 0, "then they do")


# Written down and read back, through JSON as a saved game is.
func kept() -> void:
	var revolver := {"feed": {"rounds": 6, "bolt_time": 0.25, "reload_time": 1.0, "chambers": true}}
	var a := Action.new(revolver)
	for i in 3:
		a.trigger()
		a.tick(0.3)
	var b := Action.new(revolver)
	b.restore(JSON.parse_string(JSON.stringify(a.saved())))
	var log := heard(b)
	b.reload(10)
	b.tick(2.0)
	check(log == ["case", "case", "case", 6] and b.shots == 3, "its three cases are still in it")
	var pistol := {"feed": {"rounds": 2, "bolt_time": 0.06, "reload_time": 1.0, "self_loading": true, "holds_open": true}}
	var c := Action.new(pistol)
	for i in 2:
		c.trigger()
		c.tick(0.1)
	var d := Action.new(pistol)
	d.restore(JSON.parse_string(JSON.stringify(c.saved())))
	check(d.open and d.count() == 0, "a slide that stayed back")
	c.reload(2)
	c.tick(0.4)
	d.restore(c.saved())
	d.tick(1.0)
	check(d.count() == 2 and d.ready(), "saved half way through a reload, it is loaded")
	# Saved as the last case is on its way out, and a bolt rifle fired and not worked yet.
	var e := Action.new(pistol, 1)
	e.trigger()
	e.tick(0.005)
	var f := Action.new(pistol)
	log = heard(f)
	var dry := [0]
	f.ran_dry.connect(func(): dry[0] += 1)
	f.restore(JSON.parse_string(JSON.stringify(e.saved())))
	f.tick(1.0)
	check(log == ["case"] and f.open and dry[0] == 1, "the case still leaves, and it says that it is empty")
	var g := Action.new(sheet)
	g.trigger()
	var h := Action.new(sheet)
	h.restore(JSON.parse_string(JSON.stringify(g.saved())))
	h.tick(5.0)
	check(h.chamber == Action.Chamber.CASE and h.count() == 4 and h.work(), "a bolt waits for its hand")


func volleys() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var buck := {"mass": 0.0035, "speed": 400.0, "bc": 0.04, "drag": "G1", "powder": 0.002, "pellets": 9, "spread": 60.0}
	var f := Flight.new()
	var widest := 0.0
	var middle := Vector3.ZERO
	for i in 200:
		var shot := f.volley(Vector3.ZERO, Vector3.FORWARD, buck, 0.0, rng)
		check(shot.size() == 9, "nine pellets")
		for p in shot:
			widest = maxf(widest, p.velocity.normalized().angle_to(Vector3.FORWARD))
			middle += p.velocity.normalized() / 1800.0
	f.shots.clear()
	f.ear = Vector3(3, 0, -40)
	var cracks := [0]
	f.cracked.connect(func(_s, _at, _wait): cracks[0] += 1)
	f.volley(Vector3.ZERO, Vector3.FORWARD, buck.merged({"speed": 500.0}, true), 0.0, rng, 0)
	for i in 30: f.tick(1.0 / 60.0, root.world_3d.direct_space_state)
	check(cracks[0] == 1, "one crack for one shell, not %d" % cracks[0])
	f.ear = null
	f.shots.clear()
	check(widest > deg_to_rad(0.8) and widest < deg_to_rad(2.5), "spread")
	near(middle.angle_to(Vector3.FORWARD), 0.0, 0.001, "about the bore")
	var darts := buck.merged({"pellets": 2, "pattern": [[0, 0], [2, -8]], "reach": 5.0}, true)
	for way in [Vector3.FORWARD, Vector3(1, 0.2, 0.3).normalized()]:
		var two := f.volley(Vector3.ZERO, way, darts, 0.0, rng)
		check(two[0].velocity.normalized().is_equal_approx(way), "the first goes straight")
		var side: Vector3 = way.cross(Vector3.UP).normalized()
		near(rad_to_deg(asin(two[1].velocity.normalized().dot(side))), 2.0, 0.05, "the second to the right")
		near(rad_to_deg(asin(two[1].velocity.normalized().dot(side.cross(way)))), -8.0, 0.05, "and below")
	var gone := []
	f.shots.clear()
	f.spent.connect(func(s): gone.append(s.travelled))
	f.volley(Vector3.ZERO, Vector3.FORWARD, darts, 0.0, rng, 0)
	f.volley(Vector3.ZERO, Vector3.FORWARD, SMALL, 0.0, rng, 0)
	for i in 6: f.tick(1.0 / 60.0, root.world_3d.direct_space_state)
	check(gone.size() == 2 and f.shots.size() == 1, "what has a reach of its own ends there, the rest flies on")
	if gone: near(gone[0], 5.0, 0.01, "and just there")
	f.shots.clear()
	check(f.volley(Vector3.ZERO, Vector3.FORWARD, SMALL, 2.0, rng).size() == 1, "a bullet is one")
	near(Recoil.impulse(buck), 400.0 * (9 * 0.0035 + 0.002 * 1.75), 1e-6, "all pellets kick")


func tracks() -> void:
	var model := Node3D.new()
	for part in ["Slide", "Cylinder", "Barrels", "Bolt"]:
		var node := Node3D.new()
		node.name = part
		node.position = Vector3(0.01, 0.02, -0.03)
		model.add_child(node)
	var rig := Moves.new(model, {"lift": 0.0, "draw": 0.09, "parts": {
		"Slide": [{"on": "bolt", "move": [0, 0, 0.045], "out": [0.0, 0.35], "back": [0.45, 1.0]}],
		"Cylinder": [{"on": "reload", "move": [-0.03, 0, 0], "turn": [0, 0, 20], "out": [0.0, 0.2], "back": [0.8, 1.0]}, {"on": "shots", "turn": [0, 0, 60]}],
		"Barrels": [{"on": "barrels", "turn": [0, 0, 360]}], "Missing": [{"on": "bolt", "out": [0, 1]}]}})
	var gun := Action.new({"feed": {"rounds": 2, "bolt_time": 0.1, "reload_time": 1.0, "self_loading": true, "holds_open": true}})
	var last := 0.0
	var top := 0.0
	var step := 0.0
	for i in 2:
		gun.trigger()
		while gun.doing != "":
			gun.tick(0.0005)
			rig.follow(gun)
			check(absf(rig.shift("Slide").z - last) < 0.002, "a slide never jumps")
			last = rig.shift("Slide").z
			top = maxf(top, last)
			var now := fposmod(model.get_node("Cylinder").rotation.z, TAU)
			check(now - step < deg_to_rad(2.0), "nor does a cylinder")
			step = now
		if i == 0: near(last, 0.0, 1e-6, "forward again")
	near(top, 0.045, 1e-4, "all the way back")
	near(last, 0.045, 1e-6, "and stays there when empty")
	near(rig.shift("Bolt").z, 0.09, 1e-6, "so does a bolt")
	near(model.get_node("Cylinder").rotation.z, deg_to_rad(120), 1e-4, "a step a shot")
	gun.reload(2)
	while gun.doing != "":
		gun.tick(0.0005)
		rig.follow(gun)
		check(absf(rig.shift("Slide").z - last) < 0.002, "nor on the way to a new magazine")
		last = rig.shift("Slide").z
		if gun.doing == "reload" and gun.phase() > 0.4 and gun.phase() < 0.6: near(rig.shift("Cylinder").x, -0.03, 1e-5, "swung out")
	near(last, 0.0, 1e-6, "closed")
	# A barrel that kicks back with the bolt but does not stay there with it.
	rig.sheet.parts["Barrels"] = [{"on": "bolt", "move": [0, 0, 0.02], "out": [0.0, 0.2], "back": [0.3, 0.8], "held": false}]
	rig.open = true
	rig.pose("", 0.0)
	near(rig.shift("Barrels").z, 0.0, 1e-6, "a barrel goes back to its place")
	near(rig.shift("Slide").z, 0.045, 1e-6, "while the slide stays")
	rig.open = false
	rig.sheet.parts["Barrels"] = [{"on": "barrels", "turn": [0, 0, 360]}]
	# A string: stays let go after the last of two shots, and is drawn while loading.
	var bow := Node3D.new()
	var string := Node3D.new()
	string.name = "String"
	bow.add_child(string)
	var round_ := Node3D.new()
	round_.name = "Round"
	bow.add_child(round_)
	var tension := Moves.new(bow, {"parts": {"String": [{"on": "empty", "move": [0, 0, -0.2], "out": [0.0, 0.5], "back": [0.1, 0.7]}],
		"Round": [{"on": "empty", "hide": true, "out": [0, 0.1], "back": [0.4, 0.7]}]}})
	var seen := []
	var arrows := Action.new({"feed": {"rounds": 2, "bolt_time": 0.1, "reload_time": 1.0, "chambers": true, "caseless": true}})
	var was := 0.0
	for want in [0.0, -0.2, 0.0]:
		if want == 0.0 and arrows.count() == 0: arrows.reload(2)
		else: arrows.trigger()
		while arrows.doing != "":
			arrows.tick(0.0005)
			tension.follow(arrows)
			check(absf(tension.shift("String").z - was) < 0.005, "a string never jumps")
			was = tension.shift("String").z
			if not seen or seen[-1][0] != round_.visible: seen.append([round_.visible, arrows.doing, snappedf(arrows.phase(), 0.01)])
		near(was, want, 1e-6, "where the string is left")
	check(seen.size() == 3 and seen[0][0], "a round to be seen at first")
	check(seen.size() == 3 and seen[1][0] == false and seen[1][1] == "bolt" and seen[1][2] < 0.02, "gone with the last shot")
	check(seen.size() == 3 and seen[2] == [true, "reload", 0.4], "and back with the next: %s" % [seen])
	bow.free()
	rig.sheet.parts["Bolt"] = [{"on": "mode", "turn": [0, 90, 0], "at": [0.5, 1.0]}]
	for case in [[0, 45.0], [1, 90.0], [-1, 0.0]]:
		rig.mode = case[0]
		rig.pose("", 0.0)
		near(model.get_node("Bolt").rotation.y, deg_to_rad(case[1]), 1e-4, "a flat selector")
	rig.sheet.parts["Bolt"] = [{"on": "open", "turn": [180, 0, 0]}]
	for case in [[false, 1.0], [0.5, 0.0], [true, -1.0]]:
		rig.open = case[0]
		rig.pose("", 0.0)
		near(model.get_node("Bolt").basis.z.z, case[1], 1e-4, "a blade half way open")
	rig.open = false
	rig.turned = 7.25
	rig.pose("", 0.0)
	near(model.get_node("Barrels").rotation.z, deg_to_rad(90), 1e-4, "a quarter turn")
	model.free()


func recoil() -> void:
	# SAAMI by hand: 14.26 g and 4.7 g of powder at 869 m/s, rifle of 7.95 kg.
	var bare: Dictionary = sheet.load.duplicate()
	bare.gas = 1.75
	near(Recoil.impulse(bare), 19.54, 0.01, "momentum without suppressor")
	var share: float = (Recoil.impulse(sheet.load) / Recoil.impulse(bare)) ** 2
	near(share, 0.4, 0.01, "recoil energy the suppressor leaves")
	var peaks := []
	for dt in [1.0 / 30.0, 1.0 / 240.0]:
		var r := Recoil.new(sheet.hold)
		r.kick(sheet.load, sheet.body.mass, sheet.body.length)
		var top := 0.0
		for i in int(1.0 / dt / 30.0): r.tick(dt)
		top = r.back
		peaks.append([r.back, r.rise])
		check(top > 0.01 and top < 0.03 and r.rise > 0.0 and r.turn == 0.0, "a push of centimetres")
		for i in int(2.0 / dt): r.tick(dt)
		check(absf(r.back) < 1e-5 and absf(r.rise) < 1e-5, "comes to rest")
	near(peaks[0][0], peaks[1][0], 1e-6, "same kick at every frame rate")
	near(peaks[0][1], peaks[1][1], 1e-6, "same rise at every frame rate")
	# By hand: a rod about the shoulder, and a critically damped spring at its peak.
	var free := Recoil.new({"shoulder": 30.0, "aim": 12.0, "lever": 0.03})
	free.kick(sheet.load, 7.95, 1.18, 0.5)
	for i in 5: free.tick(1.0 / 60.0)
	near(free.rise, 12.392 * 0.03 / (7.95 * 1.18 ** 2 / 3.0) / 12.0 / exp(1.0), 1e-5, "how far the muzzle rises")
	near(free.turn, free.rise * 0.5, 1e-7, "and turns")
	var small := Recoil.new({"shoulder": 20.0, "aim": 14.0, "lever": 0.04})
	small.kick(SMALL, 0.9, 0.2, -0.5)
	small.tick(0.02)
	check(small.turn < 0.0 and small.rise > 0.05, "a light pistol flips and leans")


func moves() -> void:
	var model := Node3D.new()
	for part in [["Bolt", Vector3(0, 0, -0.09)], ["Magazine", Vector3(0, -0.055, -0.1)], ["Trigger", Vector3(0, -0.055, 0)]]:
		var node := Node3D.new()
		node.name = part[0]
		node.position = part[1]
		model.add_child(node)
	var rig := Moves.new(model, {"lift": 60.0, "draw": 0.1, "drop": 0.2, "pull": 12.0})
	var bolt: Node3D = model.get_node("Bolt")
	var gun := Action.new(sheet)
	gun.trigger()
	gun.work()
	rig.pose(gun.doing, gun.phase())
	check(model.get_node("Trigger").rotation.x < -0.2 and rig.shift("Bolt") == Vector3.ZERO, "the trigger is back before the bolt moves")
	var far := [0.0]
	gun.ejected.connect(func(_live): far[0] = -1.0)
	var top := 0.0
	var last := 0.0
	while gun.doing == "bolt":
		gun.tick(sheet.feed.bolt_time / 200.0)
		rig.pose(gun.doing, gun.phase())
		if far[0] < 0.0: far[0] = rig.shift("Bolt").z # the case leaves with the bolt fully back
		if rig.shift("Bolt").z > 0.001: check(bolt.rotation.z > deg_to_rad(59.0), "the bolt slides only when lifted")
		check(absf(rig.shift("Bolt").z - last) < 0.006, "the bolt never jumps")
		last = rig.shift("Bolt").z
		top = maxf(top, last)
	near(far[0], 0.1, 0.02, "drawn when the case leaves")
	near(top, 0.1, 0.01, "drawn all the way")
	check(bolt.transform.is_equal_approx(Transform3D(Basis.IDENTITY, Vector3(0, 0, -0.09))), "the bolt closes")
	rig.pose("", 0.0, 0.4, true)
	near(model.get_node("Trigger").rotation.x, deg_to_rad(-12.0), 1e-4, "a held trigger stays back")
	rig.pose("reload", 0.5)
	near(rig.shift("Magazine").y, -0.2, 1e-3, "the magazine is out")
	rig.pose("", 0.0)
	check(rig.shift("Magazine") == Vector3.ZERO and rig.shift("Sling") == Vector3.ZERO, "and back in")
	# A magazine that rocks and a selector, on a second model in another place.
	var rocker := Node3D.new()
	for part in ["Magazine", "Selector"]:
		var node := Node3D.new()
		node.name = part
		node.position = Vector3(0.02, -0.01, -0.17)
		rocker.add_child(node)
	var second := Moves.new(rocker, {"drop": 0.25, "rock": 30.0, "select": [-26.0, -13.0]})
	var foot := func(): return rocker.get_node("Magazine").transform * Vector3(0, -0.2, 0)
	var still: Vector3 = foot.call()
	second.pose("reload", 0.17)
	check(foot.call().z < still.z - 0.03 and second.shift("Magazine").y > -0.02, "its foot swings forward before it falls")
	second.pose("reload", 0.5)
	near(second.shift("Magazine").y, -0.25, 1e-3, "then it is out")
	check(rocker.get_node("Selector").rotation == Vector3.ZERO, "the selector stays as the model has it")
	for case in [[0, -26.0], [1, -13.0]]:
		second.mode = case[0]
		second.pose("", 0.0)
		near(rocker.get_node("Selector").rotation.x, deg_to_rad(case[1]), 1e-4, "the selector shows the mode")
	check(foot.call().is_equal_approx(still), "and the magazine is back in")
	rocker.free()
	model.free()
	var bare := Node3D.new()
	Moves.new(bare, {}).pose("bolt", 0.5)
	bare.free()


func cases() -> void:
	var carbine: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/carbine.json"))
	var pistol := [[0.0, 0.005], [0.019, 0.0048]]
	var tall := Cases.lathe(carbine.case).get_aabb()
	near(tall.size.z, 0.0447, 1e-6, "length of the case")
	near(tall.size.x, 0.0096, 1e-6, "width of its rim")
	var shell := Cases.lathe([[0, 0.011], [0.001, 0.011], [0.0012, 0.0102], [0.016, 0.0102], [0.065, 0.01]], 14, {"from": 0.016, "colour": [0.5, 0.05, 0.04]})
	check(shell.get_surface_count() == 2 and Cases.lathe(pistol).get_surface_count() == 1, "a hull of its own, only where there is one")
	near(shell.surface_get_material(1).albedo_color.r, 0.5, 1e-3, "in its colour")
	near(shell.get_aabb().size.z, 0.065, 1e-6, "and whole")
	var ends := [INF, -INF]
	for v in shell.surface_get_arrays(1)[Mesh.ARRAY_VERTEX]: ends = [minf(ends[0], v.z), maxf(ends[1], v.z)]
	near(ends[1] - ends[0], 0.049, 1e-6, "from where the brass ends to the mouth")
	var mesh := Cases.lathe(pistol).surface_get_arrays(0)
	for i in range(0, mesh[Mesh.ARRAY_VERTEX].size(), 3):
		var out: Vector3 = mesh[Mesh.ARRAY_VERTEX][i] * Vector3(1, 1, 0)
		if absf(mesh[Mesh.ARRAY_NORMAL][i].z) < 0.5: check(out.dot(mesh[Mesh.ARRAY_NORMAL][i]) > 0.0, "the outside faces out")
	# Two guns, two places, two floors, one of them turned: all come down on the right and lie on the floor.
	for case in [[carbine.case, Transform3D.IDENTITY, 1.4], [pistol, Transform3D(Basis(Vector3.UP, 2.1), Vector3(40, 200, -9)), 0.9]]:
		var place: Transform3D = case[1]
		var floor_ := wall(place, Vector3(0, -case[2] - 0.5, 0), Vector3(30, 1, 30))
		await physics_frame
		await physics_frame
		for dt in [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0]:
			var brass := Cases.new(case[0], 8)
			root.add_child(brass)
			var rings := []
			brass.landed.connect(func(_at, speed): rings.append(speed))
			for i in 5: brass.throw(place)
			check(brass.flying() == 5 and brass.multimesh.visible_instance_count == 5, "five in the air")
			for i in roundi(4.0 / dt): brass.tick(dt, root.world_3d.direct_space_state)
			check(brass.flying() == 0, "all at rest after four seconds")
			check(rings.size() >= 10 and rings.max() > 3.0, "each rings more than once")
			for i in 5:
				var lies: Vector3 = place.affine_inverse() * brass.places[i].origin
				near(lies.y, brass.radius - case[2], 0.002, "on the floor, not in it")
				check(lies.x > 0.8 and lies.x < 4.0, "to the right, %.2f m" % lies.x)
				near(brass.places[i].basis.z.y, 0.0, 0.01, "on its side")
			for i in 6: brass.throw(place)
			check(brass.multimesh.visible_instance_count == 8 and brass.flying() == 6, "the oldest make room")
			for i in 6: brass.throw(place)
			check(brass.flying() == 8, "even one still in the air, and it falls once")
			brass.throw(place, place.basis * Vector3(0, 0, -20))
			var fast: int = brass._flying[-1].i
			for k in roundi(0.25 / dt): brass.tick(dt, root.world_3d.direct_space_state)
			check((place.affine_inverse() * brass.places[fast].origin).z < -3.5, "carried on by a gun that moves")
			brass.away = Vector3(3, 1, -3)
			brass.throw(place)
			var i: int = brass._flying[-1].i
			for k in roundi(0.2 / dt): brass.tick(dt, root.world_3d.direct_space_state)
			check((place.affine_inverse() * brass.places[i].origin).z < -0.3, "thrown forward when told to")
			brass.free()
		floor_.free()


func flash() -> void:
	var bright := Flash.new(0.2)
	var quiet := Flash.new(0.2, 0.0)
	for f in [bright, quiet]:
		root.add_child(f)
		check(not f.visible, "dark before the shot")
		f.fire()
	check(bright.visible and bright.light.light_energy > 1.0 and not quiet.visible, "lit at once, and not through a suppressor")
	bright._process(0.5)
	check(bright.visible and bright.light.light_energy > 1.0, "drawn once even in a long frame")
	bright._process(0.017)
	check(bright.light.light_energy < 1.0, "mostly gone a frame later")
	bright._process(0.017)
	check(not bright.visible, "gone after three")
	bright.free()
	quiet.free()
