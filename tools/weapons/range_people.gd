extends RefCounted
# People on the range, to see what a blow does to them. How much somebody bears is decided here, as a game would, and is made up.
const Body := preload("res://addons/anka_world/reacting/body.gd")
const FROM := "res://assets/walkers/rocketbox/"
const HOMES := [[4.5, -9.0, "m01", 0.0], [7.5, -10.5, "f01", 0.0], [5.5, -14.0, "f01", 0.0], [6.3, -17.0, "m01", 1.6], [7.0, -20.0, "f01", 2.2]] # clear of the lines to the steel and to the crates. right, away, who, metres walked to and fro
const DRAMA := 3.0 # a bullet pushes nobody over. Three times as hard as real, so that one sees it from here
const AGAIN := 9.0 # seconds until a dead one stands there again

var all: Array[Body] = []
var counts := {"hit": 0, "fell": 0, "died": 0, "rose": 0}


func build(world: Node) -> void:
	var clips: AnimationLibrary = load(FROM + "clips.res")
	for home in HOMES:
		var who := CharacterBody3D.new()
		var shape := CollisionShape3D.new()
		shape.shape = CapsuleShape3D.new()
		shape.shape.height = 1.75
		shape.shape.radius = 0.24
		shape.position.y = 0.88
		who.add_child(shape)
		var state := GLTFState.new()
		var file := GLTFDocument.new()
		file.append_from_buffer(FileAccess.get_file_as_bytes(FROM + home[2] + ".glb.bin"), "", state)
		who.add_child(file.generate_scene(state))
		who.set_meta("surface", "cloth_body")
		who.position = Vector3(home[0], 0, home[1])
		world.add_child(who)
		var body := Body.new(who, who.find_children("*", "Skeleton3D", true, false)[0], clips)
		body.drama = DRAMA
		who.add_child(body)
		for limb in body.ragdoll.bones.values(): limb.set_meta("surface", "cloth_body")
		body.set_meta("home", home)
		body.set_meta("wounds", 0)
		body.set_meta("dead", 0.0)
		body.fell.connect(func(): counts.fell += 1)
		body.died.connect(func(): counts.died += 1)
		body.stood_up.connect(func(): counts.rose += 1)
		all.append(body)


func tick(dt: float) -> void:
	for body in all:
		var home: Array = body.get_meta("home")
		var want := Vector3.ZERO
		if home[3] > 0.0 and body.state == Body.STANDS:
			var side: float = body.get_meta("side", 1.0)
			if (body.who.position.x - home[0]) * side > home[3]: side = -side
			body.set_meta("side", side)
			want = Vector3(side, 0, clampf((home[1] - body.who.position.z) * 0.5, -0.5, 0.5)) * (0.9 if body.limp else body.walk)
		body.go(want, dt)
		if body.state != Body.DEAD: continue
		body.set_meta("dead", body.get_meta("dead") + dt)
		if body.get_meta("dead") < AGAIN: continue
		body.set_meta("dead", 0.0)
		body.set_meta("wounds", 0)
		body.limp = ""
		body.who.position = Vector3(home[0], 0, home[1])
		body.reset()


var _cut := {} # whom this swing has met: somebody who is struck turns from one body into fifteen limbs


func swing() -> void: _cut.clear()


func cut(on: Object, at: Vector3, way: Vector3, push: float, joules: float, blunt: bool) -> void:
	if not on.has_meta("reacting") or _cut.has(on.get_meta("reacting")): return
	_cut[on.get_meta("reacting")] = true
	struck(on, at, way, push, joules, blunt)


# A bullet or a blade. `push`: newton seconds. `joules` say what it does inside.
func struck(on: Object, at: Vector3, way: Vector3, push: float, joules: float, blunt := false) -> void:
	if not on.has_meta("reacting"): return
	var body: Body = on.get_meta("reacting")
	var part := body.hit(at, way, push)
	if part == "" or body.state == Body.DEAD: return
	counts.hit += 1
	if blunt and joules < 60.0: return
	var trunk := part in ["Hips", "Spine", "Chest", "UpperChest"]
	body.set_meta("wounds", body.get_meta("wounds") + (1 if trunk else 0))
	if part == "Head" and joules > 60.0 or trunk and (joules > 2500.0 or body.get_meta("wounds") > 2):
		body.die()
		return
	if part.contains("Leg") or part.contains("Foot"):
		body.limp = "HurtBadly" if body.limp != "" else "HurtLeg"
		if joules > 1500.0: body.fall()
	elif trunk: body.limp = "HurtStomach"
	else: return
	body.pain(part, 1.0)


# From Blast.reach: everybody once, by the limb that got most.
func blasted(reached: Array) -> void:
	var worst := {}
	for hit in reached:
		if not hit.collider.has_meta("reacting"): continue
		var body: Body = hit.collider.get_meta("reacting")
		if not worst.has(body) or worst[body].share < hit.share: worst[body] = hit
	for body: Body in worst:
		var by: Vector3 = (worst[body].way + Vector3.UP * 0.3).normalized() * worst[body].share * 110.0
		if body.state != Body.DEAD: counts.hit += 1
		if worst[body].share > 0.6: body.die(by, "Hips")
		elif worst[body].share > 0.2: body.fall(by, "UpperChest")
		else: body.hit(body.who.global_position + Vector3.UP * 1.2, by, by.length())
