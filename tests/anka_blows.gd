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
const PEOPLE := "res://assets/walkers/rocketbox/"
const CAR := "res://assets/cars/model_y"
const HALF := Vector2(0.96, 2.4)
const MASS := 1980.0

var failed := 0


# Whoever writes down what it feels.
class Notes:
	var got := []
	var say := {}
	func struck(blow: Dictionary) -> Dictionary:
		got.append(blow)
		return say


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
	await hulls()
	floor_.free()
	for folder in OS.get_cmdline_user_args(): await town(folder)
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
	# A game that counts its own.
	body.bears = null
	give.call("shot", "Head", 3000.0, 3.0)
	check(body.state == Body.STANDS, "without bears.gd nobody dies of anything")
	body.who.queue_free()
	await frames(2)


# Drives on at that speed, sixty times a second. Returns what is left of it and where the car ends.
func drive(from: Vector3, speed: float, n: int, each := Callable(), wait := 0) -> Dictionary:
	var bumps := Bumps.new()
	bumps.space = space()
	var got := []
	bumps.bumped.connect(func(_id, blow, came): got.append([blow, came]))
	var before := Transform3D(Basis(), from)
	var held := 0
	for i in n:
		var now := before.translated(Vector3(0, 0, -speed / 60.0))
		var came := bumps.run("it", before, now, HALF, 1.62, Vector3(0, 0, -speed), MASS)
		speed = came.speed
		if came.held: held += 1
		else: before = now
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
	near(past.speed, 10.0 * (1.0 - 20.0 / 2000.0), 0.01, "what a crate costs")
	check(crate.linear_velocity.z < -5.0 or crate.position.z < 498.0, "and it does not fly")
	crate.queue_free()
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
