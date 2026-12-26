extends SceneTree
## A cantilever that holds with two supports, and tips when it loses one.
## godot --headless --script tests/anka_bending.gd
const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
var failures := 0

func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failures += 1

func _initialize() -> void: run.call_deferred()

func plank(size: Vector3, centre: Vector3) -> Dictionary:
	return {"size": size, "place": Transform3D(Basis(), centre)}

func beam(bend: bool, half: float, x: float, yaw := 0.) -> Node:
	var slab := Breakable.new("brick", [
		plank(Vector3(.2,.8,.2), Vector3(-half,.4,0)),
		plank(Vector3(.2,.8,.2), Vector3(half,.4,0)),
		plank(Vector3(2.*half+.2,.2,.2), Vector3(0,.9,0))], 200)
	slab.fixed = func(p): return p.y < .01
	slab.position = Vector3(x,0,0)
	slab.rotation.y = yaw
	slab.bending = bend
	root.add_child(slab)
	# A pair of supports under the load should distribute its weight evenly.
	slab._weigh_all()
	return slab

func run() -> void:
	var samples := [beam(false, 1., 0.), beam(true, 1., 5.), beam(true, 1., 10.),
		beam(true, .13, 15.), beam(true, 1., 20., 1.17)]
	for i in 2: await physics_frame
	for slab in samples: check(slab.standing() == 3, "An intact span failed")
	for i in samples.size():
		var side := -1. if i == 2 else 1.
		samples[i].loosen(func(box): return side * box.get_center().x > .05)
	for i in 2: await physics_frame
	check(samples[0].standing() == 2, "The default changed")
	check(samples[3].standing() == 2, "A short overhang fell")
	for i in [1,2,4]:
		var slab: Node3D = samples[i]
		check(slab.standing() == 1, "The long overhang survived")
		for body in slab.chunks:
			if not body.bits.has(2): continue
			var omega: Vector3 = slab.global_basis.inverse() * body.angular_velocity
			var expected := 1. if i == 2 else -1.
			check(omega.z * expected > .1, "Wrong rotation on %d, got %s" % [i,omega])
			check(body.linear_velocity.y < 0., "The unsupported side rose")
	# Two beams on the same failed pier should give way in succession.
	var pair := Breakable.new("brick", [
		plank(Vector3(.2,.8,1.2), Vector3(-1.,.4,0)),
		plank(Vector3(.2,.8,1.2), Vector3(1.,.4,0)),
		plank(Vector3(2.2,.2,.2), Vector3(0,.9,-.45)),
		plank(Vector3(2.2,.2,.2), Vector3(0,.9,.45))], 201)
	pair.fixed = func(p): return p.y < .01
	pair.position.x = 25.
	pair.bending = true
	root.add_child(pair)
	pair.loosen(func(box): return box.get_center().x > .05)
	await physics_frame
	check(pair.standing() == 2, "Expected only one failed overhang on the first tick")
	await physics_frame
	check(pair.standing() == 1, "The second overhang was never weighed again")
	if not failures: print("ANKA BENDING OK")
	quit(mini(1, failures))
