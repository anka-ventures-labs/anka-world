extends SceneTree
# Hand weapons in two unlike places: a sword of 0.9 m, a knife of 0.25 m, a pole of 2 m and a pair of short swords, at
# the origin and in a place that is turned, leaning and raised. Headless. The weapons are invented.
const Blade := preload("res://addons/anka_world/weapons/blade.gd")
const RATES := [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 2.0] # the last one is a single long stall
const SWORD := {"set": "sword", "kind": ["cut", "thrust"], "blade": {"base": 0.12, "tip": 0.9},
		"body": {"mass": 1.1, "length": 1.05, "balance": 0.12}}
const KNIFE := {"set": "knife", "kind": ["cut", "thrust"], "blade": {"base": 0.02, "tip": 0.17},
		"body": {"mass": 0.3, "length": 0.25, "balance": 0.01}}
const POLE := {"set": "pole", "kind": "blunt", "blade": {"base": 1.0, "tip": 1.4},
		"body": {"mass": 2.2, "length": 2.0, "balance": 0.45}}
const TWIN := {"set": "twin", "kind": "cut", "blade": {"base": 0.1, "tip": 0.5},
		"body": {"mass": 0.65, "length": 0.62, "balance": 0.08}}
var failed := false
var sets: Dictionary


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.5f, not %.5f" % [label, a, b])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	Engine.physics_ticks_per_second = 1000 # only waiting for what was put up to be there: the swings have their own time
	sets = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json"))
	data()
	weight()
	for sheet in [SWORD, KNIFE, POLE, TWIN]:
		smooth(sheet)
		row(sheet)
	guard()
	parry()
	await aimed()
	await gone_meanwhile()
	await close_by()
	await inside()
	for place in [Transform3D.IDENTITY, Transform3D(Basis(Vector3.UP, 2.1) * Basis(Vector3.RIGHT, -0.4), Vector3(300, 1500, -80))]:
		for case in [[SWORD, 0.95], [KNIFE, 0.68], [POLE, 1.4]]: await cuts(case[0], place, case[1])
		await thrusts(place)
		await misses(place)
		await stops(place)
		await moving(place)
		await pair(place)
		await shaft(place)
		await through(place)
		await turning(place)
		await areas(place)
	if not failed: print("ANKA BLADES OK")
	quit(int(failed))


func board(place: Transform3D, at: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.add_child(shape)
	root.add_child(body)
	body.global_transform = place * Transform3D(Basis.IDENTITY, at)
	return body


# Every set is whole, in order, and leads with the edge.
func data() -> void:
	for name in ["knife", "sword", "club", "pole", "twin"]:
		var set_: Dictionary = sets[name]
		check(set_.light.size() >= 3 and set_.heavy.size() >= 1 and set_.has("idle") and set_.has("guard"), name + " is a whole set")
		var tip: float = {"knife": 0.18, "sword": 0.85, "club": 0.7, "pole": 1.4, "twin": 0.5}[name]
		var sheet := {"set": name, "kind": "cut", "blade": {"base": tip / 2.0, "tip": tip}, "body": {"mass": 1.0, "length": 1.0, "balance": 0.1}}
		for kind in ["light", "heavy"]:
			for i in set_[kind].size():
				var swing: Dictionary = set_[kind][i]
				var label := "%s, %s" % [name, swing.name]
				var keys: Array = swing.keys if not swing.has("hands") or 0.0 in swing.hands else swing.second
				check(keys[0][0] <= swing.hit[0] and swing.hit[0] < swing.hit[1] and swing.hit[1] <= swing.chain[0]
						and swing.chain[0] < swing.chain[1] and swing.chain[1] <= swing.end and keys[-1][0] < swing.end, label + ": times in order")
				var b := Blade.new(sheet, sets)
				b.pace = 1.0
				b._start(kind, i)
				for hand in swing.get("hands", [0]):
					var top := 0.0
					for k in 41:
						var t: float = lerpf(swing.hit[0], swing.hit[1], k / 40.0)
						var now: Transform3D = b._place(hand, t)
						var spot := Vector3(0, 0, -tip)
						var speed: Vector3 = (b._place(hand, t + 0.0005) * spot - b._place(hand, t - 0.0005) * spot) / 0.001
						top = maxf(top, speed.length())
						if speed.length() < 2.0: continue
						var lead: Vector3 = now.basis.z if swing.get("thrust", false) else now.basis.y
						check(speed.normalized().dot(-lead) > 0.85, "%s: the %s leads" % [label, "point" if swing.get("thrust", false) else "edge"])
					# Knife: 14.9 m/s was the fastest slash of 87 people. Nothing here is meant to be faster than a cut can be.
					check(top > 5.0 and top < (14.9 if name == "knife" else 32.0), "%s: %.1f m/s at the tip" % [label, top])


func weight() -> void:
	var heavy := SWORD.duplicate(true)
	heavy.body.mass *= 2.0
	near(Blade.new(heavy, sets).pace / Blade.new(SWORD, sets).pace, 1.2058, 0.001, "twice the weight, 21 percent slower")
	near(Blade.new(KNIFE, sets).pace, 1.0, 1e-6, "a knife is as light as the arm")
	# (0.05 + 1.1 * 0.12^2) / 0.12, to the power 0.27.
	near(Blade.new(measured(), sets).pace, 0.8504, 0.001, "a measured inertia is used")


func measured() -> Dictionary:
	var sheet := SWORD.duplicate(true)
	sheet.body.inertia = 0.05
	return sheet


# Place and speed run on without a jump: through a row, into the guard out of a recovery, and out of it.
func smooth(sheet: Dictionary) -> void:
	var dt := 0.0005
	var b := Blade.new(sheet, sets)
	var lasts := [b.pose(0), b.pose(1)]
	var speeds := [Vector3.ZERO, Vector3.ZERO]
	var tip := Vector3(0, 0, -sheet.blade.tip)
	var starts := []
	var worst := 0.0
	b.began.connect(func(kind, index): starts.append([kind, index]))
	for i in roundi(8.0 / dt):
		var t := i * dt
		if t < 3.0 and i % 200 == 0: b.attack()
		elif t < 3.3 and i % 200 == 0: b.attack("heavy")
		if absf(t - 5.0) < dt / 2.0: b.attack()
		if absf(t - 5.45) < dt / 2.0: b.guard(true)
		if absf(t - 5.52) < dt / 2.0: b.guard(false)
		b.tick(dt, Transform3D.IDENTITY)
		for hand in 2:
			var now := b.pose(hand)
			var speed: Vector3 = (now * tip - lasts[hand] * tip) / dt
			worst = maxf(worst, speed.distance_to(speeds[hand]))
			check(speed.length() < 35.0, "%s at %.3f: %.1f m/s is a jump" % [sheet.set, t, speed.length()])
			check(speed.distance_to(speeds[hand]) < 2.0, "%s at %.3f: speed jumps by %.1f m/s" % [sheet.set, t, speed.distance_to(speeds[hand])])
			lasts[hand] = now
			speeds[hand] = speed
	check(starts.size() >= 5 and ["heavy", 0] in starts and ["light", 2] in starts, "%s went through its row" % sheet.set)
	check(b.pose().is_equal_approx(Blade.new(sheet, sets).pose()) and b.doing == "", "%s rests where it is carried" % sheet.set)
	# From -100 to -140 degrees it turns 40, not 320, though Godot's quaternions change sign in between.
	b._go("", [[[0.1, 0, 0, 0, 0, -100, 0], [0.3, 0, 0, 0, 0, -140, 0]], []])
	b.tick(0.2, Transform3D.IDENTITY)
	check(b.pose().basis.z.dot(Vector3.BACK.rotated(Vector3.UP, deg_to_rad(-120))) > 0.99, "the short way round")


# The row of swings: remembered when early, at once in the window, over when late. The same at every frame rate.
func row(sheet: Dictionary) -> void:
	var last := Transform3D.IDENTITY
	for dt in RATES:
		var b := Blade.new(sheet, sets)
		var starts := []
		b.began.connect(func(_kind, index): starts.append(index))
		b.attack()
		var early: float = snappedf(b.swings.light[0].chain[0] * b.pace - 0.08, 1.0 / 12.0)
		_run(b, early, dt)
		check(b.attack() and starts == [0], "%s: pressed early, and remembered" % sheet.set)
		_run(b, 7.0 / 12.0 - early, dt)
		check(starts == [0, 1] and b.index == 1, "%s: goes on to the second" % sheet.set)
		if dt != RATES[0]: check(b.pose().is_equal_approx(last), "%s: in the same place at any frame rate" % sheet.set)
		last = b.pose()
	var swing: Dictionary = sets[sheet.set].light[0]
	for case in [[(swing.chain[0] + swing.chain[1]) / 2.0, [0, 1], true], [(swing.chain[1] + swing.end) / 2.0, [0], true], [swing.end + 0.1, [0, 0], true], [0.01, [0], false]]:
		var b := Blade.new(sheet, sets)
		var starts := []
		b.began.connect(func(_kind, index): starts.append(index))
		b.attack()
		b.tick(case[0] * b.pace, Transform3D.IDENTITY)
		check(b.attack() == case[2] and starts == case[1], "%s: pressed at %.2f s" % [sheet.set, case[0]])
		b.tick(swing.end * b.pace, Transform3D.IDENTITY)
		check(starts == ([0] if not case[2] else [0, 1] if case[1] == [0, 1] else [0, 0]), "%s: a late press begins again, a far too early one is lost" % sheet.set)
	var b := Blade.new(sheet, sets)
	check(not b.attack("dance") and b.doing == "", "a swing the set does not have")


func _run(b: RefCounted, time: float, dt: float, eye := Transform3D.IDENTITY, space: PhysicsDirectSpaceState3D = null) -> void:
	for i in maxi(1, roundi(time / dt)): b.tick(minf(dt, time), eye, space)


func guard() -> void:
	for eye in [Transform3D.IDENTITY, Transform3D(Basis(Vector3.UP, 2.1), Vector3(300, 1500, -80))]:
		var b := Blade.new(SWORD, sets)
		b.tick(0.01, eye)
		check(not b.blocks(eye.basis * Vector3.FORWARD), "nothing is blocked without a guard")
		b.guard(true)
		check(b.blocks(eye.basis * Vector3(0.3, 0.1, -1)) and not b.parrying(), "a guard blocks at once")
		check(not b.blocks(eye.basis * Vector3.BACK) and not b.blocks(eye.basis * Vector3(1, 0, -0.1)), "but not from behind or the side")
		_run(b, 0.5, 1.0 / 60.0, eye)
		check(b.blocks(eye.basis * Vector3.FORWARD) and not b.parrying(), "later it only blocks")
		var up := b.pose()
		b.stop()
		b.tick(0.05, eye)
		check(b.pose().origin.z > up.origin.z + 0.01 and b.doing == "guard", "a blow pushes it back")
		_run(b, 0.5, 1.0 / 60.0, eye)
		check(b.pose().is_equal_approx(up), "and it comes up again")
		check(b.attack() and not b.blocks(eye.basis * Vector3.FORWARD), "a swing opens the guard")
		_run(b, 1.5, 1.0 / 60.0, eye)
		check(b.doing == "guard", "a held guard comes back after it")
		check(b.blocks(eye.basis * Vector3.FORWARD) and not b.parrying(), "and blocks")
		b.guard(false)
		_run(b, 0.5, 1.0 / 60.0, eye)
		check(b.doing == "" and not b.blocks(eye.basis * Vector3.FORWARD), "and is lowered")
	var own := SWORD.duplicate(true)
	own.guard = {"arc": 120, "parry": 0.0}
	var wide := Blade.new(own, sets)
	wide.guard(true)
	check(wide.blocks(Vector3.RIGHT) and not wide.parrying(), "a weapon may have a guard of its own")
	# In the way up it breaks the swing off, in the hitting window it waits.
	var swing: Dictionary = sets.sword.light[0]
	for case in [[swing.hit[0] * 0.5, true], [(swing.hit[0] + swing.hit[1]) / 2.0, false], [swing.hit[1] + 0.01, true]]:
		var b := Blade.new(SWORD, sets)
		b.attack()
		b.tick(case[0] * b.pace, Transform3D.IDENTITY)
		b.guard(true)
		check((b.doing == "guard") == case[1], "guard at %.2f s of a swing" % case[0])
		b.tick(0.12, Transform3D.IDENTITY)
		check(b.doing == "guard", "up as soon as it can be")
	# The later wish counts: a swing remembered before the guard was raised is forgotten.
	var b := Blade.new(SWORD, sets)
	var starts := []
	b.began.connect(func(_kind, index): starts.append(index))
	b.attack()
	b.tick((swing.hit[0] + swing.hit[1]) / 2.0 * b.pace, Transform3D.IDENTITY)
	check(b.attack(), "remembered")
	b.guard(true)
	_run(b, 1.0, 1.0 / 60.0)
	check(starts == [0] and b.doing == "guard", "the guard comes up in its stead: %s, %s" % [starts, b.doing])
	b.guard(false)
	_run(b, 1.0, 1.0 / 60.0)
	check(starts == [0] and b.doing == "", "and it does not come later")


# A parry needs a guard that is up and was pressed for, and a rest since the last. Pressing over and over does not help.
func parry() -> void:
	var dt := 1.0 / 60.0
	for name in ["knife", "sword", "club", "pole", "twin"]:
		var sheet := SWORD.duplicate(true)
		sheet.set = name
		var set_: Dictionary = sets[name].guard
		for rate in RATES:
			var b := Blade.new(sheet, sets)
			b.guard(true)
			b.tick(set_.raise * 0.5, Transform3D.IDENTITY)
			check(b.blocks(Vector3.FORWARD) and not b.parrying(), name + ": on its way up it blocks, no more")
			b.tick(set_.raise * 0.5 + 0.01, Transform3D.IDENTITY)
			check(b.parrying(), name + ": a press just before the blow parries")
			_run(b, set_.parry + 0.05, rate)
			check(not b.parrying() and b.blocks(Vector3.FORWARD), name + ": later it only blocks")
		for frames in range(1, 31):
			var b := Blade.new(sheet, sets)
			var turned := 0
			for i in 1200:
				if i % frames == 0: b.guard(not b.guarding)
				b.tick(dt, Transform3D.IDENTITY)
				turned += int(b.parrying())
			check(turned < 1200 * 0.25, "%s: tapping every %d frames parries %d percent of the time" % [name, frames, turned / 12])
			# An honest press after a rest works again, however wild the tapping was.
			b.guard(false)
			_run(b, set_.get("rest", 0.5) + 0.02, dt)
			b.guard(true)
			_run(b, set_.raise + 0.03, dt)
			check(b.parrying(), "%s: after a rest it parries again" % name)
		sheet.guard = {"rest": 0.0}
		var b := Blade.new(sheet, sets)
		b.guard(true)
		_run(b, 1.0, dt)
		b.attack()
		for i in 120:
			b.tick(dt, Transform3D.IDENTITY)
			check(not b.parrying(), name + ": a guard that comes back by itself does not parry")


# Every swing of every set meets a post as narrow as a person's neck and shoulders, straight ahead at the range it is made for,
# and somebody anywhere nearer.
func aimed() -> void:
	var sheets := []
	for name in ["knife", "sword", "club", "pole", "twin"]:
		for tip in {"knife": [0.12, 0.18], "sword": [0.45, 0.85], "club": [0.5, 0.75], "pole": [1.25, 1.55], "twin": [0.35, 0.5]}[name]:
			sheets.append({"title": "%s of %.2f m" % [name, tip], "set": name, "kind": ["cut", "thrust"], "blade": {"base": tip * {"club": 0.5, "pole": 0.8}.get(name, 0.2), "tip": tip},
					"body": {"mass": 1.0, "length": tip + 0.2, "balance": tip * 0.3}})
	# And the weapons there are.
	for file in DirAccess.get_files_at("res://addons/anka_world/weapons/sheets"):
		var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/" + file))
		if sheet.has("set"): sheets.append(sheet)
	check(sheets.size() > 10, "sheets to try")
	for sheet in sheets:
		var far := clampf(0.35 + sheet.blade.tip * 0.8, 0.5, 1.7)
		await _meets(sheet, board(Transform3D.IDENTITY, Vector3(0, -0.67, -far - 0.12), Vector3(0.24, 1.9, 0.24)), "a post at %.2f m" % far)
		# Somebody 0.3 m round, from as near as two people stand to the reach the weapon is made for.
		for step in range(roundi(sets[sheet.set].get("from", 0.5) * 10.0), floori((far + 0.3) * 10.0) + 1):
			await _meets(sheet, person(Transform3D.IDENTITY, step / 10.0), "somebody at %.1f m" % (step / 10.0))


func person(place: Transform3D, far: float) -> StaticBody3D:
	var body := board(place, Vector3(0, -0.67, -far), Vector3.ONE)
	var round_ := CylinderShape3D.new()
	round_.radius = 0.3
	round_.height = 1.9
	body.get_child(0).shape = round_
	return body


# Whoever is already within the reach of a thrust as it starts gets a real one: at least a third of the energy it has at
# its best distance, once, the same at any frame rate. And so does whoever a cut starts in.
func close_by() -> void:
	for file in DirAccess.get_files_at("res://addons/anka_world/weapons/sheets"):
		var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/" + file))
		if not sheet.has("set"): continue
		for kind in ["light", "heavy"]:
			for i in sets[sheet.set][kind].size():
				var swing: Dictionary = sets[sheet.set][kind][i]
				# Backhands start in somebody near by, thrusts nearly always.
				if not swing.get("thrust", false) and not swing.name.begins_with("back"): continue
				var nearest := roundi(sets[sheet.set].get("from", 0.5) * 10.0)
				var label := "%s, %s" % [file.get_basename(), swing.name]
				var energies := {}
				var made_for := floori((clampf(0.35 + sheet.blade.tip * 0.8, 0.5, 1.7) + 0.3) * 10.0)
				for step in range(5, made_for + 4): # a little further, to find the best
					var somebody := person(Transform3D.IDENTITY, step / 10.0)
					await physics_frame
					await physics_frame
					var first := {}
					for dt in RATES:
						var b := Blade.new(sheet, sets)
						var hits := []
						b.struck.connect(func(hit): hits.append(hit))
						b._start(kind, i)
						_run(b, 2.0, dt, Transform3D.IDENTITY, root.world_3d.direct_space_state)
						if step >= nearest and step <= made_for: check(hits.size() == 1, "%s at %.1f m: %d times" % [label, step / 10.0, hits.size()])
						if hits.size() != 1: continue
						if first.is_empty(): first = hits[0]
						near(hits[0].energy, first.energy, 0.02 * first.energy + 0.01, "%s at %.1f m, the energy at %.0f frames a second" % [label, step / 10.0, 1.0 / dt])
						check(hits[0].position.distance_to(first.position) < 0.005 and hits[0].kind == first.kind and hits[0].normal.is_normalized(), "%s at %.1f m: the place at %.0f frames a second" % [label, step / 10.0, 1.0 / dt])
						check(Vector2(hits[0].position.x, hits[0].position.z + step / 10.0).length() < 0.302, "%s at %.1f m: on or in him" % [label, step / 10.0])
					if not first.is_empty(): energies[step] = first.energy
					somebody.free()
				var best: float = energies.values().max()
				if not swing.get("thrust", false): continue # how hard a cut is near by is for its arc to say
				for step in range(5, made_for + 1): check(energies.get(step, 0.0) > best / 3.0, "%s at %.1f m: %.1f J of %.1f" % [label, step / 10.0, energies.get(step, 0.0), best])


# What a swing begins inside of: struck when the point in it is fastest, not at the start and not at the end, where the
# weapon goes in at that moment; at once when it is gone; and what is nearer along the weapon first.
func inside() -> void:
	var at := Transform3D.IDENTITY
	var space := root.world_3d.direct_space_state
	var somebody := person(at, 0.5)
	await physics_frame
	await physics_frame
	# A cut that starts with the hand and the blade in him counts as far out on the blade as it is in him.
	var b := Blade.new(SWORD, sets)
	var hits := []
	b.struck.connect(func(hit): hits.append(hit))
	b._start("light", 2)
	_run(b, 2.0, 1.0 / 60.0, at, space)
	check(hits.size() == 1 and hits[0].along > 0.18 and hits[0].speed > 7.0, "a cut that starts in somebody: %s" % [hits.map(func(hit): return [hit.along, hit.speed])])
	for case in [[SWORD, 3, 0.8], [POLE, 1, 0.8], [POLE, 2, 0.8]]:
		var sheet: Dictionary = case[0]
		somebody.global_position.z = -case[2]
		await physics_frame
		await physics_frame
		var it: WeakRef
		var found := []
		b = Blade.new(sheet, sets)
		it = weakref(b)
		b.struck.connect(func(hit): found.append([hit, it.get_ref().clock, it.get_ref().pose()]))
		b._start("light", case[1])
		# When the point that struck is fastest, looked for apart from the engine.
		_run(b, 2.0, 0.001, at, space)
		check(found.size() == 1, "%s: once" % sheet.set)
		if found.size() != 1: continue
		var hit: Dictionary = found[0][0]
		var c := Blade.new(sheet, sets)
		c._start("light", case[1])
		var spot := Vector3(0, 0, -hit.along)
		var top := 0.0
		var when := 0.0
		for t in range(roundi(c._swing.hit[0] * c.pace * 1000.0), roundi(c._swing.hit[1] * c.pace * 1000.0)):
			var speed: float = (c._place(0, t / 1000.0 + 0.0005) * spot).distance_to(c._place(0, t / 1000.0 - 0.0005) * spot) / 0.001
			if speed > top:
				top = speed
				when = t / 1000.0
		near(hit.speed, top, 0.05 * top, sheet.set + ": as fast as that point goes")
		near(found[0][1], when, 0.016, sheet.set + ": and at that moment")
		var on: Vector3 = found[0][2].affine_inverse() * hit.position
		check(Vector2(on.x, on.y).length() < 0.01, "%s: where the weapon goes in, %.3f m beside it" % [sheet.set, Vector2(on.x, on.y).length()])
	# He is gone before the thrust is fast.
	b = Blade.new(SWORD, sets)
	hits.clear()
	b.struck.connect(func(hit): hits.append(hit))
	b._start("light", 3)
	b.tick(b._swing.hit[0] * b.pace + 0.001, at, space)
	check(hits.is_empty(), "not at the start")
	somebody.global_position.z = -30.0
	await physics_frame
	await physics_frame
	b.tick(b._apart * 1.1, at, space)
	check(hits.size() == 1 and hits[0].speed < 6.0, "struck as he leaves, with what it had: %s" % [hits.map(func(hit): return hit.speed)])
	_run(b, 1.0, 1.0 / 60.0, at, space)
	check(hits.size() == 1, "and not again")
	somebody.free()
	# Two plates across the blade as a cut opens. The outer point is fastest long before the inner, and still comes second.
	b = Blade.new(SWORD, sets)
	b._start("light", 0)
	var open: Transform3D = b._place(0, b._swing.hit[0] * b.pace)
	var plates := [board(open, Vector3(0, 0, -0.13), Vector3(0.6, 0.6, 0.02)), board(open, Vector3(0, 0, -0.8), Vector3(0.1, 0.1, 0.02))]
	await physics_frame
	await physics_frame
	for stops in [false, true]:
		b = Blade.new(SWORD, sets)
		var order := []
		var it: WeakRef = weakref(b)
		b.struck.connect(func(hit):
			order.append(hit.collider)
			if stops: it.get_ref().stop())
		b._start("light", 0)
		_run(b, 1.0, 1.0 / 60.0, at, space)
		check(order == (plates.slice(0, 1) if stops else plates), "the nearer first, and the other safe if it stops there: %d" % order.size())
	for plate in plates: plate.free()


# The whole row, each swing asked for once the one before it runs.
# Somebody else may kill him while the blade is in him. Then nobody is struck, and whoever stands there too still is.
func gone_meanwhile() -> void:
	var times := 0
	for sheet in [KNIFE, SWORD, POLE]:
		for kind in ["light", "heavy"]:
			var him := person(Transform3D.IDENTITY, 0.55)
			var other := person(Transform3D.IDENTITY, 0.6)
			await physics_frame
			await physics_frame
			var b := Blade.new(sheet, sets)
			var met := []
			b.struck.connect(func(hit): met.append(hit.collider if is_instance_valid(hit.collider) else null))
			for t in 2000: # the whole row, until a swing begins inside of him
				if b.doing == "": b.attack(kind)
				elif b.phase() > 0.6: b.attack(kind)
				b.tick(1.0 / 240.0, Transform3D.IDENTITY, root.world_3d.direct_space_state)
				if b._held.any(func(held): return held.collider == him): break
			if b._held.any(func(held): return held.collider == him):
				times += 1
				met.clear()
				him.free()
				await physics_frame
				_run(b, 2.0, 1.0 / 240.0, Transform3D.IDENTITY, root.world_3d.direct_space_state)
				check(met == [other], "only who is still there: %s" % [met])
			else: him.free()
			other.free()
	check(times >= 3, "freed while a blade was in him: %d" % times)


func _meets(sheet: Dictionary, thing: StaticBody3D, what: String) -> void:
	await physics_frame
	await physics_frame
	for kind in ["light", "heavy"]:
		var b := Blade.new(sheet, sets)
		var met := {}
		b.struck.connect(func(hit): met[hit.swing] = met.get(hit.swing, 0) + 1)
		var begun := [0]
		b.began.connect(func(_kind, _index): begun[0] += 1)
		var asked := 0
		for t in 400:
			if asked == begun[0] and asked < b.swings[kind].size() and b.attack(kind): asked += 1
			b.tick(1.0 / 60.0, Transform3D.IDENTITY, root.world_3d.direct_space_state)
			if asked == b.swings[kind].size() and b.doing == "": break
		for swing in b.swings[kind]: check(met.get(swing.name, 0) == 1, "%s: %s meets %s %d times" % [sheet.title, swing.name, what, met.get(swing.name, 0)])
	thing.free()


# 5 mm of board stood in the way of a cut: struck once, on the near side, at the same place and speed at any frame rate.
func cuts(sheet: Dictionary, place: Transform3D, far: float) -> void:
	var thin := board(place, Vector3(0.05, -0.3, -far), Vector3(0.005, 1.0, 0.16))
	var small := board(place, Vector3(-0.1, -0.3, -far), Vector3(0.005, 1.0, 0.045))
	await physics_frame
	await physics_frame
	var space := root.world_3d.direct_space_state
	var first := {}
	for dt in RATES:
		var b := Blade.new(sheet, sets)
		var hits := []
		var airs := []
		b.struck.connect(func(hit): hits.append(hit))
		b.swung.connect(func(speed, _hand): airs.append(speed))
		b.attack()
		_run(b, 2.0, dt, place, space)
		var label := "%s at %.0f frames a second" % [sheet.set, 1.0 / dt]
		check(hits.size() == 2, "%s: two boards, %d hits" % [label, hits.size()])
		check(airs.size() == 1, label + ": heard once")
		if hits.size() != 2: continue
		check(hits[0].collider == thin and hits[1].collider == small, label + ": the near one first")
		var hit: Dictionary = hits[0]
		var at: Vector3 = place.affine_inverse() * hit.position
		near(at.x, 0.0525, 0.001, label + ": on its near face")
		check((place.basis.inverse() * hit.normal).x > 0.99 and (place.basis.inverse() * hit.direction).x < -0.7, label + ": from the right")
		check(hit.speed > 5.0 and hit.speed <= airs[0] * 1.05, "%s: %.1f m/s" % [label, hit.speed])
		check(hit.kind == ("blunt" if sheet.set == "pole" else "cut") and hit.hand == 0, label + ": how it struck")
		near(hit.energy, 0.5 * hit.mass * hit.speed * hit.speed, 1e-3, label + ": energy")
		# An even rod struck across at r from its middle: m / (1 + 12 (r / L)^2).
		near(hit.mass, sheet.body.mass / (1.0 + 12.0 * pow((hit.along - sheet.body.balance) / sheet.body.length, 2)), sheet.body.mass * 0.06, label + ": mass behind it")
		if first.is_empty(): first = hit
		else:
			check(hit.position.distance_to(first.position) < 0.002, label + ": in the same place as at 24")
			near(hit.speed, first.speed, 0.01 * first.speed, label + ": as fast as at 24")
	# What the game leaves out, and what is on another layer.
	var b := Blade.new(sheet, sets)
	var hits := []
	b.struck.connect(func(hit): hits.append(hit))
	b.attack()
	for i in 60: b.tick(1.0 / 60.0, place, space, 0xFFFFFFFF, [thin.get_rid(), small.get_rid()])
	b.attack()
	for i in 60: b.tick(1.0 / 60.0, place, space, 2)
	check(hits.is_empty(), "%s: left out" % sheet.set)
	thin.free()
	small.free()


func thrusts(place: Transform3D) -> void:
	# 1 mm of sheet, a hand's width, before the point.
	var thin := board(place, Vector3(0.05, -0.12, -0.85), Vector3(0.4, 0.4, 0.001))
	await physics_frame
	await physics_frame
	for case in [[KNIFE, 2, "thrust"], [SWORD, 3, "thrust"], [POLE, 2, "blunt"]]:
		thin.global_transform = place * Transform3D(Basis.IDENTITY, Vector3(0.08, -0.15, -0.45 - case[0].blade.tip))
		await physics_frame
		await physics_frame
		for dt in RATES:
			var b := Blade.new(case[0], sets)
			var hits := []
			b.struck.connect(func(hit): hits.append(hit))
			b._start("light", case[1])
			_run(b, 2.0, dt, place, root.world_3d.direct_space_state)
			check(hits.size() == 1, "%s: a thrust, %d hits" % [case[0].set, hits.size()])
			if hits.is_empty(): continue
			check(hits[0].kind == case[2], "%s: counts as %s" % [case[0].set, hits[0].kind])
			near(hits[0].along, case[0].blade.tip, 0.01, case[0].set + ": with the point")
			check(hits[0].mass > case[0].body.mass * 0.75, "%s: with the whole weight behind it, %.2f kg" % [case[0].set, hits[0].mass])
	# Inside the reach, against the shaft: met when the pole starts forward.
	thin.global_transform = place * Transform3D(Basis.IDENTITY, Vector3(0.08, -0.3, -0.7))
	await physics_frame
	await physics_frame
	var near_ := Blade.new(POLE, sets)
	var close := []
	near_.struck.connect(func(hit): close.append(hit))
	near_._start("light", 2)
	_run(near_, 2.0, 1.0 / 60.0, place, root.world_3d.direct_space_state)
	check(close.size() == 1, "something closer than the striking part is met: %d" % close.size())
	thin.free()


# Behind the holder, above, and a hand out of reach: never struck by anything.
func misses(place: Transform3D) -> void:
	var walls := [board(place, Vector3(0, 0, 0.75), Vector3(4, 4, 0.02)), board(place, Vector3(0, 0, -2.3), Vector3(6, 6, 0.02)),
			board(place, Vector3(0, 1.9, 0), Vector3(4, 0.02, 4))]
	await physics_frame
	await physics_frame
	for sheet in [SWORD, KNIFE, POLE, TWIN]:
		for kind in ["light", "heavy"]:
			for i in sets[sheet.set][kind].size():
				for dt in [1.0 / 24.0, 1.0 / 144.0]:
					var b := Blade.new(sheet, sets)
					b.struck.connect(func(hit): check(false, "%s, %s struck %s" % [sheet.set, hit.swing, place.affine_inverse() * hit.position]))
					b._start(kind, i)
					_run(b, 1.5, dt, place, root.world_3d.direct_space_state)
	for wall in walls: wall.free()


# Stopped by a wall: what is behind it is safe, and the weapon springs back without a jump.
func stops(place: Transform3D) -> void:
	var wall := board(place, Vector3(0.1, -0.3, -1.0), Vector3(0.1, 1.5, 0.6))
	var behind := board(place, Vector3(-0.1, -0.3, -1.0), Vector3(0.1, 1.5, 0.6))
	await physics_frame
	await physics_frame
	var first = null
	for dt in RATES:
		var b := Blade.new(SWORD, sets)
		var hits := []
		var it: WeakRef = weakref(b) # a blade held by its own signal would never be freed
		b.struck.connect(func(hit): hits.append(hit.collider); it.get_ref().stop())
		b.attack()
		_run(b, 5.0 / 12.0, dt, place, root.world_3d.direct_space_state)
		check(hits == [wall], "stopped at the wall")
		check(b.doing == "recoil", "and springing back")
		if first == null: first = b.pose()
		else: check(b.pose().origin.distance_to(first.origin) < 0.002, "the same at any frame rate")
		b.attack()
		_run(b, 2.0, dt, place)
		check(b.doing == "" and b.pose().is_equal_approx(Blade.new(SWORD, sets).pose()), "and back at rest")
	for case in [[SWORD, 0.0], [POLE, 0.0], [POLE, 0.03], [POLE, 0.06]]:
		var sheet: Dictionary = case[0]
		if sheet == POLE: wall.global_transform = place * Transform3D(Basis.IDENTITY, Vector3(case[1], -0.35, -0.85)) # at the shaft
		if sheet == POLE: wall.get_child(0).shape.size = Vector3(0.1, 1.0, 0.1)
		await physics_frame
		await physics_frame
		var b := Blade.new(sheet, sets)
		var it: WeakRef = weakref(b)
		b.struck.connect(func(_hit): it.get_ref().stop())
		b.attack()
		var last := b.pose()
		var tip := Vector3(0, 0, -sheet.blade.tip)
		for i in 4000:
			b.tick(0.00025, place, root.world_3d.direct_space_state)
			var step: float = (b.pose() * tip).distance_to(last * tip)
			check(step < 0.01, "%s: %.3f m is a jump" % [sheet.set, step])
			if sheet == SWORD and b.doing == "swing" and b.clock > sets.sword.light[0].hit[0] * b.pace:
				var ray := PhysicsRayQueryParameters3D.create(place * b.pose() * Vector3(0, 0, -0.12), place * b.pose() * tip)
				ray.exclude = [behind.get_rid()]
				check(root.world_3d.direct_space_state.intersect_ray(ray).is_empty(), "it is never drawn in what it has not struck")
			last = b.pose()
		check(b.doing == "", sheet.set + " was stopped and is at rest")
	wall.free()
	behind.free()


# The holder's own way counts: running and turning into it is faster, and what a stall skips over is still struck.
func moving(place: Transform3D) -> void:
	var post := board(place, Vector3(0.05, -0.2, -3.5), Vector3(0.6, 2.0, 0.005))
	await physics_frame
	await physics_frame
	var still := 0.0
	for dt in RATES:
		var b := Blade.new(SWORD, sets)
		var hits := []
		b.struck.connect(func(hit): hits.append(hit))
		b.tick(1e-4, place)
		b._start("light", 3)
		var t := 0.0
		while t < 1.0 - 1e-6:
			var step := minf(dt, 1.0 - t)
			t += step
			b.tick(step, place.translated_local(Vector3(0, 0, -8.0 * t)), root.world_3d.direct_space_state)
		check(hits.size() == 1, "struck on the run")
		if hits.size() != 1: continue
		check(hits[0].speed > 8.0, "with the runner's speed added, %.1f m/s" % hits[0].speed)
		if still == 0.0: still = hits[0].speed
		near(hits[0].speed, still, 0.15, "at any frame rate")
	post.free()


func pair(place: Transform3D) -> void:
	var rest := Blade.new(TWIN, sets)
	near(rest.pose(1).origin.x, -rest.pose(0).origin.x, 1e-6, "the second hand is on the left")
	near(rest.pose(1).basis.z.x, -rest.pose(0).basis.z.x, 0.02, "and mirrors the first")
	var left := board(place, Vector3(-0.18, -0.2, -0.95), Vector3(0.06, 1.6, 0.3))
	var right := board(place, Vector3(0.18, -0.2, -0.95), Vector3(0.06, 1.6, 0.3))
	await physics_frame
	await physics_frame
	for dt in RATES:
		for case in [["light", 0, [right, left], [0, 0]], ["light", 1, [left, right], [1, 1]], ["heavy", 0, [], []]]:
			var b := Blade.new(TWIN, sets)
			var things := []
			var hands := []
			b.struck.connect(func(hit): things.append(hit.collider); hands.append(hit.hand))
			b._start(case[0], case[1])
			_run(b, 2.0, dt, place, root.world_3d.direct_space_state)
			if case[0] == "light": check(things == case[2] and hands == case[3], "the pair, %s %d: hands %s" % [case[0], case[1], hands])
			else: check(things.size() == 2 and hands.size() == 2 and left in things and right in things and 0 in hands and 1 in hands, "both at once: hands %s" % [hands])
	left.free()
	right.free()
	var wide := board(place, Vector3(0, -0.2, -0.8), Vector3(1.5, 1.5, 0.05))
	await physics_frame
	await physics_frame
	var b := Blade.new(TWIN, sets)
	var hits := []
	b.struck.connect(func(hit): hits.append(hit))
	b.attack("heavy")
	_run(b, 2.0, 1.0 / 60.0, place, root.world_3d.direct_space_state)
	check(hits.size() == 1, "one thing is struck once, even by two: %d" % hits.size())
	wide.free()


# The shaft of a pole meets who stands inside the reach of its blade: blunt, with less behind it, once. Where both meet
# the same thing at the same moment the blade counts.
func shaft(place: Transform3D) -> void:
	var sharp := POLE.duplicate(true)
	sharp.kind = ["cut", "thrust"]
	var thin := board(place, Vector3(0.1, -0.35, -0.85), Vector3(0.005, 1.0, 0.1))
	await physics_frame
	await physics_frame
	var hits := []
	for dt in RATES:
		for which in 2:
			hits.clear()
			var b := Blade.new(sharp, sets)
			b.struck.connect(func(hit): hits.append(hit))
			b._start("light", which)
			_run(b, 2.0, dt, place, root.world_3d.direct_space_state)
			check(hits.size() == 1, "the shaft strikes once, not %d times" % hits.size())
			if hits.size() != 1: continue
			check(hits[0].kind == "blunt", "a shaft does not cut")
			near(hits[0].along, 0.62, 0.1, "where along the shaft")
			check(hits[0].speed > 2.0 and hits[0].speed < 13.0, "slower than the tip, %.1f m/s" % hits[0].speed)
			near(hits[0].energy, 0.5 * hits[0].mass * hits[0].speed * hits[0].speed, 1e-3, "energy of the shaft")
	# A thrust slides along its shaft: what it brushes sideways is not struck.
	thin.global_transform = place * Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0.1, -0.25, -1.0))
	await physics_frame
	await physics_frame
	hits.clear()
	var slides := Blade.new(sharp, sets)
	slides.struck.connect(func(hit): hits.append(hit))
	slides._start("light", 2)
	_run(slides, 2.0, 1.0 / 60.0, place, root.world_3d.direct_space_state)
	check(hits.is_empty(), "a thrust does not strike with the side of its shaft")
	thin.free()
	# A wall before the blade and somebody behind it, both in the way as a thrust starts: the wall first, and he is safe.
	var wall := board(place, Vector3(0, -0.3, -0.7), Vector3(2, 2, 0.05))
	var he := board(place, Vector3(0, -0.3, -1.15), Vector3(1, 2, 0.1))
	await physics_frame
	await physics_frame
	hits.clear()
	var stopped := Blade.new(sharp, sets)
	var it: WeakRef = weakref(stopped)
	stopped.struck.connect(func(hit): hits.append(hit.collider); it.get_ref().stop())
	stopped._start("light", 2)
	_run(stopped, 2.0, 1.0 / 60.0, place, root.world_3d.direct_space_state)
	check(hits == [wall], "the wall before who stands behind it")
	wall.free()
	he.free()
	# A sheet as long as shaft and blade together, leaning so that the shaft comes first by a hair.
	var long := board(place * Transform3D(Basis(Vector3.UP, 0.0), Vector3(0.22, 0, 0)), Vector3(0, -0.4, -1.1), Vector3(0.002, 1.0, 1.1))
	for lean in [0.0, 0.01, 0.02]:
		long.global_transform = place * Transform3D(Basis(Vector3.UP, lean), Vector3(0.22, -0.4, -1.1))
		await physics_frame
		await physics_frame
		hits.clear()
		var b := Blade.new(sharp, sets)
		b.struck.connect(func(hit): hits.append(hit))
		b._start("light", 0)
		b.tick(2.0, place, root.world_3d.direct_space_state)
		check(hits.size() == 1 and hits[0].kind == "cut" and hits[0].along > 0.99, "the blade counts before the shaft, leaning %.2f: %s" % [lean, hits.map(func(hit): return [hit.kind, hit.along])])
	long.free()


# Turning into a blow adds to it: held to the way of the point worked out from both turnings. And a measured inertia sets
# the mass behind it.
func turning(place: Transform3D) -> void:
	var thin := board(place, Vector3(0.0, -0.3, -0.95), Vector3(0.005, 1.4, 0.3))
	await physics_frame
	await physics_frame
	var eye := func(t: float) -> Transform3D: return place * Transform3D(Basis(Vector3.UP, 4.0 * t - 1.2), Vector3.ZERO)
	for dt in [1.0 / 60.0, 1.0 / 144.0]:
		var b := Blade.new(measured(), sets)
		var hits := []
		var it: WeakRef = weakref(b)
		b.struck.connect(func(hit): hit.time = it.get_ref().clock; hits.append(hit))
		b.tick(1e-6, eye.call(0.0))
		b.attack()
		for i in roundi(0.6 / dt): b.tick(dt, eye.call((i + 1) * dt), root.world_3d.direct_space_state)
		check(hits.size() == 1, "struck while turning")
		if hits.size() != 1: continue
		var hit: Dictionary = hits[0]
		var c := Blade.new(measured(), sets)
		c.attack()
		var spot := Vector3(0, 0, -hit.along)
		var at := func(t: float) -> Vector3: return place.affine_inverse() * eye.call(t) * c._place(0, t) * spot
		var speed: float = (at.call(hit.time + 0.001) - at.call(hit.time - 0.001)).length() / 0.002
		var own: float = (c._place(0, hit.time + 0.001) * spot - c._place(0, hit.time - 0.001) * spot).length() / 0.002
		check(speed > own + 2.0, "the turning matters here: %.1f and %.1f m/s" % [speed, own])
		near(hit.speed, speed, 0.4, "with the turning in it")
		near(hit.mass, 1.0 / (1.0 / 1.1 + pow(hit.along - 0.12, 2) / 0.05), 0.02, "the measured inertia behind it")
	thin.free()


# Areas are passed through unless the game asks for them.
func areas(place: Transform3D) -> void:
	var area := Area3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	area.add_child(shape)
	root.add_child(area)
	area.global_transform = place * Transform3D(Basis.IDENTITY, Vector3(0, -0.3, -1.2))
	await physics_frame
	await physics_frame
	for asked in [false, true]:
		var b := Blade.new(SWORD, sets)
		b.areas = asked
		var hits := []
		b.struck.connect(func(hit): hits.append(hit.collider))
		b.attack()
		_run(b, 1.0, 1.0 / 60.0, place, root.world_3d.direct_space_state)
		check(hits == ([area] if asked else []), "areas, asked for: %s" % asked)
	area.free()


# Somebody the thrust starts in, and a wall it comes to later: both are struck, he first, each once, and it stops there.
# Then the wall moves in between, and he is safe.
func through(place: Transform3D) -> void:
	for sheet in [SWORD, POLE]:
		var which := 3 if sheet.set == "sword" else 2
		var somebody := person(place, sheet.blade.tip)
		var wall := board(place, Vector3(0, -0.3, -sheet.blade.tip - 0.45), Vector3(2, 2, 0.05))
		await physics_frame
		await physics_frame
		var energy := 0.0
		for dt in RATES:
			for stops in [true, false]:
				var b := Blade.new(sheet, sets)
				var it: WeakRef = weakref(b)
				var hits := []
				b.struck.connect(func(hit):
					hits.append(hit)
					if stops and hit.collider == wall: it.get_ref().stop())
				b._start("light", which)
				_run(b, 2.0, dt, place, root.world_3d.direct_space_state)
				check(hits.map(func(hit): return hit.collider) == [somebody, wall], "%s: he, then the wall, once each: %d hits" % [sheet.set, hits.size()])
				if hits.is_empty(): continue
				if energy == 0.0: energy = hits[0].energy
				check(hits[0].speed > 2.0, "%s: struck in earnest, %.1f m/s" % [sheet.set, hits[0].speed])
				near(hits[0].energy, energy, 0.03 * energy, sheet.set + ": the same whether it is stopped or not, and at any frame rate")
		wall.global_transform = place * Transform3D(Basis.IDENTITY, Vector3(0, -0.3, -sheet.blade.tip + 0.35))
		await physics_frame
		await physics_frame
		for dt in RATES:
			var b := Blade.new(sheet, sets)
			var it: WeakRef = weakref(b)
			var hits := []
			b.struck.connect(func(hit): hits.append(hit.collider); it.get_ref().stop())
			b._start("light", which)
			_run(b, 2.0, dt, place, root.world_3d.direct_space_state)
			check(hits == [wall], "%s: behind a wall he is safe" % sheet.set)
		somebody.free()
		wall.free()
