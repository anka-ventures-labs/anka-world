extends SceneTree
## Run from the project root: godot --headless --script tests/anka_impact_response.gd
const Wrecks := preload("res://addons/anka_world/streets/wrecks.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Driver := preload("res://addons/anka_world/streets/driver.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Network := preload("res://addons/anka_world/streets/network.gd")
const Contact := preload("res://addons/anka_world/vehicles/contact.gd")

class ClearGround:
	func body_clear(_pose, _half): return true

var failed := 0


func check(yes: bool, what: String) -> void:
	if not yes:
		failed += 1
		push_error(what)


func _initialize():
	for hz in [60, 120]:
		var center := trial(0.0, hz)
		check(absf(center.dx) < 0.00001 and absf(center.spin) < 0.00001, "centred hit moves sideways")
		var near := trial(0.001, hz)
		check(absf(near.dx) < 0.001 and absf(near.spin) < 0.02, "one mm of offset must be continuous")
		var left := trial(-1.4, hz)
		var right := trial(1.4, hz)
		check(absf(right.dx + left.dx) < 0.001 and absf(left.spin + right.spin) < 0.001 and absf(left.spin) > 0.1, "spin mirrors")
		check(absf(left.yaw) > 0.01 and absf(right.yaw + left.yaw) < 0.0001, "driver yaws too")
		var t := trial(1.0, hz, true)
		check(absf(t.spin) > 0.5, "off-centre side contact must yaw")
		var pile := trial(0.0, hz, false, true)
		check(pile.secondary > 0, "collision propagates through stationary vehicles")
	damage()
	rear_ended()
	conservation()
	if not failed: print("ANKA IMPACT RESPONSE OK")
	quit(mini(1, failed))


func trial(offset: float, hz: int, cross := false, chain := false) -> Dictionary:
	var traffic := Traffic.new()
	traffic.setup(Network.new())
	var driver := Driver.new()
	driver.setup(ClearGround.new(), traffic, {}, {"length": 4.81, "width": 1.95, "axles": 2.89})
	driver.hard = true
	driver.place(Vector3.ZERO, 0.0)
	driver.drive.speed = 20.0
	var first := Transform3D(Basis(Vector3.UP, PI * 0.5 if cross else 0.0), Vector3(offset, 0, -3.43 if cross else -4.86))
	var target := traffic.add_loose(driver.kind, first)
	if chain: traffic.add_loose(driver.kind, first.translated(Vector3(0, 0, -6.0)))
	var hits := []
	var secondary := []
	driver.crashed.connect(func(hit): hits.append(hit))
	traffic.secondary.connect(func(_a, _b, _hit, _result): secondary.append(_hit))
	var out := {}
	var depth := 0.0
	var previous := first.origin
	for i in 4 * hz:
		driver.step(1.0 / hz)
		traffic.step(1.0 / hz, driver.seen())
		var at := traffic.pose(target)
		check(at.origin.distance_to(previous) < 22.0 / hz, "target moved implausibly fast")
		previous = at.origin
		depth = maxf(depth, Contact.overlap(driver.pose, at, driver._half).depth)
		if i == 0:
			check(hits.size() == 1, "one impact")
			out.dx = at.origin.x - first.origin.x
			out.spin = target.loose.spin
			var total: Vector3 = driver.velocity() + target.loose.velocity * 0.85
			check(total.distance_to(Vector3.FORWARD * 20.0) < 0.25, "impulse must conserve momentum less tyre drag")
		if i == hz / 2: out.yaw = driver.pose.basis.get_euler().y
	out.secondary = secondary.size()
	check(depth < 0.035, "interpenetration above 3.5 cm")
	return out


# The same impulses that move the second pair should bend both cars and
# act on the sprung body, including when the first car has no player.
func damage() -> void:
	var traffic := Traffic.new()
	traffic.setup(Network.new())
	var kind := {"length": 4.81, "width": 1.95, "axles": 2.89, "model": 0}
	var first := traffic.add_loose(kind, Transform3D())
	var next := traffic.add_loose(kind, Transform3D(Basis(), Vector3(0, 0, -5.0)))
	var wrecks := Wrecks.new()
	var cars := {first.id: Car.new(), next.id: Car.new()}
	var ride := {"models": [{"folder": "res://assets/cars/model_y"}], "traffic": traffic, "fleet": {"cars": cars}}
	traffic.secondary.connect(wrecks._secondary.bind(ride))
	traffic.shunt(first, Vector3.FORWARD * 14.0, 0.0)
	traffic.step(1.0 / 60.0)
	check(wrecks.all.has(first.id) and wrecks.all[first.id].depth[0] > 0.0, "second crash has no frontal damage")
	check(wrecks.all.has(next.id) and wrecks.all[next.id].depth[1] > 0.0, "second crash has no rear damage")
	check(cars[first.id].springs.pitch_rate < 0.0 and cars[next.id].springs.pitch_rate > 0.0, "chassis kick direction")
	for car in cars.values(): car.free()
	wrecks.free()


# Pure contact, without any road force. A lighter target accelerates more
# and the energy lost from translation and spin is the actual damage budget.
func conservation() -> void:
	var h := Vector2(0.95, 2.4)
	var a := Transform3D()
	var b := Transform3D(Basis(), Vector3(1.3, 0.0, -4.89))
	var v := Vector3.FORWARD * 20.0
	var meet := Contact.meet(a, a.translated(v / 60.0), h, b, b, h)
	var last := INF
	for mass in [1200.0, 1980.0, 2600.0]:
		var r := Contact.exchange(meet, v, 0.0, 1980.0, h, Vector3.ZERO, 0.0, mass, h, 0.22)
		check(r.vb.length() < last, "mass effect reversed")
		last = r.vb.length()
		var j := Contact.inertia(h)
		var energy: float = 990.0 * (v.length_squared() - r.va.length_squared() - j * r.wa ** 2)
		energy -= 0.5 * mass * (r.vb.length_squared() + j * r.wb ** 2)
		check(absf(energy - 2.0 * r.energy) < 0.25, "damage should account for the energy lost on both bodies")
		check(r.wa < 0.0 and r.wb < 0.0, "right corner into rear left should turn both noses right")


# A faster car hits the moving player's rear. Travel alone cannot locate the dent.
func rear_ended() -> void:
	var driver := Driver.new()
	var traffic := Traffic.new()
	traffic.setup(Network.new())
	driver.setup(ClearGround.new(), traffic)
	driver.hard = true
	driver.place(Vector3.ZERO,0.)
	driver.drive.speed = 4.
	var chasing := traffic.add_loose(driver.kind, Transform3D(Basis(), Vector3(0,0,4.8)))
	chasing.loose.velocity = Vector3.FORWARD*19.
	var wrecks := Wrecks.new()
	var car := Car.new()
	driver.crashed.connect(wrecks._crashed.bind({"driver":driver, "car":car, "folder":"res://assets/cars/model_y"}))
	driver.step(1./60.)
	check(wrecks.all.has("own") and wrecks.all.own.depth[1]>.03 and wrecks.all.own.depth[0]==0., "A rear impact failed to crush the rear")
	car.free()
	wrecks.free()
