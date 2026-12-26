extends SceneTree
## Unsupported masonry sections, timber splinters and staggered floor release.
const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
const Chips := preload("res://addons/anka_world/breaking/chips.gd")
const Chunk := preload("res://addons/anka_world/breaking/chunk.gd")
const Ruins := preload("res://addons/anka_world/streets/ruins.gd")
var failures := 0


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, what: String) -> void:
	if ok: return
	failures += 1
	push_error(what)


func largest(wall: Breakable) -> int:
	var amount := 0
	for one in wall.chunks:
		if not one.held: amount = maxi(one.bits.size(), amount)
	return amount


func facade(fine: bool) -> void:
	var holes := []
	for x in [-2.2, 0., 2.2]:
		holes.append(Rect2(x - .65, 3.85, 1.3, 1.45))
		holes.append(Rect2(x - .65, .65, 1.3, 1.7))
	var wall := Breakable.new("brick", Breakable.blocks(Vector3(7., 6., .24), Vector2(.53, .3), holes), 7)
	wall.bending = true
	wall.fragmentation = fine
	wall.threaded = false
	wall.most = 8
	wall.fixed = func(p): return p.y < .01
	root.add_child(wall)
	await physics_frame
	var kg: float = wall.chunks[0].mass
	var intact := wall.standing()
	var start := Time.get_ticks_usec()
	wall.blast(Vector3(-1., .9, 1.5), 10., 1250000.)
	var micros := Time.get_ticks_usec() - start
	check(Chips.active == int(fine), "Only detailed breakage should spray chips")
	await physics_frame
	var initial := wall.standing()
	check(initial < intact and initial > intact * .8, "A local strike must leave the upper storey")
	# No ground. Separate seams should propagate before any landing.
	var peak := 0
	for i in 90:
		await physics_frame
		peak = maxi(peak, largest(wall))
	var final := largest(wall)
	var total := 0.
	for one in wall.chunks: total += one.mass
	check(wall.standing() < initial / 2 and wall.standing() > 0, "Failure should propagate beyond the blast")
	check(absf(total / kg - 1.) < .001, "Mass changed when joints failed")
	check(peak >= 100 and (final < 25 if fine else final >= 100), "Unexpected size of a released section")
	check(Chunk.loose.size() <= Chunk.most and Chips.active == 0, "Debris budget or lifetime")
	print("Masonry detailed=", fine, " blast call us ", micros, " standing ", wall.standing(),
		" largest section ", peak, " -> ", final)
	wall.queue_free()
	await physics_frame


func timber(fine: bool) -> int:
	var box := Breakable.new("wood", Breakable.crate(Vector3(1.2, .95, 1.)), 11)
	box.lies = true
	box.fragmentation = fine
	box.threaded = false
	root.add_child(box)
	await physics_frame
	var p := box.global_position + Vector3(0., .06, .5)
	check(not box.strike(p, Vector3.FORWARD, .05), "Small knock split a crate")
	check(Chips.active == 0, "Small knock emitted splinters")
	check(box.strike(p, Vector3.FORWARD, 12500., .15), "A hard hit failed to release timber")
	check(Chips.active == int(fine), "A wood hit should emit one optional chip burst")
	await physics_frame
	var pieces := 0
	for one in box.chunks:
		for i in one.bits:
			if box.bits[i].loose: pieces += 1
	box.queue_free()
	await physics_frame
	check(Chips.active == 0, "A deleted crate retained active particles")
	return pieces


func floors() -> void:
	var ruins := Ruins.new()
	root.add_child(ruins)
	var house := {"middle": Vector3.ZERO, "foot": 0., "high": 3., "top": 6., "pieces": []}
	for y in [1., 5.9]:
		ruins._slab(Transform3D(Basis.IDENTITY, Vector3.UP * y), Vector3(2., .2, 2.), "inside", house, 6)
	check(house.pieces.size() == 12, "A floor lost parts")
	check(not house.pieces.front().freeze and house.pieces.back().freeze, "Both floors began moving together")
	for i in 14: await physics_frame
	check(not house.pieces.back().freeze and house.pieces.back().position.y < 5.9, "Upper floor never fell")
	ruins.queue_free()
	await physics_frame


# No strike() call. Only a Jolt contact between two moving bodies.
func ram(speed: float) -> void:
	var box := Breakable.new("wood", Breakable.crate(Vector3.ONE), 42)
	box.lies = true
	box.fragmentation = true
	box.threaded = false
	box.most = 6
	root.add_child(box)
	var weight := RigidBody3D.new()
	var collider := CollisionShape3D.new()
	collider.shape = BoxShape3D.new()
	collider.shape.size = Vector3.ONE * .85
	weight.add_child(collider)
	weight.mass = 600.
	weight.position.z = 1.15
	weight.linear_velocity = Vector3.FORWARD * speed
	root.add_child(weight)
	for i in 22: await physics_frame
	check((box.chunks.size() > 1) == (speed > 8.), "Crate response to an oncoming body at %s" % speed)
	box.queue_free()
	weight.queue_free()
	await physics_frame


func run() -> void:
	seed(82)
	await facade(false)
	await facade(true)
	var coarse := await timber(false)
	var fine := await timber(true)
	check(fine > coarse, "Expected more real splinters after a detailed wood hit")
	print("Crate fragment counts ", coarse, " -> ", fine)
	await floors()
	await ram(1.5)
	await ram(15.)
	if failures == 0: print("ANKA FRAGMENTS OK")
	quit(mini(failures, 1))
