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
	sets = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json"))
	data()
	weight()
	for sheet in [SWORD, KNIFE, POLE, TWIN]:
		smooth(sheet)
		row(sheet)
	guard()
	await aimed()
	for place in [Transform3D.IDENTITY, Transform3D(Basis(Vector3.UP, 2.1) * Basis(Vector3.RIGHT, -0.4), Vector3(300, 1500, -80))]:
		for case in [[SWORD, 0.95], [KNIFE, 0.68], [POLE, 1.4]]: await cuts(case[0], place, case[1])
		await thrusts(place)
		await misses(place)
		await stops(place)
		await moving(place)
		await pair(place)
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
		check(b.blocks(eye.basis * Vector3(0.3, 0.1, -1)) and b.parrying(), "a guard blocks and parries at once")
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


# 5 mm of board stood in the way of a cut: struck once, on the near side, at the same place and speed at any frame rate.
# Every swing of every set meets a post as narrow as a person's neck and shoulders, straight ahead at the range it is made for.
func aimed() -> void:
	for name in ["knife", "sword", "club", "pole", "twin"]:
		for tip in {"knife": [0.12, 0.18], "sword": [0.45, 0.85], "club": [0.5, 0.75], "pole": [1.25, 1.55], "twin": [0.35, 0.5]}[name]:
			var sheet := {"set": name, "kind": ["cut", "thrust"], "blade": {"base": tip * 0.7, "tip": tip}, "body": {"mass": 1.0, "length": tip + 0.2, "balance": tip * 0.3}}
			var far := clampf(0.35 + tip * 0.8, 0.5, 1.7)
			var post := board(Transform3D.IDENTITY, Vector3(0, -0.67, -far - 0.12), Vector3(0.24, 1.9, 0.24))
			await physics_frame
			await physics_frame
			for kind in ["light", "heavy"]:
				var b := Blade.new(sheet, sets)
				var met := {}
				b.struck.connect(func(hit): met[hit.swing] = met.get(hit.swing, 0) + 1)
				var begun := [0]
				b.began.connect(func(_kind, _index): begun[0] += 1)
				var asked := 0
				for t in 1500: # the whole row, each asked for once the one before it runs
					if asked == begun[0] and asked < sets[name][kind].size() and b.attack(kind): asked += 1
					b.tick(1.0 / 120.0, Transform3D.IDENTITY, root.world_3d.direct_space_state)
				for swing in sets[name][kind]: check(met.has(swing.name), "%s of %.2f m: %s misses what is straight ahead" % [name, tip, swing.name])
			post.free()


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
	var b := Blade.new(SWORD, sets)
	var it: WeakRef = weakref(b)
	b.struck.connect(func(_hit): it.get_ref().stop())
	b.attack()
	var last := b.pose()
	for i in 4000:
		b.tick(0.00025, place, root.world_3d.direct_space_state)
		var step: float = (b.pose() * Vector3(0, 0, -0.9)).distance_to(last * Vector3(0, 0, -0.9))
		check(step < 0.01, "%.3f m is a jump" % step)
		last = b.pose()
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
