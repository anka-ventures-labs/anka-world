extends SceneTree
# Makes people who can be hit, and the recorded clips they need, from open sources: see README.md here.
#
#   godot --headless --path . --script tools/reacting/make.gd -- WORK OUT          WORK is what fetch.py filled
#
# OUT gets NAME.glb for each person in people.json, with humanoid bone names and unturned rests, and clips.res, one library for all of them.
const BODY := {"Bip01 Pelvis": "Hips", "Bip01 Spine": "Spine", "Bip01 Spine1": "Chest", "Bip01 Spine2": "UpperChest", "Bip01 Neck": "Neck", "Bip01 Head": "Head"}
const LIMB := {"Clavicle": "Shoulder", "UpperArm": "UpperArm", "Forearm": "LowerArm", "Hand": "Hand", "Thigh": "UpperLeg", "Calf": "LowerLeg", "Foot": "Foot", "Toe0": "Toes"}
const FINGER := ["Thumb", "Index", "Middle", "Ring", "Little"]
const UP := {"Hips": "", "Spine": "Hips", "Chest": "Spine", "UpperChest": "Chest", "Neck": "UpperChest", "Head": "Neck", "Shoulder": "UpperChest", "UpperArm": "Shoulder", "LowerArm": "UpperArm", "Hand": "LowerArm", "UpperLeg": "Hips", "LowerLeg": "UpperLeg", "Foot": "LowerLeg", "Toes": "Foot"}
const CMU := {"Hips": "Hips", "Spine": "LowerBack", "Chest": "Spine", "UpperChest": "Spine1", "Neck": "Neck1", "Head": "Head"}
const CMU_LIMB := {"Shoulder": "Shoulder", "UpperArm": "Arm", "LowerArm": "ForeArm", "Hand": "Hand", "UpperLeg": "UpLeg", "LowerLeg": "Leg", "Foot": "Foot", "Toes": "ToeBase"}
var names := {} # source bone -> ours
var at := {} # ours -> place at rest
var turn := {} # ours -> turn of the source at rest
var sk := Skeleton3D.new()

func load_fbx(f: String) -> Node:
	var d := FBXDocument.new()
	var st := FBXState.new()
	d.append_from_file(f, st)
	return d.generate_scene(st)

func side_of(n: String) -> String: return "Left" if n.begins_with("Left") else "Right" if n.begins_with("Right") else ""

func up_of(n: String) -> String:
	var s := side_of(n)
	var b := n.substr(s.length())
	for f in FINGER:
		if b.begins_with(f):
			var parts: Array = ["Metacarpal", "Proximal", "Distal"] if f == "Thumb" else ["Proximal", "Intermediate", "Distal"]
			var i := parts.find(b.substr(f.length()))
			return s + ("Hand" if i == 0 else f + parts[i - 1])
	var u: String = UP[b]
	return s + u if s and UP.has(u) and u in ["Shoulder", "UpperArm", "LowerArm", "UpperLeg", "LowerLeg", "Foot"] else u

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var work := args[0]
	var out := args[1]
	var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tools/reacting/people.json"))
	for n in BODY: names[n] = BODY[n]
	for s in [["L", "Left"], ["R", "Right"]]:
		for l in LIMB: names["Bip01 %s %s" % [s[0], l]] = s[1] + LIMB[l]
		for f in 5: for k in 3:
			var parts: Array = ["Metacarpal", "Proximal", "Distal"] if f == 0 else ["Proximal", "Intermediate", "Distal"]
			names["Bip01 %s Finger%d%s" % [s[0], f, ["", "1", "2"][k]]] = s[1] + FINGER[f] + parts[k]
	for who: String in recipe.people:
		body(work, recipe.people[who], out.path_join(who + ".glb"))
	# The clips are turns and hip heights, so one body, the last, stands for all.
	var lib := AnimationLibrary.new()
	for name: String in recipe.clips:
		var c: Dictionary = recipe.clips[name]
		var file := work.path_join(c.from.trim_prefix("cmu ").get_file())
		var took := bvh(file, c.get("cut", [])) if file.ends_with(".bvh") else box(file)
		var travel := Vector3.ZERO
		match c.kind:
			"loop": if file.ends_with(".bvh"): took = stride(took)
			"up": took = settle(took)
		if c.kind == "loop": travel = strip(took)
		var clip := write(took.frames, took.fps)
		if c.kind == "loop": clip.loop_mode = Animation.LOOP_LINEAR
		clip.set_meta("speed", snappedf(travel.length(), 0.01))
		clip.set_meta("from", c.from)
		lib.add_animation(name, clip)
		print("%-12s %.2f s, %.2f m/s" % [name, clip.length, travel.length()])
	print("clips ", error_string(ResourceSaver.save(lib, out.path_join("clips.res"), ResourceSaver.FLAG_COMPRESS)))
	quit()


func body(work: String, who: Dictionary, to: String) -> void:
	var from := load_fbx(work.path_join(who.avatar.get_file()))
	var old: Skeleton3D = from.find_children("*", "Skeleton3D", true, false)[0]
	var skin_old: MeshInstance3D = from.find_children("*", "MeshInstance3D", true, false)[0]
	sk = Skeleton3D.new()
	sk.name = "GeneralSkeleton"
	at.clear()
	turn.clear()
	for b in old.get_bone_count():
		var n: String = names.get(old.get_bone_name(b), "")
		if n == "": continue
		at[n] = old.get_bone_global_rest(b).origin
		turn[n] = old.get_bone_global_rest(b).basis.orthonormalized()
	var order: Array = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"]
	for s in ["Left", "Right"]:
		for l in ["Shoulder", "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot", "Toes"]: order.append(s + l)
	for n in at: if not order.has(n): order.append(n)
	for n in order:
		var i := sk.add_bone(n)
		var u := up_of(n)
		sk.set_bone_parent(i, sk.find_bone(u) if u else -1)
		sk.set_bone_rest(i, Transform3D(Basis.IDENTITY, at[n] - (at[u] if u else Vector3.ZERO)))
	sk.motion_scale = at.Hips.y
	sk.reset_bone_poses()
	# The same mesh: each bind hangs on ours, or on the nearest that we have (face on the head).
	var skin := Skin.new()
	for k in skin_old.skin.get_bind_count():
		var b := old.find_bone(skin_old.skin.get_bind_name(k)) if skin_old.skin.get_bind_name(k) else skin_old.skin.get_bind_bone(k)
		var g := old.get_bone_global_rest(b)
		var c := b
		while c >= 0 and not names.has(old.get_bone_name(c)): c = old.get_bone_parent(c)
		var n: String = names[old.get_bone_name(c)] if c >= 0 else "Hips"
		skin.add_named_bind(n, Transform3D(Basis.IDENTITY, -at[n]) * g * skin_old.skin.get_bind_pose(k))
	var body := MeshInstance3D.new()
	body.name = "Body"
	body.mesh = skin_old.mesh
	body.skin = skin
	body.skeleton = NodePath("..")
	sk.add_child(body)
	for s in body.mesh.get_surface_count():
		var m := StandardMaterial3D.new()
		var was: String = body.mesh.surface_get_material(s).resource_name.to_lower() if body.mesh.surface_get_material(s) else ""
		var part := "opacity" if "opac" in was or "hair" in was else "head" if "head" in was else "body"
		m.albedo_texture = picture(work.path_join("%s_%s.png" % [who.pictures, part]))
		if part == "opacity": m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.roughness = 0.8
		body.mesh.surface_set_material(s, m)
	var top := Node3D.new()
	top.name = "Person"
	top.add_child(sk)
	root.add_child(top)
	for c in top.find_children("*", "", true, false): c.owner = top
	var doc := GLTFDocument.new()
	doc.image_format = "JPEG"
	doc.lossy_quality = 0.88
	var state := GLTFState.new()
	doc.append_from_scene(top, state)
	var tall: float = at.Head.y
	print("%s %s, head joint at %.2f m, hips %.2f m" % [to.get_file(), error_string(doc.write_to_filesystem(state, to)), tall, at.Hips.y])
	from.free()
	root.remove_child(top)


func picture(file: String) -> ImageTexture: return ImageTexture.create_from_image(Image.load_from_file(file))


# Writes global turns, relative to the rest, as turns of our unturned bones.
func write(frames: Array, fps: float) -> Animation:
	var out := Animation.new()
	out.length = (frames.size() - 1) / fps
	var tracks := {}
	for i in sk.get_bone_count():
		var n := sk.get_bone_name(i)
		if not frames[0].turns.has(n): continue
		var t := out.add_track(Animation.TYPE_ROTATION_3D)
		out.track_set_path(t, NodePath("GeneralSkeleton:" + n))
		tracks[n] = t
	var p := out.add_track(Animation.TYPE_POSITION_3D)
	out.track_set_path(p, NodePath("GeneralSkeleton:Hips"))
	for f in frames.size():
		var turns: Dictionary = frames[f].turns
		for n in tracks:
			var u := up_of(n)
			while u and not turns.has(u): u = up_of(u)
			var q: Quaternion = turns[n] if not u else turns[u].inverse() * turns[n]
			out.rotation_track_insert_key(tracks[n], f / fps, q.normalized())
		out.position_track_insert_key(p, f / fps, frames[f].hips / sk.motion_scale)
	return out

func box(file: String) -> Dictionary:
	var n := load_fbx(file)
	var s: Skeleton3D = n.find_children("*", "Skeleton3D", true, false)[0]
	var a: AnimationPlayer = n.find_children("*", "AnimationPlayer", true, false)[0]
	var clip := a.get_animation(a.get_animation_list()[0])
	var fps := 30.0
	var frames := []
	var first := Vector3.ZERO
	for f in int(clip.length * fps) + 1:
		for t in clip.get_track_count():
			var b := s.find_bone(clip.track_get_path(t).get_concatenated_subnames())
			if b < 0: continue
			match clip.track_get_type(t):
				Animation.TYPE_ROTATION_3D: s.set_bone_pose_rotation(b, clip.rotation_track_interpolate(t, f / fps))
				Animation.TYPE_POSITION_3D: s.set_bone_pose_position(b, clip.position_track_interpolate(t, f / fps))
		var whole := []
		for b in s.get_bone_count():
			var u := s.get_bone_parent(b)
			whole.append(s.get_bone_pose(b) if u < 0 else whole[u] * s.get_bone_pose(b))
		var turns := {}
		for b in s.get_bone_count():
			var m: String = names.get(s.get_bone_name(b), "")
			# Both were made for one rig: the turn at rest is the avatar's.
			if at.has(m): turns[m] = (whole[b].basis.orthonormalized() * turn[m].inverse()).get_rotation_quaternion()
		var hips := (whole[s.find_bone("Bip01 Pelvis")] as Transform3D).origin
		if f == 0: first = Vector3(hips.x, 0, hips.z)
		frames.append({"turns": turns, "hips": hips - first})
	n.free()
	return {"frames": frames, "fps": fps}

func arc(a: Vector3, b: Vector3) -> Quaternion: return Quaternion(a.normalized(), b.normalized())

func bvh(file: String, span: Array) -> Dictionary:
	var lines := FileAccess.get_file_as_string(file).replace("\r", "").split("\n")
	var bones := [] # [name, parent, offset, channels]
	var stack := []
	var i := 0
	while not lines[i].begins_with("MOTION"):
		var t := lines[i].strip_edges().replace("\t", " ").split(" ", false)
		if t.size():
			match t[0]:
				"ROOT", "JOINT":
					bones.append([t[1], stack[-1] if stack else -1, Vector3.ZERO, []])
					stack.append(bones.size() - 1)
				"End": stack.append(-2)
				"OFFSET": if stack[-1] != -2: bones[stack[-1]][2] = Vector3(float(t[1]), float(t[2]), float(t[3]))
				"CHANNELS": bones[stack[-1]][3] = Array(t.slice(2))
				"}": stack.pop_back()
		i += 1
	var step := float(lines[i + 2].split(":")[1])
	var hop := roundi(1.0 / 60.0 / step)
	var fps := 1.0 / (step * hop)
	var ours := {}
	for n in CMU: ours[CMU[n]] = n
	for s in ["Left", "Right"]: for l in CMU_LIMB: ours[s + CMU_LIMB[l]] = s + l
	# How the two neutral poses differ: a limb points another way.
	var zero := {}
	for b in bones: zero[b[0]] = b[2] + (zero[bones[b[1]][0]] if b[1] >= 0 else Vector3.ZERO)
	var fix := {}
	for n in ours.values(): fix[n] = Quaternion.IDENTITY
	for s in ["Left", "Right"]:
		for p in [["Shoulder", "UpperArm"], ["UpperArm", "LowerArm"], ["LowerArm", "Hand"], ["UpperLeg", "LowerLeg"], ["LowerLeg", "Foot"], ["Foot", "Toes"]]:
			fix[s + p[0]] = arc(at[s + p[1]] - at[s + p[0]], zero[s + CMU_LIMB[p[1]]] - zero[s + CMU_LIMB[p[0]]])
		fix[s + "Hand"] = fix[s + "LowerArm"]
		fix[s + "Foot"] = Quaternion.IDENTITY
	var data := lines.slice(i + 3)
	var from := int(float(span[0]) / step) if span.size() else 1 # the first line is the neutral pose
	var to := int(float(span[1]) / step) if span.size() else data.size()
	var frames := []
	var k0 := Vector3.INF
	var leg: float = (zero.LeftUpLeg - zero.LeftFoot).length()
	var mine: float = (at.LeftUpperLeg - at.LeftFoot).length()
	var scale := mine / leg
	for f in range(maxi(from, 1), mini(to, data.size()), hop):
		var v := data[f].split_floats(" ", false)
		if v.size() < 10: break
		var k := 0
		var g := []
		var hips := Vector3.ZERO
		var turns := {}
		for b in bones:
			var q := Quaternion.IDENTITY
			var p := Vector3.ZERO
			for c: String in b[3]:
				var x: float = v[k]
				k += 1
				match c:
					"Xposition": p.x = x
					"Yposition": p.y = x
					"Zposition": p.z = x
					"Xrotation": q *= Quaternion(Vector3.RIGHT, deg_to_rad(x))
					"Yrotation": q *= Quaternion(Vector3.UP, deg_to_rad(x))
					"Zrotation": q *= Quaternion(Vector3.BACK, deg_to_rad(x))
			g.append(q if b[1] < 0 else g[b[1]] * q)
			if b[1] < 0: hips = p * scale
			if ours.has(b[0]): turns[ours[b[0]]] = g[-1] * fix[ours[b[0]]]
		if not k0.is_finite(): k0 = Vector3(hips.x, 0, hips.z)
		frames.append({"turns": turns, "hips": hips - k0})
	return {"frames": frames, "fps": fps}


# Where a bone is in a frame.
func place(frame: Dictionary, bone: String) -> Vector3:
	var chain := [bone]
	while chain[0] != "Hips": chain.push_front(up_of(chain[0]))
	var p: Vector3 = frame.hips
	var q: Quaternion = frame.turns.Hips
	for i in range(1, chain.size()):
		p += q * (at[chain[i]] - at[chain[i - 1]])
		q = frame.turns.get(chain[i], q)
	return p


# Everything moved and turned as one: `from` comes to the origin, and what looked along `ahead` looks along +Z.
func rebase(frames: Array, from: Vector3, ahead: Vector3) -> void:
	var q := Quaternion(Vector3.UP, -atan2(ahead.x, ahead.z))
	for f in frames:
		f.hips = q * (f.hips - from)
		for n in f.turns: f.turns[n] = (q * f.turns[n]).normalized()


# Puts the lower foot of the given frames on the floor.
func ground(all: Array, standing: Array) -> void:
	var low := INF
	for f in standing: low = minf(low, minf(place(f, "LeftFoot").y - at.LeftFoot.y, place(f, "RightFoot").y - at.RightFoot.y))
	for f in all: f.hips.y -= low


# A get-up ends standing over the origin, looking along +Z. The waiting at both ends is cut off.
func settle(took: Dictionary) -> Dictionary:
	var fr: Array = took.frames
	var moves := func(a: Dictionary, b: Dictionary) -> float:
		var sum: float = a.hips.distance_to(b.hips)
		for n in ["Hips", "UpperChest", "LeftUpperLeg", "RightUpperLeg", "LeftUpperArm", "RightUpperArm"]: sum += a.turns[n].angle_to(b.turns[n]) * 0.1
		return sum
	var lies: float = fr[0].hips.y
	var a := 0
	while a < fr.size() - 20 and moves.call(fr[0], fr[a + 8]) < 0.09: a += 1
	var high := 0.0
	for f in fr: high = maxf(high, f.hips.y)
	var b := a
	while b < fr.size() - 1 and fr[b].hips.y < lies + (high - lies) * 0.93: b += 1
	b = mini(b + int(took.fps * 0.35), fr.size() - 1)
	fr = fr.slice(a, b + 1)
	ground(fr, fr.slice(-6))
	var last: Dictionary = fr[-1]
	rebase(fr, Vector3(last.hips.x, 0, last.hips.z), last.turns.Hips * Vector3.BACK)
	took.frames = fr
	return took


# The one stride in a long walk that begins as it ends, and goes straight on.
func stride(took: Dictionary) -> Dictionary:
	var fr: Array = took.frames
	var fps: float = took.fps
	var best := INF
	var cut := [0, 0]
	for a in range(0, fr.size() - int(fps * 2.4), 3):
		for n in range(int(fps * 0.8), int(fps * 2.4), 2):
			var b := a + n
			var way: Vector3 = fr[b].hips - fr[a].hips
			way.y = 0.0
			if way.length() / n * fps < 0.35: continue
			var half: Vector3 = fr[a + n / 2].hips - fr[a].hips
			half.y = 0.0
			var bad: float = way.angle_to(half) * 0.7
			for m in ["Hips", "UpperChest", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg", "LeftUpperArm", "RightUpperArm"]: bad += fr[a].turns[m].angle_to(fr[b].turns[m])
			# and both legs have gone through: half way it is another pose
			bad += maxf(0.35 - fr[a].turns.LeftUpperLeg.angle_to(fr[a + n / 2].turns.LeftUpperLeg), 0.0) * 4.0
			if bad < best:
				best = bad
				cut = [a, b]
	fr = fr.slice(cut[0], cut[1] + 1)
	print("  stride at %.2f s, %d frames, ends off by %.2f rad" % [cut[0] / fps, fr.size(), best])
	ground(fr, fr)
	took.frames = fr
	return took


# On the spot, looking the way it went. Returns metres a second. The ends are drawn together.
func strip(took: Dictionary) -> Vector3:
	var fr: Array = took.frames
	var way: Vector3 = fr[-1].hips - fr[0].hips
	way.y = 0.0
	var secs: float = (fr.size() - 1) / took.fps
	if way.length() / secs > 0.2: rebase(fr, Vector3(fr[0].hips.x, 0, fr[0].hips.z), way)
	else: rebase(fr, Vector3(fr[0].hips.x, 0, fr[0].hips.z), Vector3.BACK)
	var go: Vector3 = fr[-1].hips - fr[0].hips
	go.y = 0.0
	var off := {}
	for n in fr[0].turns: off[n] = (fr[0].turns[n] * fr[-1].turns[n].inverse()).normalized()
	var lift: float = fr[0].hips.y - fr[-1].hips.y
	var mean := Vector3.ZERO
	for i in fr.size():
		var k := i / float(fr.size() - 1)
		fr[i].hips -= go * k
		fr[i].hips.y += lift * k
		for n in fr[i].turns: fr[i].turns[n] = (Quaternion.IDENTITY.slerp(off[n], k) * fr[i].turns[n]).normalized()
		mean += fr[i].hips / fr.size()
	for f in fr: f.hips -= Vector3(mean.x, 0, mean.z)
	return go / secs if way.length() / secs > 0.2 else Vector3.ZERO
