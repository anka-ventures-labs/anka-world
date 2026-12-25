extends SceneTree
# A blow is told to whoever it lands on, whoever gives it: shots, blades, grenades and cars, at people, things that break, cars and houses.
#   godot --headless --fixed-fps 60 --script tests/anka_blows.gd -- [towns by tests/streets.py]

const Blow := preload("res://addons/anka_world/blow.gd")
const Matter := preload("res://addons/anka_world/matter.gd")
const Blast := preload("res://addons/anka_world/weapons/blast.gd")
const Lands := preload("res://addons/anka_world/weapons/lands.gd")
const Report := preload("res://addons/anka_world/weapons/report.gd")
const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
const Body := preload("res://addons/anka_world/reacting/body.gd")
const Bumps := preload("res://addons/anka_world/streets/bumps.gd")
const Hulls := preload("res://addons/anka_world/streets/hulls.gd")
const Solid := preload("res://addons/anka_world/streets/solid.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")
const Contact := preload("res://addons/anka_world/vehicles/contact.gd")
const PEOPLE := "res://assets/walkers/rocketbox/"
const CAR := "res://assets/cars/model_y"
const HALF := Vector2(0.96, 2.4)
const MASS := 1980.0

var failed := 0


# Whoever writes down what it feels.
# Always still coming apart.
class Slow:
	var asked := 0
	func struck(_blow: Dictionary) -> Dictionary:
		asked += 1
		return {"broke": true, "busy": true}


class Notes:
	var got := []
	var say := {}
	func struck(blow: Dictionary) -> Dictionary:
		got.append(blow)
		return say


# Somebody of 600 kg, who takes a good part of a car's speed.
class Heavy:
	var got := []
	func mass() -> float: return 600.0
	func struck(blow: Dictionary) -> Dictionary:
		got.append(blow)
		return {}


# In place of impact.gd and report.gd.
class Marks extends Node:
	var got := []
	func strike(a, b, c = null, d = null, e = null, f = null, g = null) -> void: got.append([a, b, c, d, e, f, g])


func check(good: bool, what: String) -> void:
	if good: return
	failed += 1
	push_error(what)


func near(a: float, b: float, by: float, what: String) -> void: check(absf(a - b) <= by, "%s: %.4f and not %.4f" % [what, a, b])


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var floor_ := StaticBody3D.new()
	var plane := CollisionShape3D.new()
	plane.shape = WorldBoundaryShape3D.new()
	floor_.add_child(plane)
	root.add_child(floor_)
	telling()
	matter()
	await landing()
	await fragments()
	await crowded()
	await bearing()
	await driving()
	await sliding()
	await hulls()
	await parked()
	floor_.free()
	for folder in OS.get_cmdline_user_args():
		await town(folder)
		await riding(folder)
	if failed == 0: print("ANKA BLOWS OK")
	quit(mini(failed, 1))


func box(size: Vector3, at: Vector3, body: PhysicsBody3D = StaticBody3D.new(), surface := "") -> PhysicsBody3D:
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.add_child(shape)
	body.position = at
	if surface: body.set_meta("surface", surface)
	root.add_child(body)
	return body


func space() -> PhysicsDirectSpaceState3D: return root.world_3d.direct_space_state


func frames(n: int) -> void: for i in n: await physics_frame


func telling() -> void:
	# A bullet of 4 g at 900 m/s, and a club of half a kilo at 12.
	var bullet := Blow.out_of({"position": Vector3.ONE, "direction": Vector3(0, 0, -2), "energy": 1620.0, "speed": 900.0, "collider": null})
	near(bullet.push, 3.6, 1e-3, "the push of a bullet is its mass times its speed")
	check(bullet.way == Vector3(0, 0, -1) and bullet.kind == "shot" and bullet.normal == Vector3.ZERO, "a hit is told otherwise")
	near(Blow.out_of({"position": Vector3.ONE, "direction": Vector3.UP, "energy": 36.0, "mass": 0.5, "speed": 12.0, "kind": "blunt"}, "blunt").push, 6.0, 1e-3, "and that of a club")
	check(Blow.land(Blow.of(Vector3.ZERO, Vector3.UP, 5, 5)).is_empty(), "nobody is hit")
	var body := StaticBody3D.new()
	var notes := Notes.new()
	notes.say = {"broke": true}
	Blow.feel(body, notes)
	var blow := Blow.of(Vector3.ONE, Vector3(3, 0, 0), 50.0, 2.0, "cut", {"on": body, "wide": 0.2})
	check(Blow.land(blow).broke and notes.got.size() == 1 and notes.got[0].wide == 0.2 and notes.got[0].way == Vector3.RIGHT, "whoever feels it is told, and says what came of it")
	for wrong in [["at", Vector3(NAN, 0, 0)], ["way", Vector3(INF, 0, 0)], ["energy", NAN], ["push", INF]]:
		var bad := blow.duplicate()
		bad[wrong[0]] = wrong[1]
		check(Blow.land(bad).is_empty() and notes.got.size() == 1, "a blow of no number is told: " + wrong[0])
	var gone := Node.new()
	Blow.feel(body, gone)
	gone.free()
	check(Blow.feeler(body) == null and Blow.land(blow).is_empty(), "somebody who is gone is told")
	check(Blow.surface(body) == "stone" and Blow.surface(null, -1, "earth") == "earth", "what nobody says is stone")
	body.set_meta("surface", "wood")
	body.set_meta("surfaces", ["glass", "rubber"])
	check(Blow.surface(body) == "wood" and Blow.surface(body, 1) == "rubber" and Blow.surface(body, 7) == "wood", "a body of many materials")
	body.free()


# Everything has a density, and everybody who asks by name finds something for each.
func matter() -> void:
	var looks: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/surfaces.json"))
	for name in Matter.names():
		check(Matter.row(name).get("density", 0.0) > 0.0, "Nobody knows how heavy %s is" % name)
		check(looks.has(Matter.among(name, looks)), "Nobody knows how a shot looks in " + name)
		check(Report.STRIKES.has(Matter.among(name, Report.STRIKES)), "Nobody knows how a shot sounds in " + name)
	for name in looks: check(name == "about" or not Matter.row(name).is_empty(), "%s is seen and no matter" % name)
	check(Matter.among("concrete", {"stone": 1}) == "stone" and Matter.among("concrete", {"stone": 1, "concrete": 2}) == "concrete" and Matter.among("jelly", {"stone": 1}) == "jelly", "what is like what")
	check(Matter.row("about").is_empty() and not "about" in Matter.names(), "the words about it are no matter")


func person(at: Vector3, who_ := "m01") -> Body:
	var who := CharacterBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.height = 1.75
	shape.shape.radius = 0.24
	shape.position.y = 0.88
	who.add_child(shape)
	var state := GLTFState.new()
	var file := GLTFDocument.new()
	file.append_from_buffer(FileAccess.get_file_as_bytes(PEOPLE + who_ + ".glb.bin"), "", state)
	who.add_child(file.generate_scene(state))
	who.position = at
	root.add_child(who)
	var body := Body.new(who, who.find_children("*", "Skeleton3D", true, false)[0], load(PEOPLE + "clips.res"))
	who.add_child(body)
	return body


func stay(some: Array, n: int) -> void:
	for i in n:
		for body in some: body.go(Vector3.ZERO, 1.0 / 60.0)
		await physics_frame


func shot_at(body: Object, at: Vector3, energy := 1700.0) -> Dictionary:
	return {"position": at, "direction": Vector3(0, 0, -1), "normal": Vector3(0, 0, 1), "energy": energy, "speed": 800.0, "collider": body, "shape": 0}


func landing() -> void:
	var lands := Lands.new()
	lands.impact = Marks.new()
	lands.report = Marks.new()
	lands.walls = 4
	root.add_child(lands)
	var told := []
	lands.landed.connect(func(blow, came, surface): told.append([blow, came, surface]))
	# A post keeps a mark, a pane that breaks does not, a loose thing is pushed.
	var post := box(Vector3(0.2, 2, 0.2), Vector3(0, 1, 0), StaticBody3D.new(), "wood")
	lands.shot({}, shot_at(post, Vector3(0, 1, 0.1)))
	check(told[-1][2] == "wood" and lands.impact.got[-1][4] == "wood" and lands.impact.got[-1][6] == "shot" and lands.report.got[-1][0] == "wood", "a post is marked and heard: %s" % [told[-1]])
	var pane := Breakable.new("glass", [{"size": Vector3(1, 1, 0.006), "place": Transform3D.IDENTITY}], 3)
	pane.fixed = func(p): return absf(p.x) > 0.49
	pane.layer = 4
	pane.position = Vector3(4, 1, 0)
	root.add_child(pane)
	await frames(2)
	check(lands.shot({}, shot_at(pane.chunks[0], Vector3(4, 1, 0))).broke and lands.impact.got[-1][6] == "blunt" and told[-1][2] == "glass", "a pane that breaks keeps no mark")
	var ball := box(Vector3.ONE * 0.2, Vector3(8, 3, 0), RigidBody3D.new(), "metal")
	ball.mass = 2.0
	ball.gravity_scale = 0.0
	await frames(2)
	lands.shot({}, shot_at(ball, Vector3(8, 3, 0)))
	await frames(1)
	near(ball.linear_velocity.z, -2.0 * 1700.0 / 800.0 / 2.0, 0.02, "a loose thing is pushed")
	# One swing through somebody who turns into limbs is felt once, the next again, and a wall each time.
	var notes := Notes.new()
	for b in [post, ball]: Blow.feel(b, notes)
	var cut := func(on: Object) -> void: lands.cut(shot_at(on, Vector3(0, 1, 0), 40.0).merged({"kind": "cut", "mass": 1.0}))
	for b in [post, ball, post]: cut.call(b)
	check(notes.got.size() == 1 and notes.got[0].kind == "cut", "one swing is felt %d times" % notes.got.size())
	check(lands.impact.got.slice(-3).all(func(mark): return mark[6] == "cut"), "and seen wherever it goes")
	lands.swing()
	cut.call(ball)
	check(notes.got.size() == 2, "the next swing is not felt")
	# A blast: once for each, not behind a wall, and a thing of many bodies hears of it by its group.
	var there := Notes.new()
	var hidden := Notes.new()
	Blow.feel(box(Vector3(0.5, 1.8, 0.5), Vector3(20, 0.9, 3)), there)
	Blow.feel(box(Vector3(0.3, 0.3, 0.3), Vector3(20.6, 0.9, 3)), there)
	box(Vector3(4, 4, 0.3), Vector3(20, 2, -2))
	Blow.feel(box(Vector3(0.5, 1.8, 0.5), Vector3(20, 0.9, -3)), hidden)
	pane.queue_free()
	var window := Breakable.new("glass", [{"size": Vector3(1, 1, 0.006), "place": Transform3D.IDENTITY}], 4)
	window.fixed = func(p): return absf(p.x) > 0.49
	window.layer = 4
	window.position = Vector3(21.5, 1, 2)
	root.add_child(window)
	await frames(3)
	var charge := {"blast": {"core": 2.0, "radius": 10.0}, "breaks": {"radius": 6.0, "energy": 45000.0}}
	var felt := lands.bang(charge, Vector3(20, 0.5, 0))
	check(felt == 1 and there.got.size() == 1 and hidden.got.is_empty(), "a blast is felt by %d, %d times, and %d times behind a wall" % [felt, there.got.size(), hidden.got.size()])
	check(there.got[0].kind == "blast" and there.got[0].share > 0.5 and there.got[0].way.z > 0.5, "it pushes away from it")
	for i in 60:
		OS.delay_msec(3)
		await physics_frame
	check(window.bits.size() > 5, "a window beside it stays whole")
	check(lands.impact.got[-1][3] == 20000.0, "and it leaves a crater")
	check(lands.bang({"blast": {"core": 0.0, "radius": 0.0}}, Vector3(20, 0.5, 0)) == 0 and lands.bang({"blast": {"core": 1.5, "radius": 15.0, "behind": 0.15}}, Vector3(20, 0.5, 0)) == 0 and there.got.size() == 1, "smoke and flashes hurt nobody")
	# A can and a cupboard beside it: what shows it more is pushed more, and neither flies like a shell.
	var can := box(Vector3(0.066, 0.12, 0.066), Vector3(40, 0.5, 1.2), RigidBody3D.new(), "metal")
	can.mass = 0.3
	var cupboard := box(Vector3(1, 1.8, 0.5), Vector3(38, 0.95, 1.2), RigidBody3D.new(), "wood")
	cupboard.mass = 40.0
	await frames(2)
	lands.bang(charge, Vector3(40, 0.5, 0))
	await frames(1)
	check(can.linear_velocity.length() > 1.0 and can.linear_velocity.length() < 20.0 and cupboard.linear_velocity.length() > 0.5, "a can flies at %.0f m/s and a cupboard at %.1f" % [can.linear_velocity.length(), cupboard.linear_velocity.length()])
	# A grenade between two walls marks both, and not only the ground it lies on.
	var frag: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/grenade_frag.json"))
	box(Vector3(3, 3, 0.2), Vector3(60, 1.5, 2.6), StaticBody3D.new(), "brick")
	box(Vector3(3, 3, 0.2), Vector3(60, 1.5, -2.6), StaticBody3D.new(), "wood")
	for i in 5: box(Vector3(1.2, 2, 0.2), Vector3(58.0 if i % 2 else 62.0, 1, -1.2 + i * 0.6), StaticBody3D.new(), "stone")
	await frames(2)
	lands.impact.got.clear()
	lands.bang(frag, Vector3(60, 0.03, 0))
	var marks := {}
	for mark in lands.impact.got: marks[mark[4]] = marks.get(mark[4], 0) + 1
	check(marks.get("brick", 0) >= 2 and marks.get("wood", 0) >= 2 and lands.impact.got.size() <= Lands.MARKS + 1, "marks of a grenade: %s" % marks)
	# A wall that comes down is one sound, not hundreds.
	var before: int = lands.report.got.size()
	for i in 20: lands.broke(Vector3.ZERO, "brick", 500.0, 3)
	check(lands.report.got.size() == before + 1 and lands.report.got[-1][0] == "brick", "a wall is heard %d times" % (lands.report.got.size() - before))
	for child in root.get_children(): if child is Node3D and (child.position.x > 3.0 or child == post): child.queue_free()
	lands.impact.free()
	lands.report.free()
	lands.queue_free()
	await frames(2)


# Lethal within 5 m and dangerous to 15 is what is published. The number, the mass and the speed of the pieces were not chosen by it.
func fragments() -> void:
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/grenade_frag.json"))
	var men := {}
	var middle := Vector3(0, 0, 100)
	for far in [5.0, 10.0, 14.0, 17.0]:
		for i in 6: men[box(Vector3(0.45, 1.75, 0.3), middle + Vector3(far, 0.875, 0).rotated(Vector3.UP, i * TAU / 6 + far * 0.09))] = far
	await frames(3)
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var out := {}
	for i in 20:
		var hurt := {}
		for hit in Blast.fragments(space(), middle + Vector3(0, 0.1, 0), sheet.fragments, rng):
			near(hit.speed, 2050.0 * exp(-hit.distance / 20.0), 1e-2, "how fast a piece is")
			near(hit.energy, 0.5 * 0.000175 * hit.speed * hit.speed, 1e-4, "and what it brings")
			check(hit.energy >= 7.99, "one that brings nothing is told")
			if men.has(hit.collider) and hit.energy >= 80.0: hurt[hit.collider] = true
		for man in hurt: out[men[man]] = out.get(men[man], 0) + 1
	var share := func(far: float) -> float: return out.get(far, 0) / 120.0
	check(share.call(5.0) > 0.9 and share.call(10.0) > 0.3 and share.call(10.0) < share.call(5.0) and share.call(14.0) > 0.05 and share.call(14.0) < share.call(10.0) and share.call(17.0) == 0.0, "out of action at 5, 10, 14 and 17 m: %s" % [[5.0, 10.0, 14.0, 17.0].map(share)])
	check(Blast.fragments(space(), middle, sheet.fragments.merged({"speed": 100.0}, true), rng).is_empty(), "pieces that hurt nobody anywhere")
	for man in men: man.queue_free()
	box(Vector3(0.2, 3, 3), middle + Vector3(2.0, 1.5, 0))
	var behind := box(Vector3(0.45, 1.75, 0.3), middle + Vector3(4.0, 0.875, 0))
	await frames(3)
	for i in 5: check(not Blast.fragments(space(), middle + Vector3(0, 0.1, 0), sheet.fragments, rng).any(func(hit): return hit.collider == behind), "a piece goes through a wall")
	for child in root.get_children(): if child is StaticBody3D and child.position.x > 1.0: child.queue_free()
	await frames(2)


# Jolt counts triangles, so a car once hid from itself whoever it ran into, and a street everybody who stood on it.
func crowded() -> void:
	var street := StaticBody3D.new()
	var tiles := PlaneMesh.new()
	tiles.size = Vector2(12, 12)
	tiles.subdivide_width = 40
	tiles.subdivide_depth = 40
	var shape := CollisionShape3D.new()
	shape.shape = tiles.create_trimesh_shape()
	street.add_child(shape)
	street.position = Vector3(0, 0.02, 200)
	root.add_child(street)
	var man := box(Vector3(0.4, 1.8, 0.4), Vector3(2, 0.92, 200))
	var hulls := Hulls.new()
	root.add_child(hulls)
	hulls.sync([{"id": 1, "folder": CAR, "at": Transform3D(Basis(), Vector3(2, 0, 202.3))}], man.position)
	await frames(3)
	check(Blast.reach(space(), Vector3(0, 0.5, 200), {"core": 2.0, "radius": 8.0}, 0xFFFFFFFF, [], 0xFFFFFFFF, 16).any(func(hit): return hit.collider == man), "a street hides who stands on it from a blast")
	var bumps := Bumps.new()
	bumps.space = space()
	var notes := Notes.new()
	Blow.feel(man, notes)
	bumps.run(1, Transform3D(Basis(), Vector3(2, -0.2, 203)), Transform3D(Basis(), Vector3(2, -0.2, 202.5)), HALF, 1.6, Vector3(0, 0, -10), MASS)
	check(notes.got.size() == 1, "and from a car")
	street.queue_free()
	man.queue_free()
	hulls.queue_free()
	await frames(2)


func bearing() -> void:
	var body := person(Vector3(0, 0, 300))
	await stay([body], 20)
	var give := func(kind: String, part: String, energy: float, push := 1.0, more := {}) -> void:
		var limb: Node3D = body.ragdoll.bones[part]
		var at: Vector3 = (limb.global_transform if body.ragdoll.is_running() else body.skeleton.global_transform * body.skeleton.get_bone_global_pose(body.skeleton.find_bone(part)) * limb.body_offset).origin
		Blow.land(Blow.of(at, Vector3(0, 0, -1), energy, push, kind, {"on": body.who}.merged(more)))
	give.call("fragment", "Spine", 60.0)
	check(body.bears.wounds == 0 and body.limp == "" and body.state == Body.STANDS, "a piece of less than 80 J puts somebody out of action")
	give.call("fragment", "LeftLowerLeg", 200.0)
	check(body.limp == "HurtLeg" and body.state == Body.STANDS, "one in the leg does not make them limp: " + body.limp)
	give.call("blunt", "Spine", 30.0, 5.0)
	check(body.bears.wounds == 0, "a push is a wound")
	for i in 2: give.call("shot", "Spine", 1500.0, 3.0)
	check(body.bears.wounds == 2 and body.state != Body.DEAD, "two shots, %d wounds, state %d" % [body.bears.wounds, body.state])
	give.call("shot", "Spine", 1500.0, 3.0)
	check(body.state == Body.DEAD, "nobody bears three")
	await stay([body], 10)
	body.reset()
	check(body.bears.wounds == 0 and body.limp == "" and body.state == Body.STANDS, "a new life begins with old wounds")
	await stay([body], 20)
	give.call("blast", "Spine", 0.0, 30.0, {"share": 0.3})
	check(body.state == Body.LIES, "a blast of 0.3 leaves them on their feet")
	give.call("blast", "Spine", 0.0, 90.0, {"share": 0.9})
	check(body.state == Body.DEAD, "one of 0.9 does not kill")
	await stay([body], 5)
	body.reset()
	await stay([body], 20)
	give.call("thrust", "Head", 8.0)
	check(body.state != Body.DEAD, "a knife that touches a head kills")
	give.call("cut", "Head", 200.0)
	check(body.state == Body.DEAD, "a sword on the head does not")
	await stay([body], 5)
	body.reset()
	await stay([body], 20)
	# A game that counts its own.
	body.bears = null
	give.call("shot", "Head", 3000.0, 3.0)
	check(body.state == Body.STANDS, "without bears.gd nobody dies of anything")
	body.who.queue_free()
	await frames(2)


# Drives on at that speed, sixty times a second. Returns what is left of it and where the car ends.
# `wants`: with the pedal down, up to so many m/s.
func drive(from: Vector3, speed: float, n: int, each := Callable(), wait := 0, wants := 0.0) -> Dictionary:
	var bumps := Bumps.new()
	bumps.space = space()
	var got := []
	bumps.bumped.connect(func(_id, blow, came): got.append([blow, came]))
	var before := Transform3D(Basis(), from)
	var held := 0
	for i in n:
		# Where its nose points.
		var way := -before.basis.z * speed
		var came := bumps.run("it", before, before.translated(way / 60.0), HALF, 1.62, way, MASS)
		speed = came.speed
		if speed < wants: speed = minf(speed + 3.0 / 60.0, wants)
		if came.held: held += 1
		before = came.pose
		if each.is_valid(): each.call()
		if wait: OS.delay_msec(wait)
		await physics_frame
	return {"speed": speed, "at": before.origin, "held": held, "got": got}


func driving() -> void:
	# How far somebody is thrown: v^2 / 2 mu g with 0.6 on the road is 16 m at 50 km/h, as in a published case (arXiv 0803.2402, quoted by a search).
	for kmh in [20.0, 50.0]:
		var body := person(Vector3(0, 0, 400))
		await stay([body], 20)
		var v: float = kmh / 3.6
		var step := func() -> void: body.go(Vector3.ZERO, 1.0 / 60.0)
		var ran := await drive(Vector3(0, 0, 403.0 + v * 0.1), v, 40, step)
		check(ran.got.size() == 1 and ran.held == 0, "one car is felt %d times" % ran.got.size())
		near(ran.speed / v, 1.0 - body.mass() / (MASS + body.mass()), 0.01, "what the car keeps")
		check(body.state != Body.STANDS, "somebody stands after %d km/h" % kmh)
		var far := 0.0
		for i in 240:
			step.call()
			await physics_frame
			var hips: Vector3 = body.ragdoll.bones["Hips"].global_position
			if body.state == Body.LIES or body.state == Body.DEAD: far = Vector2(hips.x, hips.z - 400.0).length()
		var want := v * v / (2.0 * 0.6 * 9.81)
		# And whoever only falls over lies a metre further on.
		check(far > want * 0.65 and far < want * 1.4 + 1.2, "thrown %.1f m at %d km/h and not some %.1f" % [far, kmh, want])
		body.who.queue_free()
		await frames(2)
	# Faster than most people survive.
	var last := person(Vector3(0, 0, 400))
	await stay([last], 20)
	await drive(Vector3(0, 0, 405), 24.0, 20, func(): last.go(Vector3.ZERO, 1.0 / 60.0))
	check(last.state == Body.DEAD, "somebody lives after 86 km/h")
	last.who.queue_free()
	await frames(2)

	# A wall of bricks costs speed, a thick slab holds a slow car, whoever backs off is free, and a crate costs next to nothing.
	var wall := Breakable.new("brick", Breakable.bricks(Vector3(2.6, 2.0, 0.2)), 5)
	wall.gap = 0.01
	wall.fixed = func(p): return p.y < 0.01
	wall.position = Vector3(0, 0, 500)
	root.add_child(wall)
	await frames(3)
	var through := await drive(Vector3(0, 0, 504), 14.0, 60, Callable(), 6)
	var weight := 0.0
	for one in through.got: weight += one[1].get("mass", 0.0)
	check(weight > 150.0 and weight < 2000.0, "%.0f kg of bricks were set in motion" % weight)
	check(through.speed > 3.0 and through.speed < 14.0 * MASS / (MASS + weight * 0.9) and through.at.z < 498.0, "a car that went through a wall has %.1f m/s left at %.1f" % [through.speed, through.at.z - 500.0])
	check(wall.standing() < 500, "%d bricks still stand" % wall.standing())
	wall.queue_free()
	# It waits with all its speed, and not for ever.
	var gate := box(Vector3(3, 1.6, 0.2), Vector3(0, 0.8, 540))
	var slow := Slow.new()
	Blow.feel(gate, slow)
	await frames(2)
	var waits := await drive(Vector3(0, 0, 543), 10.0, 14)
	check(waits.speed == 10.0 and waits.at.z > 542.2 and waits.held == 0 and slow.asked > 5, "nobody waits for what is coming apart: %s" % [waits.at])
	waits = await drive(Vector3(0, 0, 543), 10.0, 40)
	check(waits.at.z < 541.0, "a car waits for ever: %s" % [waits.at])
	gate.queue_free()
	var twice := Breakable.new("concrete", [{"size": Vector3(3, 1.6, 0.2), "place": Transform3D(Basis(), Vector3(0, 0.8, 0))}], 6)
	twice.position = Vector3(0, 0, 540)
	root.add_child(twice)
	await frames(2)
	var hits := []
	for i in 2: hits.append(Blow.land(Blow.of(Vector3(0, 0.8, 540.1), Vector3.FORWARD, 2e5, 2e4, "car", {"on": twice.chunks[0], "wide": 0.9})))
	check(not hits[0].get("busy", false) and hits[0].get("mass", 0.0) > 100.0 and hits[1].get("busy", false), "what is being cut does not say so: %s" % [hits])
	twice.queue_free()
	await frames(2)
	# With 330 frames a second, quicker than the cutting, and with 125: it waits for what it broke and pays for it.
	for wait in [3, 8]:
		var thin := Breakable.new("concrete", [{"size": Vector3(3, 1.6, 0.2), "place": Transform3D(Basis(), Vector3(0, 0.8, 0))}], 6)
		thin.fixed = func(p): return p.y < 0.01
		thin.position = Vector3(0, 0, 520)
		root.add_child(thin)
		await frames(3)
		var ran := await drive(Vector3(0, 0, 524), 14.0, 60, Callable(), wait)
		check(ran.speed < 3.0 and thin.bits.size() > 1, "a slab of 20 cm leaves a car %.1f m/s with frames of %d ms, %.2f m on" % [ran.speed, wait, 520.0 - ran.at.z])
		thin.queue_free()
		await frames(2)
	var slab := Breakable.new("concrete", [{"size": Vector3(3, 1.6, 0.4), "place": Transform3D(Basis(), Vector3(0, 0.8, 0))}], 6)
	slab.fixed = func(p): return p.y < 0.01
	slab.position = Vector3(0, 0, 500)
	root.add_child(slab)
	await frames(3)
	var stopped := await drive(Vector3(0, 0, 503), 1.2, 60)
	check(stopped.speed == 0.0 and stopped.held > 0 and stopped.at.z > 502.0 and slab.bits.size() == 1, "a slab lets a car through at walking pace: %s" % [stopped])
	var bumps := Bumps.new()
	bumps.space = space()
	var back := bumps.run(2, Transform3D(Basis(), Vector3(0, 0, 502.5)), Transform3D(Basis(), Vector3(0, 0, 502.55)), HALF, 1.62, Vector3(0, 0, 3), MASS)
	check(back.speed == 3.0 and not back.held, "whoever backs off is held")
	slab.queue_free()
	var crate := box(Vector3.ONE * 0.6, Vector3(0, 0.3, 500), RigidBody3D.new(), "wood")
	crate.mass = 20.0
	await frames(3)
	var past := await drive(Vector3(0, 0, 504), 10.0, 20)
	near(past.speed, 10.0 * (1.0 - 20.0 / 2000.0), 0.04, "what a crate costs")
	check(crate.linear_velocity.z < -5.0 or crate.position.z < 498.0, "and it does not fly")
	crate.queue_free()
	await frames(2)


# Nobody stops dead at what they only graze, and nobody is driven through.
func sliding() -> void:
	for turn in [3.0, 12.0, -6.0]:
		# Along the way, and a little across it. It feels blows and never gives.
		var slab := box(Vector3(16, 1.6, 0.4), Vector3(1.35 if turn > 0.0 else -1.35, 0.8, 700))
		slab.rotation.y = PI * 0.5 + deg_to_rad(turn)
		var felt := Notes.new()
		Blow.feel(slab, felt)
		await frames(3)
		var ran := await drive(Vector3(0, 0, 711), 6.0, 200)
		check((felt.got.size() > 0) == (absf(turn) > 5.8) and ran.held == 0 and ran.speed > 2.5 and ran.speed < 5.99 and ran.at.z < 703.0, "along a wall at %d degrees: %.2f m/s left at %.1f, held %d times" % [turn, ran.speed, ran.at.z - 700.0, ran.held])
		# Only what goes into it hurts, beyond what the bumper takes.
		var into := 6.0 * sin(deg_to_rad(absf(turn)))
		if felt.got.size() > 0:
			near(felt.got[0].push, MASS * into, MASS * 0.05, "the push into a wall at %d degrees" % turn)
			near(felt.got[0].energy, 0.5 * MASS * maxf(into * into - 1.21, 0.0), 40.0, "and what it brings")
		var side: Vector3 = slab.transform.affine_inverse() * ran.at
		check(absf(side.z) > 1.0, "and is %.2f m from its middle" % side.z)
		slab.queue_free()
		await frames(2)
	var post := box(Vector3(0.6, 1.8, 0.6), Vector3(0, 0.9, 700))
	var hard := Notes.new()
	Blow.feel(post, hard)
	await frames(3)
	var ran_ := await drive(Vector3(0, 0, 703.5), 5.0, 60)
	check(ran_.held > 0 and ran_.speed == 0.0 and ran_.at.z > 702.4 and hard.got.size() == 1, "straight into a post: %s, %d blows" % [ran_.at.z - 700.0, hard.got.size()])
	near(hard.got[0].energy, 0.5 * MASS * (25.0 - 1.21), 40.0, "what it brings to a post")
	post.queue_free()
	await frames(2)
	# Slowly against somebody who stands: they go along in front of it.
	for v in [0.5, 1.0, 2.4]:
		var body := person(Vector3(0, 0, 720))
		await stay([body], 20)
		var ran := await drive(Vector3(0, 0, 723), v, 240, func(): body.go(Vector3.ZERO, 1.0 / 60.0))
		var where: Vector3 = body.who.global_position if body.state == Body.STANDS else body.ragdoll.bones["Hips"].global_position
		check(ran.at.z < 722.0 and where.z < ran.at.z - 1.5, "a car at %.1f m/s stands at %.1f and somebody at %.1f" % [v, ran.at.z - 720.0, where.z - 720.0])
		body.who.queue_free()
		await frames(2)
	# Off the middle and fast: whatever its nose came through first is what it met, box, triangles or a hull.
	for v in [8.0, 14.0, 25.0, 40.0]:
		for over in [0.1, 0.3, 0.6]:
			for i in 5:
				var wall := StaticBody3D.new()
				var shape := CollisionShape3D.new()
				var mesh := BoxMesh.new()
				mesh.size = Vector3(5, 3, 0.2)
				if i % 3 == 0:
					shape.shape = BoxShape3D.new()
					shape.shape.size = mesh.size
				else: shape.shape = mesh.create_convex_shape() if i % 3 == 1 else mesh.create_trimesh_shape()
				if i % 3 == 2: wall.set_meta("box", AABB(mesh.size * -0.5, mesh.size))
				wall.add_child(shape)
				var notes := Notes.new()
				Blow.feel(wall, notes)
				wall.position = Vector3(2.5 + HALF.x - over, 1.5, 760)
				root.add_child(wall)
				await frames(1)
				var bumps := Bumps.new()
				bumps.space = space()
				var at := Transform3D(Basis(), Vector3(0, 0, 764.0 + v / 60.0 * i / 5.0))
				var went: float = v
				for k in 40:
					var came := bumps.run(7, at, at.translated(Vector3(0, 0, -went / 60.0)), HALF, 1.6, Vector3(0, 0, -went), MASS)
					at = came.pose
					went = came.speed
					if went == 0.0: break
				check(went == 0.0 and (at.origin.z > 762.0 or at.origin.x < 0.01 - over) and notes.got.size() == 1, "%.1f m of a wall at %.0f m/s: %.1f m/s left at %.1f" % [over, v, went, at.origin.z - 760.0])
				wall.free()
	# With the pedal down past a post that it only clips.
	for side in [-1.0, 1.0]:
		var clip := box(Vector3(0.3, 1.8, 0.3), Vector3(side * (HALF.x + 0.05), 0.9, 780))
		Blow.feel(clip, Notes.new())
		await frames(2)
		var past := await drive(Vector3(0, 0, 784), 5.0, 240, Callable(), 0, 5.0)
		check(past.held > 0 and past.at.z < 775.0 and absf(past.at.x) < 0.6, "whoever clips a post hangs on it: %s" % past.at)
		clip.queue_free()
		await frames(2)
	# A crate goes along before a slow car, a heavy one too.
	for weight in [20.0, 300.0]:
		var crate := box(Vector3.ONE * 0.7, Vector3(0, 0.36, 800), RigidBody3D.new(), "wood")
		crate.mass = weight
		await frames(3)
		var push := await drive(Vector3(0, 0, 800.4 + HALF.y), 0.3, 200, Callable(), 0, 1.5)
		check(push.at.z < 800.4 and crate.position.z < push.at.z - HALF.y and crate.position.y > 0.2, "a crate of %.0f kg is at %s and the car at %.1f" % [weight, crate.position - Vector3(0, 0, 800), push.at.z - 800.0])
		crate.queue_free()
		await frames(2)
	# Somebody between a slow car and a wall gets out of there.
	for v in [0.5, 1.5, 2.4]:
		var behind := box(Vector3(5, 3, 0.2), Vector3(0, 1.5, 819))
		Blow.feel(behind, Notes.new())
		var body := person(Vector3(0.1, 0, 820))
		await stay([body], 20)
		var ran := await drive(Vector3(0, 0, 823), v, int(180.0 / minf(v, 1.0)), func(): body.go(Vector3.ZERO, 1.0 / 60.0), 0, v)
		var where: Vector3 = body.who.global_position - ran.at
		check(body.state != Body.STANDS or absf(where.x) > HALF.x or absf(where.z) > HALF.y, "at %.1f m/s somebody stands in a car: %s" % [v, where])
		body.who.queue_free()
		behind.queue_free()
		await frames(2)
	# As often whatever the rate, and not again while they touch.
	for rate in [30, 60, 120]:
		var notes := Notes.new()
		var man := box(Vector3(0.5, 1.8, 0.5), Vector3(0, 0.9, 740))
		Blow.feel(man, notes)
		await frames(2)
		var bumps := Bumps.new()
		bumps.space = space()
		for i in rate: bumps.run(5, Transform3D(Basis(), Vector3(0, 0, 742.5)), Transform3D(Basis(), Vector3(0, 0, 742.4)), HALF, 1.6, Vector3(0, 0, -0.7), MASS, 1.0 / rate)
		check(notes.got.size() >= 1 and notes.got.size() in range(14, 24), "a post is struck %d times a second at %d" % [notes.got.size(), rate])
		man.queue_free()
		await frames(2)


func hulls() -> void:
	var all := Hulls.new()
	root.add_child(all)
	var got := []
	all.struck.connect(func(id, _blow, surface): got.append([id, surface]))
	var there := Transform3D(Basis(Vector3.UP, 0.7), Vector3(0, 0, 600))
	all.sync([{"id": "a", "folder": CAR, "at": there}, {"id": "far", "folder": CAR, "at": there.translated(Vector3(500, 0, 0))}], there.origin)
	await frames(3)
	check(all.bodies.keys() == ["a"], "bodies for %s" % [all.bodies.keys()])
	var at := func(place: Transform3D, low: Vector3) -> String:
		var hit := space().intersect_ray(PhysicsRayQueryParameters3D.create(place * (low + Vector3(-3, 0, 0)), place * (low + Vector3(-0.4, 0, 0))))
		if hit.is_empty(): return ""
		Blow.land(Blow.out_of(hit.merged({"direction": Vector3.RIGHT, "energy": 100.0, "speed": 300.0})))
		return Blow.surface(hit.collider, hit.shape)
	check(at.call(there, Vector3(0, 0.6, 0)) == "metal" and at.call(there, Vector3(0, 1.25, 0.1)) == "glass" and at.call(there, Vector3(0, 0.05, -1.445)) == "rubber" and at.call(there, Vector3(0, 2.2, 0)) == "", "a door, a window, a tyre and the air above")
	check(got == [["a", "metal"], ["a", "glass"], ["a", "rubber"]], "the car hears of it: %s" % [got])
	var on := there.translated(Vector3(0, 0, 30))
	all.sync([{"id": "a", "folder": CAR, "at": on}], there.origin)
	await frames(2)
	check(at.call(there, Vector3(0, 0.6, 0)) == "" and at.call(on, Vector3(0, 0.6, 0)) == "metal", "it drives on and its body stays")
	all.sync([], there.origin)
	await frames(2)
	check(all.bodies.is_empty() and at.call(on, Vector3(0, 0.6, 0)) == "", "a car that is gone still stops bullets")
	all.queue_free()


# A car feels a blast, and a whole car park hides nobody.
func parked() -> void:
	var all := Hulls.new()
	root.add_child(all)
	var lot := {"cars": []}
	for i in 60: lot.cars.append({"folder": CAR, "at": Transform3D(Basis(), Vector3((i % 10) * 2.6 - 12.0, 0, 800 + (i / 10) * 6.0))})
	var rows := []
	for i in 60: rows.append({"id": i, "folder": CAR, "at": lot.cars[i].at})
	all.sync(rows, Vector3(0, 0, 815))
	var got := []
	all.struck.connect(func(id, blow, _surface): got.append([id, blow.kind]))
	var man := box(Vector3(0.4, 1.8, 0.4), Vector3(0, 0.9, 818))
	var notes := Notes.new()
	Blow.feel(man, notes)
	await frames(3)
	for far in [6.0, 10.0, 20.0]: check(Blast.reach(space(), Vector3(0, 0.6, 815), {"core": 2.0, "radius": far}).any(func(hit): return hit.collider == man), "a car park hides somebody 3 m away from a blast of %d m" % far)
	var lands := Lands.new()
	root.add_child(lands)
	lands.bang({"blast": {"core": 2.0, "radius": 8.0}}, Vector3(0, 0.6, 815))
	check(notes.got.size() == 1 and got.size() > 3 and got.all(func(one): return one[1] == "blast"), "%d cars feel a blast among them" % got.size())
	lands.queue_free()
	man.queue_free()
	all.queue_free()
	await frames(2)


# The player's own car, by hand and by itself, up to a slab across its lane, and what the traffic and a car park give for bodies.
func riding(folder: String) -> void:
	var it := Town.new()
	root.add_child(it)
	it.open(folder)
	seed(4)
	for by_itself in [false, true]:
		var ride := Ride.new()
		root.add_child(ride)
		check(ride.setup(it, {"own": CAR, "cars": 0 if by_itself else 6, "number": 3, "with": {"probe": false}}), "nobody drives here")
		ride.bumps = Bumps.new()
		ride.bumps.space = space()
		var driver = ride.driver
		if not by_itself:
			var rows := Hulls.driving(ride.traffic, Fleet.beside(CAR))
			check(rows.size() == ride.traffic.vehicles.filter(func(v): return not v.away and v.kind.has("model")).size() and rows.size() > 2, "%d rows for the traffic" % rows.size())
			for v in ride.traffic.vehicles.duplicate(): ride.traffic.remove(v)
		check(ride.park(it.footing.standing(driver.traffic.net.point(0, 10.0))), "no place to park")
		ride.enter()
		if by_itself:
			# Boxed in at the kerb, by what feels blows and never gives.
			var told := [0]
			var tell := func(): told[0] += 1
			ride.stuck.connect(tell)
			check(ride.wander(), "no way leads anywhere from the kerb")
			var ends := []
			for end in [1.0, -1.0]:
				var stop := box(Vector3(9, 4, 0.8), Vector3.ZERO)
				stop.transform = Transform3D(driver.pose.basis, driver.pose.origin - driver.pose.basis.z * end * (HALF.y + 0.7))
				stop.position.y = it.footing.base(stop.position.x, stop.position.z)
				Blow.feel(stop, Notes.new())
				ends.append(stop)
			await frames(2)
			for i in 60 * 53:
				ride.step(1.0 / 60.0)
				if i % 20 == 0: await physics_frame
			check(told[0] == 1, "boxed in at the kerb it is stuck %d times" % told[0])
			ride.stuck.disconnect(tell)
			driver.release()
			for stop in ends: stop.free()
		# In its lane at once, the longest there is.
		var net: Object = ride.traffic.net
		var longest := 0
		for id in net.lanes.size(): if not net.is_turn(id) and net.length(id) > net.length(longest): longest = id
		var along: Vector3 = net.way(longest, 6.0)
		driver.place(net.point(longest, 6.0), atan2(-along.x, -along.z))
		check(ride.wander(), "no way leads anywhere")
		for i in 600:
			ride.step(1.0 / 60.0)
			if driver.drive.speed > 5.0: break
			await physics_frame
		check(driver.drive.speed > 4.0, "it does not get going: %.1f" % driver.drive.speed)
		var way: Vector3 = -driver.pose.basis.z
		if by_itself:
			var heavy := Heavy.new()
			var stands := box(Vector3(0.5, 1.8, 0.5), driver.pose.origin + way * (HALF.y + 0.8) + Vector3.UP, RigidBody3D.new())
			stands.position.y += it.footing.base(stands.position.x, stands.position.z)
			stands.freeze = true
			Blow.feel(stands, heavy)
			await frames(2)
			var fast: float = driver.drive.speed
			for i in 30:
				ride.step(1.0 / 60.0)
				await physics_frame
				if heavy.got: break
			ride.step(1.0 / 60.0)
			check(heavy.got.size() == 1 and driver.drive.speed < fast * 0.85, "a car that drives itself has %.1f of %.1f m/s left after 600 kg" % [driver.drive.speed, fast])
			stands.free()
		# It feels blows and never gives.
		var slab := box(Vector3(9, 4, 0.8), Vector3.ZERO)
		var notes := Notes.new()
		Blow.feel(slab, notes)
		var at: Vector3 = driver.pose.origin + way * 6.5
		slab.transform = Transform3D(Basis.looking_at(way), Vector3(at.x, it.footing.base(at.x, at.z), at.z))
		await frames(3)
		if not by_itself: driver.release()
		var worst := INF
		for i in 240:
			ride.step(1.0 / 60.0, Vector2.ZERO if by_itself else Vector2(0, 1))
			await physics_frame
			worst = minf(worst, (slab.transform.affine_inverse() * driver.pose.origin).z)
		check(notes.got.size() > 0 and notes.got[0].by == "own", "the slab feels nothing")
		check(worst > 1.9, "%s: %s it gets to %.1f m from the middle of a slab" % [folder.get_file(), "by itself" if by_itself else "by hand", worst])
		var apart: Vector3 = (ride.car.transform.origin - driver.pose.origin) * Vector3(1, 0, 1)
		check(apart.length() < 0.01, "%s: the car and its driver are %.2f m apart" % ["by itself" if by_itself else "by hand", apart.length()])
		check(not by_itself or absf(driver.me.v) < 0.5, "it goes on against a slab at %.1f m/s" % driver.me.get("v", 0.0))
		if by_itself:
			# For good, and somebody is told.
			var told := [0]
			ride.stuck.connect(func(): told[0] += 1)
			var there: Vector3 = driver.pose.origin
			for i in 60 * 47:
				ride.step(1.0 / 60.0)
				if i % 20 == 0: await physics_frame
			check(there.distance_to(driver.pose.origin) < 0.3 and told[0] == 1, "it creeps %.2f m into a slab, and is stuck %d times" % [there.distance_to(driver.pose.origin), told[0]])
		if not by_itself:
			var from: Vector3 = driver.pose.origin
			for i in 120:
				ride.step(1.0 / 60.0, Vector2(0, -1))
				await physics_frame
			check(from.distance_to(driver.pose.origin) > 2.0, "whoever backs off is held: %.1f m" % from.distance_to(driver.pose.origin))
		slab.queue_free()
		ride.queue_free()
		await frames(2)
	it.queue_free()
	await frames(2)


# A bullet meets the ground where feet stand, and what is not there any more stops nobody.
func town(folder: String) -> void:
	var it := Town.new()
	root.add_child(it)
	check(it.open(folder), folder + " does not open")
	var solid := Solid.new()
	solid.of.wall = "brick"
	root.add_child(solid)
	it.fill(Vector3.ZERO)
	solid.take(it)
	await frames(3)
	check(solid.bodies.size() == it.shown.size() and it.shown.size() > 3, "%d bodies for %d sections" % [solid.bodies.size(), it.shown.size()])
	var told := {}
	var high: float = it.footing.base(0, 0)
	var ground := 0
	for x in range(-100, 101, 4):
		for z in range(-100, 101, 4):
			var top := Vector3(x + 0.3, high + 200, z + 0.2)
			var hit := space().intersect_ray(PhysicsRayQueryParameters3D.create(top, top + Vector3.DOWN * 400.0))
			var stands := it.footing.floor_height_at(top)
			if is_nan(stands): continue
			ground += 1
			# Feet have the ground in squares of ten centimetres, so at a kerb either level is right, and at the edge of a house its roof.
			var beside := [Vector3(0.1, 0, 0), Vector3(-0.1, 0, 0), Vector3(0, 0, 0.1), Vector3(0, 0, -0.1), Vector3.ZERO].map(func(by): return it.footing.floor_height_at(top + by))
			check(hit and beside.any(func(y): return is_nan(y) or absf(hit.position.y - y) < 0.07), "%s: a bullet and feet do not meet the same ground at %d, %d: %s and %.2f" % [folder.get_file(), x, z, hit.get("position"), stands])
			if hit: told[Blow.surface(hit.collider, hit.shape)] = true
	check(ground > 200 and told.has("asphalt") and told.has("concrete"), "%d places of %s" % [ground, told.keys()])
	# Straight into every wall, from both sides.
	var walls := 0
	for i in it.footing._walls.size() / 5:
		var w: Array = it.footing.wall(i)
		var middle: Vector2 = (w[0] + w[1]) * 0.5
		var out: Vector2 = (w[1] - w[0]).orthogonal().normalized() * 0.5
		var up: float = it.footing.base(middle.x, middle.y) + 1.5
		for s in [1.0, -1.0]:
			var a := Vector3(middle.x + out.x * s, up, middle.y + out.y * s)
			var hit := space().intersect_ray(PhysicsRayQueryParameters3D.create(a, Vector3(middle.x - out.x * s, up, middle.y - out.y * s)))
			if hit and Blow.surface(hit.collider, hit.shape) == "brick": walls += 1
	check(walls >= it.footing._walls.size() / 5 * 2 * 0.9, "%d of %d sides of walls stop a bullet" % [walls, it.footing._walls.size() / 5 * 2])
	var one: String = it.shown.keys()[0]
	it._drop(one)
	check(not solid.bodies.has(one), "a section that is gone still stops bullets")
	solid.let_go()
	check(solid.bodies.is_empty(), "let go of, and still solid")
	it.free()
	solid.free()
	await frames(2)
