extends SceneTree
## How well people touch things, in millimetres:
## godot --headless --path STAGE --script touch.gd -- LIBRARY VERSION [BODY ...]
## Skins every vertex as the renderer does and measures it against the wheel,
## the cup, the seat and the floor. Prints one line per contact.

const People := preload("res://addons/anka_world/people/people.gd")
const Props := preload("res://addons/anka_world/people/props.gd")
const WEAR := {"mara": {"body": "mara", "top": "blouse", "legs": "blue_jeans", "feet": "trainers", "moves": "f"},
	"owen": {"body": "owen", "top": "sweater", "legs": "worn_jeans", "feet": "boots", "moves": "m"}}
const FINGERS := ["Thumb", "Index", "Middle", "Ring", "Little"]

var people: RefCounted
var who: Node3D
var props: Node3D
var _poses: Array[Transform3D] = []


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	people = People.new(args[0], args[1])
	for name in (args.slice(2) if args.size() > 2 else PackedStringArray(["mara", "owen"])):
		await wheel(name)
		await cup(name, "Idle")
		await cup(name, "Sit")
		await chair(name)
		await feet(name, "Walk")
		await feet(name, "Run")
		await feet(name, "Idle")
		for action in ["Idle", "Walk", "Talk", "Sit"]: await posture(name, action)
	quit()


func enter(name: String, prop: String) -> void:
	who = people.person(WEAR[name])
	root.add_child(who)
	who.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	props = Node3D.new()
	root.add_child(props)
	Props.scene(prop, props, who)
	who._solver.modification_processed.connect(func():
		_poses.clear()
		for i in who.rig.get_bone_count(): _poses.append(who.rig.get_bone_global_pose(i)))


func leave() -> void:
	props.free()
	who.free()


func settle(frames := 6) -> void:
	for i in frames:
		if is_instance_valid(who): who.snap()
		await process_frame


## World places of a surface's vertices, and the bone that leads each.
func skin(name: String) -> Dictionary:
	var node: MeshInstance3D = who.rig.get_node(name)
	var arrays := node.mesh.surface_get_arrays(0)
	var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var b: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var w: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var used := {}
	for i in arrays[Mesh.ARRAY_INDEX]: used[i] = true
	var moves: Array[Transform3D] = []
	for i in _poses.size(): moves.append(who.rig.global_transform * _poses[i] * who.rig.get_bone_global_rest(i).affine_inverse())
	var at := PackedVector3Array()
	var lead := PackedStringArray()
	for i in used:
		var p := Vector3.ZERO
		for k in 4: p += moves[b[i * 4 + k]] * v[i] * w[i * 4 + k]
		at.append(p)
		lead.append(who.rig.get_bone_name(b[i * 4]))
	return {"at": at, "lead": lead}


## Nearest approach of each finger and the palm to a shape, and the deepest cut.
func grip(side: String, away: Callable) -> String:
	var body := skin("Body")
	var near := {}
	for i in body.at.size():
		if not body.lead[i].begins_with(side): continue
		var part := "Palm" if body.lead[i] == side + "Hand" else ""
		for finger in FINGERS:
			if body.lead[i].begins_with(side + finger): part = finger
		if part == "": continue
		near[part] = minf(near.get(part, INF), away.call(body.at[i]))
	var out := side + ":"
	for part in ["Palm"] + FINGERS: out += " %s %.1f" % [part.to_lower(), near.get(part, INF) * 1000]
	return out


func wheel(name: String) -> void:
	await enter(name, "car")
	var rim: Node3D = props.get_node("Car/Wheel")
	for angle in [-0.75, -0.4, 0.0, 0.4, 0.75]:
		Props.steer(props, angle)
		await settle()
		for side in ["Left", "Right"]:
			print("%s wheel %+.2f %s" % [name, angle, grip(side, func(p):
				var q: Vector3 = rim.global_transform.affine_inverse() * p
				return Vector2(Vector2(q.x, q.y).length() - Props.CAR.radius, q.z).length() - Props.CAR.section)])
	print("%s car seat %.1f" % [name, seat_gap(props.get_node("Car").global_transform * Props.driver()) * 1000])
	var car: Transform3D = props.get_node("Car").global_transform
	for side in ["Left", "Right"]:
		var foot := skin("Feet")
		var plane := Transform3D(who.global_basis * Basis(Vector3.RIGHT, Props.CAR.pitch), car * Props.CAR.pedals[side]).affine_inverse()
		var low := INF
		for i in foot.at.size():
			if foot.lead[i].begins_with(side): low = minf(low, (plane * foot.at[i]).y)
		print("%s pedal %s %.1f" % [name, side, low * 1000])
	leave()


## Lowest cloth over the middle of the seat, against the seat.
func seat_gap(place: Transform3D, nodes := ["Legs", "Top"]) -> float:
	var back := place.affine_inverse()
	var low := INF
	for node in nodes:
		var cloth := skin(node)
		for i in cloth.at.size():
			if not ["Hips", "Spine", "UpperLeg"].any(func(b): return b in cloth.lead[i]): continue           # not a shin drawn back under the seat
			var q: Vector3 = back * cloth.at[i]
			if absf(q.x) < 0.2 and absf(q.z) < 0.12: low = minf(low, q.y)
	return low


## How upright somebody is over a whole clip, contacts and all: lean of the lines from hip to
## chest, chest to neck and neck to head, degrees forward, how far the shoulders are
## before the hips and the ears before the shoulders, in millimetres. clips.py makes them stand as
## their own captures do; compare with what it prints for those.
func posture(name: String, action: String) -> void:
	await enter(name, "chair" if action == "Sit" else "")
	who.play(action, 0.0)
	var length: float = who.player.get_animation(action).length
	var sum := [0.0, 0.0, 0.0, 0.0, 0.0]
	for i in 24:
		who.player.seek(length * i / 24.0, true)
		await settle(2)
		var at := func(n): return _poses[who._bone[n]].origin
		var hip: Vector3 = (at.call("LeftUpperLeg") + at.call("RightUpperLeg")) * 0.5
		var shoulder: Vector3 = (at.call("LeftUpperArm") + at.call("RightUpperArm")) * 0.5
		var across: Vector3 = at.call("LeftUpperLeg") - at.call("RightUpperLeg")
		var ahead := (across * Vector3(1, 0, 1)).normalized().cross(Vector3.UP)
		var rest: Vector3 = (who._at("LeftEye") + who._at("RightEye")) * 0.5
		var ear: Vector3 = _poses[who._bone.Head] * (Vector3(0, rest.y - 0.03, who._at("Head").z) - who._at("Head"))
		var spine := [hip, at.call("UpperChest"), at.call("Neck"), at.call("Head")]
		for k in 3: sum[k] += rad_to_deg(atan2((spine[k + 1] - spine[k]).dot(ahead), spine[k + 1].y - spine[k].y)) / 24.0
		sum[3] += (shoulder - hip).dot(ahead) * 1000.0 / 24.0
		sum[4] += (ear - shoulder).dot(ahead) * 1000.0 / 24.0
	print("%s posture %s: hip-chest %.1f chest-neck %.1f neck-head %.1f degrees, shoulder over hip %.0f ear over shoulder %.0f mm" % ([name, action] + sum))
	leave()


func cup(name: String, action: String) -> void:
	await enter(name, "cup" + (" chair" if action == "Sit" else ""))
	if action == "Idle": who.play("Idle", 0.0)
	who.player.advance(0.4)
	who.sip_at(0.0)
	await settle()
	var held: Node3D = props.get_node("Cup")
	var wall := func(p: Vector3) -> float:
		var q: Vector3 = held.global_transform.affine_inverse() * p
		return maxf(Vector2(q.x, q.z).length() - lerpf(0.029, 0.040, clampf(q.y / 0.104, 0.0, 1.0)), maxf(-q.y, q.y - 0.104))
	print("%s cup %s %s, leans %.1f deg" % [name, action, grip("Right", wall), rad_to_deg(held.global_basis.y.angle_to(Vector3.UP))])
	for amount in [0.45, 0.55]:
		who.sip_at(amount)
		await settle()
		var near := held.global_transform * (Props.CUP.rim + Vector3(0, 0, -Props.CUP.mouth))
		var lips: Vector3 = who.rig.global_transform * _poses[who._bone.Head] * (who._vector(who.about.measures.lips) - who._at("Head"))
		var into := INF
		var face := skin("Head")
		for p in face.at: into = minf(into, wall.call(p))
		print("%s sip %s %.2f rim to lips %.1f, cup to face %.1f, tilt %.0f deg" % [name, action, amount, near.distance_to(lips) * 1000, into * 1000, rad_to_deg(held.global_basis.y.angle_to(Vector3.UP))])
	leave()


func chair(name: String) -> void:
	await enter(name, "chair")
	who.player.advance(0.5)
	await settle(60)         # the hands are laid down in a third of a second
	var chair: Transform3D = props.get_node("Chair").global_transform
	print("%s chair seat %.1f, with the hem of the top %.1f, soles %s" % [name, seat_gap(chair, ["Legs"]) * 1000, seat_gap(chair) * 1000, soles()])
	var thighs := skin("Legs")
	for side in ["Left", "Right"]:
		var hand := skin("Body")
		var deep := INF
		for i in hand.at.size():
			if not hand.lead[i].begins_with(side) or not ("Hand" in hand.lead[i] or "Middle" in hand.lead[i]): continue
			var hip: Vector3 = who.rig.global_transform * _poses[who._bone[side + "UpperLeg"]].origin
			var knee: Vector3 = who.rig.global_transform * _poses[who._bone[side + "LowerLeg"]].origin
			var t := clampf((hand.at[i] - hip).dot(knee - hip) / (knee - hip).length_squared(), 0.0, 1.0)
			deep = minf(deep, hand.at[i].distance_to(hip.lerp(knee, t)) - lerpf(who.about.measures.thigh[0], who.about.measures.thigh[1], t))
		print("%s chair %s hand to thigh %.1f" % [name, side, deep * 1000])
	leave()


func soles() -> String:
	var out := ""
	var foot := skin("Feet")
	for side in ["Left", "Right"]:
		var low := INF
		for i in foot.at.size():
			if foot.lead[i].begins_with(side): low = minf(low, foot.at[i].y)
		out += "%s %.1f " % [side, low * 1000]
	return out


## Slip of the standing foot while the walker goes at the clip's own speed.
func feet(name: String, action: String) -> void:
	await enter(name, "")
	who.play(action, 0.0)
	var length: float = who.player.get_animation(action).length
	var speed: float = who.speed_of(action)
	var old := {}
	var slip := {"Left": 0.0, "Right": 0.0}
	var down := 0
	var low := INF
	var steps := 48
	for i in steps + 1:
		who.player.seek(length * i / steps * 0.9999, true)
		who.position.z = speed * length * i / steps
		await process_frame
		await process_frame
		var foot := skin("Feet")
		for side in ["Left", "Right"]:
			# The patch of sole that bears: vertices on the ground now and before.
			var now := {}
			for k in foot.at.size():
				if foot.lead[k].begins_with(side):
					low = minf(low, foot.at[k].y)
					if foot.at[k].y < 0.006: now[k] = foot.at[k]
			var least := INF
			for k in now:
				if old.has(side) and old[side].has(k): least = minf(least, Vector2(now[k].x - old[side][k].x, now[k].z - old[side][k].z).length())
			if least < INF and who._steps.get(side, {}).get("on", "") + str(who._planted.has(side)) != "false":         # a foot that swings close over the ground does not slip
				slip[side] += least
				down += 1
			old[side] = now
	print("%s %s slip in one cycle, mm: left %.0f right %.0f over %d frames down; deepest sole %.1f; speed %.2f m/s" % [name, action, slip.Left * 1000, slip.Right * 1000, down, low * 1000, speed])
	leave()
