extends SceneTree
# What a body feels, and the smoke behind a rocket: a light and a heavy blow, a near and a far blast, two unlike trails, frame rates
# and a stall. Headless.
const Jolt := preload("res://addons/anka_world/weapons/jolt.gd")
const Trail := preload("res://addons/anka_world/weapons/trail.gd")
const Thrown := preload("res://addons/anka_world/weapons/thrown.gd")
const RATES := [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 0.5]
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	await physics_frame
	stops()
	waves()
	smoke()
	if not failed: print("ANKA JOLT OK")
	quit(int(failed))


# A blade stands still for a moment, longer for a heavy blow, for the same time at every frame rate.
func stops() -> void:
	var lost := {}
	for energy in [8.0, 220.0]:
		for dt in RATES:
			var j := Jolt.new()
			j.blow(energy, Vector3.LEFT)
			var got := 0.0
			for i in roundi(1.0 / dt):
				var part: float = j.slow(dt)
				check(part > 0.0, "never quite still")
				got += part
				j.tick(dt)
			lost[[energy, dt]] = 1.0 - got
		for dt in RATES: check(absf(lost[[energy, dt]] - lost[[energy, RATES[1]]]) < 1e-6, "as long at every frame rate: %s" % lost)
	check(lost[[8.0, RATES[1]]] > 0.015 and lost[[220.0, RATES[1]]] > 2.0 * lost[[8.0, RATES[1]]] and lost[[220.0, RATES[1]]] < 0.1, "%s" % lost)
	for way in [Vector3.LEFT, Vector3.RIGHT]:
		var j := Jolt.new()
		j.blow(150.0, way)
		var sum := 0.0
		for i in 12:
			j.tick(1.0 / 60.0)
			sum += (j.view().basis * Vector3.FORWARD).x
		check(sum * way.x > 0.01, "the look goes with the blow: %.3f for %s" % [sum, way])
	var calm := Jolt.new()
	calm.strength = 0.0
	calm.knock(200.0, Vector3.BACK)
	calm.tick(0.02)
	check(calm.view().is_equal_approx(Transform3D.IDENTITY), "nothing for who wants nothing")
	check(calm.slow(0.02) == 0.02, "a knock does not stop the own weapon")


# Felt when the wave arrives, less from afar, and over soon.
func waves() -> void:
	for case in [[6.0, 25.0], [60.0, 25.0]]:
		for dt in [1.0 / 24.0, 1.0 / 144.0]:
			var j := Jolt.new()
			j.blast(case[0], case[1])
			var time := 0.0
			while j.shake == 0.0 and time < 1.0:
				j.tick(dt)
				time += dt
			check(absf(time - case[0] / 343.0) <= dt + 1e-6, "arrives after %.3f s, not %.3f" % [time, case[0] / 343.0])
	var by := []
	for metres in [3.0, 25.0, 75.0, 400.0]:
		var j := Jolt.new()
		j.blast(metres, 25.0)
		var top := 0.0
		for i in 120:
			j.tick(1.0 / 60.0)
			top = maxf(top, j.view().basis.z.angle_to(Vector3.BACK))
		by.append(top)
		for i in 240: j.tick(1.0 / 60.0)
		check(not j.busy(), "quiet again")
	check(by[0] > 2.0 * by[1] and by[1] > 2.0 * by[2] and by[2] > 0.0 and by[3] == 0.0 and by[0] < 0.2, "less from afar: %s" % [by])
	var ends := []
	for dt in RATES:
		var j := Jolt.new()
		j.blast(40.0, 25.0)
		j.blast(41.0, 25.0)
		for i in roundi(0.5 / dt): j.tick(dt)
		ends.append(Vector2(j.shake, j._turn.x))
	for e in ends: check(e.distance_to(ends[1]) < 1e-5, "the same at every frame rate: %s" % [ends])


# As many puffs in the same places at every frame rate, only while the motor burns.
func smoke() -> void:
	var space := root.world_3d.direct_space_state
	for case in [[{"every": 1.5, "size": 0.35, "last": 2.5, "colour": [0.5, 0.5, 0.5], "dense": 0.5}, {"speed": 100.0, "radius": 0.03, "fuse": 9.0, "thrust": {"push": 300.0, "delay": 0.1, "time": 0.5}}, Vector3(0, 0.2, -1)],
			[{"every": 0.4, "size": 0.1, "last": 0.8, "colour": [0.1, 0.1, 0.1], "dense": 0.3}, {"speed": 20.0, "radius": 0.03, "fuse": 9.0}, Vector3(1, 0.5, 0)]]:
		var seen := []
		for dt in [1.0 / 30.0, 1.0 / 60.0, 1.0 / 240.0]:
			var thrown := Thrown.new()
			var trail := Trail.new()
			root.add_child(trail)
			var item := thrown.throw(Transform3D(Basis.IDENTITY, Vector3(0, 50, 0)), case[2].normalized(), case[1])
			trail.follow(item, case[0], case[1])
			for i in roundi(0.7 / dt):
				thrown.tick(dt, space)
				trail.tick(dt)
			seen.append([trail.count(), trail._puffs[0][0], trail._puffs[-1][0]])
			for i in roundi(4.0 / dt): trail.tick(dt)
			var way: float = trail._puffs.size()
			if case[1].has("thrust"): check(way == 0, "and it is gone: %d" % way)
			trail.queue_free()
		for s in seen:
			check(absi(s[0] - seen[1][0]) <= 1 and s[1].distance_to(seen[1][1]) < 0.35 and s[2].distance_to(seen[1][2]) < case[0].every + 0.35, "the same smoke at every frame rate: %s" % [seen])
		check(seen[1][0] > 20, "enough of it: %d" % seen[1][0])
		if case[1].has("thrust"): check(seen[1][1].distance_to(Vector3(0, 50, 0)) > 8.0, "none before the motor burns")
	var many := Trail.new()
	root.add_child(many)
	for i in 400: many._leave(Vector3(i, 0, 0), 0.0, {"every": 1.0, "size": 1.0, "last": 9.0, "colour": [1, 1, 1], "dense": 1.0})
	check(many.count() == Trail.MOST and many._puffs[-1][0].x == 399.0, "never more than there is room for")
	many.queue_free()
