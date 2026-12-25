extends SceneTree
# People who are hit: on the shared person, and on an invented tall one whose bones point along the limbs, as Godot's own retargeting makes
# them. Headless.
const Body := preload("res://addons/anka_world/reacting/body.gd")
const Flinch := preload("res://addons/anka_world/reacting/flinch.gd")
const FROM := "res://assets/walkers/rocketbox/"
const STEP := 1.0 / 60.0
# Joints of the invented one, metres: [parent, place]
const TALL := {"Hips": ["", Vector3(0, 1.08, 0)], "Spine": ["Hips", Vector3(0, 1.2, 0)], "Chest": ["Spine", Vector3(0, 1.36, 0)], "UpperChest": ["Chest", Vector3(0, 1.52, 0)],
	"Neck": ["UpperChest", Vector3(0, 1.72, 0)], "Head": ["Neck", Vector3(0, 1.82, 0)],
	"Shoulder": ["UpperChest", Vector3(0.05, 1.66, 0)], "UpperArm": ["Shoulder", Vector3(0.21, 1.66, 0)], "LowerArm": ["UpperArm", Vector3(0.52, 1.66, 0)], "Hand": ["LowerArm", Vector3(0.8, 1.66, 0)],
	"UpperLeg": ["Hips", Vector3(0.1, 1.04, 0)], "LowerLeg": ["UpperLeg", Vector3(0.1, 0.56, 0.01)], "Foot": ["LowerLeg", Vector3(0.1, 0.09, -0.01)], "Toes": ["Foot", Vector3(0.1, 0.02, 0.14)]}
var failed := false
var clips: AnimationLibrary
var bodies: Array = []
var drawn := {} # skeleton and bone -> where it was drawn last


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void: run.call_deferred()


func run() -> void:
	clips = load(FROM + "clips.res")
	var ground := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(400, 1, 400)
	ground.add_child(shape)
	ground.position.y = -0.5
	root.add_child(ground)
	physics_frame.connect(func(): for b in bodies: if is_instance_valid(b) and b.is_inside_tree(): b.go(b.get_meta("want", Vector3.ZERO), STEP))
	await parts()
	for kind in ["shared", "tall"]:
		await small(kind)
		await shoved(kind)
		await knocked(kind)
		await arms(kind)
		await killed(kind)
		await twisted(kind)
	await hurts()
	await walks()
	await again()
	await places()
	await cramped()
	await smooth()
	await settings()
	await swung()
	await odd()
	if not failed: print("ANKA REACTING OK")
	quit(int(failed))


func skeleton_of(kind: String) -> Node3D:
	if kind == "shared":
		var file := GLTFDocument.new()
		var state := GLTFState.new()
		file.append_from_buffer(FileAccess.get_file_as_bytes(FROM + "m01.glb.bin"), "", state)
		return file.generate_scene(state)
	var sk := Skeleton3D.new()
	sk.name = "Bones"
	var place := {}
	for bone: String in TALL:
		for side in ([""] if bone in ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"] else ["Left", "Right"]):
			var at: Vector3 = TALL[bone][1]
			if side == "Right": at.x = -at.x
			place[side + bone] = [at, (side if TALL[bone][0] in ["Shoulder", "UpperArm", "LowerArm", "UpperLeg", "LowerLeg", "Foot"] else "") + TALL[bone][0]]
	var turn := {}
	for bone: String in place:
		# Y along the limb, to the first bone that hangs from it
		var y := Vector3.UP
		for other in place: if place[other][1] == bone:
			y = (place[other][0] - place[bone][0]).normalized()
			break
		if bone in ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"]: y = Vector3.UP
		var x := y.cross(Vector3.BACK if absf(y.z) < 0.7 else Vector3.UP).normalized()
		turn[bone] = Basis(x, y, x.cross(y))
	for bone: String in place:
		var i := sk.add_bone(bone)
		var up: String = place[bone][1]
		var rest := Transform3D(turn[bone], place[bone][0])
		if up:
			sk.set_bone_parent(i, sk.find_bone(up))
			rest = Transform3D(turn[up], place[up][0]).affine_inverse() * rest
		sk.set_bone_rest(i, rest)
	sk.reset_bone_poses()
	var top := Node3D.new()
	top.add_child(sk)
	return top


# The clips are made for unturned bones. For the tall one they are turned over, as a place would do for its own people.
func clips_for(kind: String, sk: Skeleton3D) -> AnimationLibrary:
	if kind == "shared": return clips
	var out := AnimationLibrary.new()
	for name in clips.get_animation_list():
		var a: Animation = clips.get_animation(name).duplicate()
		for t in range(a.get_track_count() - 1, -1, -1):
			var bone := a.track_get_path(t).get_concatenated_subnames()
			var i := sk.find_bone(bone)
			if i < 0:
				a.remove_track(t)
				continue
			if a.track_get_type(t) != Animation.TYPE_ROTATION_3D: continue
			var up := sk.get_bone_parent(i)
			var mine := sk.get_bone_global_rest(i).basis.get_rotation_quaternion()
			var theirs := sk.get_bone_global_rest(up).basis.get_rotation_quaternion() if up >= 0 else Quaternion.IDENTITY
			# The shared one stands with arms hanging at 45 degrees, this one holds them out.
			var hang := Quaternion.IDENTITY
			if bone.ends_with("UpperArm"): hang = Quaternion(Vector3.BACK, 0.75 if bone.begins_with("Left") else -0.75)
			for k in a.track_get_key_count(t): a.track_set_key_value(t, k, (theirs.inverse() * (a.track_get_key_value(t, k) as Quaternion) * hang.inverse() * mine).normalized())
		out.add_animation(name, a)
	return out


func person(kind: String, at := Vector3.ZERO, turn := 0.0) -> Body:
	var who := CharacterBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.height = 1.75
	shape.shape.radius = 0.24
	shape.position.y = 0.88
	who.add_child(shape)
	who.add_child(skeleton_of(kind))
	who.position = at
	who.rotation.y = turn
	root.add_child(who)
	var sk: Skeleton3D = who.find_children("*", "Skeleton3D", true, false)[0]
	var out := Body.new(who, sk, clips_for(kind, sk))
	who.add_child(out)
	bodies.append(out)
	# What is drawn: outside of this signal a skeleton tells of the clip only, not of the body.
	sk.skeleton_updated.connect(func(): for i in sk.get_bone_count(): drawn[sk.get_instance_id() * 1000 + i] = sk.global_transform * sk.get_bone_global_pose(i))
	return out


func gone(body: Body) -> void:
	bodies.erase(body)
	body.who.free()


func wait(seconds: float) -> void: for i in roundi(seconds / STEP): await physics_frame


# Where a bone is drawn, in the world.
func bone(body: Body, name: String) -> Vector3:
	return drawn[body.skeleton.get_instance_id() * 1000 + body.skeleton.find_bone(name)].origin


func limb(body: Body, name: String) -> Vector3: return body.ragdoll.bones[name].global_position


func parts() -> void:
	var body := person("shared")
	await wait(0.2)
	for name in ["Head", "UpperChest", "Hips", "LeftLowerLeg", "RightUpperLeg", "LeftFoot", "RightLowerArm"]:
		var on: PhysicalBone3D = body.ragdoll.bones[name]
		var at := (body.skeleton.global_transform * body.skeleton.get_bone_global_pose(body.skeleton.find_bone(name)) * on.body_offset).origin
		var found := body.part_at(at + Vector3(0, 0, 0.3), Vector3.FORWARD)
		check(found == name, "a line through the %s meets %s" % [name, found])
	# From the side the near arm is met, not the ribs behind it.
	check(body.part_at(bone(body, "RightUpperArm") + Vector3(-0.5, -0.12, 0), Vector3.RIGHT) == "RightUpperArm", "the near arm")
	check(body.part_at(bone(body, "Chest") + Vector3(0, 0.02, 0), Vector3.RIGHT).begins_with("Right"), "through the arm into the chest it is the arm: " + body.part_at(bone(body, "Chest") + Vector3(0, 0.02, 0), Vector3.RIGHT))
	gone(body)


# A bullet's push rocks, no more. Then the body is only drawn again, in the pose it had.
func small(kind: String) -> void:
	var body := person(kind)
	await wait(0.5)
	check(not body.ragdoll.is_puppet(), kind + ": whoever stands costs no physics")
	var stood := bone(body, "Hips")
	var part := body.hit(bone(body, "UpperChest") + Vector3(0, 0.05, 0.3), Vector3.FORWARD, 4.0)
	check(part in ["UpperChest", "Chest"], kind + ": the chest was hit: " + part)
	check(body.ragdoll.is_puppet() and body.who.collision_layer == 0, kind + ": the limbs are there")
	var far := 0.0
	for i in 60:
		await physics_frame
		far = maxf(far, limb(body, "Hips").distance_to(body.ragdoll.bones.Hips.global_transform * Vector3.ZERO + Vector3.ZERO) + absf(limb(body, "Hips").z - stood.z))
	check(body.state == Body.STANDS and far < 0.09, "%s: 4 N s move nobody: %.2f m" % [kind, far])
	await wait(3.5)
	check(not body.ragdoll.is_puppet() and body.who.collision_layer == 1, kind + ": calm again")
	check(bone(body, "Hips").distance_to(stood) < 0.05, "%s: stands where it stood: %.3f" % [kind, bone(body, "Hips").distance_to(stood)])
	gone(body)


# Shoved: leans at once, steps after the time a human needs, catches it, and has gone the way it was sent.
func shoved(kind: String) -> void:
	for case in [[70.0, Vector3(0, 0, -1)], [120.0, Vector3(0, 0, -1)], [120.0, Vector3(0, 0, 1)], [120.0, Vector3(1, 0, 0)], [120.0, Vector3(-1, 0, 0)]]:
		var body := person(kind, Vector3(3, 0, -2), 0.6)
		await wait(0.4)
		var way: Vector3 = body.who.global_basis * case[1]
		var stood := body.who.global_position
		body.hit(bone(body, "Chest") - way * 0.3 + Vector3.UP * 0.1, way, case[0])
		await physics_frame
		var feet := [limb(body, "LeftFoot"), limb(body, "RightFoot")]
		var chest := limb(body, "UpperChest")
		var step := -1.0
		var lean := 0.0
		for i in 120:
			await physics_frame
			if i == 8: lean = (limb(body, "UpperChest") - chest).dot(way)
			for f in 2: if step < 0.0 and limb(body, ["LeftFoot", "RightFoot"][f]).distance_to(feet[f]) > 0.06: step = (i + 1) * STEP
		var label := "%s, %.0f N s along %s" % [kind, case[0], case[1]]
		check(lean > 0.04, "%s: the chest goes first: %.2f m" % [label, lean])
		check(step > 0.16 and step < 0.5, "%s: the first step after %.2f s" % [label, step])
		check(body.state == Body.STANDS, label + ": caught")
		await wait(1.5)
		var went := body.who.global_position - stood
		check(went.dot(way) > 0.1 and went.dot(way) < 2.2 and went.slide(way).length() < 0.35, "%s: went %.2f m that way, %.2f aside" % [label, went.dot(way), went.slide(way).length()])
		check(bone(body, "Head").y > stood.y + 1.4, label + ": upright")
		gone(body)


# Knocked over: down as fast as people fall, whole, on the ground and not in it. Gets up by a clip that begins as they lie.
func knocked(kind: String) -> void:
	var used := {}
	for case in [Vector3(0, 0, -1), Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(-1, 0, 0)]:
		var body := person(kind, Vector3(-4, 0, 5), -1.1)
		body.lie_for = 2.5
		await wait(0.4)
		var way: Vector3 = body.who.global_basis * case
		var said := []
		body.fell.connect(func(): said.append("fell"))
		body.stood_up.connect(func(): said.append("up"))
		body.hit(bone(body, "Chest") - way * 0.3 + Vector3.UP * 0.1, way, 230.0)
		var label := "%s, 230 N s along %s" % [kind, case]
		var down := -1.0
		var hand := -1.0
		var long := 0.0
		var deep := 0.0
		for i in 150:
			await physics_frame
			if down < 0.0 and limb(body, "Hips").y < 0.3: down = i * STEP
			for h in ["LeftHand", "RightHand"]: if hand < 0.0 and bone(body, h).y < 0.25: hand = i * STEP
			long = maxf(long, absf(bone(body, "LeftLowerLeg").distance_to(bone(body, "LeftFoot")) / body.skeleton.get_bone_rest(body.skeleton.find_bone("LeftFoot")).origin.length() - 1.0))
			for name in ["Head", "UpperChest", "Hips", "LeftFoot", "RightLowerArm"]: deep = minf(deep, limb(body, name).y)
		check(down > 0.35 and down < 1.3, "%s: hips down after %.2f s" % [label, down])
		check(hand > 0.0 and hand < down + 0.25, "%s: a hand is there to take it, %.2f s, hips %.2f s" % [label, hand, down])
		check(deep > -0.02 and long < 0.02, "%s: %.3f m in the ground, stretched by %.3f" % [label, deep, long])
		check(said == ["fell"], label + ": says that it fell: " + str(said))
		var lay := limb(body, "Hips")
		var was := {}
		var seen := {}
		var leap := 0.0
		while body.state == Body.LIES or body.state == Body.RISES and body._rise_left > 1.0:
			if body.state == Body.LIES: for name in body.ragdoll.bones: was[name] = limb(body, name)
			else: from_rise(body, was, label)
			await physics_frame
			for name in body.ragdoll.bones:
				var now := bone(body, name)
				if seen.has(name): leap = maxf(leap, now.distance_to(seen[name]))
				seen[name] = now
		check(leap < 0.16, "%s: no drawn bone leaps while it lies and rises: %.2f m" % [label, leap])
		lay = was.Hips
		var from: String = body._clip
		used[from] = true
		var lies: float = was.roll
		var off := absf(angle_difference(lies, body._roll[from]))
		for name in body._roll: check(off <= absf(angle_difference(lies, body._roll[name])) + 0.35, "%s: %s fits better than %s" % [label, name, from])
		var jump := 0.0
		var before := limb(body, "Hips")
		while body.state == Body.RISES:
			await physics_frame
			jump = maxf(jump, limb(body, "Hips").distance_to(before))
			before = limb(body, "Hips")
		check(jump < 0.09, "%s: gets up without a jump: %.2f m in a tick" % [label, jump])
		await wait(1.0)
		check(said == ["fell", "up"] and body.state == Body.STANDS, label + ": says that it stands")
		check(bone(body, "Head").y > 1.4 and absf(minf(bone(body, "LeftFoot").y, bone(body, "RightFoot").y) - body.skeleton.get_bone_global_rest(body.skeleton.find_bone("LeftFoot")).origin.y) < 0.06, "%s: upright on the ground: head %.2f, foot %.2f" % [label, bone(body, "Head").y, bone(body, "LeftFoot").y])
		check(Vector2(bone(body, "Hips").x - lay.x, bone(body, "Hips").z - lay.z).length() < 1.6, label + ": where it lay")
		gone(body)
	check(used.size() >= 2, "%s: not always the same way up: %s" % [kind, used.keys()])


# The limbs are where they were when the rise begins. Once only.
func from_rise(body: Body, was: Dictionary, label: String) -> void:
	if was.has("told"): return
	for name in was: check(limb(body, name).distance_to(was[name]) < 0.05, "%s: %s jumps by %.2f m as it begins to rise" % [label, name, limb(body, name).distance_to(was[name])])
	was.told = true
	var pelvis: PhysicalBone3D = body.ragdoll.bones.Hips
	was.roll = Body.roll_of((pelvis.global_transform * pelvis.body_offset.affine_inverse()).basis)


# Which way an upper arm points.
func points(body: Body, side: String) -> Vector3: return -body.ragdoll.bones[side + "UpperArm"].global_basis.z.normalized()


# Degrees an upper arm is turned about itself.
func wound(body: Body, side: String) -> float:
	var name := side + "UpperArm"
	var rel: Basis = body.ragdoll._bone_basis("UpperChest").inverse() * body.ragdoll._bone_basis(name)
	# as it hangs, 40 degrees out
	var along: Vector3 = body.skeleton.get_bone_rest(body.skeleton.find_bone(side + "LowerArm")).origin.normalized()
	var rest := body.skeleton.get_bone_global_rest(body.skeleton.find_bone(name)).basis.orthonormalized()
	var out := rest * along
	var angle := out.angle_to(Vector3.DOWN)
	if angle > deg_to_rad(40.0): rest = Basis(Quaternion(out, Vector3.DOWN.rotated(Vector3.DOWN.cross(out).normalized(), deg_to_rad(40.0)))) * rest
	var q := (rest.inverse() * rel).get_rotation_quaternion()
	return absf(rad_to_deg(wrapf(2.0 * atan2(Vector3(q.x, q.y, q.z).dot(along), q.w), -PI, PI)))


# The arms go out when the feet have to catch somebody, and reach for the ground when they cannot. They are not wound up like a doll's.
func arms(kind: String) -> void:
	for way in [Vector3(0, 0, -1), Vector3(0, 0, 1)]:
		var body := person(kind)
		await wait(0.4)
		body.hit(bone(body, "Chest") - way * 0.3 + Vector3.UP * 0.1, way, 125.0)
		var out := {"Left": 0.0, "Right": 0.0}
		for i in 50:
			await physics_frame
			for side in out: out[side] += points(body, side).dot(Vector3.RIGHT if side == "Left" else Vector3.LEFT) / 50.0
		for side in out: check(out[side] > 0.42, "%s, shoved along %s: the %s arm goes out: %.2f" % [kind, way, side, out[side]])
		gone(body)
	for case in [[Vector3(0, 0, 1), Vector3(0, -0.7, 0.75), 0.85], [Vector3(0, 0, -1), Vector3(0, -0.75, -0.55), 0.7]]:
		var body := person(kind)
		body.lie_for = -1.0
		await wait(0.4)
		body.fall(case[0] * 170.0, "UpperChest")
		var best := -1.0
		for i in 30:
			await physics_frame
			best = maxf(best, (points(body, "Left").dot(case[1].normalized()) + points(body, "Right").dot(case[1].normalized())) * 0.5)
		check(best > case[2], "%s, falling along %s: the arms reach for the ground: %.2f" % [kind, case[0], best])
		await wait(1.5)
		for side in ["Left", "Right"]: check(wound(body, side) < 62.0, "%s, fallen along %s: the %s arm is wound by %.0f degrees" % [kind, case[0], side, wound(body, side)])
		gone(body)


# Even limp arms that are twisted by force do not wind up.
func twisted(kind: String) -> void:
	var body := person(kind)
	await wait(0.3)
	body.die()
	await wait(1.5)
	var most := 0.0
	for i in 60:
		for side in ["Left", "Right"]: body.ragdoll.bones[side + "UpperArm"].angular_velocity += points(body, side) * (4.0 if side == "Left" else -4.0)
		await physics_frame
		for side in ["Left", "Right"]: most = maxf(most, wound(body, side))
	check(most < 80.0, "%s: an arm twisted by force is wound by %.0f degrees" % [kind, most])
	gone(body)


# The dead lie. A shot moves them, nothing wakes them but `reset`.
func killed(kind: String) -> void:
	var body := person(kind, Vector3(0, 0, 3))
	body.lie_for = 0.3
	await wait(0.4)
	var said := []
	body.died.connect(func(): said.append(1))
	body.hit(bone(body, "Chest") + Vector3(0, 0.1, 0.3), Vector3.FORWARD, 10.0)
	body.die()
	body.die()
	await wait(3.0)
	check(limb(body, "Hips").y < 0.35 and limb(body, "Head").y < 0.45, "%s: lies: hips %.2f, head %.2f" % [kind, limb(body, "Hips").y, limb(body, "Head").y])
	var lay := limb(body, "UpperChest")
	body.hit(lay, Vector3.RIGHT, 60.0)
	body.fall()
	check(not body.rise(), kind + ": the dead do not rise")
	await wait(1.5)
	check(limb(body, "UpperChest").distance_to(lay) > 0.03, "%s: a blow moves the dead: %.2f" % [kind, limb(body, "UpperChest").distance_to(lay)])
	check(body.state == Body.DEAD and said.size() == 1 and not body.ragdoll.is_puppet() and limb(body, "Hips").y < 0.35, kind + ": and does not wake them")
	body.reset()
	await wait(0.6)
	check(body.state == Body.STANDS and bone(body, "Head").y > 1.4 and body.who.collision_layer == 1, kind + ": stands after a reset")
	body.hit(bone(body, "Chest") + Vector3(0, 0.1, 0.3), Vector3.FORWARD, 60.0)
	await wait(1.0)
	check(body.state == Body.STANDS and body.ragdoll.is_puppet(), kind + ": and can be hit again")
	gone(body)


# A hand goes to the belly, or they bend down over the leg, not at once and not for ever.
func hurts() -> void:
	var held := {}
	for blow in [false, true]:
		for case in [["Chest", 0.0], ["LeftLowerLeg", 30.0]]:
			var body := person("shared")
			await wait(0.4)
			var hand := func() -> float:
				var belly := bone(body, "Spine") + body.who.global_basis * Vector3(0, 0.08, 0.13)
				return minf(bone(body, "LeftHand").distance_to(belly), bone(body, "RightHand").distance_to(belly))
			var bent := func() -> float: return rad_to_deg((bone(body, "Neck") - bone(body, "Hips")).angle_to(Vector3.UP))
			var idle: float = hand.call()
			if blow: body.hit(bone(body, "Chest" if case[0] == "Chest" else "LeftLowerLeg") + Vector3(0, 0, 0.3), Vector3.FORWARD, 5.0)
			body.pain(case[0], 1.0)
			await wait(0.05)
			check(body.flinch.weight() < 0.02, "nobody feels it at once")
			await wait(0.65)
			# With and without a blow both arms lie as they were recorded.
			for side in ["Left", "Right"]:
				var at := body.who.global_basis.inverse() * (bone(body, side + "Hand") - bone(body, "UpperChest"))
				if blow: check(at.distance_to(held[case[0] + side]) < 0.12, "%s hurts: the %s hand is %.2f m from where it was held" % [case[0], side, at.distance_to(held[case[0] + side])])
				else: held[case[0] + side] = at
			if case[0] == "Chest": check(hand.call() < 0.16 and hand.call() < idle - 0.04, "a hand on the belly: %.2f m, before %.2f, blow %s" % [hand.call(), idle, blow])
			else: check(bent.call() > case[1], "bent down over the leg by %.0f degrees, blow %s" % [bent.call(), blow])
			await wait(3.5)
			check(body.flinch.weight() == 0.0 and bent.call() < 12.0 and absf(hand.call() - idle) < 0.08, "and up again: %.0f degrees, hand %.2f" % [bent.call(), hand.call()])
			gone(body)


func walks() -> void:
	for case in [["", 1.4, "Walk"], ["", 3.0, "Run"], ["HurtLeg", 0.5, "HurtLeg"], ["HurtBadly", 0.6, "HurtBadly"]]:
		var body := person("shared")
		body.limp = case[0]
		body.set_meta("want", Vector3(case[1], 0, 0))
		await wait(1.5)
		var from := body.who.position
		await wait(1.0)
		var went := body.who.position - from
		check(absf(went.x - case[1]) < 0.05 and absf(went.z) < 0.02, "%s goes %.2f m in a second" % [case[2], went.x])
		check(body._clip == case[2] and body.who.global_basis.z.dot(Vector3.RIGHT) > 0.99, "%s looks where it goes, by %s" % [case[2], body._clip])
		# Hit while walking: it stumbles and walks on.
		if case[2] == "Walk":
			body.hit(bone(body, "Chest") + Vector3(0, 0.1, 0.4), Vector3.FORWARD, 80.0)
			await wait(2.5)
			check(body.state == Body.STANDS and body._clip == "Walk", "walks on after a shove")
		gone(body)


func odd() -> void:
	var body := person("shared")
	await wait(0.3)
	for wrong in [[Vector3.ZERO, Vector3.FORWARD, NAN], [Vector3(NAN, 0, 0), Vector3.FORWARD, 9.0], [Vector3.ZERO, Vector3.ZERO, 9.0], [Vector3.ZERO, Vector3.FORWARD, 0.0], [Vector3.ZERO, Vector3.FORWARD, -4.0]]:
		check(body.hit(wrong[0], wrong[1], wrong[2]) == "" and not body.ragdoll.is_puppet(), "%s is no blow" % [wrong])
	# Many at once, then gone in the middle of it.
	for i in 12: body.hit(bone(body, "Chest") + Vector3(0, 0, 0.3), Vector3.FORWARD, 9.0)
	await wait(0.2)
	check(limb(body, "Hips").is_finite() and limb(body, "Hips").length() < 3.0, "twelve at once: hips at %s" % limb(body, "Hips"))
	gone(body)
	body = person("shared")
	await wait(0.2)
	body.fall(Vector3(0, 0, 90))
	await wait(0.3)
	gone(body)
	# Nobody gets up who is told to stay.
	body = person("shared")
	body.lie_for = -1.0
	await wait(0.2)
	body.fall()
	await wait(4.0)
	check(body.state == Body.LIES, "stays down")
	check(body.rise(), "until told to rise")
	# Hit while getting up: does not end between two states.
	await wait(1.2)
	body.hit(bone(body, "Chest") + Vector3(0, 0, 0.3), Vector3.FORWARD, 8.0)
	await wait(6.0)
	check(body.state == Body.STANDS and bone(body, "Head").y > 1.4, "stands in the end: state %d" % body.state)
	gone(body)
	await physics_frame


func solid(size: Vector3, at: Vector3, turn := Basis.IDENTITY) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.add_child(shape)
	body.transform = Transform3D(turn, at)
	root.add_child(body)
	return body


func shove(body: Body, way: Vector3, much: float) -> void: body.hit(bone(body, "Chest") - way * 0.3 + Vector3.UP * 0.1, way, much)


func until(body: Body, states: Array, seconds: float) -> float:
	for i in roundi(seconds / STEP):
		if body.state in states: return i * STEP
		await physics_frame
	return -1.0


# Whoever has got up, or was put back on their feet, falls as easily as before. And in the middle of getting up too.
func again() -> void:
	for how in ["fresh", "up", "reset in a rise"]:
		var body := person("shared")
		body.lie_for = 0.2
		await wait(0.4)
		if how != "fresh":
			body.fall(Vector3(0, 0, -150))
			await until(body, [Body.RISES], 6.0)
			if how == "up": await until(body, [Body.STANDS], 9.0)
			else:
				await wait(0.05)
				body.reset()
				for i in 20:
					check(body.ragdoll.strength == 1.0 and body.player.speed_scale == 1.0, "reset in a rise: as strong and as quick as ever, %.2f, %.2f" % [body.ragdoll.strength, body.player.speed_scale])
					await physics_frame
			await wait(0.6)
			check(body.ragdoll.strength == 1.0 and body.player.speed_scale == 1.0, how + ": nothing goes on: %.2f, %.2f" % [body.ragdoll.strength, body.player.speed_scale])
		shove(body, body.who.global_basis.z, 230.0)
		var t: float = await until(body, [Body.LIES], 3.0)
		check(t >= 0.0 and t < 0.8, "%s: down %.2f s after a shove" % [how, t])
		gone(body)
	var body := person("shared")
	body.lie_for = 0.2
	await wait(0.4)
	body.fall(Vector3(0, 0, -150))
	await until(body, [Body.RISES], 6.0)
	await wait(1.5)
	shove(body, Vector3.RIGHT, 120.0)
	check(body.state == Body.LIES, "shoved while getting up: down again")
	check(await until(body, [Body.STANDS], 14.0) > 0.0, "and up in the end")
	gone(body)


# Off a ledge, on a slope, and beside walls: gets up where it lies, on the ground there is and on this side of the wall.
func places() -> void:
	var far := Vector3(60, 0, 0)
	var ledge := solid(Vector3(4, 3, 4), far + Vector3(0, 1.5, 0))
	var body := person("shared", far + Vector3(0, 3.01, 1.6))
	body.lie_for = 0.4
	await wait(0.5)
	shove(body, Vector3.BACK, 260.0)
	await until(body, [Body.RISES], 8.0)
	check(body.who.position.y < 0.1 and limb(body, "Hips").y < 0.5, "off a ledge: rises from %.2f m, hips %.2f" % [body.who.position.y, limb(body, "Hips").y])
	check(await until(body, [Body.STANDS], 9.0) > 0.0 and absf(body.who.position.y) < 0.05, "and stands below")
	gone(body)
	ledge.free()
	var slope := solid(Vector3(30, 1, 30), far, Basis(Vector3.RIGHT, 0.35))
	for way in [Vector3.BACK, Vector3.FORWARD]:
		body = person("shared", far + Vector3(0, 0.56, 0))
		body.lie_for = 0.4
		await wait(0.5)
		shove(body, way, 230.0)
		await until(body, [Body.RISES], 8.0)
		var hips := limb(body, "Hips")
		var under := root.world_3d.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(body.who.position + Vector3.UP * 2.0, body.who.position + Vector3.DOWN * 3.0, 1))
		check(under and absf(under.position.y - body.who.position.y) < 0.3, "on a slope, along %s: rises %.2f m off the ground" % [way, body.who.position.y - under.position.y if under else INF])
		check(await until(body, [Body.STANDS], 9.0) > 0.0 and body.who.position.distance_to(hips) < 3.0, "on a slope, along %s: stands" % way)
		gone(body)
	slope.free()
	for case in [[0.1, 0.0], [0.1, PI / 2], [0.1, -PI / 2], [0.1, PI], [0.3, PI / 2], [0.3, -PI / 2]]:
		var wall := solid(Vector3(8, 3, case[0]), far + Vector3(0, 1.5, -1.0))
		body = person("shared", far, case[1])
		body.lie_for = 0.4
		await wait(0.4)
		shove(body, Vector3.FORWARD, 230.0)
		await until(body, [Body.LIES], 3.0)
		var up: float = await until(body, [Body.STANDS], 14.0)
		await wait(0.7)
		check(up > 0.0 and body.who.position.z > -1.0 and bone(body, "Head").z > -1.0 and bone(body, "Head").y > 1.4, "by a wall of %.1f m, turned by %.1f: up after %.1f s, at %.2f m, the wall is at -1" % [case[0], case[1], up, body.who.position.z])
		gone(body)
		wall.free()


# What is drawn does not leap, whatever follows on pain.
func smooth() -> void:
	for then in ["leg", "fall", "shove", "bullet", "die", "nothing"]:
		var body := person("shared")
		await wait(0.4)
		body.pain("Chest", 1.0)
		await wait(0.6)
		match then:
			"leg": body.pain("LeftLowerLeg", 1.0)
			"fall": body.fall()
			"shove": shove(body, Vector3.FORWARD, 80.0)
			"bullet": shove(body, Vector3.FORWARD, 5.0)
			"die": body.die()
		var was := {}
		var leap := 0.0
		var what := ""
		for i in 40:
			for name in ["Head", "LeftHand", "RightHand", "LeftLowerArm", "RightLowerArm"]:
				var now := bone(body, name)
				if was.has(name) and now.distance_to(was[name]) > leap:
					leap = now.distance_to(was[name])
					what = name
				was[name] = now
			await physics_frame
		check(leap < 0.16, "pain, then %s: the %s leaps by %.2f m" % [then, what, leap])
		gone(body)


func settings() -> void:
	# Those who lie are moved by what comes, and `drama` counts for all of it.
	var went := {}
	for how in ["die", "fall", "hit"]:
		for drama in [1.0, 2.0]:
			var body := person("shared")
			body.lie_for = -1.0
			await wait(0.3)
			body.fall(Vector3(0, 0, -1))
			await wait(2.5)
			body.drama = drama
			var lay := limb(body, "Hips")
			match how:
				"die": body.die(Vector3(100, 0, 0))
				"fall": body.fall(Vector3(100, 0, 0))
				"hit": body.hit(limb(body, "Hips"), Vector3.RIGHT, 100.0)
			await wait(1.0)
			went[how + str(drama)] = limb(body, "Hips").x - lay.x
			gone(body)
		check(went[how + "1.0"] > 0.08 and went[how + "2.0"] > went[how + "1.0"] * 1.4, "%s moves one who lies by %.2f m, twice as hard by %.2f" % [how, went[how + "1.0"], went[how + "2.0"]])
	# Layers are the game's.
	var body := person("shared")
	body.layer = 1 << 5
	body.who.collision_layer = 4
	await wait(0.3)
	shove(body, Vector3.FORWARD, 5.0)
	await physics_frame
	check(body.ragdoll.bones.Head.collision_layer & (1 << 5) and not body.ragdoll.bones.Head.collision_layer & (1 << 9), "the limbs lie on the layer that was set: %d" % body.ragdoll.bones.Head.collision_layer)
	await wait(3.5)
	check(body.who.collision_layer == 4, "and the character goes back to its own: %d" % body.who.collision_layer)
	gone(body)
	# A big one stays big.
	body = person("shared")
	body.lie_for = 0.2
	body.who.scale = Vector3.ONE * 1.15
	await wait(0.3)
	body.fall(Vector3(0, 0, -120))
	await until(body, [Body.RISES], 6.0)
	await until(body, [Body.STANDS], 9.0)
	check(absf(body.who.scale.x - 1.15) < 0.01, "a big one stays big: %.2f" % body.who.scale.x)
	gone(body)
	# Made before it is in the world, the skeleton right under the character, and without a neck.
	var who := CharacterBody3D.new()
	var top := skeleton_of("tall")
	var sk: Skeleton3D = top.get_child(0)
	top.remove_child(sk)
	top.free()
	who.add_child(sk)
	sk.set_bone_name(sk.find_bone("Neck"), "Collar")
	var other := Body.new(who, sk, clips) # with turns for a neck that is not there
	who.add_child(other)
	root.add_child(who)
	await wait(0.3)
	check(other.player.is_playing() and sk.get_bone_pose_rotation(sk.find_bone("LeftUpperArm")).angle_to(sk.get_bone_rest(sk.find_bone("LeftUpperArm")).basis.get_rotation_quaternion()) > 0.3, "it moves, wherever the skeleton hangs")
	bodies.append(other)
	other.pain("Chest", 1.0)
	await wait(0.5)
	gone(other)


# One swing meets somebody once, though they turn from one body into fifteen limbs. With the people of the range, joined to the blade by lands.gd.
func swung() -> void:
	var people: Object = load("res://tools/weapons/range_people.gd").new()
	var world := Node3D.new()
	root.add_child(world)
	people.build(world)
	var tick := func(): people.tick(STEP)
	physics_frame.connect(tick)
	await wait(0.4)
	var body: Node = people.all[0]
	var blade: RefCounted = load("res://addons/anka_world/weapons/blade.gd").new(JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/sheets/sabre.json")),
			JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json")))
	var met := [0]
	var counts := [0]
	var lands: Node = load("res://addons/anka_world/weapons/lands.gd").new()
	world.add_child(lands)
	lands.landed.connect(func(_blow, came, _surface): if came.has("part"): counts[0] += 1)
	blade.began.connect(func(_kind, _index): lands.swing())
	blade.struck.connect(func(hit):
		met[0] += 1
		lands.cut(hit))
	for swing in 2:
		blade.attack()
		var eye := Transform3D(Basis.IDENTITY, body.who.global_position + Vector3(0, 1.6, 0.85))
		for i in 60:
			blade.tick(STEP, eye, root.world_3d.direct_space_state)
			await physics_frame
		check(counts[0] == swing + 1, "swing %d of a sabre met %d bodies and counts as %d" % [swing + 1, met[0], counts[0]])
	check(met[0] > 2, "the blade itself meets several: %d" % met[0])
	physics_frame.disconnect(tick)
	world.free()


# Beside a step or a bench, near an edge, and under a table: stands up where there is room, on the ground they lie on, or not yet.
func cramped() -> void:
	var far := Vector3(-60, 0, 0)
	for high in [0.15, 0.45]:
		for i in 6:
			var turn := TAU * i / 6.0
			var bench := solid(Vector3(3, high, 0.8), far + Vector3(0, high * 0.5, -1.15))
			var body := person("shared", far, turn)
			body.lie_for = 0.3
			await wait(0.4)
			shove(body, Vector3.FORWARD, 230.0)
			await until(body, [Body.LIES], 3.0)
			var low := 0.0
			var leap := 0.0
			var was := {}
			for k in roundi(16.0 / STEP):
				await physics_frame
				low = minf(low, body.who.position.y)
				for name in ["Head", "Hips", "LeftFoot", "RightHand"]:
					var now := bone(body, name)
					if was.has(name): leap = maxf(leap, now.distance_to(was[name]))
					was[name] = now
				if body.state == Body.STANDS: break
			check(body.state == Body.STANDS and low > -0.1 and leap < 0.45, "beside %.2f m, turned by %.1f: state %d, %.2f m under the ground, leaps %.2f m" % [high, turn, body.state, -low, leap])
			gone(body)
			bench.free()
	var stage := solid(Vector3(3, 3, 3), far + Vector3(0, 1.5, 0))
	for i in 6:
		var body := person("shared", far + Vector3(0, 3.01, 0.9), TAU * i / 6.0)
		body.lie_for = 0.3
		await wait(0.4)
		body.fall(Vector3(0, 0, 25))
		await until(body, [Body.RISES], 6.0)
		var above := limb(body, "Hips").y > 2.9
		await until(body, [Body.STANDS], 9.0)
		check(not above or body.who.position.y > 2.9, "near an edge, turned by %.1f: lay above and stands at %.2f m" % [TAU * i / 6.0, body.who.position.y])
		gone(body)
	stage.free()
	var body := person("shared", far)
	body.lie_for = 0.3
	await wait(0.4)
	body.fall(Vector3(0, 0, -90))
	await wait(0.9)
	var table := solid(Vector3(5, 0.06, 5), limb(body, "Hips") * Vector3(1, 0, 1) + Vector3.UP * 0.75)
	await wait(5.0)
	check(body.state == Body.LIES and not body.rise() and limb(body, "Head").y < 0.7, "lies under a table: state %d, head %.2f" % [body.state, limb(body, "Head").y])
	table.free()
	check(await until(body, [Body.STANDS], 9.0) > 0.0, "and gets up when it has gone")
	gone(body)
	# Slumped against a wall, the hips high above the ground.
	var wall := solid(Vector3(8, 3, 0.2), far + Vector3(0, 1.5, -1.0))
	body = person("shared", far + Vector3(0, 0, 20))
	await wait(0.2)
	var spot := body._room(far + Vector3(-0.1, 0.7, -0.78), Transform3D(Basis.IDENTITY, far + Vector3(0.3, 0, -0.6)))
	check(spot != Transform3D() and absf(spot.origin.y) < 0.1 and spot.origin.z > -0.67, "slumped against a wall with the hips at 0.7 m: room at %s" % (spot.origin - far))
	gone(body)
	wall.free()
	# `rise` called by the game before `go`, in the same tick.
	for way in [Vector3.RIGHT, Vector3.LEFT]:
		body = person("shared", far)
		body.lie_for = -1.0
		await wait(0.4)
		shove(body, way, 230.0)
		await wait(3.0)
		bodies.erase(body)
		var was := {}
		var leap := 0.0
		for k in 40:
			if k == 5: check(body.rise(), "rises when told")
			body.go(Vector3.ZERO, STEP)
			await physics_frame
			for name in body.ragdoll.bones:
				var now := bone(body, name)
				if was.has(name): leap = maxf(leap, now.distance_to(was[name]))
				was[name] = now
		check(leap < 0.2, "told to rise before `go`: leaps %.2f m" % leap)
		gone(body)
	# On no layer before, on none after, and a layer given meanwhile stays.
	for case in [[0, -1, 0], [1, 8, 8]]:
		body = person("shared", far)
		body.who.collision_layer = case[0]
		await wait(0.3)
		shove(body, Vector3.FORWARD, 5.0)
		if case[1] >= 0: body.who.collision_layer = case[1]
		body.layer = 1 << 6
		await physics_frame
		check(body.ragdoll.bones.Head.collision_mask & (1 << 6), "limbs meet each other on the new layer")
		await wait(3.5)
		check(body.who.collision_layer == case[2], "on layer %d before, %d given, %d after" % [case[0], case[1], body.who.collision_layer])
		gone(body)
