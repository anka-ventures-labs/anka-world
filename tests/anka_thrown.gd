extends SceneTree
# Things that fly slowly and go off, in two unlike places, one of them turned and raised: a grenade that bounces and
# waits, a rocket that is pushed and goes off on what it meets, a charge that sticks. Then who a blast and a flash reach,
# and how much room the smoke takes. Headless; the pictures are for eyes.
const Thrown := preload("res://addons/anka_world/weapons/thrown.gd")
const Blast := preload("res://addons/anka_world/weapons/blast.gd")
const Burst := preload("res://addons/anka_world/weapons/burst.gd")
const SHEETS := "res://addons/anka_world/weapons/sheets/%s.json"
const PLACES := [Transform3D.IDENTITY, Transform3D(Basis(Vector3.UP, 2.1), Vector3(300, 1500, -80))]
const FRAMES := [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 7.0] # the last is one long stall
# Launch, burn and drag fitted outside this code so that it is fastest at 294 m/s and 920 m away after 4.5 s
const ROCKET := {"speed": 117.0, "radius": 0.04, "nose": true, "fuse": 4.5, "impact": {"arm": 5.0}, "drag": 0.000858,
	"thrust": {"push": 336.5, "delay": 0.094, "time": 0.6}}
const SHELL := {"speed": 76.0, "radius": 0.02, "nose": true, "impact": {"arm": 14.0}, "drag": 0.001142}
var failed := false
var frag: Dictionary
var pack: Dictionary
var flash: Dictionary
var smoke: Dictionary


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.5f, not %.5f" % [label, a, b])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	frag = JSON.parse_string(FileAccess.get_file_as_string(SHEETS % "grenade_frag"))
	flash = JSON.parse_string(FileAccess.get_file_as_string(SHEETS % "grenade_flash"))
	smoke = JSON.parse_string(FileAccess.get_file_as_string(SHEETS % "grenade_smoke"))
	pack = JSON.parse_string(FileAccess.get_file_as_string(SHEETS % "charge"))
	check(Burst._noise == null, "nothing made before it is asked for")
	Burst.prepare()
	var made: Texture2D = Burst._noise
	var first := Burst.new(frag.burst)
	check(made != null and Burst._noise == made, "the noise picture is ready before the first burst")
	first.free()
	ways()
	between()
	for place in PLACES:
		await grenade(place)
		await slopes(place)
		await room(place)
		await rocket(place)
		await sticks(place)
		await hands(place)
		await pile(place)
		await cover(place)
		await dazzle(place)
	await carried()
	await bursts()
	if not failed: print("ANKA THROWN OK")
	quit(int(failed))


func space() -> PhysicsDirectSpaceState3D:
	return root.world_3d.direct_space_state


func solid(place: Transform3D, at: Transform3D, shape: Shape3D, body: CollisionObject3D = null) -> CollisionObject3D:
	if body == null: body = StaticBody3D.new()
	var holder := CollisionShape3D.new()
	holder.shape = shape
	body.add_child(holder)
	root.add_child(body)
	body.global_transform = place * at
	return body


func box(place: Transform3D, at: Vector3, size: Vector3, turn := Basis.IDENTITY) -> CollisionObject3D:
	var shape := BoxShape3D.new()
	shape.size = size
	return solid(place, Transform3D(turn, at), shape)


func settle() -> void:
	await physics_frame
	await physics_frame


func without(sheet: Dictionary, fields: Array) -> Dictionary:
	var other := sheet.duplicate()
	for field in fields: other.erase(field)
	return other


# Nothing in the way: against the school's formula, and against a program run apart from this code.
func ways() -> void:
	var t := Thrown.new()
	var plain := {"speed": 20.0, "up": 30.0}
	var way := t.path(Transform3D.IDENTITY, Vector3.FORWARD, plain, 2.0)
	near(way[-1].y, 20.0 * 0.5 * 2.0 - 0.5 * 9.80665 * 4.0, 1e-3, "height after two seconds")
	near(way[-1].z, -20.0 * cos(deg_to_rad(30.0)) * 2.0, 1e-3, "distance after two seconds")
	near(t.path(Transform3D.IDENTITY, Vector3(0, 1, -0.05), {"speed": 10.0, "up": 45.0}, 0.5)[-1].z, 0.0, 1e-3, "never thrown back over the head")
	near(t.path(Transform3D.IDENTITY, Vector3.FORWARD, plain, 1.0, null, [], Vector3(3, 0, 0))[-1].x, 3.0, 1e-3, "the thrower's own speed")
	# The best throw goes as far as a soldier's.
	var best := 0.0
	for up in range(30, 60, 2):
		var line := t.path(Transform3D(Basis.IDENTITY, Vector3(0, 1.8, 0)), Vector3.FORWARD, frag.throw.merged({"up": up, "fuse": null}, true), 6.0)
		for i in line.size():
			if line[i].y < 0.0:
				best = maxf(best, -line[i].z)
				break
	near(best, 34.6, 0.6, "the best throw")
	# The rocket: 294 m/s at its fastest and 920 m out when it gives up.
	var gone := []
	var ends := func(item, at, _n): gone.append([at, item.time])
	t.went_off.connect(ends)
	var item := t.throw(Transform3D.IDENTITY, Vector3(0, sin(deg_to_rad(3.0)), -cos(deg_to_rad(3.0))), ROCKET)
	var top := 0.0
	while t.items.size() > 0:
		t.tick(1.0 / 60.0, null)
		top = maxf(top, item.velocity.length())
		check(rad_to_deg((-item.turn.z).angle_to(item.velocity)) < 0.1, "it flies nose first")
	near(top, 294.0, 1.0, "the rocket at its fastest")
	near(-gone[0][0].z, 920.0, 1.5, "where the rocket gives up")
	near(gone[0][1], 4.5, 1.0 / 60.0, "and when")
	var line := t.path(Transform3D(Basis.IDENTITY, Vector3(0, 1.5, 0)), Vector3.FORWARD, SHELL.merged({"up": 26.351}), 6.379)
	near(-line[-1].z, 350.0, 0.5, "a launcher round at 26 degrees")
	near(line[-1].y, 0.0, 0.5, "comes down after 6.4 seconds")


# Wind on it, and what is drawn between two steps.
func between() -> void:
	var t := Thrown.new()
	t.wind = Vector3(8, 0, 0)
	var item := t.throw(Transform3D.IDENTITY, Vector3.FORWARD, {"speed": 0.0, "drag": 0.05})
	t.tick(20.0, null)
	near(item.velocity.x, 8.0, 0.01, "in the end it goes with the wind")
	near(-item.velocity.y, sqrt(9.80665 / 0.05), 0.01, "and falls as fast as its drag lets it")
	near(t.path(Transform3D.IDENTITY, Vector3.FORWARD, {"speed": 0.0, "drag": 0.05}, 20.0)[-1].x, item.at.x, 0.01, "the line knows the wind")
	t = Thrown.new()
	for dt: float in [1.0 / 144.0, 1.0 / 90.0, 0.013]:
		item = t.throw(Transform3D.IDENTITY, Vector3.FORWARD, {"speed": 100.0, "spin": [6, 0, 0]})
		for k in 100:
			t.tick(dt, null)
			var now: float = dt * (k + 1)
			var far: float = item.place.origin.distance_to(Vector3(0, -0.5 * 9.80665 * now * now, -100.0 * now))
			check(far < 0.001, "drawn where it is at that moment, %.3f m off" % far)
			near(item.place.basis.get_rotation_quaternion().angle_to(Quaternion(Vector3.RIGHT, 6.0 * now)), 0.0, 0.002, "and turned as far")


func grenade(place: Transform3D) -> void:
	var floor_ := box(place, Vector3(0, -2.3, 0), Vector3(90, 1, 90))
	await settle()
	var from := place * Transform3D.IDENTITY
	var ahead := place.basis * Vector3(0.2, 0.0, -1.0)
	var where := []
	for dt in FRAMES:
		for sheet in [frag.throw, without(frag.throw, ["fuse"]), without(flash.throw, ["fuse"])]:
			var t := Thrown.new()
			var rings := []
			var bangs := []
			var lowest := [INF]
			t.bounced.connect(func(_i, _at, speed): rings.append(speed))
			t.went_off.connect(func(i, at, n): bangs.append([i.time, at, n]))
			var item := t.throw(from, ahead, sheet)
			var last: Vector3 = item.place.origin
			for k in ceili(7.0 / dt):
				t.tick(dt, space())
				lowest[0] = minf(lowest[0], (place.affine_inverse() * item.at).y)
				var hop: float = last.distance_to(item.place.origin)
				check(hop <= 26.0 * dt + 0.01, "what is drawn does not jump: %.3f m" % hop)
				last = item.place.origin
			var ended: Vector3 = place.affine_inverse() * item.place.origin
			check(rings.size() >= 3 and rings[0] > 5.0, "it bounces")
			check(lowest[0] > -1.8 + sheet.radius - 0.003, "never in the floor: %.4f" % (lowest[0] + 1.8 - sheet.radius))
			if sheet.has("fuse"):
				check(bangs.size() == 1 and item.state == "gone" and t.items.is_empty(), "it goes off once")
				if bangs:
					check(bangs[0][0] > 4.5 - Thrown.STEP and bangs[0][0] < 4.5 + dt, "when its fuse ends: %.3f s" % bangs[0][0])
					check(bangs[0][2].is_equal_approx(place.basis * Vector3.UP), "with the floor's normal")
			else:
				check(item.state == "resting" and bangs.is_empty(), "it comes to rest without a fuse")
				near(ended.y, -1.8 + sheet.radius, 0.002, "on the floor")
				if sheet.has("axis"): near(item.turn.y.y, 0.0, 0.03, "a can lies on its side")
			where.append(ended)
	for i in where.size():
		check(where[i].distance_to(where[i % 3]) < 0.002, "the same end at every frame rate, %.4f m off" % where[i].distance_to(where[i % 3]))
	# The line for aiming is the way it goes, with the bounces, and ends where it lies.
	var t := Thrown.new()
	var told := [0]
	t.bounced.connect(func(_i, _at, _s): told[0] += 1)
	t.went_off.connect(func(_i, _at, _n): told[0] += 1)
	var line := t.path(from, ahead, frag.throw, 6.0, space())
	check(told[0] == 0 and t.items.is_empty(), "looking ahead throws nothing and tells nobody")
	var item := t.throw(from, ahead, frag.throw)
	var seen := [item.at]
	while t.items.size() > 0:
		t.tick(Thrown.STEP, space())
		seen.append(item.at)
	var worst := 0.0
	for point in line:
		var close := INF
		for at in seen: close = minf(close, point.distance_to(at))
		worst = maxf(worst, close)
	check(worst < 0.001 and line.size() > 40, "the line is the way, %.4f m off" % worst)
	near(line[-1].distance_to(item.at), 0.0, 0.001, "and ends where it goes off")
	check(told[0] > 3, "the real one does tell")
	# In the middle of a hop it still knows the floor. High up it does not.
	for case in [[0.4, true], [1.5, false]]:
		var hop := Thrown.new()
		var normals := []
		hop.went_off.connect(func(_i, _at, n): normals.append(n))
		hop.throw(place * Transform3D(Basis.IDENTITY, Vector3(0, case[0] - 1.8, 0)), place.basis * Vector3.FORWARD, {"speed": 1.0, "radius": 0.03, "fuse": 0.05})
		for k in 10: hop.tick(1.0 / 60.0, space())
		check(normals.size() == 1 and normals[0].is_equal_approx(Vector3.UP if case[1] else Vector3.ZERO), "the floor %.1f m below: %s" % [case[0], normals])
	# Smoke goes on rolling after it starts. A held grenade goes off sooner. The thrower is not in the way.
	var me := box(place, Vector3(0, 0, 0), Vector3(0.6, 1.8, 0.6))
	await settle()
	var bangs := []
	t.went_off.connect(func(i, _at, _n): bangs.append(i))
	var can := t.throw(from, ahead, smoke.throw, [me.get_rid()])
	var held := t.throw(from, ahead, frag.throw, [me.get_rid()])
	held.fuse -= 4.0
	for k in 40: t.tick(1.0 / 60.0, space())
	check(bangs == [held], "a held one goes off early")
	for k in 80: t.tick(1.0 / 60.0, space())
	check(bangs.size() == 2 and can.off and can.state != "gone", "the smoke has started")
	var then: Vector3 = can.at
	for k in 400: t.tick(1.0 / 60.0, space())
	check(can.state == "resting" and can.at.distance_to(then) > 0.3 and bangs.size() == 2, "and the can rolled on")
	check(not t.set_off(can), "it does not start twice")
	floor_.free()
	await settle()
	var fallen := []
	t.lost.connect(func(i): fallen.append(i))
	t.bottom = place.origin.y - 30.0
	for k in 300: t.tick(1.0 / 60.0, space())
	check(fallen == [can] and t.items.is_empty(), "without a floor it falls, and is told lost")
	me.free()


func slopes(place: Transform3D) -> void:
	for case in [[14.0, true], [35.0, false]]:
		var lean := Basis(Vector3.RIGHT, deg_to_rad(case[0]))
		var hill := box(place, lean * Vector3(0, -0.5, 0), Vector3(200, 1, 200), lean)
		await settle()
		var ends := []
		for dt in FRAMES:
			var t := Thrown.new()
			var item := t.throw(place * Transform3D(Basis.IDENTITY, Vector3(0, 1, 0)), place.basis * Vector3(1, 0, 0), {"speed": 4.0, "radius": 0.03, "bounce": 0.3})
			for k in ceili(7.0 / dt): t.tick(dt, space())
			var over: float = (place.basis * lean.y).dot(item.at - place.origin)
			near(over, 0.03, 0.002, "it lies on the slope of %d degrees" % case[0])
			check((item.state == "resting") == case[1], "a slope of %d degrees holds it: %s" % [case[0], case[1]])
			if not case[1]: check((place.affine_inverse() * item.at).y < -20.0, "else it rolls away down")
			ends.append(item.at)
		for end in ends: check(end.distance_to(ends[0]) < 0.002, "the same on a slope at every frame rate, %.4f m off" % end.distance_to(ends[0]))
		hill.free()


# Hard throws to all sides in a small room with walls of 5 mm. Whatever leaves it is counted.
func room(place: Transform3D) -> void:
	var walls := []
	for side in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		walls.append(box(place, side * 1.5025, Vector3(3.01, 3.01, 3.01) - side.abs() * 3.005))
	await settle()
	var t := Thrown.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	for i in 60:
		var way := Vector3(rng.randfn(), rng.randfn(), rng.randfn())
		t.throw(place, way, {"speed": [6.0, 25.0, 300.0][i % 3], "radius": 0.03, "bounce": 0.6, "grip": 0.8})
	var out := 0
	for k in 900:
		t.tick(1.0 / 60.0, space())
		for item in t.items:
			var at: Vector3 = (place.affine_inverse() * item.at).abs()
			if maxf(at.x, maxf(at.y, at.z)) > 1.5: out += 1
	check(out == 0 and t.items.size() == 60, "none leaves the room: %d" % out)
	var still := t.items.filter(func(i): return i.state == "resting").size()
	check(still == 60, "all lie still in the end: %d of 60" % still)
	for wall in walls: wall.free()
	# In a slot lower than itself, under a thin board.
	var slot := [box(place, Vector3(0, -0.5, 0), Vector3(20, 1, 20)), box(place, Vector3(0, 0.0225, 0), Vector3(20, 0.005, 20))]
	await settle()
	var jammed := t.throw(place * Transform3D(Basis.IDENTITY, Vector3(0, 0.012, 0)), place.basis * Vector3(1, -0.02, 0), {"speed": 3.0, "radius": 0.03})
	for k in 200:
		t.tick(1.0 / 60.0, space())
		var up: float = (place.affine_inverse() * jammed.at).y
		if up < 0.0 or up > 0.02: out += 1
	check(out == 0, "it is not pushed through the board over it: %d" % out)
	for board in slot: board.free()


func rocket(place: Transform3D) -> void:
	var board := box(place, Vector3(0, 0, -150.0025), Vector3(20, 20, 0.005))
	await settle()
	var ahead := place.basis * Vector3.FORWARD
	var hits := []
	for dt in FRAMES:
		var t := Thrown.new()
		t.went_off.connect(func(i, at, n): hits.append([at, n, i.hit.collider]))
		t.throw(place, ahead, ROCKET)
		for k in ceili(3.0 / dt): t.tick(dt, space())
		check(t.items.is_empty(), "the rocket is gone")
	check(hits.size() == FRAMES.size(), "a thin board stops it every time: %d" % hits.size())
	for hit in hits:
		check(hit[0].distance_to(hits[0][0]) < 0.002, "at the same place at every frame rate")
		near((place.affine_inverse() * hit[0]).z, -149.96, 0.002, "with its skin on the board")
		check(hit[2] == board and hit[1].is_equal_approx(-ahead), "it says what it met")
	board.free()
	# Too near to be armed: a dud that falls down. Just far enough: not.
	for case in [[4.0, 0], [6.0, 1]]:
		var near_ := box(place, Vector3(0, 0, -case[0]), Vector3(6, 6, 0.1))
		var floor_ := box(place, Vector3(0, -2, 0), Vector3(60, 1, 60))
		await settle()
		var t := Thrown.new()
		var bangs := []
		t.went_off.connect(func(i, _at, _n): bangs.append(i.time))
		var item := t.throw(place, ahead, without(ROCKET, ["fuse"]).merged({"bounce": 0.2, "grip": 0.5}))
		for k in 400: t.tick(1.0 / 60.0, space())
		check(bangs.size() == case[1], "arming, a wall at %.0f m" % case[0])
		if case[1] == 0:
			check(item.dud and item.state == "resting", "a dud lies there")
			check((place.affine_inverse() * item.at).z > -4.0, "on this side of the wall")
			check(t.set_off(item) and bangs.size() == 1, "and can still be set off")
		near_.free()
		floor_.free()


func sticks(place: Transform3D) -> void:
	var wall := box(place, Vector3(0, 0, -3.05), Vector3(6, 6, 0.1))
	var roof := box(place, Vector3(0, 3.05, 0), Vector3(6, 0.1, 6))
	var car := AnimatableBody3D.new()
	car.sync_to_physics = false
	solid(place, Transform3D(Basis(Vector3.UP, 0.5), Vector3(-4, 0, 0)), BoxShape3D.new(), car)
	await settle()
	for dt in FRAMES:
		var t := Thrown.new()
		var told := []
		var bangs := []
		t.stuck.connect(func(i, hit): told.append([i, hit.collider]))
		t.went_off.connect(func(_i, at, n): bangs.append([at, n]))
		for case in [[Vector3.FORWARD, wall, Vector3.BACK], [Vector3(0.05, 1, 0), roof, Vector3.DOWN]]:
			var item := t.throw(place, place.basis * case[0], pack.throw.merged({"speed": 12.0}, true))
			for k in ceili(7.0 / dt): t.tick(dt, space())
			check(told.size() == 1 and told[0] == [item, case[1]] and item.state == "stuck", "it sticks and says to what")
			var then: Transform3D = item.place
			for k in 100: t.tick(0.1, space())
			check(item.place.is_equal_approx(then) and bangs.is_empty(), "and stays")
			check(item.place.basis.y.is_equal_approx(place.basis * case[2]), "its +Y out of the surface")
			near(absf((place.affine_inverse() * item.place.origin).dot(case[2])), 3.0 - pack.throw.radius, 0.001, "lying on it")
			check(t.set_off(item) and not t.set_off(item) and bangs.size() == 1, "it goes off once, when told")
			check(bangs[0][0] == item.at and bangs[0][1].is_equal_approx(place.basis * case[2]), "there")
			told.clear()
			bangs.clear()
	# On something that drives off, and is then destroyed.
	var t := Thrown.new()
	var item := t.throw(place, place.basis * Vector3.LEFT, pack.throw.merged({"speed": 12.0}, true))
	for k in 90: t.tick(1.0 / 60.0, space())
	check(item.state == "stuck" and item.hit.collider == car, "it sticks to a car")
	var local: Transform3D = car.global_transform.affine_inverse() * item.place
	car.global_transform = place * Transform3D(Basis(Vector3.UP, 1.7), Vector3(5, 1, 9))
	t.tick(1.0 / 60.0, space())
	var moved: Transform3D = car.global_transform.affine_inverse() * item.place
	check(moved.origin.distance_to(local.origin) < 0.002 and moved.basis.is_equal_approx(local.basis), "and rides along: %s, not %s" % [moved, local])
	car.free()
	var height: float = item.at.y
	for k in 30: t.tick(1.0 / 60.0, space())
	check(item.state == "flying" and item.at.y < height - 0.5, "and falls when that is gone")
	wall.free()
	roof.free()


# The hand is in a wall of 10 cm, or through it, or in the open.
func hands(place: Transform3D) -> void:
	var wall := box(place, Vector3(0, 0, -0.45), Vector3(6, 6, 0.1))
	var floor_ := box(place, Vector3(0, -2, 0), Vector3(20, 1, 20))
	await settle()
	var sheet := without(frag.throw, ["fuse"])
	var eye := place.origin
	for reach in [0.2, 0.39, 0.45, 0.6]:
		for dt in FRAMES:
			var t := Thrown.new()
			var hand := place * Transform3D(Basis.IDENTITY, Vector3(0.1, -0.1, -reach))
			var line := t.path(hand, place.basis * Vector3.FORWARD, sheet, 6.0, space(), [], Vector3.ZERO, eye)
			var item := t.throw(hand, place.basis * Vector3.FORWARD, sheet, [], Vector3.ZERO, eye)
			if reach == 0.2 and dt < 0.01:
				t.tick(1e-6, space())
				check(item.at.distance_to(hand.origin) < 0.3, "in the open it starts from the hand")
			for k in ceili(6.0 / dt):
				t.tick(dt, space())
				if (place.affine_inverse() * item.at).z < -0.4: break
			check((place.affine_inverse() * item.at).z > -0.4 and item.state == "resting", "a hand %.2f m ahead, a wall at 0.4: it stays on this side" % reach)
			check(line[-1].distance_to(item.at) < 0.002, "and the line says so")
	wall.free()
	floor_.free()


# Duds, burnt-out cans and live ones lying about, more than there is room for.
func pile(place: Transform3D) -> void:
	var floor_ := box(place, Vector3(0, -1, 0), Vector3(60, 1, 60))
	await settle()
	var t := Thrown.new()
	var gone := []
	t.lost.connect(func(i): gone.append(i))
	var made := []
	var can := without(smoke.throw, []).merged({"fuse": 0.5}, true)
	var dud := without(ROCKET, ["fuse", "thrust"]).merged({"speed": 3.0}, true)
	for sheet in [pack.throw, can, dud, pack.throw, can, dud, frag.throw.merged({"fuse": 100.0}, true), can, pack.throw]:
		made.append(t.throw(place * Transform3D(Basis.IDENTITY, Vector3(made.size() * 0.5, 0, 0)), place.basis * Vector3.FORWARD, sheet))
	t.tick(0.1, space())
	check(gone.is_empty() and t.items.size() == 9, "none is taken away while it flies")
	for k in 400: t.tick(1.0 / 60.0, space())
	check(gone.is_empty(), "nor while there is room")
	t.most = 6
	t.tick(1.0 / 60.0, space())
	check(gone == [made[1], made[2], made[4]] and t.items.size() == 6, "the oldest duds and burnt-out ones go: %d" % gone.size())
	check(gone.all(func(i): return i.state == "gone"), "and are gone")
	made[3].dud = true # one that failed on impact and whose fuse still burns
	made[3].fuse = made[3].time + 60.0
	t.most = 0
	t.tick(1.0 / 60.0, space())
	check(t.items == [made[0], made[3], made[6], made[8]], "a live one never: %d left" % t.items.size())
	check(t.set_off(made[0]) and made[6].state == "resting", "it can still be set off")
	# Lying there costs no more than looking whether its floor moved. Counted by the clock against one in the air.
	var cost := []
	for sheet in [{"speed": 2.0, "radius": 0.03}, {"speed": 2.0, "radius": 0.03, "bounce": 1.0, "grip": 1.0}]:
		var many := Thrown.new()
		for i in 60: many.throw(place * Transform3D(Basis.IDENTITY, Vector3(i * 0.3 - 9.0, 1, 0)), Vector3.UP, sheet)
		for k in 200: many.tick(1.0 / 60.0, space())
		var least := INF
		for again in 9:
			var begin := Time.get_ticks_usec()
			for k in 5: many.tick(1.0 / 60.0, space())
			least = minf(least, (Time.get_ticks_usec() - begin) / 300.0)
		cost.append(least)
	check(cost[0] < cost[1] * 0.35, "one at rest takes %.1f us, one in the air %.1f" % cost)
	floor_.free()


# Lifts, a truck and a bed that tips, all at once in both places, since moving bodies need real physics frames. Things are dropped
# on them while they move, or lie there before they start.
func carried() -> void:
	var usual := Engine.physics_ticks_per_second
	for ticks: int in [24, 60, 144]:
		Engine.physics_ticks_per_second = ticks
		Engine.max_fps = ticks # or the loop would turn many times for each physics frame
		for k in 3: await process_frame # physics steps already begun still have the old length
		var t := Thrown.new()
		var decks := []
		for place in PLACES:
			for case in [[1.0, 0.0], [2.0, 0.0], [3.0, 0.0], [-2.0, 0.0], [1.0, 1.0], [2.0, 1.0], [3.0, 1.0], [-3.0, 1.0], ["truck", 1.0], ["tip", 1.0]]:
				var shape := BoxShape3D.new()
				shape.size = Vector3(4, 0.4, 4)
				var deck := AnimatableBody3D.new()
				deck.sync_to_physics = false
				var home: Transform3D = place * Transform3D(Basis.IDENTITY, Vector3(decks.size() % 10 * 60.0, 0, 0))
				solid(home, Transform3D.IDENTITY, shape, deck)
				decks.append({"body": deck, "home": home, "does": case[0], "from": case[1], "item": null, "still": null})
		await settle()
		for d in decks:
			d.item = t.throw(d.home * Transform3D(Basis.IDENTITY, Vector3(0, 0.6, 0)), d.home.basis * Vector3(1, 0, 0), {"speed": 0.4, "radius": 0.03, "bounce": 0.3})
		for k in ceili(2.4 * ticks):
			var now: float = float(k) / ticks
			for d in decks:
				var on := maxf(now - d.from, 0.0)
				if d.does is float: d.body.global_transform = d.home * Transform3D(Basis.IDENTITY, Vector3(0, d.does * on, 0))
				elif d.does == "truck": d.body.global_transform = d.home * Transform3D(Basis(Vector3.UP, 0.8 * on), Vector3(3, 0, 15) * on)
				else: d.body.global_transform = d.home * Transform3D(Basis(Vector3.RIGHT, minf(on, 0.6)), Vector3.ZERO)
			await physics_frame
			t.tick(1.0 / ticks, space())
			for d in decks:
				var local: Transform3D = d.body.global_transform.affine_inverse() * d.item.place
				if now < 0.9 or d.does is String and d.does == "tip": continue
				if d.still == null: d.still = local
				if d.from > 0.0: check(d.item.state == "resting" and local.origin.distance_to(d.still.origin) < 0.003 and local.basis.is_equal_approx(d.still.basis),
					"it rides on %s at %d ticks, %.3f m off" % [d.does, ticks, local.origin.distance_to(d.still.origin)])
		for d in decks:
			var local: Vector3 = d.body.global_transform.affine_inverse() * d.item.place.origin
			if d.does is String and d.does == "tip":
				check(d.item.state != "resting" and local.z > 0.5, "a bed that tips throws it off: %.2f m, %s" % [local.z, d.item.state])
				continue
			check(d.item.state == "resting", "it lies on %s, met at %.0f s, at %d ticks: %s" % [d.does, d.from, ticks, d.item.state])
			near(local.y, 0.23, 0.003, "on the deck of %s" % d.does)
			d.body.free()
		await physics_frame
		t.tick(1.0 / ticks, space())
		for d in decks:
			if d.does is String and d.does == "tip":
				d.body.free()
				continue
			check(d.item.state == "flying", "it falls when %s is gone" % d.does)
			near(d.item.velocity.length(), absf(d.does) if d.does is float else Vector3(3, 0, 15).length(), 2.5, "with the speed of %s" % d.does)
	Engine.physics_ticks_per_second = usual
	Engine.max_fps = 0


func person(place: Transform3D, at: Vector3) -> CollisionObject3D:
	var shape := CapsuleShape3D.new()
	shape.radius = 0.3
	shape.height = 1.8
	return solid(place, Transform3D(Basis.IDENTITY, at), shape, CharacterBody3D.new())


func cover(place: Transform3D) -> void:
	var blast := {"core": 2.0, "radius": 12.0}
	var floor_ := box(place, Vector3(0, -1.4, 0), Vector3(60, 1, 60))
	var open := person(place, Vector3(0, 0, -7.3))
	var close := person(place, Vector3(1.5, 0, 0))
	var half := person(place, Vector3(-7.3, 0, 0))
	var hidden := person(place, Vector3(0, 0, 6.3))
	var far := person(place, Vector3(12.4, 0, 3))
	# Its edge ends in the middle of the one behind it.
	var walls := [box(place, Vector3(-5, 0, 2.0), Vector3(0.1, 4, 4)), box(place, Vector3(0, 0, 4), Vector3(4, 4, 0.02))]
	await settle()
	var at := place * Vector3(0, -0.85, 0)
	var by := {}
	for r in Blast.reach(space(), at, blast): by[r.collider] = r
	check(by.has(open) and by.has(close) and by.has(half) and not by.has(hidden) and not by.has(far), "who is reached")
	if by.has(open) and by.has(half) and by.has(close):
		near(by[open].distance, 7.0, 0.01, "distance to its nearest point")
		near(by[open].share, 0.5, 0.01, "half the effect half way out")
		near(by[close].share, 1.0, 1e-6, "full effect inside the core")
		near(by[half].open, 0.5, 1e-6, "half behind a wall is half covered")
		near(by[half].share, by[open].share * 0.5, 0.01, "and takes half")
		check(by[open].way.dot(place.basis * Vector3.FORWARD) > 0.95 and by[open].way.y > 0.05, "pushed away and up")
		check(place.affine_inverse() * by[open].position == (place.affine_inverse() * by[open].position).clamp(Vector3(-0.31, -0.91, -7.61), Vector3(0.31, 0.91, -6.99)), "a place on the body")
	var list := Blast.reach(space(), at, blast, 0xFFFFFFFF, [close.get_rid()])
	check(not list.any(func(r): return r.collider == close), "who is left out is left out")
	for i in list.size() - 1: check(list[i].share >= list[i + 1].share, "the most hurt first")
	check(Blast.reach(space(), at, {"core": 0.0, "radius": 0.0}).is_empty(), "smoke hurts nobody")
	near(Blast.fall(15.0, frag.blast), 0.5, 1e-6, "half at the published radius")
	# A body of two shapes is one body, and a big one counts from its near side.
	var pair := person(place, Vector3(0, 0, -7.3))
	var head := CollisionShape3D.new()
	head.shape = SphereShape3D.new()
	head.position = Vector3(0, 1.2, 0)
	pair.add_child(head)
	open.free()
	var house := box(place, Vector3(30, 0, 0), Vector3(50, 2, 50))
	await settle()
	var twice := Blast.reach(space(), at, blast).filter(func(r): return r.collider == pair)
	check(twice.size() == 1, "once for each body")
	var built := Blast.reach(space(), at, blast).filter(func(r): return r.collider == house)
	check(built.size() == 1 and absf(built[0].distance - 5.0) < 0.01, "a house counts from its wall")
	# A shape that sits beside its body's middle, and one made of points: by hand from where they are. Hitboxes only when asked for.
	var aside := StaticBody3D.new()
	var off := CollisionShape3D.new()
	off.shape = BoxShape3D.new()
	off.transform = Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(0, 0, -5))
	off.shape.size = Vector3(1, 1, 3)
	aside.add_child(off)
	root.add_child(aside)
	aside.global_transform = place * Transform3D(Basis.IDENTITY, Vector3(-3, 0, -3))
	var points := ConvexPolygonShape3D.new()
	points.points = PackedVector3Array([Vector3(4, 0, 0), Vector3(5, 0, 0), Vector3(4, 1, 0), Vector3(4, 0, 1), Vector3(5, 1, 1)])
	var stone := solid(place, Transform3D(Basis.IDENTITY, Vector3(-1, 0, -9)), points)
	var hitbox := Area3D.new()
	var skull := SphereShape3D.new()
	skull.radius = 0.25
	solid(place, Transform3D(Basis.IDENTITY, Vector3(3, 0.5, -4)), skull, hitbox)
	await settle()
	var seen := {}
	for found in Blast.reach(space(), at, blast): seen[found.collider] = found
	check(seen.has(aside) and seen.has(stone) and not seen.has(hitbox), "a shape beside its body and one of points are found, an area is not")
	if seen.has(aside) and seen.has(stone):
		near(seen[aside].distance, Vector3(1.5, 0.35, 7.5).length(), 0.01, "the way to where the shape is")
		near(seen[stone].distance, Vector3(3, 0.85, 8).length(), 0.01, "the way to the points")
	var parts := Blast.reach(space(), at, blast, 0xFFFFFFFF, [], 0xFFFFFFFF, 128, true).filter(func(found): return found.collider == hitbox)
	check(parts.size() == 1, "an area is found when asked for")
	if parts: near(parts[0].distance, Vector3(2.75, 1.1, 3.75).length(), 0.01, "where it is")
	for body in [aside, stone, hitbox]: body.free()
	for body in [floor_, close, half, hidden, far, pair, house] + walls: body.free()


func dazzle(place: Transform3D) -> void:
	var wall := box(place, Vector3(0, 0, 4), Vector3(6, 4, 0.02))
	var me := person(place, Vector3(0, -0.6, -6))
	await settle()
	var at := place.origin
	var but: Array[RID] = [me.get_rid()]
	var look := func(from: Vector3, to: Vector3): return Blast.dazzle(space(), at, place * Transform3D(Basis.looking_at(to - from), from), flash.blast, but)
	var ahead: float = look.call(Vector3(0, 0, -6), Vector3.ZERO)
	near(ahead, (15.0 - 6.0) / 13.5, 1e-4, "looking at it")
	near(look.call(Vector3(0, 0, -1), Vector3.ZERO), 1.0, 1e-6, "close by")
	near(look.call(Vector3(0, 0, -6), Vector3(0, 0, -12)), ahead * 0.15, 1e-4, "with the back to it")
	var side: float = look.call(Vector3(0, 0, -6), Vector3(-6, 0, -6))
	check(side > ahead * 0.15 and side < ahead * 0.6, "out of the corner of the eye")
	check(look.call(Vector3(0, 0, 6), Vector3.ZERO) == 0.0, "nothing behind a wall")
	check(look.call(Vector3(0, 0, -16), Vector3.ZERO) == 0.0, "nothing far off")
	wall.free()
	me.free()


# Share of space in smoke that hides, by throwing darts.
func volume(b: Node3D, wide: float, at: Vector3) -> float:
	var rng := RandomNumberGenerator.new()
	rng.seed = 1
	var inside := 0
	var many := 6000
	for i in many:
		var dart := Vector3(rng.randf_range(-wide, wide), rng.randf_range(0, wide), rng.randf_range(-wide, wide))
		var left := 1.0
		for p in b.puffs:
			if p.kind == 0: left *= 1.0 - p.alpha * smoothstep(1.0, 0.45, dart.distance_to(p.at + b._start - at) / maxf(p.radius, 1e-3))
		if left < 0.5: inside += 1
	return inside / float(many) * 4.0 * wide ** 3


func bursts() -> void:
	# All four end, by themselves, at every frame rate, and the flash is there for one frame.
	for sheet in [frag, flash, pack]:
		for dt in [1.0 / 24.0, 1.0 / 144.0, 20.0]:
			var b := Burst.new(sheet.burst, 3)
			b.keep = true
			var ended := [0]
			b.done.connect(func(): ended[0] += 1)
			root.add_child(b)
			check(not b.visible, "nothing before")
			for again in 2:
				b.go(Vector3(3, 1, 0), Vector3.UP)
				b._process(dt)
				check(b.visible and b.light.visible and b.puffs[-1].alpha == 1.0, "the flash is drawn, even in a long frame")
				b._process(dt)
				check(not b.visible or b.puffs[-1].alpha == 0.0, "for one frame")
				var time: float = dt
				while time < 0.6:
					b._process(dt)
					time += dt
				check(not b.visible or b.puffs.all(func(p): return p.kind != 2 or p.alpha == 0.0), "no fire after half a second")
				for k in ceili(12.0 / dt): b._process(dt)
				check(ended[0] == again + 1 and not b.visible, "it ends once and can go again")
			b.free()
	var once := Burst.new(frag.burst)
	root.add_child(once)
	once.go(Vector3.ZERO, Vector3.ZERO)
	check(once.puffs.all(func(p): return p.kind != 1), "no dust in the air")
	for k in 30: once.tick(1.0)
	check(once.is_queued_for_deletion(), "it frees itself")
	# Dust leaves the surface it comes from: here a wall that looks along +X.
	var wall := Burst.new(pack.burst, 5)
	root.add_child(wall)
	wall.go(Vector3.ZERO, Vector3.RIGHT)
	wall.tick(0.5)
	check(wall.puffs.all(func(p): return p.kind != 1 or p.at.x > 0.0), "dust comes off the wall")
	wall.free()
	# Smoke: its volume in its time, on the ground, in two places and at two frame rates.
	for case in [[Vector3.ZERO, 1.0 / 24.0], [Vector3(40, 300, -9), 1.0 / 3.0]]:
		var b := Burst.new(smoke.burst, 9)
		root.add_child(b)
		b.go(case[0], Vector3.UP)
		var full: float = smoke.burst.smoke.volume
		for part in [[15.0, 0.25], [30.0, 0.5], [59.9, 1.0]]:
			while b.clock < part[0] - 1e-6: b.tick(minf(case[1], part[0] - b.clock))
			var is_ := volume(b, 9.0, case[0])
			check(is_ > full * part[1] * 0.75 and is_ < full * part[1] * 1.25, "%.0f m3 of smoke after %.0f s, not %.0f" % [is_, part[0], full * part[1]])
		var a: Vector3 = case[0] + Vector3(-12, 1.5, 0)
		check(b.veil(a, case[0] + Vector3(12, 1.5, 0)) > 0.97, "it hides what is behind it")
		check(b.veil(a, a + Vector3(0, 0, 9)) == 0.0 and b.veil(a, a + Vector3(2, 0, 0)) < 0.01, "and not what is beside or before it")
		b.tick(19.0)
		check(b.veil(a, case[0] + Vector3(12, 1.5, 0)) < 0.4 and b.visible, "it thins out")
		b.free()
	# Wind carries it off, while it still comes out of a can that is moved.
	for dt in [1.0 / 30.0, 0.5]:
		var b := Burst.new(smoke.burst, 9)
		b.wind = Vector3(2, 0, 0)
		root.add_child(b)
		b.go(Vector3.ZERO, Vector3.UP)
		while b.clock < 40.0: b.tick(dt)
		var middle := 0.0
		var born := 0
		for p in b.puffs:
			middle += p.at.x / b.puffs.size()
			if p.radius > 0.0 and p.at.length() < 6.0: born += 1
		check(middle > 4.0 and middle < 20.0, "it drifts with the wind, %.1f m" % middle)
		check(born > 5, "and still comes out here: %d" % born)
		b.global_position = Vector3(0, 0, 30)
		b.tick(dt)
		check(b.puffs.filter(func(p): return p.at.z > 20.0).size() < 9, "smoke that is out stays")
		for k in ceili(8.0 / dt): b.tick(dt)
		check(b.puffs.any(func(p): return p.at.z > 25.0), "new smoke comes from where the can is now")
		b.free()
	# A wall holds it in when asked to.
	var side := box(Transform3D.IDENTITY, Vector3(2.05, 0, 0), Vector3(0.1, 30, 30))
	await settle()
	for mask in [0, 1]:
		var b := Burst.new(smoke.burst, 9)
		b.walls = mask
		root.add_child(b)
		b.go(Vector3.ZERO, Vector3.UP)
		while b.clock < 59.0: b.tick(0.25)
		var through := b.puffs.any(func(p): return p.at.x > 2.0)
		check(through == (mask == 0), "a wall holds the smoke: %s" % mask)
		b.free()
	side.free()
