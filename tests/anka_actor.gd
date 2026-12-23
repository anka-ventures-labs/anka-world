extends SceneTree
# People made of parts, on two made-up bodies of different build, headless:
# what a garment hides, dyes and pieces, then every contact the actor solves,
# in millimetres. Needs no scan: bodies, clips and measures are built here.
const Part := preload("res://addons/anka_world/people/part.gd")
const People := preload("res://addons/anka_world/people/people.gd")
const Props := preload("res://addons/anka_world/people/props.gd")
const FOLDER := "user://anka_actor_fixture"
const SIDES := ["Left", "Right"]
const FINGERS := {"Index": 0.027, "Middle": 0.009, "Ring": -0.009, "Little": -0.027}
const PHALANX := ["Proximal", "Intermediate", "Distal"]
const LOOKS := {"small": 0.92, "large": 1.1}
var failed := false
var worst := {}
var names: Array[String] = []
var parents: Array[int] = []
var places: Array[Vector3] = []
var poses: Array[Transform3D] = []


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


func note(what: String, millimetres: float, limit: float) -> void:
	worst[what] = maxf(worst.get(what, 0.0), absf(millimetres))
	check(absf(millimetres) <= limit, "%s is off by %.1f mm, limit %.1f" % [what, millimetres, limit])


func bone(name: String, up: String, at: Vector3) -> void:
	names.append(name)
	parents.append(names.find(up))
	places.append(at)


func ring(centre: Vector3, along: Vector3, radius: float, count := 8) -> Array:
	var u := along.cross(Vector3(0.3, 0.2, 1.0)).normalized()
	var v := along.normalized().cross(u)
	return range(count).map(func(i): return centre + (u * cos(TAU * i / count) + v * sin(TAU * i / count)) * radius)


func plain(points: Array) -> Array:
	return points.map(func(p): return [p.x, p.y, p.z])


## A body of size k in the rest pose: bones, skin points and measures.
func body(name: String, k: float) -> Resource:
	names.clear()
	parents.clear()
	places.clear()
	bone("Hips", "", Vector3(0, 0.9, 0) * k)
	bone("Spine", "Hips", Vector3(0, 1.02, 0) * k)
	bone("Chest", "Spine", Vector3(0, 1.14, 0) * k)
	bone("UpperChest", "Chest", Vector3(0, 1.26, 0) * k)
	bone("Neck", "UpperChest", Vector3(0, 1.42, 0) * k)
	bone("NeckTwist", "Neck", Vector3(0, 1.46, 0) * k)
	bone("Head", "Neck", Vector3(0, 1.5, 0.01) * k)
	bone("LeftEye", "Head", Vector3(0.031, 1.57, 0.08) * k)
	bone("RightEye", "Head", Vector3(-0.031, 1.57, 0.08) * k)
	var tips := {}
	var measures := {"lips": plain([Vector3(0, 1.505, 0.105) * k])[0], "thigh": [0.08 * k, 0.05 * k], "seat": 0.204 * k, "back": 0.1 * k}
	for side in SIDES:
		var x := 1.0 if side == "Left" else -1.0
		var arm := Vector3(0.851 * x, -0.524, 0)
		var palm := Vector3(-0.524 * x, -0.851, 0)
		var shoulder := Vector3(0.17 * x, 1.38, 0) * k
		bone(side + "Shoulder", "UpperChest", Vector3(0.03 * x, 1.36, 0) * k)
		bone(side + "UpperArm", side + "Shoulder", shoulder)
		for i in 2: bone(side + "UpperArmTwist%d" % i, side + "UpperArm", shoulder + arm * 0.07 * (i + 1) * k)
		bone(side + "LowerArm", side + "UpperArm", shoulder + arm * 0.28 * k)
		for i in 2: bone(side + "LowerArmTwist%d" % (i + 1), side + "LowerArm", shoulder + arm * (0.36 + 0.08 * i) * k)
		var wrist := shoulder + arm * 0.53 * k
		bone(side + "Hand", side + "LowerArm", wrist)
		var skin := {"Hand": []}
		for i in 5:
			for j in 5: skin.Hand.append(wrist + (arm * (0.02 + 0.018 * i) + Vector3.BACK * 0.018 * (j - 2) + palm * 0.013) * k)
		for finger in FINGERS:
			var at: Vector3 = wrist + (arm * 0.09 + Vector3.BACK * FINGERS[finger]) * k
			var up: String = side + "Hand"
			for i in 3:
				bone(side + finger + PHALANX[i], up, at)
				up = side + finger + PHALANX[i]
				var length: float = [0.042, 0.026, 0.022][i] * k
				skin[finger + PHALANX[i]] = ring(at + arm * length * 0.35, arm, 0.008 * k) + ring(at + arm * length * 0.9, arm, 0.007 * k)
				at += arm * length
			tips[side + finger] = plain([at])[0]
		var thumb: Vector3 = wrist + (arm * 0.02 + Vector3.BACK * 0.02 + palm * 0.005) * k
		var line := (arm * 0.7 + Vector3.BACK * 0.7).normalized()
		var from: String = side + "Hand"
		for i in 3:
			bone(side + "Thumb" + ["Metacarpal", "Proximal", "Distal"][i], from, thumb)
			from = side + "Thumb" + ["Metacarpal", "Proximal", "Distal"][i]
			skin["Thumb" + ["Metacarpal", "Proximal", "Distal"][i]] = ring(thumb + line * 0.02 * k, line, 0.009 * k)
			thumb += line * [0.04, 0.032, 0.026][i] * k
		tips[side + "Thumb"] = plain([thumb])[0]
		var hip := Vector3(0.09 * x, 0.86, 0) * k
		bone(side + "UpperLeg", "Hips", hip)
		for i in 2: bone(side + "UpperLegTwist%d" % i, side + "UpperLeg", hip + Vector3(0, -0.12 * (i + 1), 0) * k)
		bone(side + "LowerLeg", side + "UpperLeg", Vector3(0.09 * x, 0.47, 0.01) * k)
		bone(side + "LowerLegTwist", side + "LowerLeg", Vector3(0.09 * x, 0.3, 0) * k)
		bone(side + "Foot", side + "LowerLeg", Vector3(0.09 * x, 0.08, -0.02) * k)
		bone(side + "Toes", side + "Foot", Vector3(0.09 * x, 0.03, 0.1) * k)
		for finger in skin: skin[finger] = plain(skin[finger])
		measures[side] = {"palm": plain([palm])[0], "depth": 0.013 * k, "skin": skin, "heel": [0.09 * x * k, 0, -0.06 * k], "ball": [0.09 * x * k, 0, 0.1 * k], "toe": [0.09 * x * k, 0, 0.15 * k]}
	measures.sits = []
	for side in SIDES:
		for i in 6:
			var spot: Vector3 = places[names.find(side + "UpperLeg")] + Vector3(0, -0.03 * i, -0.075) * k
			measures.sits.append([spot.x, spot.y, spot.z, side + "UpperLeg", 1.0, "Hips"])
	var part := Part.new()
	part.about = {"kind": "body", "name": name, "bones": names.duplicate(), "parents": parents.duplicate(), "at": plain(places), "tips": tips,
		"height": 1.7 * k, "surfaces": ["head", "body"], "textures": {}, "measures": measures, "iris": [0.5, 0.5, 30.0, 0.006]}
	part.surfaces = {"head": lump(["Head"], 0.09 * k), "body": lump(names.filter(func(n): return n != "Head" and not "Eye" in n), 0.02 * k)}
	for id in part.surfaces: part.ids[id] = PackedInt32Array(range(part.surfaces[id].arrays[Mesh.ARRAY_VERTEX].size()))
	part.surfaces.head.shapes = {"blink_l": part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].duplicate(), "blink_r": part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].duplicate()}
	return part


## One small eight-sided solid on each bone.
func lump(on: Array, size: float) -> Dictionary:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var at := PackedVector3Array()
	var normal := PackedVector3Array()
	var index := PackedInt32Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for n in on:
		var first := at.size()
		for way in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
			at.append(places[names.find(n)] + way * size)
			normal.append(way)
			bones.append_array([names.find(n), 0, 0, 0])
			weights.append_array([1.0, 0.0, 0.0, 0.0])
		for t in [[0, 2, 4], [4, 2, 1], [1, 2, 5], [5, 2, 0], [4, 3, 0], [1, 3, 4], [5, 3, 1], [0, 3, 5]]:
			for v in t: index.append(first + v)
	var uv := PackedVector2Array()
	uv.resize(at.size())
	var tangent := PackedFloat32Array()
	for v in at.size(): tangent.append_array([1.0, 0.0, 0.0, 1.0])
	var color := PackedColorArray()
	for v in at.size(): color.append(Color(1, 0, 0, 0))
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = normal
	arrays[Mesh.ARRAY_TANGENT] = tangent
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_COLOR] = color
	arrays[Mesh.ARRAY_INDEX] = index
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	return {"arrays": arrays, "shapes": {}, "lods": {}}


## A clip from functions of time: turns {bone: f(t) -> Quaternion} and hips f(t).
func clip(length: float, hips: Callable, turns: Dictionary, loop := true) -> Animation:
	var out := Animation.new()
	out.length = length
	out.loop_mode = Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
	var track := out.add_track(Animation.TYPE_POSITION_3D)
	out.track_set_path(track, "Skeleton3D:Hips")
	var steps := 30
	for i in steps + 1: out.position_track_insert_key(track, length * i / steps, hips.call(float(i) / steps))
	if not turns.has("Hips"): turns.Hips = func(_t): return Quaternion.IDENTITY
	for n in turns:
		track = out.add_track(Animation.TYPE_ROTATION_3D)
		out.track_set_path(track, "Skeleton3D:" + n)
		for i in steps + 1: out.rotation_track_insert_key(track, length * i / steps, turns[n].call(float(i) / steps))
	return out


func about_x(angle: float) -> Quaternion:
	return Quaternion(Vector3.RIGHT, angle)


func clips() -> Resource:
	var part := Part.new()
	part.clips = AnimationLibrary.new()
	var stand := func(_t): return Vector3(0, 0.995, 0)
	var down := func(_t): return Vector3(0, 0.64, 0)
	var sitting := {}
	for side in SIDES:
		sitting[side + "UpperLeg"] = func(_t): return about_x(-1.5)
		sitting[side + "LowerLeg"] = func(_t): return about_x(1.5)
		sitting[side + "UpperArm"] = func(_t): return Quaternion(Vector3.BACK, -0.9 if side == "Left" else 0.9)
	var still := {"Neck": func(_t): return Quaternion.IDENTITY, "Head": func(_t): return Quaternion.IDENTITY}
	var walk := {}
	for side in SIDES:
		var phase := 0.0 if side == "Left" else 0.5
		walk[side + "UpperLeg"] = func(t): return about_x(-0.4 * cos(TAU * (t + phase)))
		walk[side + "LowerLeg"] = func(t): return about_x(0.5 * maxf(-sin(TAU * (t + phase)), 0.0))
	var bearing := PackedByteArray()
	for i in 31:
		var t := i / 30.0
		var left := 1 if fposmod(t, 1.0) < 0.45 else 0
		var right := 1 if fposmod(t + 0.5, 1.0) < 0.45 else 0
		bearing.append_array([left, left, right, right])
	var board := sitting.duplicate()
	for n in board: board[n] = func(t): return Quaternion.IDENTITY.slerp(sitting[n].call(1.0), smoothstep(0.3, 1.0, t))
	board.Hips = func(t): return Quaternion(Vector3.UP, PI / 2 * t)
	var all := {"Idle": clip(2, stand, still.duplicate()), "Walk": clip(1, stand, walk), "Run": clip(0.7, stand, walk.duplicate()), "Sit": clip(2, down, sitting.duplicate()),
		"Seat": clip(2, down, sitting.duplicate()), "Drink": clip(3, stand, still.duplicate(), false), "Jump": clip(1, stand, {}, false),
		"BoardIn": clip(3, func(t): return Vector3(-0.15 * t, lerpf(0.995, 0.64, smoothstep(0.3, 1.0, t)), 0.8 * t), board, false)}
	var info := {}
	for n in all:
		part.clips.add_animation(n, all[n])
		info[n] = {"fps": 30.0, "frames": 31, "loop": true, "down": PackedByteArray()}
	info.Walk.merge({"stride": 1.3, "speed": 1.3, "down": bearing}, true)
	info.Run.merge({"stride": 1.9, "speed": 1.9 / 0.7}, true)
	info.Drink.marks = [0.1, 0.3, 0.6, 0.8]
	info.Jump.marks = [0.0, 0.4, 0.6, 1.0]
	part.about = {"kind": "clips", "clips": info}
	return part


func fixture() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FOLDER + "/game"))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FOLDER + "/textures"))
	for name in LOOKS:
		ResourceSaver.save(body(name, LOOKS[name]), "%s/game/body.%s.res" % [FOLDER, name])
		var shirt := Part.new()
		shirt.surfaces = {"cloth": lump(["Chest", "UpperChest", "Spine"], 0.12)}
		shirt.ids = {"cloth": PackedInt32Array(range(18))}
		shirt.cover.resize(names.size() * 6)
		shirt.rim.resize(names.size() * 6)
		# Hides the lumps on spine and chest; the upper chest lies near its edge.
		var bare := names.filter(func(n): return n != "Head" and not "Eye" in n)
		for n in ["Spine", "Chest", "UpperChest"]:
			for v in 6:
				shirt.cover[bare.find(n) * 6 + v] = 1
				shirt.rim[bare.find(n) * 6 + v] = 5 if n == "UpperChest" else 60
		shirt.about = {"kind": "garment", "name": "shirt", "slot": "top", "textures": {"cloth": "shirt"}, "lift": 0.0}
		ResourceSaver.save(shirt, "%s/game/garment.shirt.%s.res" % [FOLDER, name])
		var shoes := Part.new()
		shoes.surfaces = {"cloth": lump(["LeftFoot", "RightFoot"], 0.05)}
		shoes.ids = {"cloth": PackedInt32Array(range(12))}
		shoes.cover.resize(names.size() * 6)
		shoes.rim.resize(names.size() * 6)
		shoes.about = {"kind": "garment", "name": "shoes", "slot": "feet", "textures": {"cloth": "shoes"}, "lift": 0.024}
		ResourceSaver.save(shoes, "%s/game/garment.shoes.%s.res" % [FOLDER, name])
		var hat := Part.new()
		hat.surfaces = {"felt": lump(["Head"], 0.1)}
		for slot in [Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS]: hat.surfaces.felt.arrays[slot] = null
		hat.about = {"kind": "piece", "name": "hat", "bone": "Head", "materials": {"felt": {"color": "#202020", "dye": true}}}
		ResourceSaver.save(hat, "%s/game/piece.hat.%s.res" % [FOLDER, name])
	ResourceSaver.save(clips(), FOLDER + "/game/clips.f.res")


func settle(frames := 4) -> void:
	for i in frames: await process_frame


## Places of the skin of one hand, by finger, in world space.
func skin(who: Node3D, side: String) -> Dictionary:
	var out := {}
	var points: Dictionary = who.about.measures[side].skin
	for id in points:
		var b: int = who._bone[side + id]
		out[id] = points[id].map(func(p): return who.rig.global_transform * poses[b] * (Vector3(p[0], p[1], p[2]) - who._rest[b]))
	return out


func holds(who: Node3D, side: String, away: Callable, what: String, limit: float) -> void:
	var near := {}
	for id in skin(who, side):
		var part: String = id if id == "Hand" else ["Thumb", "Index", "Middle", "Ring", "Little"].filter(func(f): return id.begins_with(f))[0]
		for p in skin(who, side)[id]: near[part] = minf(near.get(part, INF), away.call(p))
	for part in near:
		if part != "Thumb": note("%s, %s" % [what, "palm" if part == "Hand" else "fingers"], near[part] * 1000, limit)
		else: check(near[part] > -0.009, "%s: thumb %.1f mm inside" % [what, near[part] * 1000])


func sole(who: Node3D, side: String, point: String) -> Vector3:
	var b: int = who._bone[side + "Foot"]
	var m: Array = who.about.measures[side][point]
	return who.rig.global_transform * poses[b] * (Vector3(m[0], -who.lift, m[2]) - who._rest[b])


func make(people: RefCounted, name: String) -> Node3D:
	var who: Node3D = people.person({"body": name, "top": "shirt", "feet": "shoes", "dye": {"top": Color(0.2, 0.3, 0.6)}, "wear": ["hat"]})
	root.add_child(who)
	who._solver.modification_processed.connect(func():
		poses.clear()
		for i in who.rig.get_bone_count(): poses.append(who.rig.get_bone_global_pose(i)))
	return who


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	fixture()
	var people := People.new(FOLDER, "game")
	check(people.names("body").size() == 2 and people.names("garment").size() == 2, "The library lists the wrong names")
	for name in LOOKS:
		await dressed(people, name)
		await driving(people, name)
		await drinking(people, name)
		await walking(people, name)
		await handing(people, name)
		await boarding(people, name)
	if not failed: print("ANKA ACTOR OK, worst in mm: ", ", ".join(worst.keys().map(func(k): return "%s %.1f" % [k, worst[k]])))
	quit(1 if failed else 0)


func dressed(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	await settle()
	var bare: MeshInstance3D = who.rig.get_node("Body")
	var arrays := bare.mesh.surface_get_arrays(0)
	var on := names.filter(func(n): return n != "Head" and not "Eye" in n)
	check(arrays[Mesh.ARRAY_INDEX].size() / 3 == (on.size() - 2) * 8, "Two covered lumps should be gone, one near the edge should stay")
	check(arrays[Mesh.ARRAY_COLOR][on.find("UpperChest") * 6].a > 0.9 and arrays[Mesh.ARRAY_COLOR][on.find("Neck") * 6].a < 0.1, "Skin near the edge of cloth should be drawn in, bare skin not")
	var cloth: ShaderMaterial = who.rig.get_node("Top").get_active_material(0)
	check(cloth.get_shader_parameter("dye").a == 1.0 and is_equal_approx(cloth.get_shader_parameter("dye").b, 0.6), "The dye did not reach the cloth")
	var hat: Node3D = who.rig.get_node("Hat")
	check(hat.global_position.distance_to(who.rig.global_transform * poses[who._bone.Head].origin) < 0.001, "The hat is not on the head")
	check(who.materials().size() >= 4, "Too few materials to bind to a place")
	who.look(Vector3(1.2, 1.6, 2.0))
	await settle(60)
	var ahead: Vector3 = poses[who._bone.Head].basis.z
	check(ahead.x > 0.15, "The head does not turn to what is looked at")
	var low := INF
	for side in SIDES: low = minf(low, sole(who, side, "heel").y)
	note("standing soles on the floor", low * 1000, 1.0)
	who.free()


func driving(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var props := Node3D.new()
	root.add_child(props)
	Props.scene("car", props, who)
	for side in SIDES: who.hands[side].weight = 1.0
	await settle(90)
	var rim: Node3D = props.get_node("Car/Wheel")
	for angle in [-0.75, -0.3, 0.0, 0.3, 0.75]:
		Props.steer(props, angle)
		await settle()
		for side in SIDES:
			holds(who, side, func(p):
				var q: Vector3 = rim.global_transform.affine_inverse() * p
				return Vector2(Vector2(q.x, q.y).length() - Props.CAR.radius, q.z).length() - Props.CAR.section, "hand on the wheel", 8.0)
	for side in SIDES: note("sole on the pedal", sole(who, side, "ball").distance_to(props.get_node("Car").global_transform * Props.CAR.pedals[side]) * 1000, 2.0)
	var seat: Transform3D = (who.seat.global_transform * who.seat_at).affine_inverse()
	var low := INF
	for p in who.about.measures.sits:
		var b: int = who._bone[p[3]]
		var at: Vector3 = seat * who.rig.global_transform * poses[b] * (Vector3(p[0], p[1], p[2]) - who._rest[b])
		if absf(at.z) < 0.12: low = minf(low, at.y)
	note("hips on the seat", low * 1000, 2.0)
	props.free()
	who.free()


func drinking(people: RefCounted, name: String) -> void:
	for place in ["cup", "cup chair"]:
		var who := make(people, name)
		var props := Node3D.new()
		root.add_child(props)
		Props.scene(place, props, who)
		if place == "cup": who.play("Idle", 0.0)
		await settle(40)
		var held: Node3D = props.get_node("Cup")
		check(held.global_basis.y.dot(Vector3.UP) > 0.999, "A carried cup is not level")
		holds(who, "Right", func(p):
			var q: Vector3 = held.global_transform.affine_inverse() * p
			return Vector2(q.x, q.z).length() - Props.CUP.radius, "hand round the cup", 8.0)
		who.sip_at(0.5)
		await settle()
		var m: Array = who.about.measures.lips
		var lips: Vector3 = who.rig.global_transform * poses[who._bone.Head] * (Vector3(m[0], m[1], m[2]) - who._at("Head"))
		note("rim to lips", held.global_transform.translated_local(Props.CUP.rim + Vector3(0, 0, -Props.CUP.mouth)).origin.distance_to(lips) * 1000, 1.0)
		check(held.global_basis.y.dot(Vector3.UP) < 0.85, "The cup is not tipped to drink")
		props.free()
		who.free()


## The foot that bears weight must not slide, though this clip's speed is only roughly right.
func walking(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	who.play("Walk", 0.0)
	var old := {}
	for i in 60:
		who.player.seek(fposmod(i / 60.0, 1.0), true)
		who.position.z = who.speed_of("Walk") * i / 60.0
		await settle(2)
		for side in SIDES:
			var step: Dictionary = who._steps.get(side, {})
			var now := sole(who, side, "ball")
			if step.get("on", "") == "ball" and old.has(side): note("standing foot, slip in a frame", Vector2(now.x - old[side].x, now.z - old[side].z).length() * 1000, 1.5)
			if step.get("on", "") == "ball": old[side] = now
			else: old.erase(side)
			check(minf(now.y, sole(who, side, "heel").y) > -0.001, "A sole went %.1f mm into the floor" % (-now.y * 1000))
	who.free()


func handing(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Idle", 0.0)
	var held := Props.cup()
	root.add_child(held)
	held.position = Vector3(-0.15, 1.02, 0.5)
	var done := []
	who.finished.connect(func(what): done.append(what))
	who.pick_up(held, Transform3D(Basis(), Props.CUP.grip), Props.CUP.radius, {"rim": Props.CUP.rim, "mouth": Props.CUP.mouth, "seconds": 0.2})
	for i in 400:
		await process_frame
		if "PickUp" in done: break
	check("PickUp" in done and held.position.distance_to(Vector3(-0.15, 1.02, 0.5)) > 0.05, "The cup was not picked up")
	var place := Transform3D(Basis(), Vector3(-0.1, 1.02, 0.55))
	who.put_down(place, "Right", 0.2)
	for i in 400:
		await process_frame
		if "PutDown" in done: break
	await settle(30)
	note("cup set down", held.global_position.distance_to(place.origin) * 1000, 1.0)
	held.free()
	who.free()


func boarding(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var car := Props.car()
	root.add_child(car)
	car.position = Vector3(3, 0, 1)
	car.rotation.y = 0.7
	var stand: Transform3D = who.stand_point(car, Props.driver())
	who.board(car, Props.driver(), 0.0)
	await settle()
	var hips: Vector3 = who.rig.global_transform * poses[0].origin
	note("boarding starts where it says", Vector2(hips.x - stand.origin.x, hips.z - stand.origin.z).length() * 1000, 2.0)
	who.board(car, Props.driver(), 1.0)
	await settle()
	var before: Vector3 = who.rig.global_transform * poses[0].origin
	who.sit(car, Props.driver(), "Seat")
	await settle(60)
	note("boarding ends on the seat", (who.rig.global_transform * poses[0].origin).distance_to(before) * 1000, 40.0)
	car.free()
	who.free()
