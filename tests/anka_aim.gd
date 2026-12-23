extends SceneTree
# How a gun is held, for a heavy rifle and a light pistol: at the eye, breathing, holding the breath, turning, walking and kicked.
# Headless.
const Aim := preload("res://addons/anka_world/weapons/aim.gd")
const RATES := [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 0.5]
var failed := false
var rifle: Dictionary
var pistol: Dictionary


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.6f, not %.6f" % [label, a, b])


func sheet(name: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/%s.json" % name))


# A gun with its empty nodes, one of them inside another.
func model(long: bool) -> Node3D:
	var gun := Node3D.new()
	var inner := Node3D.new()
	inner.position = Vector3(0, 0.02, 0)
	gun.add_child(inner)
	for row in [["Eye", Vector3(0, 0.05, 0.13)], ["Grip", Vector3(0, -0.13, 0.07)]] + ([["Shoulder", Vector3(0, -0.09, 0.35)]] if long else []):
		var node := Node3D.new()
		node.name = row[0]
		node.position = row[1]
		inner.add_child(node)
	return gun


func _initialize() -> void:
	rifle = sheet("bolt_300wm")
	pistol = sheet("pistol45")
	for case in [[rifle, true], [pistol, false]]:
		at_the_eye(case[0], case[1])
		wandering(case[0], case[1])
		breath(case[0], case[1])
		kicked(case[0], case[1])
		turning(case[0], case[1])
	scale_of_kicks()
	if not failed: print("ANKA AIM OK")
	quit(int(failed))


func made(data: Dictionary, long: bool) -> RefCounted:
	var m := model(long)
	var a := Aim.new(data, m)
	m.free()
	return a


func run(a: RefCounted, seconds: float, dt := 1.0 / 60.0) -> void:
	for i in roundi(seconds / dt): a.tick(dt)


# Raised, the sight stands before the eye and looks where the bullet goes. Lowered it is away from it, and nothing jumps.
func at_the_eye(data: Dictionary, long: bool) -> void:
	var a := made(data, long)
	near(a.points.Eye.y, 0.07, 1e-6, "an eye inside another node")
	var low: Vector3 = a.gun() * a.points.Eye
	check(low.length() > 0.12, "not at the eye before it is raised")
	a.aiming = true
	var last: Vector3 = low
	var time := 0.0
	while a.ready < 1.0 and time < 2.0:
		a.tick(1.0 / 240.0)
		time += 1.0 / 240.0
		var now: Vector3 = a.gun() * a.points.Eye
		check(now.distance_to(last) < 0.02, "it does not jump")
		last = now
	near(time, 0.13 + 0.035 * data.body.mass, 0.01, "a heavier one takes longer")
	run(a, 1.0)
	var seen: Transform3D = a.view().affine_inverse() * a.gun()
	check((seen * a.points.Eye).length() < 0.004, "the sight is at the eye: %.4f" % (seen * a.points.Eye).length())
	check(seen.basis.z.angle_to(Vector3.BACK) < 0.0002, "and looks where the head looks")
	a.aiming = false
	run(a, 1.0)
	check(a.ready == 0.0, "and down again")


func spread_of(a: RefCounted, seconds: float) -> float:
	var most := 0.0
	for i in roundi(seconds * 60.0):
		a.tick(1.0 / 60.0)
		most = maxf(most, a.wander().length())
	return rad_to_deg(most) * 60.0


func wandering(data: Dictionary, long: bool) -> void:
	var by := []
	for stance in [Aim.STANDING, Aim.CROUCHED, Aim.RESTED]:
		var a := made(data, long)
		a.stance = stance
		a.aiming = true
		run(a, 3.0)
		by.append(spread_of(a, 20.0))
	check(by[0] > 1.7 * by[1] and by[1] > 2.5 * by[2], "steadier when crouched and rested: %s" % [by])
	check(by[0] < 26.0 and by[2] > 1.0 and by[2] < 4.0, "in minutes of angle: %s" % [by])
	# The same at every frame rate, and it never jumps.
	var ends := []
	for dt in RATES:
		var a := made(data, long)
		a.aiming = true
		run(a, 7.0, dt)
		ends.append(a.wander())
	for e in ends: check(e.distance_to(ends[1]) < 2e-5, "wanders alike at every frame rate: %s" % [ends])
	var tired := made(data, long)
	tired.speed = 5.0
	run(tired, 9.0)
	tired.speed = 0.0
	tired.aiming = true
	run(tired, 0.5)
	check(tired.effort > 0.9 and spread_of(tired, 3.0) > 1.6 * by[0], "after a run it is worse")
	run(tired, 14.0)
	check(tired.effort == 0.0, "and passes")


func breath(data: Dictionary, long: bool) -> void:
	var a := made(data, long)
	var said := []
	a.held.connect(func(): said.append("held"))
	a.let_go.connect(func(spent): said.append("spent" if spent else "let go"))
	a.steady = true
	run(a, 0.05)
	check(said.is_empty(), "not while the gun is down")
	a.aiming = true
	run(a, 1.5)
	check(said == ["held"], "held once")
	check(spread_of(a, 2.5) < 6.0, "it quietens")
	a.steady = false
	run(a, 0.1)
	check(said == ["held", "let go"] and a.air > 0.2, "let go in time")
	run(a, 6.0)
	check(a.air == 1.0, "and got back")
	a.steady = true
	run(a, 5.9)
	check(said.size() == 3, "six seconds")
	run(a, 0.3)
	check(said[-1] == "spent" and not a.steady and a.effort > 0.6, "then it goes by itself, with a gasp")
	a.steady = true
	run(a, 0.5)
	check(said.size() == 4, "not at once again")


func kicked(data: Dictionary, long: bool) -> void:
	var tops := []
	for dt in [1.0 / 60.0, 1.0 / 240.0]:
		var a := made(data, long)
		a.aiming = true
		a.stance = Aim.RESTED
		run(a, 2.0, dt)
		var before: Vector3 = (a.gun().basis * Vector3.FORWARD)
		a.fire(0.0)
		check((a.gun().basis * Vector3.FORWARD).angle_to(before) < 1e-6, "the bullet is gone before anything moves")
		var top := 0.0
		var shift := 0.0
		for i in roundi(0.4 / dt):
			a.tick(dt)
			top = maxf(top, (a.gun().basis * Vector3.FORWARD).y - before.y)
			shift = maxf(shift, ((a.view().affine_inverse() * a.gun()) * a.points.Eye).length())
		tops.append([top, shift])
		check(top > 0.003 and shift > 0.004, "the muzzle rises, and the sight leaves the eye: %s" % [tops[-1]])
		var by: Vector2 = a.moved()
		check(by.y > 0.0 and by.y < top and a.moved() == Vector2.ZERO, "a part of the climb stays, told once")
		run(a, 3.0, dt)
		check(a.shake < 1e-4 and absf(a.recoil.rise) < 1e-5 and ((a.view().affine_inverse() * a.gun()) * a.points.Eye).length() < 0.004, "all quiet again")
	near(tops[0][0], tops[1][0], tops[1][0] * 0.03, "as high at every frame rate")
	near(tops[0][1], tops[1][1], tops[1][1] * 0.03, "as far")


func turning(data: Dictionary, long: bool) -> void:
	var most := []
	for aiming in [false, true]:
		var a := made(data, long)
		a.aiming = aiming
		run(a, 2.0)
		var still: float = (a.gun().basis * Vector3.FORWARD).x
		var top := 0.0
		for i in 30:
			a.tick(1.0 / 60.0, Vector2(0.05, 0)) # three radians a second to the right
			top = minf(top, (a.gun().basis * Vector3.FORWARD).x - still)
		most.append(-top)
		run(a, 1.5)
	check(most[0] > 0.03 and most[0] < 0.14, "it comes after a quick turn: %s" % [most])
	check(most[1] < most[0] * 0.35, "far less at the eye")
	# A long stall in the middle of a turn: nothing flies off, and the same as in small steps.
	var after := []
	for dt in [0.5, 1.0 / 120.0]:
		var a := made(data, long)
		run(a, 0.5, dt)
		for i in roundi(0.5 / dt): a.tick(dt, Vector2(1.5 * dt, 0))
		after.append(a.gun().basis * Vector3.FORWARD)
	check(after[0].distance_to(after[1]) < 0.002, "a stall is like small steps: %s" % [after])
	var walking := made(data, long)
	var idle: Vector3 = walking.gun().origin
	walking.speed = 1.5
	var far := 0.0
	for i in 120:
		walking.tick(1.0 / 60.0)
		far = maxf(far, walking.gun().origin.distance_to(idle))
	check(far > 0.008 and far < 0.05, "moves with the steps")


# From light to heavy without a number set by hand, and never too much for the eyes.
func scale_of_kicks() -> void:
	var rows := []
	for name in ["pistol", "ak", "carbine", "pistol45", "bolt_300wm", "shotgun", "sniper50"]:
		var a := made(sheet(name), true)
		a.fire()
		rows.append([name, snappedf(a.energy(), 0.1), snappedf(a.shake, 0.01)])
	print(rows)
	check(rows[0][2] < 0.5 and rows[-1][2] > 1.0 and rows[-1][2] <= 1.6, "the .50 far above the .22: %s" % [rows])
	var fast := made(sheet("sniper50"), true)
	for i in 4: fast.fire()
	check(fast.shake <= 1.6, "never more than the eyes bear")
	var mini := made(sheet("minigun"), false)
	for i in 100:
		mini.fire(0.3)
		mini.tick(0.02)
		check(mini.shake <= 1.6 and mini.recoil.rise < 0.4, "held for two seconds it stays bearable")
