extends SceneTree
# People made of parts, on two made-up bodies of different build, headless:
# what a garment hides, dyes and pieces, then every contact the actor solves,
# in millimetres. Needs no scan: bodies, clips and measures are built here.
const Part := preload("res://addons/anka_world/people/part.gd")
const People := preload("res://addons/anka_world/people/people.gd")
const Pack := preload("res://tools/people/godot/pack.gd")
const Props := preload("res://addons/anka_world/people/props.gd")
const FOLDER := "user://anka_actor_fixture"
## How far ahead of the toes' joint the made shoe still bends.
const BENDS := 0.03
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
var placed := Transform3D.IDENTITY
## Seconds of the game, so that the test may run as fast as it can: --fixed-fps 60.
var clock := 0.0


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
	bone("Spine0", "Hips", Vector3(0, 0.96, 0) * k)          # bones between those that an actor knows by name, as real skeletons have them
	bone("Spine", "Spine0", Vector3(0, 1.02, 0) * k)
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
	# The head's points come after the body's, so that trousers do not hide it.
	var count: int = part.surfaces.body.arrays[Mesh.ARRAY_VERTEX].size()
	part.ids = {"body": PackedInt32Array(range(count)), "head": PackedInt32Array(range(count, count + part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].size()))}
	part.surfaces.head.shapes = {"jaw": part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].duplicate(), "smile": part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].duplicate(), "purse": part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].duplicate(), "blink_l": part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].duplicate(), "blink_r": part.surfaces.head.arrays[Mesh.ARRAY_VERTEX].duplicate()}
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
	var stands := {"stand": true, "feet": [0.09, 0.02, 0.1, -0.09, 0.02, -0.1]}
	var info := {}
	# A quarter turn to the left that also steps ahead, on root motion.
	all.TurnLeft = clip(0.4, stand, {}, false)
	for type in [Animation.TYPE_POSITION_3D, Animation.TYPE_ROTATION_3D]: all.TurnLeft.track_set_path(all.TurnLeft.add_track(type), ".")
	for i in 11:
		all.TurnLeft.position_track_insert_key(all.TurnLeft.get_track_count() - 2, 0.04 * i, Vector3(0, 0, 0.03 * i))
		all.TurnLeft.rotation_track_insert_key(all.TurnLeft.get_track_count() - 1, 0.04 * i, Quaternion(Vector3.UP, PI / 20 * i))
	for i in 3: all["Fidget%d" % i] = clip(0.08, stand, {}, false)
	all.Rest = clip(0.5, stand, {})
	var alight := {}
	for n in board: alight[n] = func(t): return board[n].call(1.0 - t)
	all.BoardOut = clip(3, func(t): return Vector3(-0.15 * (1 - t), lerpf(0.995, 0.64, smoothstep(0.3, 1.0, 1 - t)), 0.8 * (1 - t)), alight, false)
	all.Sway = clip(0.9, stand, {})
	var bow := {}
	for n in sitting: bow[n] = func(t): return Quaternion.IDENTITY.slerp(sitting[n].call(1.0), smoothstep(0.1, 0.9, t))
	all.SitDown = clip(0.6, func(t): return Vector3(0, lerpf(0.995, 0.64, smoothstep(0.1, 0.9, t)), -0.45 * t), bow, false)
	var up := {}
	for n in sitting: up[n] = func(t): return Quaternion.IDENTITY.slerp(sitting[n].call(1.0), 1.0 - smoothstep(0.1, 0.9, t))
	all.Rise = clip(0.6, func(t): return Vector3(0, lerpf(0.64, 0.995, smoothstep(0.1, 0.9, t)), 0.45 * t), up, false)
	# Hands that hang into the thighs of a sitter, and one that is lifted.
	var sunk := sitting.duplicate()
	for side in SIDES:
		var x := 1.0 if side == "Left" else -1.0
		sunk[side + "UpperArm"] = func(_t): return Quaternion(Vector3(0.851 * x, -0.524, 0).normalized(), Vector3(-0.16 * x, -0.87, 0.42).normalized())
	all.Sunk = clip(1, down, sunk)
	var lifted := sunk.duplicate()
	lifted["RightUpperArm"] = func(_t): return Quaternion(Vector3(-0.851, -0.524, 0).normalized(), Vector3(0, 0.2, 1).normalized())
	all.Lifted = clip(1, down, lifted)
	for n in all:
		part.clips.add_animation(n, all[n])
		info[n] = {"fps": 30.0, "frames": 31, "loop": true, "down": PackedByteArray()}
	info.Walk.merge({"stride": 1.3, "speed": 1.3, "down": bearing}, true)
	info.Run.merge({"stride": 1.9, "speed": 1.9 / 0.7}, true)
	info.TurnLeft.merge({"turns": PI / 2, "goes": [0.0, 0.3], "loop": false, "down": bearing}, true)
	for i in 3: info["Fidget%d" % i].merge({"group": "idle", "loop": false}, true)
	info.Sway.group = "sway"
	for n in ["Sit", "Seat", "Sunk", "Lifted"]: info[n].seat = "chair"
	info.Lifted.group = "sit idle"
	info.Rest.merge(stands)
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
		# Trousers with a made-up band above them that reaches the shirt's edge, and a vest tucked into both.
		var trousers := Part.new()
		trousers.surfaces = {"cloth": lump(["Hips"], 0.12), "band": lump(["Spine", "UpperChest"], 0.12)}
		trousers.ids = {"cloth": lumps(bare, ["Hips"]), "band": lumps(bare, ["Spine", "UpperChest"])}
		for pair in [["cover", "rim", ["Hips", "Spine"]], ["cover_low", "rim_low", ["Hips"]]]:
			var cover := PackedByteArray()
			var rim := PackedByteArray()
			cover.resize(names.size() * 6)
			rim.resize(names.size() * 6)
			for v in lumps(bare, pair[2]):
				cover[v] = 1
				rim[v] = 200
			trousers.set(pair[0], cover)
			trousers.set(pair[1], rim)
		trousers.about = {"kind": "garment", "name": "trousers", "slot": "legs", "textures": {"cloth": "trousers"}, "lift": 0.0}
		ResourceSaver.save(trousers, "%s/game/garment.trousers.%s.res" % [FOLDER, name])
		var vest := Part.new()
		vest.surfaces = {"cloth": lump(["Hips", "Spine", "Chest"], 0.06)}
		vest.ids = {"cloth": lumps(bare, ["Hips", "Spine", "Chest"])}
		vest.cover.resize(names.size() * 6)
		vest.rim.resize(names.size() * 6)
		vest.about = {"kind": "garment", "name": "vest", "slot": "under", "textures": {"cloth": "vest"}, "lift": 0.0}
		ResourceSaver.save(vest, "%s/game/garment.vest.%s.res" % [FOLDER, name])
		var shoes := Part.new()
		shoes.surfaces = {"cloth": lump(["LeftFoot", "RightFoot"], 0.05)}
		# A sole: heel, ball, and a place ahead of the toes' joint that goes half with the foot, half with the toes.
		var made: Array = shoes.surfaces.cloth.arrays
		var count: int = made[Mesh.ARRAY_VERTEX].size()
		for side in SIDES:
			var toes: Vector3 = places[names.find(side + "Toes")]
			for z: float in [-0.06 * LOOKS[name], 0.1 * LOOKS[name], toes.z + BENDS]:
				var share := 0.5 if z > toes.z else 0.0
				for slot in made.size():
					if made[slot] == null or slot == Mesh.ARRAY_INDEX: continue
					var values: Variant = made[slot]
					values.append_array(made[slot].slice(0, made[slot].size() / count))
					made[slot] = values
				count += 1
				made[Mesh.ARRAY_VERTEX][count - 1] = Vector3(toes.x, -0.024, z)
				for k in 4:
					made[Mesh.ARRAY_BONES][count * 4 - 4 + k] = [names.find(side + "Foot"), names.find(side + "Toes"), 0, 0][k]
					made[Mesh.ARRAY_WEIGHTS][count * 4 - 4 + k] = [1.0 - share, share, 0.0, 0.0][k]
		shoes.ids = {"cloth": PackedInt32Array(range(count))}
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


## The skin points of the lumps on these bones.
func lumps(bare: Array, on: Array) -> PackedInt32Array:
	var out := PackedInt32Array()
	for n in on:
		for v in 6: out.append(bare.find(n) * 6 + v)
	return out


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
		placed = who.rig.global_transform
		for i in who.rig.get_bone_count(): poses.append(who.rig.get_bone_global_pose(i)))
	return who


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	fixture()
	process_frame.connect(func(): clock += root.get_process_delta_time())
	var people := People.new(FOLDER, "game")
	check(people.names("body").size() == 2 and people.names("garment").size() == 4, "The library lists the wrong names")
	for name in LOOKS:
		await dressed(people, name)
		await changing(people, name)
		tucked(people, name)
		await driving(people, name)
		await drinking(people, name)
		await walking(people, name)
		await handing(people, name)
		await boarding(people, name)
		await turning(people, name)
		await idling(people, name)
		await stepping(people, name)
		await bearing(people, name)
		await seating(people, name)
		await resting(people, name)
		await feeling(people, name)
		await standing_on(people, name)
		await reaching(people, name)
		await moving(people, name)
		await breaking_off(people, name)
		await answering(people, name)
		await growing(people, name)
		await losing(people, name)
		await keeping_busy(people, name)
		await holding_still(people, name)
		await from_afar(people, name)
	await describing(people)
	pictures(people)
	thinning()
	if not failed: print("ANKA ACTOR OK, worst in mm: ", ", ".join(worst.keys().map(func(k): return "%s %.1f" % [k, worst[k]])))
	quit(1 if failed else 0)


## A shirt must reach down to the trousers that are really drawn.
func tucked(people: RefCounted, name: String) -> void:
	for top in [false, true]:
		var look := {"body": name, "under": "vest", "legs": "trousers"}
		if top: look.top = "shirt"
		var who: Node3D = people.person(look)
		var drawn := {}
		var index: PackedInt32Array = who.rig.get_node("Under").mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] if who.rig.has_node("Under") else PackedInt32Array()
		for v in index: drawn[["Hips", "Spine", "Chest"][v / 6]] = true
		var skin: PackedInt32Array = who.rig.get_node("Body").mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
		var spine := names.filter(func(n): return n != "Head" and not "Eye" in n).find("Spine")
		var bare: bool = Array(skin).any(func(v): return v / 6 == spine)
		check(not drawn.has("Hips"), "A shirt inside trousers should not be drawn")
		if top: check(who.rig.has_node("Legs Band") and not drawn.has("Spine") and not bare, "Under a top the made-up band should be drawn and hide the shirt")
		else: check(not who.rig.has_node("Legs Band") and drawn.has("Spine") and bare, "Without a top the band should be gone, and the shirt and skin behind it drawn")
		who.free()


func dressed(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	await settle()
	var bare: MeshInstance3D = who.rig.get_node("Body")
	var arrays := bare.mesh.surface_get_arrays(0)
	var on := names.filter(func(n): return n != "Head" and not "Eye" in n)
	check(arrays[Mesh.ARRAY_INDEX].size() / 3 == (on.size() - 2) * 8, "Two covered lumps should be gone, one near the edge should stay")
	check(is_equal_approx(snappedf(arrays[Mesh.ARRAY_COLOR][on.find("UpperChest") * 6].a, 0.01), 0.42) and arrays[Mesh.ARRAY_COLOR][on.find("Neck") * 6].a < 0.1, "Skin 5 mm inside the edge of cloth should be drawn in by 5 of 12 parts, bare skin not at all")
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
			var bends := Vector3(who._at(side + "Toes").x, -who.lift, who._at(side + "Toes").z + BENDS)
			var ends: Array = [side + "Foot", side + "Toes"].map(func(n): return poses[who._bone[n]] * (bends - who._at(n)))
			note("bend of the sole in the floor", minf((who.rig.global_transform * ((ends[0] + ends[1]) * 0.5)).y, 0.0) * 1000, 1.5)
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
	# So high that the feet of the clip stand on the ground: hips lie higher over thighs that slope down.
	car.position = Vector3(3, 0.368 * LOOKS[name] - Props.CAR.seat.y, 1)
	car.rotation.y = 0.7
	var stand: Transform3D = who.stand_point(car, Props.driver())
	who.board(car, Props.driver(), 0.0)
	await settle()
	var hips: Vector3 = who.rig.global_transform * poses[0].origin
	note("boarding starts where it says", Vector2(hips.x - stand.origin.x, hips.z - stand.origin.z).length() * 1000, 2.0)
	who.board(car, Props.driver(), 1.0)
	for i in 4:
		who.snap()           # the seat gives way over the last quarter, here at once
		await settle(1)
	var before: Vector3 = who.rig.global_transform * poses[0].origin
	who.sit(car, Props.driver(), "Seat")
	await seconds(0.8)
	note("boarding ends on the seat", (who.rig.global_transform * poses[0].origin).distance_to(before) * 1000, 2.0)
	# And out again: from the wheel, not with it.
	var props := Node3D.new()
	root.add_child(props)
	Props.scene("car", props, who)
	var other: Node3D = props.get_node("Car")
	await seconds(0.6)
	check(who.hands.size() == 2 and who.soles.size() == 2, "Nobody is driving")
	var from: Vector3 = who.rig.global_transform * poses[0].origin
	who.board(other, Props.driver(), 0.0, "BoardOut")
	await settle(1)
	note("getting out begins in the seat", (who.rig.global_transform * poses[0].origin).distance_to(from) * 1000, 3.0)
	for i in 40:
		who.board(other, Props.driver(), i / 39.0, "BoardOut")
		await seconds(0.015)
	check(who.hands.is_empty() and who.soles.is_empty(), "Hands and feet stayed on wheel and pedals: %s %s" % [who.hands.keys(), who.soles.keys()])
	var out: Transform3D = who.stand_point(other, Props.driver(), "BoardOut")
	var there: Vector3 = who.rig.global_transform * poses[0].origin
	note("getting out ends where it says", Vector2(there.x - out.origin.x, there.z - out.origin.z).length() * 1000, 2.0)
	who.play("Idle")
	await seconds(0.4)
	note("then stands there", Vector2(who.global_position.x - out.origin.x, who.global_position.z - out.origin.z).length() * 1000, 3.0)
	props.free()
	car.free()
	who.free()


func seconds(time: float) -> void:
	await create_timer(time).timeout


## A turn takes the actor along; with `walks` off the game is told instead.
func turning(people: RefCounted, name: String) -> void:
	for walks in [true, false]:
		var who := make(people, name)
		who.rotation.y = 0.4
		who.play("Rest", 0.0)
		await settle()
		who.walks = walks
		var told := [Transform3D.IDENTITY]
		var before: Transform3D = who.transform
		who.player.mixer_applied.connect(func(): told[0] = told[0] * who.went())
		who.play("TurnLeft", 0.0)
		await seconds(0.6)
		var gone: Transform3D = before.affine_inverse() * who.transform
		var seen: Transform3D = gone if walks else told[0]
		check(absf(seen.basis.get_euler().y - PI / 2) < 0.002, "A quarter turn turned by %.2f" % seen.basis.get_euler().y)
		check(absf(seen.origin.length() - 0.27 * who.rig.motion_scale) < 0.05, "A turn that steps %.2f ahead went %.2f" % [0.27 * who.rig.motion_scale, seen.origin.length()])
		if not walks: check(gone.origin.length() < 0.001, "The actor moved although the game was to move it")
		who.free()


## Idling goes through everything of a kind and never does the same twice running.
func idling(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var last := ""
	var count := {}
	for i in 30:
		var next: String = who.any_of("idle")
		check(next != last, "The same clip twice running")
		last = next
		count[next] = count.get(next, 0) + 1
	check(count.size() == 3 and count.values().min() == 10, "Not every variation gets its turn: %s" % count)
	var played := []
	who.player.current_animation_changed.connect(func(n): if n != "": played.append(String(n)))
	who.mingle("idle", "Rest", Vector2(0.02, 0.05))
	await seconds(1.2)
	var kinds := played.filter(func(n): return n.begins_with("Fidget"))
	check(kinds.size() >= 3 and played.has("Rest"), "Nothing happened while idling: %s" % [played])
	who.play("Rest")
	played.clear()
	await seconds(0.3)
	check(played.filter(func(n): return n.begins_with("Fidget")).is_empty(), "Idling went on after something else was asked for")
	who.free()


## Everybody holds themselves their own way, whoever the clip was captured from.
func bearing(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Rest", 0.0)
	await settle(6)
	var way := func(from: String, to: String) -> Vector3: return (poses[who._bone[to]].origin - poses[who._bone[from]].origin).normalized()
	var was: Vector3 = way.call("Chest", "UpperChest")
	var head: Basis = poses[who._bone.Head].basis.orthonormalized()
	var stood := sole(who, "Left", "heel")
	who.about = who.about.duplicate(true)
	who.about.measures.bearing = {}
	for bone in who.TIPS:
		if who.rig.find_bone(bone) >= 0: who.about.measures.bearing[bone] = plain([way.call(bone, who.TIPS[bone])])[0]
	var own := was.rotated(Vector3.RIGHT, 0.12)
	who.about.measures.bearing.Chest = plain([own])[0]
	who._bearing = who._own_bearing("Rest")
	await settle(6)
	check(rad_to_deg(way.call("Chest", "UpperChest").angle_to(own)) < 1.5, "The trunk of %s is %.1f degrees off its own bearing" % [name, rad_to_deg(way.call("Chest", "UpperChest").angle_to(own))])
	check(rad_to_deg(poses[who._bone.Head].basis.orthonormalized().get_rotation_quaternion().angle_to(head.get_rotation_quaternion())) < 1.0, "A bearing turned the head away")
	check(sole(who, "Left", "heel").distance_to(stood) < 0.002, "A bearing moved a foot")
	who.about.measures.bearing.Chest = plain([was.rotated(Vector3.RIGHT, 1.2)])[0]
	var most: Dictionary = who._own_bearing("Rest")
	check(most.Chest.get_angle() < who.BEARS + 0.01, "A mistake in the measures bends somebody double")
	# somebody recorded with crooked hips: what is corrected is how the clip really stands
	var crooked: Animation = who.player.get_animation("Rest").duplicate(true)
	var hips := crooked.find_track(NodePath("Skeleton3D:Hips"), Animation.TYPE_ROTATION_3D)
	if hips < 0:
		hips = crooked.add_track(Animation.TYPE_ROTATION_3D)
		crooked.track_set_path(hips, NodePath("Skeleton3D:Hips"))
		crooked.rotation_track_insert_key(hips, 0.0, Quaternion.IDENTITY)
	for key in crooked.track_get_key_count(hips): crooked.track_set_key_value(hips, key, Quaternion(Vector3.BACK, 0.07) * Quaternion(Vector3.RIGHT, 0.09) * crooked.track_get_key_value(hips, key))
	var extra := AnimationLibrary.new()
	extra.add_animation("Crooked", crooked)
	who.player.add_animation_library("test", extra)
	who.moves = who.moves.duplicate()
	who.moves["test/Crooked"] = who.moves.Rest
	who.about.measures.bearing.Chest = plain([was])[0]
	who.about.measures.bearing.Head = [0.0, sin(0.1), cos(0.1)]
	who._bearing = who._own_bearing("test/Crooked")
	who.play("test/Crooked", 0.0)
	await settle(6)
	var faces := rad_to_deg(atan2(poses[who._bone.Head].basis.z.y, poses[who._bone.Head].basis.z.z))
	check(absf(faces - rad_to_deg(0.1)) < 1.5, "%s looks up by %.1f degrees and not by their own 5.7" % [name, faces])
	for from in who.TIPS:
		var now: Vector3 = way.call(from, who.TIPS[from])
		if not from.ends_with("Shoulder"): now.x = 0.0          # to the side a trunk leans as it was recorded
		var off := rad_to_deg(now.angle_to(Vector3(who.about.measures.bearing[from][0], who.about.measures.bearing[from][1], who.about.measures.bearing[from][2])))
		check(off < 1.5, "On crooked hips the %s of %s is %.1f degrees off its own bearing" % [from, name, off])
	check(absf(poses[who._bone.LeftUpperArm].origin.y - poses[who._bone.RightUpperArm].origin.y) < 0.008, "On crooked hips one shoulder is %.0f mm higher" % (1000.0 * absf(poses[who._bone.LeftUpperArm].origin.y - poses[who._bone.RightUpperArm].origin.y)))
	who.free()


## Out of a walk the feet step to where the standing clip has them.
func stepping(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Walk", 0.0)
	await seconds(0.25)
	var apart: float = absf(sole(who, "Left", "ball").z - sole(who, "Right", "ball").z)
	check(apart > 0.15, "This walk takes no steps to end")
	who.play("Rest", 0.25)
	var slid := {"Left": 0.0, "Right": 0.0}
	var old := {}
	var both := 0.0
	var until := clock + 0.8
	while clock < until:
		await process_frame
		var now := {}
		for side in SIDES:
			var at := sole(who, side, "ball")
			now[side] = at.y
			if old.has(side) and at.y < 0.008 and old[side].y < 0.008: slid[side] += Vector2(at.x - old[side].x, at.z - old[side].z).length()
			old[side] = at
		if clock < until - 0.45: both = maxf(both, minf(now.Left, now.Right))
	for side in SIDES:
		var foot: Vector3 = poses[who._bone[side + "Foot"]].origin
		var k := 1.0 if side == "Left" else -1.0
		note("feet after a walk stand where they are to", Vector2(foot.x - 0.09 * k * who.rig.motion_scale, foot.z - 0.02 * who.rig.motion_scale).length() * 1000, 1.0)
	check(maxf(slid.Left, slid.Right) < 0.05, "The feet slid %.0f and %.0f mm instead of stepping" % [slid.Left * 1000, slid.Right * 1000])
	check(both < 0.02, "Both feet left the ground, by %.0f mm" % (both * 1000))
	who.free()


## Down on a chair from a little off the mark, and up again.
func seating(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var chair := Props.chair()
	root.add_child(chair)
	chair.position = Vector3(1, 0.45, 2)
	chair.rotation.y = 0.8
	var spot: Transform3D = who.stand_point(chair, Transform3D.IDENTITY, "SitDown")
	who.global_transform = spot.translated(Vector3(0.05, 0, 0.03))
	who.play("Idle", 0.0)
	await settle()
	var old: Vector3 = who.rig.global_transform * poses[0].origin
	var jump := 0.0
	who.sit_down(chair)
	var until := clock + 1.5
	while clock < until:
		await process_frame
		var now: Vector3 = who.rig.global_transform * poses[0].origin
		jump = maxf(jump, old.distance_to(now) - 2.6 * root.get_process_delta_time())
		old = now
	check(jump < 0.03, "The hips jumped %.0f mm on the way down" % (jump * 1000))
	check(who.seat == chair and who._action == "Sit", "Nobody is sitting")
	var on: Vector3 = chair.global_transform.affine_inverse() * who.rig.global_transform * poses[0].origin
	note("sat down in the middle", Vector2(on.x, on.z).length() * 1000, 1.0)
	who.stand_up()
	await seconds(1.0)
	check(who.seat == null and who._action == "Idle", "Still seated after getting up")
	var hips: Vector3 = who.rig.global_transform * poses[0].origin
	var stood: Transform3D = who.stand_point(chair, Transform3D.IDENTITY, "Rise")
	note("stands up where it says", Vector2(hips.x - stood.origin.x, hips.z - stood.origin.z).length() * 1000, 1.0)
	chair.free()
	who.free()


## Hands lie on a sitter's thighs, not in them, and come off when lifted.
func resting(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var chair := Props.chair()
	root.add_child(chair)
	chair.position.y = 0.45
	who.sit(chair, Transform3D.IDENTITY, "Sunk")
	await seconds(1.2)
	for side in SIDES:
		var depth := gap_to_thigh(who, side)
		check(depth > -0.004, "The %s hand is %.0f mm in the leg" % [side.to_lower(), -depth * 1000])
		check(who._lap.has(side), "A hand deep in the leg was not laid on it")
	who.sit(chair, Transform3D.IDENTITY, "Lifted")
	await seconds(1.0)
	check(who._lap.has("Left") and not who._lap.has("Right"), "The lifted hand is still held down, or the other let go")
	check(gap_to_thigh(who, "Right") > 0.08, "The lifted hand did not rise")
	chair.free()
	who.free()


func gap_to_thigh(who: Node3D, side: String) -> float:
	var hip: Vector3 = poses[who._bone[side + "UpperLeg"]].origin
	var knee: Vector3 = poses[who._bone[side + "LowerLeg"]].origin
	var palm: Vector3 = poses[who._bone[side + "Hand"]] * who._palm(side)[1]
	var t := clampf((palm - hip).dot(knee - hip) / (knee - hip).length_squared(), 0.0, 1.0)
	return palm.distance_to(hip.lerp(knee, t)) - lerpf(who.about.measures.thigh[0], who.about.measures.thigh[1], t)


## Expressions come and stay, and the mouth moves only while somebody speaks.
## Other clothes while walking about with a cup, smiling: everything goes on, and the change is one frame.
func changing(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var cup := Node3D.new()
	var mine := MeshInstance3D.new()
	mine.name = "Mine"
	root.add_child(cup)
	who.rig.add_child(mine)
	who.rig.get_node("Body").layers = 5
	who.play("Walk", 0.0)
	who.carry(cup)
	who.feel("smile", 0.6, 0.05)
	await settle(20)
	var face: MeshInstance3D = who._face[0]
	var smile := face.get_blend_shape_value(face.find_blend_shape_by_name("smile"))
	var told := [0]
	who.dressed.connect(func(): told[0] += 1)
	var time: float = who.player.current_animation_position
	var before := cup.global_position
	# On this very frame: made beforehand, so nothing is waited for.
	var by := {"top": null, "legs": "trousers", "wear": [], "dye": {"legs": Color(0.7, 0.1, 0.1)}}
	await people.prepare(People.altered(who.wants, by))
	time = who.player.current_animation_position
	before = cup.global_position
	check(await people.change(who, by), "The change did not happen")
	check(told[0] == 1, "Nobody was told of the change")
	check(who.player.current_animation == "Walk" and who.player.current_animation_position == time, "The walk began again with the change")
	check(cup.global_position == before and who.hands.Right.carry and who.hands.Right.thing == cup, "The cup was let go of")
	check(not who.rig.has_node("Top") and not who.rig.has_node("Hat") and who.rig.has_node("Legs") and who.rig.has_node("Feet"), "The wrong things are worn after a change")
	check(who.rig.has_node("Mine"), "A game's own thing on the skeleton was taken along")
	check(who.rig.get_node("Body").layers == 5 and who.rig.get_node("Legs").layers == 5, "The layers a game gave its person were lost")
	var worn: ShaderMaterial = who.rig.get_node("Legs").get_active_material(0)
	check(is_equal_approx(worn.get_shader_parameter("dye").r, 0.7) and not who.wants.dye.has("top"), "The dye was not changed with the clothes")
	var now: MeshInstance3D = who._face[0]
	check(who._face.size() == 1 and now != face and smile > 0.1 and is_equal_approx(now.get_blend_shape_value(now.find_blend_shape_by_name("smile")), smile), "The smile was lost with the change")
	var bare: PackedInt32Array = who.rig.get_node("Body").mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	var chest := names.filter(func(n): return n != "Head" and not "Eye" in n).find("Chest")
	check(Array(bare).any(func(v): return v / 6 == chest), "Skin under a shirt that was taken off is missing")
	check(who.rig.get_children().filter(func(n): return n.name.begins_with("Body")).size() == 1, "The old skin is still there")
	# Barefoot they stand lower, and in shoes again as before. The walk's last step would stay
	# in the made-up clip for standing, so somebody else does this.
	who.free()
	who = make(people, name)
	await settle(20)
	for bare_feet in [true, false]:
		check(await people.change(who, {"feet": null if bare_feet else "shoes"}), "The shoes did not change")
		await settle(40)
		var low := INF
		for side in SIDES: low = minf(low, sole(who, side, "heel").y)
		check(is_equal_approx(who.lift, 0.0 if bare_feet else 0.024) and who.tread.is_empty() == bare_feet, "The shoes' height did not go with them")
		note("soles after a change", absf(low) * 1000, 1.0)
	# Two at once: the later one counts, and has what the earlier one asked for.
	var first := [null]
	var early := func(): first[0] = await people.change(who, {"top": "shirt"})
	early.call()
	var last: bool = await people.change(who, {"wear": ["hat"]})
	while first[0] == null: await process_frame
	check(last and first[0] == false and who.rig.has_node("Top") and who.rig.has_node("Hat"), "Of two changes at once the later should hold both")
	check(people._waiting.is_empty(), "Somebody made for a change was left over")
	# Gone before it was ready.
	var gone := [null]
	var leaves := func(): gone[0] = await people.change(who, {"top": null})
	leaves.call()
	who.free()
	while gone[0] == null: await process_frame
	check(gone[0] == false, "Somebody who left was dressed")
	cup.free()


func feeling(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Rest", 0.0)
	var face: MeshInstance3D = who._face[0]
	# These shapes only make the head larger, so its normals must stay. Kept as
	# differences they came out as some other direction and darkened the face.
	var still: PackedVector3Array = face.mesh.surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
	for shape in face.mesh.surface_get_blend_shape_arrays(0):
		for v in still.size(): check(shape[Mesh.ARRAY_NORMAL][v].dot(still[v]) > 0.99, "An expression turns normals that it does not move")
	who.feel("smile", 0.6, 0.1)
	who.speaking = 1.0
	var wide := 0.0
	var until := clock + 0.7
	while clock < until:
		await process_frame
		wide = maxf(wide, face.get_blend_shape_value(face.find_blend_shape_by_name("jaw")))
	check(absf(face.get_blend_shape_value(face.find_blend_shape_by_name("smile")) - 0.6) < 0.01, "The smile did not come")
	check(wide > 0.05, "A speaker's mouth stays shut")
	who.speaking = 0.0
	await settle()
	check(face.get_blend_shape_value(face.find_blend_shape_by_name("jaw")) == 0.0, "The mouth stays open")
	who.free()


## Where they were drawn: the actor may have been moved since.
func hips_of(_who: Node3D) -> Vector3:
	return placed * poses[0].origin


## Rotation of a bone against its parent, as solved.
func turned(who: Node3D, name: String) -> Quaternion:
	var b: int = who._bone[name]
	return (poses[who.rig.get_bone_parent(b)].basis.inverse() * poses[b].basis).get_rotation_quaternion()


## Each foot on its own ground, and nobody with a leg too short for it.
func standing_on(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Rest", 0.0)
	await seconds(0.3)
	var tall := hips_of(who).y
	for step in [0.12, -0.12]:
		who.floor_at = func(p: Vector3) -> float: return step if p.x > 0.0 else 0.0
		await seconds(1.2)
		for point in ["heel", "ball"]:
			note("sole on its step", (sole(who, "Left", point).y - step) * 1000, 2.0)
			note("sole beside the step", sole(who, "Right", point).y * 1000, 2.0)
		note("hips over the lower foot", (hips_of(who).y - tall - minf(step, 0.0)) * 1000, 3.0)
	who.floor_at = func(p: Vector3) -> float: return -0.2 * p.z
	await seconds(1.0)
	for side in SIDES:
		for point in ["heel", "ball"]:
			var at := sole(who, side, point)
			note("sole on a slope", (at.y + 0.2 * at.z) * 1000, 3.0)
	# A walker's foot is lifted over what is higher than the clip knows.
	who.floor_at = func(_p: Vector3) -> float: return 0.05
	who.play("Walk", 0.0)
	var low := INF
	for i in 40:
		await seconds(0.02)
		for side in SIDES: low = minf(low, sole(who, side, "ball").y)
	check(low > 0.049, "A walker's foot is %.0f mm in the raised ground" % ((0.05 - low) * 1000))
	who.free()


## A palm laid on a table, a thing further off than the arm is long, and the forearm
## that turns with its hand.
func reaching(people: RefCounted, name: String) -> void:
	var k: float = LOOKS[name]
	var who := make(people, name)
	who.play("Rest", 0.0)
	var table := Node3D.new()
	root.add_child(table)
	table.position = Vector3(-0.2, 1.05, 0.35) * k
	who.reach("Right", table, Transform3D.IDENTITY, 0.0, {"flat": true, "seconds": 0.1})
	await seconds(0.4)
	var hand: Transform3D = who.rig.global_transform * poses[who._bone.RightHand]
	var palm: Array = who._palm("Right")
	note("palm on the table", (hand * palm[1]).distance_to(table.position) * 1000, 2.0)
	check((hand.basis * palm[0].z).y < -0.99, "The palm does not lie flat")
	var wrist := (who._at("RightHand") - who._at("RightLowerArm") as Vector3).normalized()
	var twist: float = who._twist(turned(who, "RightHand"), wrist)
	check(absf(twist) > 0.1, "This hand is not turned, so nothing is shown")
	check(absf(who._twist(turned(who, "RightLowerArmTwist2"), wrist) - twist * 0.8) < 0.02 and absf(who._twist(turned(who, "RightLowerArmTwist1"), wrist) - twist * 0.4) < 0.02, "The forearm does not turn with the hand")
	var chest: Vector3 = poses[who._bone.UpperChest].origin
	table.position = Vector3(-0.17, 1.2, 0.72) * k
	await seconds(0.4)
	hand = who.rig.global_transform * poses[who._bone.RightHand]
	note("palm on what is out of reach", (hand * palm[1]).distance_to(table.position) * 1000, 12.0)
	check(poses[who._bone.UpperChest].origin.z > chest.z + 0.02, "The back does not help the arm")
	who.drop("Right", 0.05)
	table.free()
	who.free()


## Lean, nod, blink, leap and pace do what they say.
func moving(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Rest", 0.0)
	await settle()
	var up: Vector3 = poses[who._bone.UpperChest].basis.y
	who.lean = Vector3(0.3, 0, 0)
	await settle()
	check(absf(up.angle_to(poses[who._bone.UpperChest].basis.y) - 0.3) < 0.02 and poses[who._bone.UpperChest].basis.y.z > 0.2, "Leaning by 0.3 leans by %.2f" % up.angle_to(poses[who._bone.UpperChest].basis.y))
	who.lean = Vector3.ZERO
	await settle()
	who.nod()
	var most := 0.0
	var face: MeshInstance3D = who._face[0]
	var lid := face.find_blend_shape_by_name("blink_l")
	var until := clock + 1
	while clock < until:
		await process_frame
		most = maxf(most, absf(poses[who._bone.Head].basis.z.y))
	check(most > 0.03, "Nobody nodded")
	check(absf(poses[who._bone.Head].basis.z.y) < 0.002, "The head stayed down after a nod")
	who._blink = 0.1
	most = 0.0
	until = clock + 0.4
	while clock < until:
		await process_frame
		most = maxf(most, face.get_blend_shape_value(lid))
	check(most > 0.6 and face.get_blend_shape_value(lid) == 0.0, "A blink shut the lids to %.2f and left them at %.2f" % [most, face.get_blend_shape_value(lid)])
	who.about = who.about.duplicate(true)
	who.about.measures.lids = 0.2
	who._blink = 0.1
	most = 0.0
	until = clock + 0.4
	while clock < until:
		await process_frame
		most = maxf(most, face.get_blend_shape_value(lid))
	check(most > 0.6 and most <= 1.0 and is_equal_approx(face.get_blend_shape_value(lid), 0.2), "Lids that rest at 0.2 shut to %.2f and came back to %.2f" % [most, face.get_blend_shape_value(lid)])
	for stage in [["gather", 0.5, 0.2], ["fly", 0.5, 0.5], ["land", 0.5, 0.8]]:
		who.leap(stage[0], stage[1])
		check(who._action == "Jump" and absf(who.player.current_animation_position - stage[2]) < 0.01, "Half way through \"%s\" the jump is at %.2f" % [stage[0], who.player.current_animation_position])
	who.pace(1.5)
	check(who._action == "Walk" and absf(who.player.speed_scale * who.speed_of("Walk") - 1.5) < 0.001, "Feet do not match a walk of 1.5 m/s")
	who.pace(3.0)
	check(who._action == "Run" and absf(who.player.speed_scale * who.speed_of("Run") - 3.0) < 0.001, "Feet do not match a run of 3 m/s")
	who.pace(0.0)
	check(who._action == "Idle", "Standing still is not standing")
	who.free()


## Whatever comes between, the hips go on from where they are and the actor is under them.
func breaking_off(people: RefCounted, name: String) -> void:
	for how in ["sit_down", "stand_up", "seated", "seated from afar", "board", "drive", "rise", "sit again", "moved by the game"]:
		var who := make(people, name)
		var chair := Props.chair()
		root.add_child(chair)
		chair.position = Vector3(1, 0.45, 2)
		chair.rotation.y = 0.8
		who.play("Idle", 0.0)
		if how == "seated from afar": who.position = Vector3(-6, 0, -4)
		else: who.global_transform = who.stand_point(chair, Transform3D.IDENTITY, "SitDown")
		if how == "board": who.board(chair, Transform3D.IDENTITY, 0.7)
		elif how == "drive": who.drive(chair, Transform3D.IDENTITY, chair, {"radius": 0.18, "section": 0.0185, "hands": {"Left": PI, "Right": 0.0}, "pedals": {"Left": Vector3(0.1, -0.4, 0.4)}})
		elif how == "sit_down": who.sit_down(chair)
		else: who.sit(chair)
		await seconds(0.3 if how == "sit_down" else 0.7)
		if how in ["stand_up", "sit again"]:
			who.stand_up()
			await seconds(0.3)
		if how == "moved by the game": who.global_transform = who.stand_point(chair, Transform3D.IDENTITY, "Rise").translated(Vector3(0.2, 0, 0.1))
		var told: Transform3D = who.global_transform
		var old := hips_of(who)
		var jump := 0.0
		if how == "rise": who.rise()
		elif how == "sit again": who.sit(chair)
		else: who.play("Walk")
		var until := clock + 0.9
		while clock < until:
			await process_frame
			var now := hips_of(who)
			jump = maxf(jump, old.distance_to(now) - 3.0 * root.get_process_delta_time())
			old = now
		check(jump < 0.02, "%s, broken off: the hips jumped %.0f mm" % [how, jump * 1000])
		if how == "sit again": check(who.seat == chair and absf(hips_of(who).x - chair.position.x) < 0.02, "Not back on the chair")
		else:
			check(who.seat == null and who._board.is_empty(), "%s, broken off: still in the chair" % how)
			check(who.hands.is_empty() and who.soles.is_empty(), "%s, broken off: hands or feet stayed" % how)
			check(Vector2(old.x - who.global_position.x, old.z - who.global_position.z).length() < 0.03, "%s, broken off: the actor is %.2f m from its hips" % [how, Vector2(old.x - who.global_position.x, old.z - who.global_position.z).length()])
			check(absf(old.y - who.rig.global_position.y - 0.995 * who.rig.motion_scale) < 0.02, "%s, broken off: hips at %.2f m" % [how, old.y])
		if how == "moved by the game": check(who.global_transform.is_equal_approx(told), "The actor was moved although the game had just put it there")
		chair.free()
		who.free()


## Every order is answered once, whatever comes between.
func answering(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Rest", 0.0)
	var said := []
	who.finished.connect(func(what): if not what in ["Rest", "Idle"]: said.append(what))
	var grip := Transform3D(Basis(), Props.CUP.grip)
	var how := {"rim": Props.CUP.rim, "mouth": Props.CUP.mouth, "seconds": 0.2}
	var cups := [Props.cup(), Props.cup()]
	for i in 2:
		root.add_child(cups[i])
		cups[i].position = Vector3([-0.15, 0.2][i], 1.02, 0.45)
	who.pick_up(cups[0], grip, Props.CUP.radius, how)
	await seconds(0.05)
	who.put_down(Transform3D(Basis(), Vector3(-0.1, 1.0, 0.5)), "Right", 0.1)
	await seconds(1.0)
	check(said == ["PickUp", "PutDown"], "Set down while picking up, it said %s" % [said])
	note("cup set down after waiting", cups[0].position.distance_to(Vector3(-0.1, 1.0, 0.5)) * 1000, 1.0)
	said.clear()
	who.pick_up(cups[0], grip, Props.CUP.radius, how)
	await seconds(0.05)
	who.drop("Right", 0.1)
	await seconds(0.3)
	check(said == ["PickUp stopped", "Drop"], "Dropped while picking up, it said %s" % [said])
	said.clear()
	who.pick_up(cups[0], grip, Props.CUP.radius, how)
	await seconds(0.5)
	who.put_down(Transform3D(Basis(), Vector3(-0.1, 1.0, 0.5)), "Right", 0.5)
	await seconds(0.2)
	var left: Vector3 = cups[0].position
	who.drop("Right", 0.1)
	await seconds(0.3)
	check(said == ["PickUp", "PutDown stopped", "Drop"], "Dropped while setting down, it said %s" % [said])
	check(cups[0].position.distance_to(left) < 0.02 and who.hands.is_empty(), "What was let go of still moves with the hand")
	said.clear()
	who.put_down(Transform3D.IDENTITY)
	who.drop()
	await settle()
	check(said == ["PutDown stopped", "Drop"], "With an empty hand it said %s" % [said])
	# From one thing to the next the hand does not go by the hip.
	who.carry(cups[0], grip, Props.CUP.radius, how)
	await seconds(0.5)
	var hand: Vector3 = poses[who._bone.RightHand].origin
	who.reach("Right", cups[1], grip, Props.CUP.radius, {"seconds": 0.3})
	await settle(2)
	check(hand.distance_to(poses[who._bone.RightHand].origin) < 0.03, "The hand jumped %.0f mm to begin with something else" % (hand.distance_to(poses[who._bone.RightHand].origin) * 1000))
	# One of two cups is drunk from.
	who.carry(cups[0], grip, Props.CUP.radius, how.merged({"side": "Left", "seconds": 0.0}, true))
	who.carry(cups[1], grip, Props.CUP.radius, how.merged({"seconds": 0.0}, true))
	await seconds(0.3)
	for side in SIDES:
		var at := cups.map(func(c): return c.position.y)
		who.sip_at(0.5, side)
		await settle()
		var one: Node3D = cups[SIDES.find(side)]
		var m: Array = who.about.measures.lips
		var lips: Vector3 = who.rig.global_transform * poses[who._bone.Head] * (Vector3(m[0], m[1], m[2]) - who._at("Head"))
		note("rim to lips, " + side, (one.global_transform * (Props.CUP.rim + Vector3(0, 0, -Props.CUP.mouth))).distance_to(lips) * 1000, 1.0)
		check(absf(cups[1 - SIDES.find(side)].position.y - at[1 - SIDES.find(side)]) < 0.03, "The other cup came along")
		who.sip_at(-1)
		await settle()
	said.clear()
	who.sip(0.2, "Left")
	await seconds(0.1)
	who.sip(0.1, "Left")
	await seconds(0.3)
	check(said == ["Sip stopped", "Sip"], "Two sips said %s" % [said])
	for cup in cups: cup.free()
	var chair := Props.chair()
	root.add_child(chair)
	chair.position.y = 0.45
	said.clear()
	who.sit_down(chair)
	await seconds(0.2)
	who.play("Walk")
	await seconds(0.2)
	check(said == ["SitDown stopped"], "Broken off on the way down it said %s" % [said])
	said.clear()
	who.play("Idle")
	who.sit_down(chair)
	await seconds(0.9)
	who.stand_up()
	await seconds(0.9)
	check(said == ["SitDown", "Rise"], "Down and up said %s" % [said])
	chair.free()
	who.free()


## Things and people of another size keep it.
func growing(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.scale = Vector3.ONE * 1.2
	who.play("Rest", 0.0)
	var held := Props.cup()
	root.add_child(held)
	held.scale = Vector3.ONE * 0.6
	who.carry(held, Transform3D(Basis(), Props.CUP.grip), Props.CUP.radius * 0.6, {"rim": Props.CUP.rim, "mouth": Props.CUP.mouth})
	await seconds(0.3)
	check(held.scale.is_equal_approx(Vector3.ONE * 0.6), "A cup of 0.6 became one of %s in the hand" % held.scale)
	who.sip_at(0.5)
	await settle()
	var m: Array = who.about.measures.lips
	var lips: Vector3 = who.rig.global_transform * poses[who._bone.Head] * (Vector3(m[0], m[1], m[2]) - who._at("Head"))
	note("small rim to large lips", (held.global_transform * (Props.CUP.rim + Vector3(0, 0, -Props.CUP.mouth))).distance_to(lips) * 1000, 1.5)
	who.sip_at(-1)
	who.put_down(Transform3D(Basis(), Vector3(-0.1, 1.0, 0.5)), "Right", 0.1)
	await seconds(0.3)
	check(held.scale.is_equal_approx(Vector3.ONE * 0.6), "Set down it is %s" % held.scale)
	var chair := Props.chair()
	root.add_child(chair)
	chair.position = Vector3(1, 0.45, 2)
	who.sit(chair)
	await seconds(0.5)
	who.stand_up()
	await seconds(0.9)
	check(who.scale.is_equal_approx(Vector3.ONE * 1.2), "Somebody of 1.2 stood up as %s" % who.scale)
	var hips := hips_of(who)
	note("a large one stands over their feet", Vector2(hips.x - who.position.x, hips.z - who.position.z).length() * 1000, 2.0)
	who.play("Walk")
	check(absf(who.speed_of("Walk") - 1.2 * 1.3 * who.stature()) < 0.001, "Longer legs walk no faster")
	chair.free()
	held.free()
	who.free()


## What is freed is let go of, and the rest goes on.
func losing(people: RefCounted, name: String) -> void:
	for how in ["seated", "sitting down", "taken out"]:
		var who := make(people, name)
		var chair := Props.chair()
		root.add_child(chair)
		chair.position = Vector3(1, 0.45, 2)
		who.play("Idle", 0.0)
		who.global_transform = who.stand_point(chair, Transform3D.IDENTITY, "SitDown")
		if how == "sitting down": who.sit_down(chair)
		else: who.sit(chair)
		var cup := Props.cup()
		root.add_child(cup)
		who.carry(cup, Transform3D(Basis(), Props.CUP.grip), Props.CUP.radius)
		var pedal := Node3D.new()
		root.add_child(pedal)
		who.soles.Left = {"where": pedal, "at": Vector3(1.1, 0.1, 2.4), "pitch": 0.0}
		await seconds(0.5)
		var hips := hips_of(who)
		var hand: Vector3 = who.rig.global_transform * poses[who._bone.RightHand].origin
		if how == "taken out": root.remove_child(chair)
		else: chair.free()
		cup.free()
		pedal.free()
		await settle(2)
		check(hips.distance_to(hips_of(who)) < 0.05, "%s: without the chair the hips jumped %.0f mm" % [how, hips.distance_to(hips_of(who)) * 1000])
		check(hand.distance_to(who.rig.global_transform * poses[who._bone.RightHand].origin) < 0.06, "%s: without the cup the hand jumped" % how)
		await seconds(1.2)
		check(who._action == "Idle" and is_same(who.seat, null) and who._board.is_empty() and who.hands.is_empty() and who.soles.is_empty(), "%s: something that is gone is still held" % how)
		check(absf(hips_of(who).y - who.lift - 0.995 * who.rig.motion_scale) < 0.02, "%s: not standing" % how)
		if how == "taken out": chair.free()
		who.free()


## Idling waits for a seat, goes round loops whole, stops with the game, and is
## another for everybody.
func keeping_busy(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var chair := Props.chair()
	root.add_child(chair)
	chair.position = Vector3(1, 0.45, 2)
	who.global_transform = who.stand_point(chair, Transform3D.IDENTITY, "SitDown")
	who.play("Idle", 0.0)
	who.sit_down(chair)
	who.mingle("sit idle", "Sit", Vector2(0.05, 0.1))
	await seconds(0.3)
	check(who._action == "SitDown", "Idling began before the seat was reached: " + who._action)
	var seen := {}
	for i in 60:
		await seconds(0.025)
		seen[who._action] = true
	check(who.seat == chair and seen.has("Lifted") and seen.has("Sit"), "No idling on the chair: %s" % [seen.keys()])
	who.sit(chair, Transform3D.IDENTITY, "Sunk")
	await seconds(0.4)
	check(who._action == "Sunk" and who._group == "", "Idling went on over what was asked for")
	# Asked for on the way into a seat that the game steers, it waits for the seat.
	who.play("Rest")
	who.board(chair, Transform3D.IDENTITY, 0.5)
	who.mingle("sit idle", "Sit", Vector2(0.05, 0.1))
	await seconds(0.3)
	check(who._action == "BoardIn", "Idling began on the way into the seat")
	who.sit(chair)
	seen.clear()
	for i in 40:
		await seconds(0.025)
		seen[who._action] = true
	check(who.seat == chair and seen.has("Lifted"), "Once seated nobody idled")
	who.play("Rest")
	# A loop of 0.9 s goes round once, however often idling is asked for and broken off.
	var began := []
	who.player.current_animation_changed.connect(func(n): if n != "": began.append([String(n), clock]))
	who.mingle("sway", "Rest", Vector2(0.01, 0.02))
	await seconds(0.35)
	who.play("Rest")
	who.mingle("sway", "Rest", Vector2(0.01, 0.02))
	for i in 20:
		who.mingle("sway", "Rest", Vector2(0.01, 0.02))
		await seconds(0.02)
	check(who._action == "Sway", "Asked for again and again, idling starts again and again")
	await seconds(0.7)
	for i in began.size() - 1:
		if i > 2 and began[i][0] == "Sway": check(began[i + 1][1] - began[i][1] > 0.5, "A loop was cut after %.2f s" % (began[i + 1][1] - began[i][1]))
	who.play("Rest")
	who.mingle("sway", "Rest", Vector2(0.1, 0.1))
	paused = true
	await create_timer(0.4, true).timeout
	check(who._action == "Rest" and who._wait > 0.05, "Idling goes on while the game is paused")
	paused = false
	who.play("Rest")
	Engine.print_error_messages = false
	who.mingle("nonsense")
	check(who._group == "" and who.any_of("nonsense") == "", "A kind that does not exist is taken for one")
	Engine.print_error_messages = true
	chair.free()
	var twins := [make(people, name), make(people, name), people.person({"body": name, "seed": 5}), people.person({"body": name, "seed": 5})]
	check(twins[0]._blink != twins[1]._blink and twins[2]._blink == twins[3]._blink and twins[2]._blink != twins[0]._blink, "Two of one body blink together, or the same seed does not repeat")
	for one in twins: one.free()
	who.free()


## Time that stands still changes nothing; `snap` brings everything there at once;
## and a face is free again after a feeling has gone.
func holding_still(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	who.play("Rest", 0.0)
	await seconds(0.2)
	who.look(Vector3(3, 1.6, 0.5))
	await seconds(0.05)
	var before := poses[who._bone.Head].basis
	Engine.time_scale = 0.0
	await settle(3)
	var head := poses[who._bone.Head]
	check(before.get_rotation_quaternion().angle_to(head.basis.get_rotation_quaternion()) < 0.2, "The head turned all the way as time stopped")
	await settle(10)
	check(head.is_equal_approx(poses[who._bone.Head]), "The head turned while time stood still")
	Engine.time_scale = 1.0
	who.look(null)
	await seconds(1.0)
	var chair := Props.chair()
	root.add_child(chair)
	chair.position.y = 0.45
	who.look(Vector3(3, 1.6, 0.5))
	who.sit(chair)
	who.snap()
	await settle(2)
	check(who._seated == 1.0 and absf(who._look.x) > 1.0, "A snap did not arrive")
	var face: MeshInstance3D = who._face[0]
	var jaw := face.find_blend_shape_by_name("jaw")
	who.feel("jaw", 0.4, 0.05)
	await seconds(0.15)
	who.feel("jaw", 0.0, 0.05)
	await seconds(0.15)
	who.express("jaw", 0.7)
	await settle()
	check(absf(face.get_blend_shape_value(jaw) - 0.7) < 0.01, "After a feeling has gone the face cannot be moved")
	chair.free()
	who.free()


## Far off and out of view less is solved, but nobody leaves their seat, drops their cup
## or forgets what they were doing.
func from_afar(people: RefCounted, name: String) -> void:
	var who := make(people, name)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.current = true
	who.play("Rest", 0.0)
	who.position = Vector3(0, -1, -6)
	await settle()
	check(who._level == who.FULL, "Somebody six metres away is not solved in full")
	who.position.z = -25.0
	await settle()
	check(who._level == who.LIGHT, "Somebody 25 m away is not solved lightly")
	who.position.z = 25.0
	await settle()
	check(who._level == who.HIPS, "Somebody behind the camera is still solved")
	var chair := Props.chair()
	root.add_child(chair)
	chair.position = Vector3(1, -0.55, 26)
	var cup := Props.cup()
	root.add_child(cup)
	cup.position = Vector3(1, 0, 26.5)
	var said := []
	who.finished.connect(func(what): said.append(what))
	who.sit(chair)
	who.pick_up(cup, Transform3D(Basis(), Props.CUP.grip), Props.CUP.radius, {"seconds": 0.1})
	await seconds(0.6)
	check("PickUp" in said, "Out of view nothing gets done")
	var on := hips_of(who) - chair.position
	check(Vector2(on.x, on.z).length() < 0.01 and cup.position.distance_to(hips_of(who)) < 0.7 and cup.position.distance_to(Vector3(1, 0, 26.5)) > 0.05, "Out of view the seat or the cup is lost")
	who.care = who.FULL
	await seconds(0.2)
	check(who._level == who.FULL, "The switch does nothing")
	holds(who, "Right", func(p):
		var q: Vector3 = cup.global_transform.affine_inverse() * p
		return Vector2(q.x, q.z).length() - Props.CUP.radius, "hand round the cup when seen again", 8.0)
	camera.free()
	chair.free()
	cup.free()
	who.free()


## What a description may and may not say, and people made beforehand.
func describing(people: RefCounted) -> void:
	Engine.print_error_messages = false          # they are meant to be reported
	check(people.person({"body": "small", "moves": "none"}) == null, "Without clips there should be nobody")
	check(people.person({"body": "nobody"}) == null and people.person({}) == null, "Without a body there should be nobody")
	var who: Node3D = people.person({"body": "small", "top": "trousers", "hat": 1})
	Engine.print_error_messages = true
	check(who and not who.rig.has_node("Top"), "Trousers were worn as a top")
	who.free()
	var look := {"body": "large", "top": "shirt", "seed": 3}
	await people.prepare(look, [0.05])
	check(who_closes("large", 0.05), "The grip was not prepared")
	var known: Array = people._waiting.get(look, []).duplicate()
	check(known.size() == 1, "Nobody is waiting")
	who = people.person(look)
	check(who == known[0] if known.size() else false, "Somebody else came than was prepared")
	root.add_child(who)
	who.play("Walk", 0.0)
	await settle()
	check(who.rig.has_node("Top") and people._waiting.is_empty(), "Made beforehand they are not dressed")
	who.free()


## Pictures are packed small enough to hold, and one painted again since is noticed.
func pictures(people: RefCounted) -> void:
	var paint := Image.create(256, 256, false, Image.FORMAT_RGBA8)
	for y in 256:
		for x in 256: paint.set_pixel(x, y, Color(0.5 + 0.3 * sin(x * 0.1), 0.5 + 0.3 * cos(y * 0.07), 0.8, x / 255.0))
	var back := {}
	for id in ["texture.a_albedo", "texture.a_normal"]:
		var made: Image = Pack.picture(paint.duplicate(), id, 128).get_image()
		check(made.get_width() == 128 and made.has_mipmaps() and made.is_compressed(), "%s was not sized, stepped and compressed" % id)
		check(made.get_data_size() < 24000, "%s takes %d bytes" % [id, made.get_data_size()])
		made.decompress()
		back[id] = made.get_pixel(60, 33)
	var was := paint.get_pixel(121, 67)
	check(absf(back["texture.a_albedo"].r - was.r) < 0.03 and absf(back["texture.a_albedo"].a - was.a) < 0.03, "Colour or alpha did not survive")
	check(absf(back["texture.a_normal"].r - was.r) < 0.03 and absf(back["texture.a_normal"].g - was.g) < 0.03, "Relief did not survive")
	check(not Pack.picture(Image.create(8, 8, false, Image.FORMAT_RGB8), "texture.b_flow", 128).get_image().is_compressed(), "A picture of a few pixels should stay as it is")
	var path := FOLDER + "/textures/a_albedo.webp"
	paint.save_webp(path)
	var packed: ImageTexture = Pack.picture(paint.duplicate(), "texture.a_albedo", 128)
	packed.set_meta("source", FileAccess.get_file_as_bytes(path).size())
	ResourceSaver.save(packed, FOLDER + "/game/texture.a_albedo.res", ResourceSaver.FLAG_COMPRESS)
	check(people.texture("a_albedo").get_width() == 128, "The packed picture was not used")
	paint.fill(Color.RED)
	paint.save_webp(path)
	Engine.print_error_messages = false
	check(People.new(FOLDER, "game").texture("a_albedo").get_width() == 256, "A picture painted again since it was packed went unnoticed")
	Engine.print_error_messages = true
	for file in [path, FOLDER + "/game/texture.a_albedo.res"]: DirAccess.remove_absolute(ProjectSettings.globalize_path(file))


func who_closes(name: String, radius: float) -> bool:
	return preload("res://addons/anka_world/people/actor.gd")._grips.has("%s Right %.4f" % [name, radius])


## Fewer keys, the same motion.
func thinning() -> void:
	var turns: Array[Quaternion] = []
	for i in 200: turns.append(Quaternion(Vector3.UP, sin(i * 0.05)) * Quaternion(Vector3.RIGHT, 0.5 * sin(i * 0.031)))
	var keep: PackedInt32Array = Pack.needed(turns, 0.01)
	check(keep.size() < 60 and keep[0] == 0 and keep[-1] == 199, "%d keys of 200 kept" % keep.size())
	var off := 0.0
	for k in keep.size() - 1:
		for i in range(keep[k], keep[k + 1]): off = maxf(off, turns[keep[k]].slerp(turns[keep[k + 1]], float(i - keep[k]) / (keep[k + 1] - keep[k])).angle_to(turns[i]))
	check(off <= 0.011, "Thinned motion is off by %.3f rad" % off)
