extends SceneTree
# Hands on weapons, headless. On two unlike invented ones: a small pistol for two hands, and a long rifle with a bolt that lies askew far from the middle of
# the world. Then guns that are loaded in every other way, two upright handles, a bow on a stock with a lever and a windlass, blades and clubs of every set, a gun with nothing for the left hand, one that is freed while it is held, one that is out of reach.
#
#   godot --headless --path . --script tests/anka_hands.gd
#   godot --headless --path . --script tests/anka_hands.gd -- MODELS [id ...]      also every built weapon of the roster, as a table
const Hands := preload("res://addons/anka_world/weapons/hands.gd")
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Aim := preload("res://addons/anka_world/weapons/aim.gd")
const SHEETS := "res://addons/anka_world/weapons/sheets/"
const TIP := 0.004 # metres: how far from the surface the tip of a finger that holds may be,
const INSIDE := 0.02 # and what share of the skin may lie more than 3 mm in the thing: flesh that gives way at an edge
const TURNS := 38.0 # degrees that a hand turns at most in a sixtieth of a second. ESTIMATE: a wrist does some 2000 degrees a second at its fastest
const FAST := 7.0 # m/s. No hand goes faster than that. ESTIMATE: a jab goes 6 to 9
var failed := false
var hands: Hands
var errors := Errors.new()


# What the engine itself complains about: a test that only looks at results would not see it.
class Errors extends Logger:
	var count := 0
	func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String, _editor: bool, _type: int, _traces: Array[ScriptBacktrace]) -> void: count += 1




func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	OS.add_logger(errors)
	agree()
	hands = Hands.new()
	root.add_child(hands)
	for person in DirAccess.get_directories_at("res://assets/hands"):
		if not hands.wear("res://assets/hands/" + person): check(false, "Cannot wear " + person)
		bones(person)
	hands.wear("res://assets/hands/field")
	var pistol := small()
	var rifle := long()
	for row in [[pistol[0], pistol[1], Transform3D.IDENTITY], [rifle[0], rifle[1], Transform3D(Basis.from_euler(Vector3(0.5, 2.1, 0)), Vector3(3000, 150, -800))]]:
		lies(row[0], row[1])
		trigger(row[0], row[1])
		rates(row[0], row[1], row[2])
		broken(row[0], row[1], row[2])
	bolt(rifle[0], rifle[1])
	change(pistol[0], pistol[1], rifle[0], rifle[1])
	away(rifle[0], rifle[1])
	handles()
	winding()
	loading()
	lifted(pistol[0], pistol[1], rifle[0], rifle[1])
	worn()
	missing()
	alone()
	blade()
	every_set()
	freed()
	thrown()
	var args := OS.get_cmdline_user_args()
	if args.size(): roster(args[0], args.slice(1))
	hands.free()
	for model in [pistol[0], rifle[0]]: model.free()
	if not failed: print("ANKA HANDS OK")
	quit(int(failed))


# --- invented weapons

func part(model: Node3D, name: String, mesh: Mesh, at: Transform3D, about := Vector3.ZERO) -> void:
	var tool := SurfaceTool.new()
	tool.append_from(mesh, 0, Transform3D(Basis.IDENTITY, -about) * at)
	var node := model.find_child(name, true, false) as MeshInstance3D
	if node: tool.append_from(node.mesh, 0, Transform3D.IDENTITY)
	else:
		node = MeshInstance3D.new()
		node.name = name
		node.position = about
		model.add_child(node)
		node.owner = model
	node.mesh = tool.commit()


func spot(model: Node3D, name: String, at: Vector3) -> void:
	var node := Node3D.new()
	node.name = name
	node.position = at
	model.add_child(node)
	node.owner = model


func box(x: float, y: float, z: float) -> BoxMesh:
	var mesh := BoxMesh.new()
	mesh.size = Vector3(x, y, z)
	return mesh


func bar(radius: float, length: float) -> CylinderMesh:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	mesh.radial_segments = 24
	return mesh


const LYING := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN) # a cylinder along the barrel


func small() -> Array:
	var gun := Node3D.new()
	var lean := Basis(Vector3.RIGHT, deg_to_rad(-16))
	part(gun, "Body", box(0.026, 0.02, 0.16), Transform3D(Basis.IDENTITY, Vector3(0, -0.018, -0.01)))
	part(gun, "Body", bar(0.5, 0.095), Transform3D(lean * Basis.from_scale(Vector3(0.034, 1, 0.052)), Vector3(0, -0.068, 0.05)))
	part(gun, "Slide", box(0.026, 0.03, 0.18), Transform3D(Basis.IDENTITY, Vector3(0, 0.007, -0.01)))
	part(gun, "Trigger", box(0.007, 0.025, 0.006), Transform3D(Basis.IDENTITY, Vector3(0, -0.041, -0.004)), Vector3(0, -0.03, -0.004))
	part(gun, "Magazine", box(0.02, 0.09, 0.03), Transform3D(lean, Vector3(0, -0.074, 0.052)), Vector3(0, -0.07, 0.05))
	for row in [["Grip", Vector3(0, -0.068, 0.05)], ["Fore", Vector3(0, -0.068, 0.028)], ["Eye", Vector3(0, 0.026, 0.35)], ["Muzzle", Vector3(0, 0.005, -0.1)], ["Ejection", Vector3(0.013, 0.01, 0)]]:
		spot(gun, row[0], row[1])
	root.add_child(gun)
	return [gun, {"load": {"mass": 0.008, "speed": 360.0, "powder": 0.0004}, "feed": {"rounds": 12, "bolt_time": 0.1, "reload_time": 1.7, "self_loading": true},
			"body": {"mass": 0.8, "length": 0.19, "sight": 0.026}, "hold": {"shoulder": 34.0, "aim": 13.0, "lever": 0.02},
			"moves": {"pull": 14.0, "parts": {"Magazine": [{"on": "reload", "move": [0, -0.2, 0.05], "out": [0.08, 0.36], "back": [0.6, 0.86]}],
			"Slide": [{"on": "bolt", "move": [0, 0, 0.04], "out": [0, 0.35], "back": [0.45, 1]}]}}}]


func long() -> Array:
	var gun := Node3D.new()
	part(gun, "Body", bar(0.024, 0.5), Transform3D(LYING, Vector3(0, -0.02, -0.33)))
	part(gun, "Body", box(0.04, 0.05, 0.24), Transform3D(Basis.IDENTITY, Vector3(0, -0.012, 0.0)))
	part(gun, "Body", bar(0.5, 0.1), Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-20)) * Basis.from_scale(Vector3(0.034, 1, 0.048)), Vector3(0, -0.085, 0.07)))
	part(gun, "Body", box(0.035, 0.06, 0.24), Transform3D(Basis.IDENTITY, Vector3(0, -0.005, 0.24)))
	part(gun, "Trigger", box(0.007, 0.028, 0.006), Transform3D(Basis.IDENTITY, Vector3(0, -0.052, 0.004)), Vector3(0, -0.038, 0.004))
	part(gun, "Bolt", bar(0.008, 0.16), Transform3D(LYING, Vector3(0, 0.01, -0.02)), Vector3(0, 0.01, 0))
	part(gun, "Bolt", box(0.045, 0.008, 0.008), Transform3D(Basis.IDENTITY, Vector3(0.032, 0.006, 0.03)), Vector3(0, 0.01, 0))
	part(gun, "Bolt", box(0.017, 0.017, 0.017), Transform3D(Basis.IDENTITY, Vector3(0.058, 0.004, 0.03)), Vector3(0, 0.01, 0))
	part(gun, "Magazine", box(0.022, 0.15, 0.06), Transform3D(Basis.IDENTITY, Vector3(0, -0.1, -0.1)), Vector3(0, -0.04, -0.1))
	for row in [["Grip", Vector3(0, -0.085, 0.075)], ["Fore", Vector3(0, -0.044, -0.29)], ["Shoulder", Vector3(0, -0.04, 0.35)], ["Eye", Vector3(0, 0.05, 0.12)], ["Muzzle", Vector3(0, 0, -0.58)],
			["Ejection", Vector3(0.02, 0.01, -0.05)]]:
		spot(gun, row[0], row[1])
	root.add_child(gun)
	return [gun, {"load": {"mass": 0.0142, "speed": 860.0, "powder": 0.0045}, "feed": {"rounds": 5, "bolt_time": 1.1, "reload_time": 2.6, "throw": 0.4},
			"body": {"mass": 6.0, "length": 1.0, "sight": 0.05}, "hold": {"shoulder": 30.0, "aim": 14.0, "lever": 0.03}, "moves": {"lift": 60.0, "draw": 0.09, "drop": 0.2, "pull": 12.0}}]


# --- what is measured

func points(side: int) -> Array:
	var out := []
	for i in 20: out.append(hands.rig.get_bone_global_pose(side * 20 + i))
	return out


# The distance of each finger's tip from the thing, and how deep the skin of the whole hand lies in it, 1 cm at most, both in metres: [tips, deepest, share of the skin deeper than 3 mm, where].
func measured(thing: Hands.Thing, hold: Hands.Hold, bend: PackedFloat32Array) -> Array:
	var solid := thing.solid
	var tips := []
	for f in 5: tips.append(hands._gap(solid, hold.side, f, hold.at, bend, 0.03))
	var axes := []
	for f in 5:
		var place := hold.at
		for j in 3:
			place *= hands._turned(hold.side, f, j, bend)
			axes.append(place)
	var worst := 0.0
	var where := Vector3.ZERO # in the hand's own space
	var many := 0
	var count := 0
	var faces := hands.skin(hold.side, hold.at, bend)
	for i in range(0, faces.size(), 3):
		var p := (faces[i] + faces[i + 1] + faces[i + 2]) / 3.0
		# From a centimetre under it out to the skin, and in a finger from its bone. What the way meets, lies inside.
		var from := p + (faces[i + 1] - faces[i]).cross(faces[i + 2] - faces[i]).normalized() * 0.01
		var near := 0.011
		for k in 15:
			var q: Vector3 = axes[k].affine_inverse() * p
			var long: float = 0.022 if k % 3 == 2 else hands._rest[hold.side][5 + k + 1].origin.length()
			var on: Vector3 = axes[k] * Vector3(0, clampf(q.y, 0.0, long), 0)
			if on.distance_to(p) < near:
				near = on.distance_to(p)
				from = on
		var far := hands._meets(solid, from, p)
		var deep := from.distance_to(p) - far
		count += 1
		if deep > worst:
			worst = deep
			where = hold.at.affine_inverse() * p
		if deep > 0.003: many += 1
	return [tips, worst, float(many) / count, where]


func bones(person: String) -> void:
	check(hands.rig.get_bone_count() == 40, person + ": not two arms of twenty bones")
	for side in 2:
		for f in range(1, 5):
			# Closing brings the tip to the side of the palm, on both hands.
			var bend := PackedFloat32Array()
			bend.resize(20)
			bend[f * 4 + 1] = 60.0
			bend[f * 4 + 2] = 60.0
			var place := Transform3D.IDENTITY
			for j in 3: place *= hands._turned(side, f, j, bend)
			check((place * Vector3(0, 0.02, 0)).z > 0.03, "%s: finger %d of hand %d does not close to the palm" % [person, f, side])


func lies(model: Node3D, sheet: Dictionary) -> void:
	var thing := hands.learn(model, sheet)
	for side in 2:
		var hold: Hands.Hold = thing.holds[side].rest
		var solid := thing.solid
		if side == 1 and thing.kind == "pistol": thing.solid = Hands._solid(thing.faces + hands.skin(0, thing.holds[0].rest.at, thing.holds[0].rest.bend)) # it lies on the other hand
		var m := measured(thing, hold, hold.bend)
		thing.solid = solid
		var holding := 0
		for f in range(0, 5): holding += int(m[0][f] < TIP)
		print("%s hand %d: tips %s mm off, deepest %.1f mm at %s, %.2f%% of the skin deeper than 3 mm" % [thing.kind, side, m[0].map(func(x): return snappedf(x * 1000, 0.1)), m[1] * 1000, m[3].snappedf(0.001), m[2] * 100])
		check(holding >= 4, "%s: only %d fingers of hand %d touch" % [thing.kind, holding, side])
		check(m[2] < INSIDE, "%s: %.1f%% of hand %d lie in it" % [thing.kind, m[2] * 100, side])
	hands.take(model)
	for place in thing.places:
		settle(model, place, null)
		arms(thing.kind)


func settle(model: Node3D, place: Transform3D, action: RefCounted, head := Transform3D.IDENTITY) -> void:
	for i in 60:
		model.global_transform = head * place
		hands.tick(1.0 / 60.0, head, action)


# Elbows hang and bend the way elbows do, arms keep their length, and nothing is broken.
func arms(label: String) -> void:
	for side in 2:
		var b := points(side)
		for t in b: check(t.is_finite(), label + ": a bone is nowhere")
		if hands._away[side] >= 1.0: continue
		var line: Vector3 = b[0].origin.lerp(b[4].origin, 0.5)
		check(b[1].origin.y < line.y, "%s: elbow %d is above the arm" % [label, side])
		check(absf(b[0].origin.distance_to(b[1].origin) - hands._upper) < 1e-4 and absf(b[1].origin.distance_to(b[4].origin) - hands._lower) < 1e-3, "%s: arm %d is stretched" % [label, side])
		# The inside of the elbow is where the forearm folds to.
		check(b[0].basis.z.dot(b[4].origin - b[1].origin) > 0.0, "%s: elbow %d bends backwards" % [label, side])
		var w := hands.bent(side)
		check(absf(w.x) < 80.0 and absf(w.y) < 60.0, "%s: wrist %d is broken, %s degrees" % [label, side, w])


func trigger(model: Node3D, sheet: Dictionary) -> void:
	var thing := hands.learn(model, sheet)
	var hold: Hands.Hold = thing.holds[0].rest
	var node := model.find_child("Trigger", true, false) as MeshInstance3D
	var rest := node.transform
	# From the skin of the finger's last two bones to the trigger, a box.
	var root_ := func(bend: PackedFloat32Array) -> float: return to_trigger(node, model, hold, bend)
	var moves := Moves.new(model, sheet.moves)
	check(root_.call(hold.bend) > 0.008, thing.kind + ": the finger rests on the trigger")
	var on: float = root_.call(hold.on)
	moves.pose("", 0.0, 0.4, true)
	var back: float = root_.call(hold.pulled)
	node.transform = rest
	print("%s trigger finger: %.1f mm off it, %.1f mm when it is back" % [thing.kind, on * 1000, back * 1000])
	check(on < TIP, "%s: the finger is %.1f mm from the trigger" % [thing.kind, on * 1000])
	check(back < TIP, "%s: the finger does not go back with the trigger, %.1f mm" % [thing.kind, back * 1000])


# From the skin of the finger's last two bones to the box round the trigger.
func to_trigger(node: MeshInstance3D, model: Node3D, hold: Hands.Hold, bend: PackedFloat32Array) -> float:
	var near := INF
	var into := Hands._within(node, model).affine_inverse()
	var box_ := node.get_aabb()
	var faces := hands.skin(hold.side, hold.at, bend)
	for i in faces.size():
		var c: int = hands._corners[hold.side][i] * 4
		if hands._joints[c] % 20 not in [9, 10]: continue
		var p := into * faces[i]
		near = minf(near, p.distance_to(p.clamp(box_.position, box_.end)))
	return near


# A reload from the start, seen at every twelfth of a second, and given up at the second `stop`. Returns where both hands and their finger tips are then.
func reload(model: Node3D, sheet: Dictionary, head: Transform3D, fps: float, quick := [], stop := INF) -> Array:
	hands.take(model, sheet)
	var action := Action.new(sheet)
	var moves := Moves.new(model, sheet.moves)
	var place: Transform3D = hands.thing.places[0]
	action.magazine = 1
	moves.follow(action)
	settle(model, place, action, head)
	action.reload(90)
	var out := []
	var last := [points(0)[4].origin, points(1)[4].origin]
	var steps := int(ceil((sheet.feed.reload_time + 0.5) * fps))
	for i in steps:
		if i == roundi(stop * fps): action.restore(action.saved())
		action.tick(1.0 / fps)
		moves.follow(action)
		model.global_transform = head * place
		hands.tick(1.0 / fps, head, action)
		for side in 2:
			var now: Vector3 = points(side)[4].origin
			if hands._away[side] < 1.0: quick.append(now.distance_to(last[side]) * fps)
			last[side] = now
		if (i + 1) % int(fps / 12.0) == 0: out.append([points(0)[4], points(1)[4], points(0)[10], points(1)[10]])
	arms("after a reload")
	return out


func rates(model: Node3D, sheet: Dictionary, head: Transform3D) -> void:
	var quick := []
	var slow := reload(model, sheet, head, 24.0)
	var usual := reload(model, sheet, head, 60.0)
	var fine := reload(model, sheet, head, 144.0, quick)
	var worst := 0.0
	for i in slow.size():
		for k in 4:
			for other in [usual, fine]: worst = maxf(worst, slow[i][k].origin.distance_to(other[i][k].origin))
	var top: float = quick.max()
	# The way back from a broken reload takes as long in few frames as in many.
	var few := reload(model, sheet, head, 24.0, [], 0.5)
	var many := reload(model, sheet, head, 144.0, quick, 0.5)
	for i in few.size():
		for k in 4: worst = maxf(worst, few[i][k].origin.distance_to(many[i][k].origin))
	print("%s reload: at most %.2f mm apart at 24, 60 and 144 frames a second, a hand goes %.1f m/s at most" % [hands.thing.kind, worst * 1000, top])
	check(worst < 0.002, "The frame rate moves the hands by %.1f mm" % (worst * 1000))
	check(top < FAST, "A hand jumps: %.1f m/s" % top)
	# The left hand has been at the magazine, and is back.
	var hold: Hands.Hold = hands.thing.holds[1].rest
	check(slow[int(12 * sheet.feed.reload_time * 0.3)][1].origin.distance_to(slow[-1][1].origin) > 0.08, "The left hand stays where it is in a reload")
	check((hands.thing.places[0] * hold.at).origin.distance_to(slow[-1][1].origin) < 0.001, "The left hand does not come back after a reload")
	# All of it in one long frame.
	hands.take(model, sheet)
	var action := Action.new(sheet)
	action.magazine = 1
	settle(model, hands.thing.places[0], action, head)
	action.reload(90)
	action.tick(sheet.feed.reload_time + 1.0)
	hands.tick(sheet.feed.reload_time + 1.0, head, action)
	for i in 30: hands.tick(1.0 / 60.0, head, action)
	check(points(1)[4].origin.distance_to(slow[-1][1].origin) < 0.001, "The left hand is elsewhere after a long frame")


# A reload that is given up at any moment: the hands leave from where they are.
func broken(model: Node3D, sheet: Dictionary, head: Transform3D) -> void:
	for share in [0.05, 0.2, 0.5, 0.8]:
		hands.take(model, sheet)
		var action := Action.new(sheet)
		var moves := Moves.new(model, sheet.moves)
		var part_ := model.find_child("Magazine", true, false) as Node3D
		action.magazine = 1
		moves.follow(action)
		var home := part_.transform
		var place: Transform3D = hands.thing.places[0]
		settle(model, place, action, head)
		action.reload(90)
		var last := points(1)[4].origin as Vector3
		for i in 330:
			if i == int(share * sheet.feed.reload_time * 100.0): action.restore(action.saved())
			action.tick(0.01)
			moves.follow(action)
			model.global_transform = head * place
			hands.tick(0.01, head, action)
			var now := points(1)[4].origin as Vector3
			check(now.distance_to(last) < FAST * 0.01, "The hand jumps %.0f mm when a reload is broken off at %.2f" % [now.distance_to(last) * 1000, share])
			last = now
		check(last.distance_to((place * hands.thing.holds[1].rest.at).origin) < 0.001, "The hand does not come back after a broken reload")
		check(part_.transform.is_equal_approx(home), "The magazine is left somewhere")


# The right hand is at the knob while the bolt moves.
func bolt(model: Node3D, sheet: Dictionary) -> void:
	hands.take(model, sheet)
	var thing := hands.thing
	var action := Action.new(sheet)
	var moves := Moves.new(model, sheet.moves)
	moves.follow(action)
	settle(model, thing.places[0], action)
	action.trigger()
	var node := model.find_child("Bolt", true, false) as MeshInstance3D
	var knob := node.transform.affine_inverse() * hands._far(thing, node)
	for i in 20: # the finger lets go, and the hand is already on its way
		action.tick(0.01)
		hands.tick(0.01, Transform3D.IDENTITY, action)
	action.work()
	var worst := 0.0
	var way := 0.0
	var first := node.transform * knob
	while action.doing == "bolt":
		action.tick(0.01)
		moves.follow(action)
		hands.tick(0.01, Transform3D.IDENTITY, action)
		if action.phase() < 0.1 or action.phase() > 0.9: continue
		var at := thing.places[0] * (node.transform * knob) as Vector3
		way = maxf(way, first.distance_to(node.transform * knob))
		var near := INF
		for i in range(5, 20): near = minf(near, points(0)[i].origin.distance_to(at))
		worst = maxf(worst, near)
	print("bolt: %.0f mm from the nearest joint of the hand to the middle of the knob at most, over %.0f mm" % [worst * 1000, way * 1000])
	check(way > 0.08, "The bolt was not worked")
	check(worst < 0.03, "The bolt moves without the hand: %.0f mm" % (worst * 1000))


# Another weapon in the middle of a reload.
func change(a: Node3D, a_sheet: Dictionary, b: Node3D, b_sheet: Dictionary) -> void:
	hands.learn(b, b_sheet)
	hands.take(a, a_sheet)
	var action := Action.new(a_sheet)
	action.magazine = 1
	settle(a, hands.thing.places[0], action)
	action.reload(90)
	for i in 78:
		action.tick(0.01)
		hands.tick(0.01, Transform3D.IDENTITY, action)
	# The magazine is on its way to the pocket. Whoever moves no parts for a while finds it in the same place, and gets it back.
	var magazine := a.find_child("Magazine", true, false) as Node3D
	var moves := Moves.new(a, a_sheet.moves)
	moves.follow(action)
	var out := magazine.transform
	hands.tick(0.0, Transform3D.IDENTITY, action)
	var down := magazine.transform
	hands.tick(0.0, Transform3D.IDENTITY, action)
	check(down.origin.distance_to(out.origin) > 0.05 and magazine.transform.is_equal_approx(down), "The magazine drifts away")
	var last := points(1)[4].origin as Vector3
	hands.take(b)
	check(magazine.transform.is_equal_approx(out), "The magazine is left in the pocket")
	moves.follow(Action.new(a_sheet))
	action = Action.new(b_sheet)
	b.global_transform = hands.thing.places[0]
	for i in 60:
		hands.tick(0.01, Transform3D.IDENTITY, action)
		var now := points(1)[4].origin as Vector3
		check(now.distance_to(last) < FAST * 0.02, "The hand jumps %.0f mm from one weapon to the other" % (now.distance_to(last) * 1000))
		last = now
	check(last.distance_to((hands.thing.places[0] * hands.thing.holds[1].rest.at).origin) < 0.001, "The hand is not on the other weapon")


# Too far away: the arms go out of sight and are not stretched.
func away(model: Node3D, sheet: Dictionary) -> void:
	hands.take(model, sheet)
	settle(model, hands.thing.places[0], null)
	for i in 100:
		model.global_transform = hands.thing.places[0].translated(Vector3(0, 0, -0.012 * i))
		hands.tick(1.0 / 60.0, Transform3D.IDENTITY)
		for side in 2:
			var b := points(side)
			if hands._away[side] < 1.0: check(b[1].origin.distance_to(b[4].origin) < hands._lower + 1e-3, "An arm is stretched to reach")
	check(hands._away == [1.0, 1.0], "The arms do not let go of what is out of reach")
	settle(model, hands.thing.places[0], null)
	check(hands._away == [0.0, 0.0], "The arms do not come back")
	hands.take(null)
	for i in 60: hands.tick(1.0 / 60.0, Transform3D.IDENTITY)
	check(not hands.visible, "Empty hands are seen")


# Two upright handles beside each other at the back: one for each hand, held as the other one is.
func handles() -> void:
	var gun := Node3D.new()
	part(gun, "Body", bar(0.05, 0.5), Transform3D(LYING, Vector3(0, -0.04, -0.35)))
	part(gun, "Body", box(0.2, 0.012, 0.05), Transform3D(Basis.IDENTITY, Vector3(0, -0.01, 0)))
	part(gun, "Body", box(0.03, 0.012, 0.12), Transform3D(Basis.IDENTITY, Vector3(0, -0.01, -0.07)))
	for x in [-0.08, 0.08]: part(gun, "Body", bar(0.016, 0.12), Transform3D(Basis.IDENTITY, Vector3(x, 0.056, 0)))
	part(gun, "Trigger", box(0.006, 0.02, 0.006), Transform3D(Basis.IDENTITY, Vector3(0.08, 0.09, -0.019)), Vector3(0.08, 0.1, -0.018))
	for row in [["Grip", Vector3(0.08, 0.05, 0)], ["Fore", Vector3(-0.08, 0.05, 0)], ["Eye", Vector3(0, 0.3, 0.4)], ["Muzzle", Vector3(0, -0.04, -0.6)]]: spot(gun, row[0], row[1])
	root.add_child(gun)
	var sheet := {"load": {"mass": 0.0142, "speed": 860.0, "powder": 0.0045}, "feed": {"rounds": 100, "bolt_time": 0.1, "reload_time": 3.0, "self_loading": true},
			"body": {"mass": 20.0, "length": 0.8, "sight": 0.3}, "hold": {"shoulder": 20.0, "aim": 10.0, "lever": 0.03, "hip": [0.09, -0.3, -0.42]}, "moves": {"pull": 10.0}}
	var thing := hands.learn(gun, sheet)
	check(thing.kind == "handles", "Two handles are taken for " + thing.kind)
	for side in 2:
		var hold: Hands.Hold = thing.holds[side].rest
		var m := measured(thing, hold, hold.bend)
		print("handles, hand %d: tips %s mm off, deepest %.1f mm" % [side, m[0].map(func(x): return snappedf(x * 1000, 0.1)), m[1] * 1000])
		for f in range(1, 5): check(m[0][f] < TIP, "handles, hand %d: finger %d is %.1f mm off" % [side, f, m[0][f] * 1000])
		check(m[2] < INSIDE, "handles, hand %d lies in it" % side)
		var middle := hold.at * Vector3(0, 0.07, 0.02) # of the palm
		check(signf(middle.x) == (1.0 if side == 0 else -1.0) and absf(middle.x) > 0.06, "Hand %d is on the other one's handle" % side)
		check((hold.at.basis * Vector3.UP).z < 0.3, "handles, hand %d points at the player" % side)
	hands.take(gun, sheet)
	settle(gun, thing.places[0], null)
	check(points(0)[1].origin.x > 0.0 and points(1)[1].origin.x < 0.0, "Arms cross over the handles")
	check(hands._away == [0.0, 0.0], "A hand does not reach its handle")
	hands.take(null)
	gun.free()


# A bow on a stock: all fingers squeeze a long lever. To wind it a windlass comes in the hand, is taken off again, and the bolt is held until it lies there.
func winding() -> void:
	var gun := Node3D.new()
	part(gun, "Body", box(0.034, 0.05, 0.85), Transform3D(Basis.IDENTITY, Vector3(0, -0.03, -0.06)))
	part(gun, "Trigger", bar(0.005, 0.16), Transform3D(LYING, Vector3(0, -0.075, 0.03)), Vector3(0, -0.06, -0.045))
	part(gun, "Crank", box(0.2, 0.012, 0.012), Transform3D(Basis.IDENTITY, Vector3(0, 0, 0)), Vector3(0, -0.03, 0.4))
	part(gun, "Crank", box(0.012, 0.012, 0.13), Transform3D(Basis.IDENTITY, Vector3(0.1, -0.03, 0.46)), Vector3(0, -0.03, 0.4))
	part(gun, "Crank", bar(0.009, 0.06), Transform3D(Basis(Vector3.BACK, PI / 2), Vector3(0.14, -0.03, 0.52)), Vector3(0, -0.03, 0.4))
	part(gun, "Windlass", box(0.05, 0.06, 0.06), Transform3D(Basis.IDENTITY, Vector3(0, -0.03, 0.38)), Vector3(0, -0.03, 0.4))
	part(gun, "Ropes", box(0.08, 0.005, 0.5), Transform3D(Basis.IDENTITY, Vector3(0, -0.02, 0.13)), Vector3(0, -0.03, 0.4))
	part(gun, "Round", bar(0.006, 0.36), Transform3D(LYING, Vector3(0, 0.004, -0.33)), Vector3(0, 0, -0.33))
	for row in [["Grip", Vector3(0, -0.03, 0.1)], ["Fore", Vector3(0, -0.055, -0.14)], ["Shoulder", Vector3(0, -0.03, 0.37)], ["Eye", Vector3(0, 0.055, 0.3)], ["Muzzle", Vector3(0, 0, -0.5)]]: spot(gun, row[0], row[1])
	root.add_child(gun)
	var sheet := {"load": {"mass": 0.07, "speed": 50.0}, "feed": {"rounds": 1, "bolt_time": 0.1, "reload_time": 5.0}, "body": {"mass": 4.0, "length": 1.0, "sight": 0.055}, "hold": {"shoulder": 30.0, "aim": 14.0, "lever": 0.03},
			"moves": {"pull": 3.0, "parts": {"Crank": [{"on": "reload", "turn": [-1440, 0, 0], "out": [0.19, 0.55]}], "Round": [{"on": "empty", "hide": true, "move": [0, 0.07, 0.03], "out": [0, 0.02], "back": [0.75, 0.9]}]}}}
	var node := func(name: String) -> Node3D: return gun.find_child(name, true, false)
	var lies_: Transform3D = node.call("Windlass").transform
	var seen := []
	for fps in [24.0, 60.0, 144.0]:
		hands.take(gun, sheet)
		var hold: Hands.Hold = hands.thing.holds[0].rest
		if fps == 24.0:
			for f in range(1, 5):
				var let := hands._gap(Hands._solid(Hands._trigger_faces(hands.thing, false)), 0, f, hold.at, hold.bend, 0.03)
				var back := hands._gap(Hands._solid(Hands._trigger_faces(hands.thing, true)), 0, f, hold.at, hold.pulled, 0.03)
				print("lever, finger %d: %.1f mm off, %.1f mm when it is squeezed" % [f, let * 1000, back * 1000])
				check(let < TIP and back < TIP, "Finger %d does not squeeze the lever: %.1f, %.1f mm" % [f, let * 1000, back * 1000])
		var action := Action.new(sheet)
		var moves := Moves.new(gun, sheet.moves)
		var place: Transform3D = hands.thing.places[0]
		action.magazine = 0
		action.chamber = 0
		moves.follow(action)
		settle(gun, place, action)
		check(not node.call("Windlass").visible and not node.call("Crank").visible and not node.call("Ropes").visible, "The windlass is on while one shoots")
		action.reload(9)
		var shown := 0.0
		for i in int(5.4 * fps):
			action.tick(1.0 / fps)
			moves.follow(action)
			gun.global_transform = place
			hands.tick(1.0 / fps, Transform3D.IDENTITY, action)
			check(hands._away == [0.0, 0.0], "A hand lets go at %.2f of winding" % hands._phase)
			shown += float(node.call("Windlass").visible) / fps
			if hands._doing != "reload": continue
			if hands._phase > 0.76 and hands._phase < 0.89: check(node.call("Round").visible and points(1)[7].origin.distance_to(node.call("Round").global_position) < 0.12, "The bolt hangs in the air at %.2f" % hands._phase)
			if hands._phase > 0.2 and hands._phase < 0.55:
				check(node.call("Windlass").transform.is_equal_approx(lies_) and node.call("Windlass").visible and node.call("Ropes").visible, "The windlass is not on while it is turned")
				check(points(0)[7].origin.distance_to(node.call("Crank").global_transform * Vector3(0.14, 0, 0.12)) < 0.1, "The hand is not at the crank")
		check(not node.call("Windlass").visible, "The windlass stays on")
		seen.append(shown)
	print("windlass seen for %s s at 24, 60 and 144 frames a second" % [seen])
	check(absf(seen[0] - seen[2]) < 0.09, "Not as long at every frame rate")
	hands.take(null)
	for name in ["Windlass", "Crank", "Ropes"]: check(node.call(name).visible and (name == "Crank" or node.call(name).transform.is_equal_approx(lies_)), name + " is not left as it was found")
	gun.free()


# Nothing for the left hand, and no trigger.
func alone() -> void:
	var gun := Node3D.new()
	part(gun, "Body", bar(0.02, 0.12), Transform3D(Basis.IDENTITY, Vector3(0, -0.06, 0.05)))
	part(gun, "Body", box(0.05, 0.05, 0.2), Transform3D(Basis.IDENTITY, Vector3(0, 0.02, 0)))
	spot(gun, "Grip", Vector3(0, -0.06, 0.05))
	root.add_child(gun)
	hands.take(gun, {"feed": {"rounds": 3, "bolt_time": 0.5, "reload_time": 2.0, "chambers": true}, "body": {"mass": 1.0, "length": 0.2, "sight": 0.05}})
	settle(gun, hands.thing.places[0], null)
	check(hands._away[1] == 1.0 and hands._away[0] == 0.0, "A gun for one hand is not held with one")
	arms("one hand")
	gun.free()


func blade() -> void:
	var sword := Node3D.new()
	part(sword, "Body", bar(0.013, 0.16), Transform3D(LYING, Vector3.ZERO))
	part(sword, "Body", box(0.004, 0.03, 0.8), Transform3D(Basis.IDENTITY, Vector3(0, 0, -0.48)))
	for row in [["Grip", Vector3.ZERO], ["Base", Vector3(0, 0, -0.1)], ["Tip", Vector3(0, 0, -0.88)]]: spot(sword, row[0], row[1])
	root.add_child(sword)
	var sheet := {"set": "sword", "kind": "cut", "blade": {"base": 0.1, "tip": 0.88}, "body": {"mass": 1.0, "length": 0.96, "balance": 0.15}}
	hands.take(sword, sheet)
	var hold: Hands.Hold = hands.thing.holds[0].rest
	var m := measured(hands.thing, hold, hold.bend)
	print("blade: tips %s mm off, deepest %.1f mm" % [m[0].map(func(x): return snappedf(x * 1000, 0.1)), m[1] * 1000])
	check(m[2] < INSIDE and m[0].slice(1).max() < TIP, "The hand does not lie on the handle")
	var Blade := load("res://addons/anka_world/weapons/blade.gd")
	var swung = Blade.new(sheet, JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json")))
	sword.global_transform = swung.pose()
	settle(sword, swung.pose(), null)
	swung.attack()
	var elbow := points(0)[1].origin as Vector3
	for i in 80:
		swung.tick(0.01, Transform3D.IDENTITY)
		sword.global_transform = swung.pose()
		hands.tick(0.01, Transform3D.IDENTITY)
		var b := points(0)
		check(b[4].origin.distance_to((swung.pose() * hold.at).origin) < 0.002, "The hand leaves the sword in a swing")
		for t in b: check(t.is_finite(), "A bone is nowhere in a swing")
		check(b[1].origin.distance_to(elbow) < 0.2, "The elbow jumps %.0f mm in a swing" % (b[1].origin.distance_to(elbow) * 1000))
		elbow = b[1].origin
	# A game may move it farther than an arm goes: the hand stays on it even so.
	var far := swung.pose().translated(Vector3(0, 0, -0.45)) as Transform3D
	settle(sword, far, null)
	check(hands.short[0] > 0.05 and points(0)[4].origin.distance_to((far * hold.at).origin) < 0.002, "The hand lets go of a sword that is held far out")
	sword.free()


func freed() -> void:
	var gun: Array = small()
	hands.take(gun[0], gun[1])
	settle(gun[0], hands.thing.places[0], null)
	var last := points(1)[4].origin as Vector3
	gun[0].free()
	for i in 60:
		hands.tick(0.01, Transform3D.IDENTITY)
		if hands._away[1] < 1.0:
			var now := points(1)[4].origin as Vector3
			check(now.distance_to(last) < FAST * 0.01 * 1.5, "The hand jumps %.0f mm when the weapon is gone" % (now.distance_to(last) * 1000))
			last = now
	check(hands.thing == null and not hands.visible, "A weapon that is gone is still held")
	hands.learn(small()[0], gun[1])
	check(hands._known.values().all(func(t): return is_instance_valid(t.model)), "What was freed is still known")


func thrown() -> void:
	var ball := Node3D.new()
	part(ball, "Body", bar(0.03, 0.1), Transform3D.IDENTITY)
	root.add_child(ball)
	hands.take(ball, {"throw": {"speed": 15.0}, "body": {"mass": 0.4}})
	var left := []
	hands.let_go.connect(func(place): left.append(place))
	for fps in [24.0, 144.0]:
		hands.take(ball)
		for i in 30: hands.tick(1.0 / fps, Transform3D.IDENTITY)
		check(ball.position.distance_to(Hands.CARRY) < 0.001, "The thing is not carried in the hand")
		check(hands.hurl() and not hands.hurl(), "One throw at a time")
		for i in int(1.5 * fps): hands.tick(1.0 / fps, Transform3D.IDENTITY)
	check(left.size() == 2 and left[0].origin.distance_to(left[1].origin) < 0.001, "A throw leaves the hand elsewhere at another frame rate")
	check(hands._away[0] == 1.0 or points(0)[4].origin.y < -0.4, "The empty hand stays in sight after a throw")
	# The game moves it and hides it when it flies: the arm goes through with the throw, and comes up again with the next.
	hands.carries = false
	ball.basis = Basis.IDENTITY
	hands.take(ball)
	var last := Vector3.ZERO
	var ahead := 0.0
	for i in 300:
		ball.visible = i < 60 or i > 220
		ball.position = Hands.CARRY + Vector3(0.1, 0.15, 0.36) * smoothstep(20, 50, i)
		if i > 220: ball.position = Hands.CARRY
		hands.tick(0.01, Transform3D.IDENTITY)
		var now := points(0)[4].origin as Vector3
		if i > 60 and i < 100: ahead = minf(ahead, now.z)
		if i > 0 and hands._away[0] < 1.0 and last.y < 0.3 and last.z < 0.35: check(now.distance_to(last) < FAST * 0.02, "The hand jumps %.0f mm in a throw of the game's" % (now.distance_to(last) * 1000))
		last = now
		if i == 215: check(hands._away[0] == 1.0, "The empty hand stays in sight")
	print("throw of the game: the wrist goes to %.2f m ahead" % -ahead)
	check(ahead < -0.4 and points(0)[4].origin.distance_to((Transform3D(Basis.IDENTITY, Hands.CARRY) * hands.thing.holds[0].rest.at).origin) < 0.001, "The arm does not follow a throw of the game's")
	hands.carries = true
	ball.free()


# holds.json has what hands.py makes of hand_poses.json, and nothing else.
func agree() -> void:
	var from: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tools/weapons/hand_poses.json")).holds
	var has: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Hands.HOLDS)).measured
	check(from.keys() == has.keys(), "Other holds were measured than holds.json has")
	for name in from:
		if not has.has(name): continue
		var h: Dictionary = from[name]
		var row := {"hand": h.hand, "photographs": h.photographs, "bones": h.bones, "count": h.count}
		if h.get("stand_in"): row.stand_in = h.stand_in
		if h.has("index"):
			row.index = {}
			for k in h.index: row.index[k] = h.index[k].bend
		if h.get("lies"):
			row.lies = {"x": h.lies.x, "y": h.lies.y, "z": h.lies.z}
			if h.lies.get("edge") == "ESTIMATE": row.turns = true
		if h.get("wrist"): row.wrist = [h.wrist.bend, h.wrist.side]
		check(row == has[name], "holds.json has another `%s` than was measured. Run tools/weapons/hands.py measured" % name)


# --- guns that are loaded otherwise

const ROUND := [[0, 0.0112], [0.0018, 0.0112], [0.0019, 0.0103], [0.06, 0.0101]]


# A rifle's body without its bolt and magazine, for parts of another kind.
func bare() -> Node3D:
	var gun := Node3D.new()
	part(gun, "Body", box(0.04, 0.05, 0.24), Transform3D(Basis.IDENTITY, Vector3(0, -0.012, 0.0)))
	part(gun, "Body", bar(0.5, 0.1), Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-20)) * Basis.from_scale(Vector3(0.034, 1, 0.048)), Vector3(0, -0.085, 0.07)))
	part(gun, "Body", box(0.035, 0.06, 0.24), Transform3D(Basis.IDENTITY, Vector3(0, -0.005, 0.24)))
	part(gun, "Trigger", box(0.007, 0.028, 0.006), Transform3D(Basis.IDENTITY, Vector3(0, -0.052, 0.004)), Vector3(0, -0.038, 0.004))
	for row in [["Grip", Vector3(0, -0.085, 0.075)], ["Shoulder", Vector3(0, -0.04, 0.35)], ["Eye", Vector3(0, 0.05, 0.12)], ["Muzzle", Vector3(0, 0, -0.55)]]: spot(gun, row[0], row[1])
	root.add_child(gun)
	return gun


func paper(feed: Dictionary, parts: Dictionary) -> Dictionary:
	return {"load": {"mass": 0.03, "speed": 400.0}, "feed": feed, "case": ROUND, "body": {"mass": 3.5, "length": 1.0, "sight": 0.05}, "hold": {"shoulder": 30.0, "aim": 14.0, "lever": 0.03}, "moves": {"pull": 12.0, "parts": parts}}


func loading() -> void:
	# One by one into a tube, from below, and pumped.
	var pump := bare()
	part(pump, "Body", bar(0.012, 0.5), Transform3D(LYING, Vector3(0, 0, -0.35)))
	part(pump, "Pump", bar(0.021, 0.17), Transform3D(LYING, Vector3(0, -0.03, -0.3)), Vector3(0, -0.03, -0.3))
	spot(pump, "Fore", Vector3(0, -0.05, -0.3))
	var sheet := paper({"rounds": 4, "bolt_time": 0.6, "reload_time": 0.6, "tube": true}, {"Pump": [{"on": "bolt", "move": [0, 0, 0.08], "out": [0.06, 0.44], "back": [0.52, 0.94]}]})
	fed(pump, sheet, 1, func(_phase): return Vector3(0, -0.06, -0.1), [0.52, 0.62], "tube")
	goes_with(pump, sheet, 1, "Pump", "bolt")
	pump.free()
	# The same at the side of a lever gun, by the right hand, which also works the lever.
	var lever := bare()
	part(lever, "Body", bar(0.02, 0.4), Transform3D(LYING, Vector3(0, -0.02, -0.3)))
	part(lever, "Lever", box(0.012, 0.012, 0.12), Transform3D(Basis.IDENTITY, Vector3(0, -0.15, 0.06)), Vector3(0, -0.04, 0.0))
	spot(lever, "Fore", Vector3(0, -0.04, -0.25))
	sheet = paper({"rounds": 6, "bolt_time": 0.8, "reload_time": 0.6, "tube": true}, {"Lever": [{"on": "bolt", "turn": [50, 0, 0], "out": [0.06, 0.42], "back": [0.52, 0.94]}]})
	fed(lever, sheet, 0, func(_phase): return Vector3(0.02, -0.03, -0.07), [0.52, 0.62], "lever")
	goes_with(lever, sheet, 0, "Lever", "bolt")
	lever.free()
	# A cylinder that swings out to the left.
	var row := small()
	var revolver: Node3D = row[0]
	part(revolver, "Cylinder", bar(0.018, 0.04), Transform3D(LYING, Vector3(0, -0.012, -0.03)), Vector3(0, -0.012, -0.03))
	sheet = row[1]
	sheet.feed = {"rounds": 6, "bolt_time": 0.4, "reload_time": 3.0, "throw": 0.36, "chambers": true}
	sheet.case = ROUND
	sheet.moves.parts = {"Cylinder": [{"on": "reload", "move": [-0.03, -0.02, 0], "out": [0.05, 0.24], "back": [0.77, 0.95]}]}
	var cylinder: Node3D = revolver.find_child("Cylinder", true, false)
	fed(revolver, sheet, 1, func(_phase): return cylinder.position + Vector3(0, 0, 0.03), [0.62, 0.7], "revolver")
	near_part(revolver, sheet, 1, "Cylinder", [[0.1, 0.36], [0.8, 0.93]], 0.03)
	revolver.free()
	# Barrels that break open, with shells for the fingers and with a thick round of its own.
	for own in [false, true]:
		var broken := bare()
		part(broken, "Barrels", bar(0.022, 0.5), Transform3D(LYING, Vector3(0, 0, -0.37)), Vector3(0, -0.02, -0.13))
		spot(broken, "Fore", Vector3(0, -0.02, -0.25))
		spot(broken, "Ejection", Vector3(0, 0, -0.12))
		var parts := {"Barrels": [{"on": "reload", "turn": [-30, 0, 0], "out": [0.06, 0.24], "back": [0.7, 0.84]}]}
		if own:
			part(broken, "Round", bar(0.019, 0.07), Transform3D(LYING, Vector3(0, 0, -0.16)), Vector3(0, -0.02, -0.13))
			parts.Round = [{"on": "empty", "hide": true, "out": [0, 0.01], "back": [0.54, 0.62]}, {"on": "reload", "turn": [-30, 0, 0], "out": [0.06, 0.24], "back": [0.7, 0.84]}, {"on": "reload", "move": [0, 0, 0.09], "out": [0, 0.05], "back": [0.54, 0.62]}]
		sheet = paper({"rounds": 1, "bolt_time": 0.12, "reload_time": 2.6, "throw": 0.27, "chambers": true}, parts)
		var barrels: Node3D = broken.find_child("Barrels", true, false)
		if not own: fed(broken, sheet, 1, func(_phase): return barrels.transform * Vector3(0, 0.02, 0.03), [0.55, 0.59], "break-open")
		else: near_part(broken, sheet, 1, "Round", [[0.55, 0.61]], 0.02)
		for at in [0.3, 0.42, 0.47, 0.5, 0.55, 0.65, -0.3, -0.41, -0.43, -0.45, -0.47, -0.5]: turned(broken, sheet, at, "break-open")
		steady(broken, sheet)
		shortest(broken, sheet, "break-open")
		ways()
		broken.free()
	# A tube on the shoulder, loaded at the muzzle, farther off than an arm is long.
	var tube := bare()
	part(tube, "Body", bar(0.025, 0.6), Transform3D(LYING, Vector3(0, 0, -0.08)))
	part(tube, "Round", bar(0.03, 0.3), Transform3D(LYING, Vector3(0, 0, -0.45)), Vector3(0, 0, -0.4))
	spot(tube, "Fore", Vector3(0, -0.03, -0.12))
	sheet = paper({"rounds": 1, "bolt_time": 0.1, "reload_time": 4.0, "chambers": true}, {"Round": [{"on": "empty", "hide": true, "move": [0, 0, -0.3], "out": [0, 0.02], "back": [0.5, 0.85]}]})
	near_part(tube, sheet, 1, "Round", [[0.56, 0.84]], 0.02)
	tube.free()
	# A handle that is pulled at the end of a reload.
	var pulled := long()
	part(pulled[0], "Handle", bar(0.006, 0.03), Transform3D(Basis(Vector3.BACK, PI / 2), Vector3(-0.035, 0.02, -0.05)), Vector3(0, 0.02, -0.05))
	pulled[1].feed.self_loading = true
	pulled[1].moves.parts = {"Magazine": [{"on": "reload", "move": [0, -0.2, 0], "out": [0.08, 0.36], "back": [0.5, 0.74]}], "Handle": [{"on": "reload", "move": [0, 0, 0.07], "out": [0.85, 0.91], "back": [0.92, 0.95]}]}
	near_part(pulled[0], pulled[1], 1, "Handle", [[0.86, 0.91]], 0.02)
	pulled[0].free()


# Plays a reload as a game does, with the gun brought up for it, and calls `each` after every frame. At `turns_at` of it the gun is brought to
# the eye, or below 0 it is there from the start and lowered then.
func play(model: Node3D, sheet: Dictionary, each: Callable, id := "", other: Node3D = null, turns_at := INF, seconds := INF) -> void:
	hands.take(model, sheet, id, other)
	var action := Action.new(sheet)
	var moves := Moves.new(model, sheet.get("moves", {}))
	action.magazine = 0
	action.chamber = 0
	var aimed := float(turns_at < 0.0)
	var place: Transform3D = hands.thing.places[int(aimed)]
	for i in 60:
		moves.follow(action)
		model.global_transform = place * hands.present(1.0 / 60.0, action)
		hands.tick(1.0 / 60.0, Transform3D.IDENTITY, action)
	action.reload(2)
	for i in int(minf(seconds, sheet.feed.reload_time * (2.0 if sheet.feed.get("tube", false) else 1.0) + 0.5) * 60):
		action.tick(1.0 / 60.0)
		if action.doing != "reload" or action.phase() >= absf(turns_at): aimed = move_toward(aimed, float(turns_at > 0.0 and turns_at < INF), 1.0 / 15.0) # in a quarter of a second
		moves.follow(action)
		place = hands.thing.places[0].interpolate_with(hands.thing.places[1], smoothstep(0, 1, aimed))
		model.global_transform = place * hands.present(1.0 / 60.0, action)
		hands.tick(1.0 / 60.0, Transform3D.IDENTITY, action)
		each.call(action)
	moves.pose("", 0.0) # or the next one takes a lifted bolt for one at rest


# A round in the fingers of `side`: seen on its way, between thumb and index, and at `port` while `at` lasts. Nobody lets go.
func fed(model: Node3D, sheet: Dictionary, side: int, port: Callable, at: Array, label: String) -> void:
	var seen := [0, 0.0, 0.0]
	play(model, sheet, func(action):
		var shell: MeshInstance3D = hands.thing.shell
		check(hands._away == [0.0, 0.0], "%s: a hand lets go at %.2f of a reload" % [label, action.phase()])
		if action.doing != "reload":
			check(shell and not shell.visible, label + ": a round is left in the empty fingers")
			return
		if not shell or not shell.visible: return
		seen[0] += 1
		var b := points(side)
		seen[1] = maxf(seen[1], (shell.global_transform * shell.get_aabb().get_center()).distance_to((b[7].origin + b[10].origin) / 2.0))
		if action.phase() >= at[0] and action.phase() <= at[1]: seen[2] = maxf(seen[2], (shell.transform * shell.get_aabb().get_center()).distance_to(port.call(action.phase()))))
	print("%s: a round is seen for %d frames, %.0f mm from the middle of the fingers and %.0f mm from where it goes in at most" % [label, seen[0], seen[1] * 1000, seen[2] * 1000])
	check(seen[0] > 5 and seen[1] < 0.055, "%s: no round between the fingers: %d frames, %.0f mm" % [label, seen[0], seen[1] * 1000])
	check(seen[2] > 0.0 and seen[2] < 0.06, "%s: the round is %.0f mm from where it goes in" % [label, seen[2] * 1000])


# How far a hand is from a part: the least of all its joints from the box round it.
func off_part(side: int, node: MeshInstance3D) -> float:
	var least := INF
	var into := node.global_transform.affine_inverse()
	var box_ := node.get_aabb()
	for b in points(side).slice(4):
		var p: Vector3 = into * b.origin
		least = minf(least, p.distance_to(p.clamp(box_.position, box_.end)))
	return least


func near_part(model: Node3D, sheet: Dictionary, side: int, name: String, times: Array, by: float) -> void:
	var worst := [0.0, 0, INF]
	var node: MeshInstance3D = model.find_child(name, true, false)
	play(model, sheet, func(action):
		if hands._away != [0.0, 0.0]: worst[2] = minf(worst[2], action.phase())
		for t in times:
			if action.doing != "reload" or action.phase() < t[0] or action.phase() > t[1]: continue
			worst[0] = maxf(worst[0], off_part(side, node))
			worst[1] += 1)
	print("%s: the hand is %.0f mm from it at most while it works it" % [name, worst[0] * 1000])
	check(worst[2] == INF, "%s: a hand lets go at %.2f of a reload" % [name, worst[2]])
	check(worst[1] > 0 and worst[0] < by, "%s: the hand is %.0f mm away from it" % [name, worst[0] * 1000])


# A hand that goes with a part as if it were fast to it.
func goes_with(model: Node3D, sheet: Dictionary, side: int, name: String, doing: String) -> void:
	hands.take(model, sheet)
	var moves := Moves.new(model, sheet.moves)
	var action := Action.new(sheet)
	var node: Node3D = model.find_child(name, true, false)
	settle(model, hands.thing.places[0], null)
	action.trigger()
	action.release()
	action.work()
	check(action.doing == doing, "Nothing is worked")
	var first := Vector3.INF
	var far := 0.0
	var begin: Transform3D = node.transform
	for i in 60:
		action.tick(1.0 / 120.0)
		if action.doing != doing: break
		moves.follow(action)
		hands.tick(1.0 / 120.0, Transform3D.IDENTITY, action)
		if action.phase() < 0.35: continue # by then the hand has come over
		var on: Vector3 = node.global_transform.affine_inverse() * points(side)[4].origin
		if first == Vector3.INF: first = on
		far = maxf(far, on.distance_to(first))
	check(first != Vector3.INF and far < 0.004, "The hand slips %.0f mm on the %s" % [far * 1000, name])
	moves.pose("", 0.0)


# The gun is brought to the eye in the middle of a reload: no hand spins round for it. Returns the fastest turn in degrees a frame.
func turned(model: Node3D, sheet: Dictionary, at: float, label: String, id := "", limit := TURNS) -> float:
	var most := [0.0, 0.0]
	var last := []
	play(model, sheet, func(action):
		var now := range(2).map(func(side): return points(side)[4].basis.get_rotation_quaternion())
		if last:
			for side in 2:
				if hands._away[side] >= 1.0: continue
				var by := rad_to_deg((now[side] as Quaternion).angle_to(last[side]))
				if by > most[0]:
					most[0] = by
					most[1] = action.phase()
		last.assign(now), id, null, at)
	check(most[0] < limit, "%s: moved to or from the eye at %.2f a hand turns %.0f degrees in a frame, at %.2f" % [label, at, most[0], most[1]])
	return most[0]


# A turn by 137 degrees, given as one by 223: a hand sets off the shorter way, and goes on the way it began although the other became shorter.
func ways() -> void:
	var long := -Quaternion(Vector3.UP, deg_to_rad(137.0))
	check(rad_to_deg(2.0 * acos(Hands.way_round(long).w)) < 137.1, "the shorter way at the start")
	var began := Quaternion(Vector3.UP, deg_to_rad(176.0))
	var now := Quaternion(Vector3.UP, deg_to_rad(184.0))
	for given in [now, -now]: check(Hands.way_round(given, began).dot(began) > 0.99, "and no turning back on the way")


# From one hold to the next a hand sets off the shorter way round.
func shortest(model: Node3D, sheet: Dictionary, label: String, id := "") -> void:
	var legs := [-1, -1]
	play(model, sheet, func(action):
		for side in 2:
			if hands._leg[side] >= 0 and hands._leg[side] != legs[side]:
				var by := rad_to_deg(2.0 * acos(clampf(hands._round[side].w, -1.0, 1.0)))
				check(by < 180.5, "%s: at %.2f hand %d goes round by %.0f degrees" % [label, action.phase(), side, by])
			legs[side] = hands._leg[side], id)


# Half way from the pocket to the gun, the gun turns a degree at a time: the hand goes with it and never swings round the other way.
func steady(model: Node3D, sheet: Dictionary) -> void:
	hands.take(model, sheet)
	var plan: Array = hands.thing.plans.reload[1]
	var most := 0.0
	for axis in [Vector3.RIGHT, Vector3.UP, Vector3.BACK]:
		for i in range(1, plan.size()):
			var last := Quaternion.IDENTITY
			hands._leg = [-1, -1]
			for k in range(-90, 91):
				var place: Transform3D = hands.thing.places[0] * Transform3D(Basis(axis, deg_to_rad(k)), Vector3.ZERO)
				var now: Quaternion = (place * hands._along(1, plan, (plan[i - 1][1] + plan[i][0]) / 2.0, place)[0]).basis.get_rotation_quaternion()
				if k > -90: most = maxf(most, rad_to_deg(now.angle_to(last)))
				last = now
	print("a hand on its way turns %.1f degrees at most when the gun turns one" % most)
	check(most < 12.0, "A hand on its way swings %.0f degrees when the gun turns one" % most)


# Up to be loaded, a little: neither out of the hands nor into the face, and back to where it was.
func lifted(pistol: Node3D, pistol_sheet: Dictionary, rifle: Node3D, rifle_sheet: Dictionary) -> void:
	for row in [[pistol, pistol_sheet], [rifle, rifle_sheet]]:
		var most := [0.0, 0.0]
		var grip := Vector3.ZERO
		hands.take(row[0], row[1])
		check(hands.thing.nearer >= 0.0 and hands.thing.nearer <= 0.131, "Brought %.2f m nearer to be held" % hands.thing.nearer)
		grip = hands.thing.points.Grip
		var by := Transform3D.IDENTITY
		var action := Action.new(row[1])
		action.magazine = 1
		action.reload(9)
		var ends := []
		for fps in [24.0, 60.0, 144.0]:
			hands.take(row[0], row[1])
			hands._present = 0.0
			hands._presents = 0.0
			action.doing = ""
			action.magazine = 1
			action.reload(9)
			for i in int(row[1].feed.reload_time * 0.5 * fps):
				action.tick(1.0 / fps)
				by = hands.present(1.0 / fps, action)
				most[0] = maxf(most[0], (by * grip).distance_to(grip))
				most[1] = maxf(most[1], rad_to_deg(by.basis.get_rotation_quaternion().get_angle()))
			ends.append(by * Vector3(0, 0, -0.5))
			for i in int((row[1].feed.reload_time * 0.5 + 1.0) * fps):
				action.tick(1.0 / fps)
				by = hands.present(1.0 / fps, action)
			check(by.is_equal_approx(Transform3D.IDENTITY), "The gun does not come back down: %s" % by)
		check(most[0] > 0.02 and most[0] < 0.15 and most[1] > 8.0 and most[1] < 45.0, "Lifted by %.2f m and %.0f degrees to be loaded" % most)
		check(ends[0].distance_to(ends[2]) < 0.004 and ends[1].distance_to(ends[2]) < 0.004, "Lifted otherwise at another frame rate: %s" % [ends])
	# The finger goes to the trigger before it is pulled, if one aims.
	hands.take(rifle, rifle_sheet)
	var hold: Hands.Hold = hands.thing.holds[0].rest
	for eager in [true, false]:
		hands.eager = eager
		settle(rifle, hands.thing.places[1], null)
		var there: bool = Array(hands._shape[0].slice(4, 8)) == Array(hold.on.slice(4, 8))
		check(there == eager, "The finger is %s the trigger" % ["on" if there else "not on"])
	# One whose fore-end is far out comes nearer, so that nobody has to stretch.
	var far := long()
	(far[0].find_child("Fore", true, false) as Node3D).position.z = -0.5
	hands.take(far[0], far[1])
	print("a far fore-end is brought %.2f m nearer" % hands.thing.nearer)
	check(hands.thing.nearer > 0.02 and hands.thing.nearer <= 0.131, "Brought %.2f m nearer to be held" % hands.thing.nearer)
	settle(far[0], hands.thing.places[0], null)
	check(hands.short == [0.0, 0.0], "An arm is too short at the hip: %s" % [hands.short])
	far[0].free()


# Other arms in the middle of a reload: no round stays on the gun, and nothing gathers on it.
func worn() -> void:
	var gun := bare()
	part(gun, "Body", bar(0.02, 0.5), Transform3D(LYING, Vector3(0, -0.02, -0.3)))
	spot(gun, "Fore", Vector3(0, -0.04, -0.25))
	var sheet := paper({"rounds": 4, "bolt_time": 0.6, "reload_time": 0.6, "tube": true}, {})
	var before := gun.get_child_count(true)
	for person in ["denim", "field"]:
		var seen := [false]
		play(gun, sheet, func(_action): seen[0] = seen[0] or hands.thing.shell.visible, "", null, INF, 0.3)
		check(seen[0] and hands.thing.shell.visible, "No round in the fingers half way")
		hands.wear("res://assets/hands/" + person)
		check(gun.get_child_count(true) == before, "Other arms leave %d things on the gun" % (gun.get_child_count(true) - before))
	gun.free()


# What lacks something hands would like to find: held as well as may be, and the engine has nothing to complain about.
func missing() -> void:
	var before := errors.count
	var empty := Node3D.new() # something to throw, without a shape
	root.add_child(empty)
	var tube := Node3D.new() # a tube gun without a trigger
	part(tube, "Body", bar(0.02, 0.8), Transform3D(LYING, Vector3(0, 0, -0.2)))
	spot(tube, "Grip", Vector3(0, -0.02, 0.1))
	spot(tube, "Fore", Vector3(0, -0.02, -0.25))
	root.add_child(tube)
	var sword := Node3D.new() # a blade without a shape, and a part of that name that has none
	spot(sword, "Grip", Vector3.ZERO)
	root.add_child(sword)
	var hollow := bare()
	hollow.find_child("Trigger", true, false).mesh = null
	var bow := bare() # wound with a crank, and no bolt
	part(bow, "Crank", box(0.2, 0.01, 0.1), Transform3D.IDENTITY, Vector3(0, 0, 0.3))
	var outside: Node3D = long()[0] # not in the tree yet
	root.remove_child(outside)
	var turns := {"Crank": [{"on": "reload", "turn": [-720, 0, 0], "out": [0.1, 0.5]}]}
	for row in [["nothing to see", empty, {"throw": {"speed": 15.0}, "body": {"mass": 0.4}}], ["a tube gun without a trigger", tube, paper({"rounds": 4, "bolt_time": 0.6, "reload_time": 0.6, "tube": true}, {})],
			["a blade without a shape", sword, {"set": "sword", "blade": {"base": 0.1, "tip": 0.8}, "body": {"mass": 1.0, "length": 0.9, "balance": 0.1}}],
			["a trigger without a shape", hollow, paper({"rounds": 4, "bolt_time": 0.6, "reload_time": 0.6}, {})], ["a crank without a bolt", bow, paper({"rounds": 1, "bolt_time": 0.1, "reload_time": 2.0}, turns)],
			["a gun outside the tree", outside, long()[1]]]:
		var model: Node3D = row[1]
		hands.take(model, row[2])
		var action: Action = null
		if row[2].has("feed"):
			action = Action.new(row[2])
			action.magazine = 0
			action.reload(3)
		for i in 60:
			if action: action.tick(1.0 / 60.0)
			if row[2].has("feed"): model.transform = hands.thing.places[0] * hands.present(1.0 / 60.0, action)
			hands.tick(1.0 / 60.0, Transform3D.IDENTITY, action)
			for side in 2: for b in points(side): check(b.is_finite(), "%s: a bone is nowhere" % row[0])
		check(errors.count == before, "%s: %d errors of the engine" % [row[0], errors.count - before])
		check(hands._away[0] == 0.0, "%s: is not held" % row[0])
		before = errors.count
		hands.take(null)
		model.free()


# --- blades and clubs in motion

# Every set of swings.json, with an invented weapon of its kind.
func every_set() -> void:
	var worst := 0.0
	for row in [["knife", 0.10, 0.2, INF, 0.3], ["sword", 0.16, 0.9, INF, 1.1], ["club", 0.2, 0.75, INF, 0.9], ["club", 0.3, 0.75, 0.1, 1.2], ["pole", 1.9, 1.4, 0.45, 2.2], ["twin", 0.13, 0.5, INF, 0.6]]:
		var model := Node3D.new()
		var rear: float = 0.55 if row[0] == "pole" else row[1] / 2.0
		part(model, "Body", bar(0.014 if row[0] != "pole" else 0.016, row[1]), Transform3D(LYING, Vector3(0, 0, rear - row[1] / 2.0)))
		part(model, "Body", box(0.004, 0.03, 0.1), Transform3D(Basis.IDENTITY, Vector3(0, 0, -row[2] + 0.05)))
		spot(model, "Grip", Vector3.ZERO)
		if row[3] < INF: spot(model, "Fore", Vector3(0, 0, -row[3]))
		root.add_child(model)
		var other: Node3D = null
		if row[0] == "twin":
			other = model.duplicate()
			root.add_child(other)
		var sheet := {"set": row[0], "kind": "cut", "blade": {"base": row[2] * 0.3, "tip": row[2]}, "body": {"mass": row[4], "length": row[2] + 0.1, "balance": row[2] * 0.3}}
		worst = maxf(worst, blows(model, sheet, "", other, "%s%s" % [row[0], " for two hands" if row[3] < INF else ""]))
		hands.take(null)
		model.free()
		if other: other.free()
	print("blows of every set: an arm is %.0f mm too short at most" % (worst * 1000))


# Every blow, the guard, and a blow that is stopped: each hand stays where it holds. Returns how far an arm falls short at most.
func blows(model: Node3D, sheet: Dictionary, id: String, other: Node3D, label: String) -> float:
	var Blade := load("res://addons/anka_world/weapons/blade.gd")
	var sets: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json"))
	hands.take(model, sheet, id, other)
	var swung = Blade.new(sheet, sets)
	var worst := [0.0, 0.0, ""]
	var step := func(dt: float, looks: bool) -> void:
		swung.tick(dt, Transform3D.IDENTITY)
		model.global_transform = swung.pose()
		if other: other.global_transform = swung.pose(1)
		hands.tick(dt, Transform3D.IDENTITY)
		if not looks: return
		for side in 2:
			var hold: Hands.Hold = hands.thing.holds[side].get("rest")
			if not hold: continue
			var want: Vector3 = (swung.pose(1 if hold.second else 0) * hold.at).origin
			var is_: Vector3 = points(side)[4].origin
			var off := is_.distance_to(want)
			if hold.slide > 0.0: # along the shaft it may go back
				var along: Vector3 = swung.pose().basis.z
				off = (is_ - want - along * clampf((is_ - want).dot(along), 0.0, hold.slide)).length()
			if off > worst[0]:
				worst[0] = off
				worst[2] = "%s at %.2f s" % [swung._swing.get("name", "") if swung.doing == "swing" else swung.doing, swung.clock]
			worst[1] = maxf(worst[1], hands.short[side])
	for i in 60: step.call(1.0 / 60.0, false)
	for kind in ["light", "heavy"]:
		for i in sets[sheet.set][kind].size():
			for stops in [false, true]:
				swung._start(kind, i)
				for k in int((swung._length() + 0.2) * 60.0):
					step.call(1.0 / 60.0, true)
					if stops and swung.doing == "swing" and swung.clock > swung._swing.hit[1] * swung.pace * 0.95: swung.stop()
	swung.guard(true)
	for i in 30: step.call(1.0 / 60.0, true)
	swung.stop()
	for i in 30: step.call(1.0 / 60.0, true)
	check(worst[0] < 0.003, "%s: a hand is %.0f mm off the weapon, %s" % [label, worst[0] * 1000, worst[2]])
	check(worst[1] < 0.02, "%s: a blow asks for an arm %.0f mm longer" % [label, worst[1] * 1000])
	return worst[1]


# --- the weapons that were built

# What moves in a reload is in a hand: how far one is at most from a round or a magazine on its way, in metres, and when.
func carried(model: Node3D, sheet: Dictionary, id: String) -> Array:
	var out := [0.0, 0.0, INF]
	var last := {}
	play(model, sheet, func(action):
		if hands._away != [0.0, 0.0] and hands.thing.holds[1].has("rest"): out[2] = minf(out[2], action.phase())
		for name in ["Round", "Magazine"]:
			var node := model.find_child(name, true, false) as MeshInstance3D
			if not node or not node.is_visible_in_tree():
				last.erase(name)
				continue
			var moves: bool = last.has(name) and last[name].origin.distance_to(node.transform.origin) > 0.002
			last[name] = node.transform
			if not moves or action.doing != "reload": continue
			var off := minf(off_part(0, node), off_part(1, node))
			if off > out[0]:
				out[0] = off
				out[1] = action.phase(), id)
	return out


func roster(folder: String, only: Array) -> void:
	var rows := []
	var motion := []
	for file in DirAccess.get_files_at(folder):
		var id := file.get_basename()
		if file.get_extension() != "gltf" or not FileAccess.file_exists(SHEETS + id + ".json") or only.size() and id not in only: continue
		var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SHEETS + id + ".json"))
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(folder.path_join(file), state) != OK: continue
		var model := doc.generate_scene(state) as Node3D
		root.add_child(model)
		var other: Node3D = null
		if sheet.get("set", "") == "twin":
			other = model.duplicate()
			root.add_child(other)
		var began := Time.get_ticks_msec()
		var thing := hands.learn(model, sheet, id, other)
		var took := Time.get_ticks_msec() - began
		for side in 2:
			var hold: Hands.Hold = thing.holds[side].get("rest")
			if not hold: continue
			var solid := thing.solid
			if side == 1 and thing.kind == "pistol": thing.solid = Hands._solid(thing.faces + hands.skin(0, thing.holds[0].rest.at, thing.holds[0].rest.bend))
			if hold.squeezes == 20: thing.solid = Hands._solid(thing.faces + Hands._trigger_faces(thing, false)) # a lever for the whole hand
			var m := measured(thing, hold, hold.bend)
			thing.solid = solid
			hands.thing = thing
			var bends := thing.places.map(func(place):
				place = Hands._mirrored(place) if hold.second else place
				return hands.wrist(side, hands._shoulder(side, place), place * hold.at))
			hands.thing = null
			var flex := 0.0
			var dev := 0.0
			for w in bends:
				flex = maxf(flex, absf(w.x))
				dev = maxf(dev, absf(w.y))
			rows.append([id, thing.kind, side, m, flex, dev, took])
			var finger := "" # from the trigger, when it is on it
			if not hold.on.is_empty():
				var node := model.find_child("Trigger", true, false) as MeshInstance3D
				finger = "%.1f" % (to_trigger(node, model, hold, hold.on) * 1000)
			# From the measured angles: the mean of all joints, and the most.
			var off := "not measured, "
			if hold.spec.has("bend"):
				var sum := 0.0
				var most := 0.0
				for k in 20:
					if k >= 4 and k < 8 and hold.spec.has("index_known"): continue
					var by: float = absf(hold.bend[k] - hold.spec.bend[k])
					sum += by
					most = maxf(most, by)
				off = "%s, %.0f, %.0f, " % [hold.spec.pose, sum / 20.0, most]
			print("| %s | %s | %s | %s | %s | %s | %.1f | %.1f | %d, %d | %d |" % [id, thing.kind, "RL"[side], off, " ".join(m[0].map(func(x): return "%.1f" % (x * 1000) if x < 0.03 else "-")), finger, m[1] * 1000, m[2] * 100, flex, dev, took])
		if sheet.has("set"): motion.append([id, "arm %.0f mm too short" % (blows(model, sheet, id, other, id) * 1000)])
		elif sheet.has("feed"):
			var off := carried(model, sheet, id)
			var spin := 0.0
			for at in ([0.1, 0.3, 0.47, 0.6, 0.8, -0.1, -0.41, -0.43, -0.45, -0.47, -0.6] if thing.holds[1].has("rest") else []): spin = maxf(spin, turned(model, sheet, at, id, id))
			shortest(model, sheet, id, id)
			motion.append([id, "%.0f mm from what moves, %.0f degrees in a frame" % [off[0] * 1000, spin]])
			check(off[2] == INF, "%s: a hand lets go at %.2f of a reload" % [id, off[2]])
			check(off[0] < 0.04, "%s: something moves %.0f mm from the nearest hand, at %.2f of a reload" % [id, off[0] * 1000, off[1]])
		hands.take(null)
		for t in hands._known.values(): Hands._forget(t)
		hands._known.clear()
		model.free()
		if other: other.free()
	for row in motion: print("%s: %s" % row)
	var touching := 0
	var all := 0
	var deep := 0.0
	for r in rows:
		for f in range(1, 5):
			all += 1
			touching += int(r[3][0][f] < TIP)
		deep = maxf(deep, r[3][1])
	print("%d hands: %d of %d finger tips within %.0f mm, deepest %.1f mm" % [rows.size(), touching, all, TIP * 1000, deep * 1000])
