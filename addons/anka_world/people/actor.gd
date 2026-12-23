extends Node3D
## A person who acts. Made by people.gd. Faces +Z, floor at y = 0.
##
## Captured clips move the body. After each clip frame `_solve` puts the parts
## that touch something where they belong: hips on the seat, soles on the floor
## or pedals, hands on what they hold, a cup's rim at the lips. Clips and
## blending are Godot's AnimationPlayer. Limbs are solved here because
## TwoBoneIK3D keeps the twist it finds, and these arms and legs need their
## hinge to lie in the bend with the twist shared out along the limb.

## Bend axes of elbow and knee at rest, measured over five captured clips by
## two performers (spread 3 to 6 degrees). The same for every body, since all
## bones rest unturned.
const HINGE := {"LeftLowerArm": Vector3(-0.524, -0.851, 0.012), "RightLowerArm": Vector3(-0.524, 0.851, -0.012),
	"LeftLowerLeg": Vector3(0.959, 0.149, -0.24), "RightLowerLeg": Vector3(0.959, -0.149, 0.24)}
const SIDES := ["Left", "Right"]
const FINGERS := ["Index", "Middle", "Ring", "Little"]
const PARTS := ["Proximal", "Intermediate", "Distal"]
## How far the palm gives under a firm hold, metres.
const GIVE := 0.0015
## Blinks a minute at rest: Bentivoglio et al. 1997.
const BLINKS := 17.0
## Feet that stay where they stand, and feet that go with the clip.
const STANDING := ["Idle", "Drink"]

## The clips step to a chair. Past a sill the last step is this much longer.
const STEP_OUT := 0.3

signal finished(action: String)

var rig: Skeleton3D
var player: AnimationPlayer
var about: Dictionary
var moves: Dictionary
## Thickness of the shoe's sole.
var lift := 0.0
## Thickness of the cloth under a sitter.
var under := 0.0
## What each hand has hold of: Left and Right to a dictionary, see `reach`.
var hands := {}
## Where each sole is to stand, in world space, or nothing.
var soles := {}
## Height of the ground under a world point, for steps, sills and car floors.
## Without it the ground is level at the actor's own height.
var floor_at: Callable
## Turns the trunk from the hips up: x forward, y to the left, z to the side.
var lean := Vector3.ZERO
var seat: Node3D
var seat_at := Transform3D.IDENTITY
var gaze: Variant = null

var _bone := {}
var _rest: PackedVector3Array = []
var _solver: SkeletonModifier3D
var _seated := 0.0
var _above := 0.12
var _sip := -1.0
var _sip_for := 4.0
var _planted := {}
var _steps := {}
var _lap := {}
var _board := {}
var _face: Array = []
var _blink := 2.0
var _nod := -1.0
var _look := Vector2.ZERO
var _action := ""
var _head_layer := {}
static var _grips := {}
var _random := RandomNumberGenerator.new()


class Solver extends SkeletonModifier3D:
	var actor: Node3D

	func _process_modification_with_delta(delta: float) -> void:
		actor._solve(delta)


func setup(from: Dictionary, clips: Resource) -> void:
	about = from
	moves = clips.about.clips
	rig = get_node("Skeleton3D")
	rig.position.y = lift
	for i in rig.get_bone_count():
		_bone[rig.get_bone_name(i)] = i
		_rest.append(rig.get_bone_global_rest(i).origin)
	player = AnimationPlayer.new()
	player.name = "AnimationPlayer"
	add_child(player)
	player.root_node = NodePath("..")
	player.add_animation_library("", clips.clips)
	player.animation_finished.connect(func(name): finished.emit(String(name)))
	_above = float(about.measures.seat)
	_solver = Solver.new()
	_solver.name = "Contacts"
	_solver.actor = self
	rig.add_child(_solver)
	for node in rig.get_children():
		if node is MeshInstance3D and node.mesh.get_blend_shape_count() > 0: _face.append(node)
	_random.seed = hash(about.name)


## Every material, for a place to bind its light and shade to.
func materials() -> Array:
	var out := []
	for node in rig.find_children("*", "MeshInstance3D", true, false):
		var look: Material = node.get_active_material(0)
		while look:
			if look is ShaderMaterial and not look in out: out.append(look)
			look = look.next_pass
	return out


# --- what a game calls ----------------------------------------------------

## Play a clip by name. The clip keeps its own pace unless told otherwise.
func play(action: String, fade := 0.25, speed := 1.0) -> void:
	if not player.has_animation(action):
		push_error("No such action: " + action)
		return
	if action != _action:
		_planted.clear()
		_lap.clear()
		_board = {}
	_action = action
	player.speed_scale = 1.0
	player.play(action, fade, speed)


## Hold a clip at a share of its length, for motion the game steers itself.
func pose(action: String, amount: float) -> void:
	if action != _action: _planted.clear()
	_action = action
	player.play(action)
	player.seek(clampf(amount, 0.0, 0.9999) * player.get_animation(action).length, true)
	player.pause()


## Stand, walk or run so that the feet match this speed over the ground.
func pace(metres_per_second: float) -> void:
	if metres_per_second < 0.12:
		if _action != "Idle": play("Idle", 0.2)
		return
	var action := "Run" if metres_per_second > 1.9 else "Walk"
	if _action != action: play(action, 0.18)
	player.speed_scale = metres_per_second / speed_of(action)


## Metres a second at which a clip's feet do not slide on this body.
func speed_of(action: String) -> float:
	return moves[action].get("speed", 0.0) * stature()


## Metres travelled in one turn of a walk or run.
func stride(action: String) -> float:
	return moves[action].get("stride", 0.0) * stature()


# Clips were fitted on a body with hips at this height.
func stature() -> float:
	return float(about.at[0][1]) / 0.870


## Sit with the hips on `at` in the space of `where`: the middle of the
## contact on top of the cushion, +Z the way the sitter faces.
func sit(where: Node3D, at := Transform3D.IDENTITY, action := "Sit") -> void:
	# Straight from boarding the hips are on the seat already.
	if not _board.is_empty(): _seated = 1.0
	seat = where
	seat_at = at
	_board = {}
	play(action, 0.3)


func rise() -> void:
	seat = null
	soles.clear()


## Bring a hand to a thing and close it. `grip` is in the thing's space: its
## origin on the middle of what is held, its Y the way the index finger's side
## of the hand points. `radius` is half the thickness there. With `flat` the
## open palm rests on a surface at the grip instead, whose Y points out of it.
func reach(side: String, thing: Node3D, grip := Transform3D.IDENTITY, radius := 0.02, how := {}) -> void:
	var hold := {"thing": thing, "grip": grip, "radius": radius, "weight": 0.0, "to": 1.0, "speed": 1.0 / maxf(how.get("seconds", 0.35), 0.001),
		"carry": false, "flat": how.get("flat", false), "elbow": how.get("elbow", Vector3.ZERO)}
	hands[side] = hold
	if hold.flat:
		hold.curl = _open()
	else:
		hold.merge(_close(side, radius))


## Take a thing along. The hand carries it before the chest, level, and `sip`
## brings its rim to the lips. `rim` is the middle of the rim and `mouth` its
## radius, in the thing's own space with Y up.
func carry(thing: Node3D, grip := Transform3D.IDENTITY, radius := 0.036, how := {}) -> void:
	var side: String = how.get("side", "Right")
	reach(side, thing, grip, radius, how)
	hands[side].carry = true
	hands[side].rim = how.get("rim", Vector3(0, 0.1, 0))
	hands[side].mouth = how.get("mouth", 0.036)
	hands[side].weight = 1.0 if how.get("seconds", 0.0) <= 0.0 else 0.0


## Take a thing from where it stands: the hand goes to it, closes, and brings it
## to the chest. Emits finished("PickUp").
func pick_up(thing: Node3D, grip := Transform3D.IDENTITY, radius := 0.036, how := {}) -> void:
	var side: String = how.get("side", "Right")
	carry(thing, grip, radius, how.merged({"seconds": how.get("seconds", 0.8) * 0.5}, true))
	hands[side].merge({"carry": false, "brings": how.get("seconds", 0.8) * 0.5})


## Set what is carried down at a place in the world, let go and draw back.
## Emits finished("PutDown") when it stands; the thing stays where it was put.
func put_down(place: Transform3D, side := "Right", seconds := 0.7) -> void:
	if not hands.has(side): return
	hands[side].merge({"place": place, "along": 0.0, "pace": 1.0 / maxf(seconds, 0.001)}, true)


## Let go. The arm goes back to the clip.
func drop(side := "Right", seconds := 0.3) -> void:
	if not hands.has(side): return
	hands[side].to = 0.0
	hands[side].speed = 1.0 / maxf(seconds, 0.001)


## Drink from what is carried, with the head and shoulder of a captured sip.
func sip(seconds := 4.0) -> void:
	_sip = 0.0
	_sip_for = seconds


## Hold the sip at a share of its length. -1 ends it.
func sip_at(amount: float) -> void:
	_sip = amount
	_sip_for = INF


## Both hands on a wheel and feet on pedals. `wheel` turns about its own Z.
## how: radius, section (half the rim's thickness), hands {Left, Right} in
## radians from +X, pedals {Left, Right} sole points in the space of `where`.
func drive(where: Node3D, at: Transform3D, wheel: Node3D, how: Dictionary) -> void:
	# Shorter drivers slide the seat forward.
	var slide := clampf((1.76 - float(about.height)) * 0.4, 0.0, 0.09)
	sit(where, at * Transform3D(Basis.IDENTITY, Vector3(0, 0, slide)), "Seat")
	for side in SIDES:
		if how.get("hands", {}).has(side): hold_wheel(side, wheel, how.hands[side], how.radius, how.section, how.get("seconds", 0.35))
		if how.get("pedals", {}).has(side): soles[side] = {"where": where, "at": how.pedals[side], "pitch": how.get("pitch", 0.0)}


## Get into a seat from its left (action BoardIn) or out of it to the left
## (BoardOut). The game steers `amount` from 0 to 1. The clip is laid so that its
## seated end is on the seat; `stand_point` says where its other end stands. Give
## `floor_at` the sill and the car's floor, and call `drive` or `sit` at the end.
func board(where: Node3D, at: Transform3D, amount: float, action := "BoardIn") -> void:
	seat = null
	soles.clear()
	pose(action, amount)
	_board = {"where": where, "at": at, "action": action, "amount": amount}


## Where a walker is to stand, and face, to begin a BoardIn or end a BoardOut.
func stand_point(where: Node3D, at: Transform3D, action := "BoardIn") -> Transform3D:
	var clip := player.get_animation(action)
	var spot := _laid(where.global_transform * at, action) * _hips(clip, 0.0 if action == "BoardIn" else clip.length)
	spot.origin += (where.global_transform * at).basis.x.normalized() * STEP_OUT
	var way := spot.basis.z
	return Transform3D(Basis(Vector3.UP, atan2(way.x, way.z)), Vector3(spot.origin.x, global_position.y, spot.origin.z))


# The clip's hips at a time, sized for this body.
func _hips(clip: Animation, time: float) -> Transform3D:
	var spot := clip.position_track_interpolate(clip.find_track(NodePath("Skeleton3D:Hips"), Animation.TYPE_POSITION_3D), time) * rig.motion_scale
	return Transform3D(Basis(clip.rotation_track_interpolate(clip.find_track(NodePath("Skeleton3D:Hips"), Animation.TYPE_ROTATION_3D), time)), spot)


# From the clip's space to the space of `place`, seated ends together, level.
func _laid(place: Transform3D, action: String) -> Transform3D:
	var clip := player.get_animation(action)
	var end := _hips(clip, clip.length if action == "BoardIn" else 0.0)
	var a := end.basis.z
	var b := place.basis.z
	var turn := Basis(Vector3.UP, atan2(b.x, b.z) - atan2(a.x, a.z))
	var offset := place.origin - turn * end.origin
	return Transform3D(turn, Vector3(offset.x, 0.0, offset.z))


func _boarding(into: Transform3D) -> void:
	var place: Transform3D = _board.where.global_transform * _board.at
	var clip := player.get_animation(_board.action)
	var laid := _laid(into * place, _board.action)
	var spot := Transform3D(Basis(rig.get_bone_pose_rotation(_bone.Hips)), rig.get_bone_pose_position(_bone.Hips))
	var low := _hips(clip, clip.length if _board.action == "BoardIn" else 0.0).origin.y
	var high := _hips(clip, 0.0 if _board.action == "BoardIn" else clip.length).origin.y
	# The lower the hips, the more they belong to the seat's height and tilt.
	var down := smoothstep(0.0, 1.0, inverse_lerp(high, low, spot.origin.y))
	var frame := (into * place).basis.orthonormalized()
	var level := Basis(Vector3.UP, atan2(frame.z.x, frame.z.z))
	var goal := laid * spot
	var away: float = _board.amount if _board.action == "BoardOut" else 1.0 - _board.amount
	goal.origin += (into * place).basis.x.normalized() * STEP_OUT * smoothstep(0.35, 0.9, away)
	goal.origin.y += ((into * place * Vector3(0, _above, 0)).y - low) * down
	goal.basis = Basis(Quaternion.IDENTITY.slerp((frame * level.inverse()).get_rotation_quaternion(), down)) * goal.basis
	rig.set_bone_pose_position(_bone.Hips, goal.origin)
	rig.set_bone_pose_rotation(_bone.Hips, goal.basis.orthonormalized().get_rotation_quaternion())


func hold_wheel(side: String, wheel: Node3D, angle: float, radius: float, section: float, seconds := 0.35) -> void:
	var out := Vector3(cos(angle), sin(angle), 0.0)
	var along := Vector3(-out.y, out.x, 0.0)
	if along.y < 0.0 or (absf(along.y) < 0.2 and along.x * (1.0 if side == "Left" else -1.0) > 0.0): along = -along
	reach(side, wheel, Transform3D(Basis(along.cross(Vector3.BACK), along, Vector3.BACK), out * radius), section,
		{"seconds": seconds, "elbow": Vector3(0.35 if side == "Left" else -0.35, -1.0, -0.1)})


## Look at a point in the world, or null to look where the clip does.
func look(at: Variant) -> void:
	gaze = at


func nod() -> void:
	_nod = 0.0


## An open expression from 0 to 1: jaw, smile, purse, blink_l, blink_r.
func express(name: String, amount: float) -> void:
	for node: MeshInstance3D in _face:
		var i := node.find_blend_shape_by_name(name)
		if i >= 0: node.set_blend_shape_value(i, amount)


## Jump. The game moves the body; this gives the pose. stage is "gather" (sink
## before the leap), "fly" or "land", amount runs from 0 to 1 within it.
func leap(stage: String, amount: float) -> void:
	var marks: Array = moves.Jump.marks
	var from: int = {"gather": 0, "fly": 2, "land": 3}[stage]
	var a: float = marks[from] if stage != "fly" else marks[1]
	var b: float = marks[1] if stage == "gather" else (marks[2] if stage == "fly" else marks[3])
	if stage == "land": a = marks[2]
	pose("Jump", lerpf(a, b, clampf(amount, 0.0, 1.0)))


## Put a rigid piece on its bone.
func wear(id: String, piece: Resource, meshes: Dictionary) -> void:
	var socket := BoneAttachment3D.new()
	socket.name = id.capitalize()
	get_node("Skeleton3D").add_child(socket)
	socket.bone_name = piece.about.bone
	for name in meshes:
		var node := MeshInstance3D.new()
		node.name = name
		node.mesh = meshes[name]
		socket.add_child(node)


# --- contacts ---------------------------------------------------------------

func _solve(dt: float) -> void:
	var into := rig.global_transform.affine_inverse()
	_seated = move_toward(_seated, 1.0 if seat else 0.0, dt / 0.3) if dt > 0.0 else float(seat != null)
	if seat: _sit(into)
	elif not _board.is_empty(): _boarding(into)
	if lean != Vector3.ZERO:
		for bone in ["Spine", "Chest", "UpperChest"]:
			var up := _global(rig.get_bone_parent(_bone[bone])).basis
			_turn(bone, up * Basis.from_euler(lean / 3.0) * up.inverse() * _global(_bone[bone]).basis)
	for side in SIDES: _foot(side, into, dt)
	if seat: _settle(into)
	_forward(into)
	_sipping(dt)
	_heads(into, dt)
	for side in SIDES:
		if hands.has(side): _hand(side, into, dt)
		elif seat: _off_lap(side)
	_twists()
	_eyes(dt)


func _global(bone: int) -> Transform3D:
	return rig.get_bone_global_pose(bone)


func _at(name: String) -> Vector3:
	return _rest[_bone[name]]


func _turn(name: String, basis: Basis) -> void:
	var bone: int = _bone[name]
	var up := rig.get_bone_parent(bone)
	var over := _global(up).basis if up >= 0 else Basis.IDENTITY
	rig.set_bone_pose_rotation(bone, (over.inverse() * basis).orthonormalized().get_rotation_quaternion())


func _sit(into: Transform3D) -> void:
	var place := into * seat.global_transform * seat_at
	var way := place.basis.orthonormalized()
	var hips := place * Vector3(0, _above, 0)
	var share := smoothstep(0.0, 1.0, _seated)
	rig.set_bone_pose_position(_bone.Hips, rig.get_bone_pose_position(_bone.Hips).lerp(hips, share))
	rig.set_bone_pose_rotation(_bone.Hips, rig.get_bone_pose_rotation(_bone.Hips).slerp((way * Basis(rig.get_bone_pose_rotation(_bone.Hips))).get_rotation_quaternion(), share))


## Let the lowest skin over the cushion, and the cloth under it, touch. The legs
## have their final pose only now, so the height found here is for the next frame.
func _settle(into: Transform3D) -> void:
	var low := INF
	var back := (into * seat.global_transform * seat_at).affine_inverse()
	for p in about.measures.sits:
		var at := Vector3(p[0], p[1], p[2])
		var spot := back * (_global(_bone[p[3]]) * (at - _at(p[3])) * float(p[4]) + _global(_bone[p[5]]) * (at - _at(p[5])) * (1.0 - float(p[4])))
		if absf(spot.z) < 0.12: low = minf(low, spot.y)
	if low < INF and _seated >= 1.0: _above += under - low


## Heel and ball under the shoe with the foot in its pose, skeleton space.
func _sole(side: String, foot: Transform3D) -> Array:
	var m: Dictionary = about.measures[side]
	var ankle := _at(side + "Foot")
	return [foot * (Vector3(m.heel[0], -lift, m.heel[2]) - ankle), foot * (Vector3(m.ball[0], -lift, m.ball[2]) - ankle)]


func _foot(side: String, into: Transform3D, dt: float) -> void:
	var now := _global(_bone[side + "Foot"])
	var knee := _global(_bone[side + "LowerLeg"]).origin
	var hip := _global(_bone[side + "UpperLeg"]).origin
	var toward := knee - (hip + now.origin) * 0.5
	var want := now
	if soles.has(side):
		# The ball of the foot goes on the mark, the foot turned as told.
		var mark: Dictionary = soles[side]
		var frame: Transform3D = into * mark.where.global_transform
		var ahead := Basis.IDENTITY
		if seat:
			var z := into.basis * seat.global_basis * seat_at.basis.z
			ahead = Basis(Vector3.UP, atan2(z.x, z.z))
		want.basis = ahead * Basis(Vector3.RIGHT, mark.pitch)
		var m: Dictionary = about.measures[side]
		want.origin = frame * (mark.at as Vector3) - want.basis * (Vector3(m.ball[0], -lift, m.ball[2]) - _at(side + "Foot"))
		mark.weight = minf(mark.get("weight", 0.0) + dt * float(mark.get("speed", 3.0)), 1.0)
		if mark.weight < 1.0: want = now.interpolate_with(want, smoothstep(0.0, 1.0, mark.weight))
		toward = ahead.z + Vector3(0, 0.5, 0) + ahead.x * (0.12 if side == "Left" else -0.12)
	elif seat or _action in STANDING:
		# Flat on the floor where the clip first put it.
		if not _planted.has(side):
			if player.is_playing() and player.current_animation_position < 0.0: return
			var z := now.basis.z
			var yaw := Basis(Vector3.UP, atan2(z.x, z.z))
			_planted[side] = Transform3D(yaw, Vector3(now.origin.x, _at(side + "Foot").y, now.origin.z))
		var planted: Transform3D = _planted[side]
		if seat:
			planted = Transform3D(Basis(Vector3.UP, atan2(now.basis.z.x, now.basis.z.z)), Vector3(now.origin.x, _at(side + "Foot").y, now.origin.z))
			planted.origin = planted.origin.lerp(now.origin, 1.0 - smoothstep(0.0, 1.0, _seated))
		want = planted
	else:
		_step(side, now, dt)
		want.origin = into * (rig.global_transform * now.origin + _steps[side].slip)
		var sole := _sole(side, want)
		var need := -INF
		for point: Vector3 in sole:
			var ground := -lift
			if floor_at.is_valid():
				var world: Vector3 = rig.global_transform * point
				ground = (into * Vector3(world.x, floor_at.call(world), world.z)).y
			need = maxf(need, ground - point.y)
		want.origin.y += maxf(need, 0.0)
	_bend(side + "UpperLeg", side + "LowerLeg", side + "Foot", want.origin, toward, 1.0)
	_turn(side + "Foot", want.basis)
	# Toes bend up rather than go through the floor.
	var root := _global(_bone[side + "Toes"])
	var m: Dictionary = about.measures[side]
	var tip: Vector3 = root.basis * (Vector3(m.toe[0], -lift, m.toe[2]) - _at(side + "Toes"))
	var floor_y := (into * global_position).y
	if floor_at.is_valid(): floor_y = (into * Vector3(global_position.x, floor_at.call(rig.global_transform * (root.origin + tip)), global_position.z)).y
	var deep := floor_y - (root.origin + tip).y
	if deep > 0.0 and not soles.has(side):
		var axis := tip.cross(Vector3.UP).normalized()
		_turn(side + "Toes", Basis(axis, minf(deep / tip.length() * 1.5, 0.9)) * root.basis)


## A foot that bears weight stays where it came down while the game moves the
## walker. The clip says when heel and ball are down.
func _step(side: String, foot: Transform3D, dt: float) -> void:
	if not _steps.has(side): _steps[side] = {"on": "", "slip": Vector3.ZERO, "at": Vector3.ZERO}
	var step: Dictionary = _steps[side]
	var down: PackedByteArray = moves.get(_action, {}).get("down", PackedByteArray())
	var on := ""
	if player.current_animation == _action and moves.get(_action, {}).has("stride") and not down.is_empty():
		var frame := clampi(roundi(player.current_animation_position * float(moves[_action].fps)), 0, down.size() / 4 - 1) * 4 + (0 if side == "Left" else 2)
		on = "ball" if down[frame + 1] else ("heel" if down[frame] else "")
	if on == "":
		step.slip *= exp(-dt * 9.0)
		step.on = ""
		return
	var under := _sole(side, foot)
	var place: Vector3 = rig.global_transform * under[0 if on == "heel" else 1]
	if step.on != on:
		step.on = on
		step.at = place + step.slip
	step.slip = (step.at - place) * Vector3(1, 0, 1)
	if step.slip.length() > 0.15:
		step.slip = Vector3.ZERO
		step.on = ""



## Two bones to a point, bent toward `toward`, hinge in the plane of the bend.
func _bend(upper: String, lower: String, end: String, target: Vector3, toward: Vector3, weight: float) -> void:
	var from := _global(_bone[upper]).origin
	var du := _at(lower) - _at(upper)
	var dl := _at(end) - _at(lower)
	var a := du.length()
	var b := dl.length()
	var way := target - from
	var far := clampf(way.length(), absf(a - b) + 0.002, (a + b) * 0.9995)
	way = way.normalized()
	var side := (toward - way * toward.dot(way)).normalized()
	var c := (a * a + far * far - b * b) / (2.0 * a * far)
	var joint := from + way * a * c + side * a * sqrt(maxf(1.0 - c * c, 0.0))
	var axis := side.cross(way)
	var hinge: Vector3 = HINGE[lower]
	var u := _frame(joint - from, axis) * _frame(du, hinge).transposed()
	var l := _frame(from + way * far - joint, axis) * _frame(dl, hinge).transposed()
	if weight < 1.0:
		var old := _global(_bone[lower]).basis
		u = Basis(_global(_bone[upper]).basis.get_rotation_quaternion().slerp(u.get_rotation_quaternion(), weight))
		_turn(upper, u)
		_turn(lower, Basis(old.get_rotation_quaternion().slerp(l.get_rotation_quaternion(), weight)))
	else:
		_turn(upper, u)
		_turn(lower, l)


static func _frame(along: Vector3, about_axis: Vector3) -> Basis:
	var x := along.normalized()
	var y := (about_axis - x * about_axis.dot(x)).normalized()
	return Basis(x, y, x.cross(y))


## The hand at rest: fingers, toward the index side, out of the palm; the
## middle of the palm's skin, from the wrist.
func _palm(side: String) -> Array:
	var wrist := _at(side + "Hand")
	var f := (_at(side + "MiddleProximal") - wrist).normalized()
	var n := Vector3(about.measures[side].palm[0], about.measures[side].palm[1], about.measures[side].palm[2])
	n = (n - f * n.dot(f)).normalized()
	var s := n.cross(f) if side == "Left" else f.cross(n)
	var c := (_at(side + "IndexProximal") + _at(side + "LittleProximal") + _at(side + "MiddleProximal")) / 3.0 - wrist
	return [Basis(f, s, n), c * 0.95 + n * float(about.measures[side].depth)]


## What the arms cannot reach, the back and shoulders do.
func _forward(into: Transform3D) -> void:
	for step in 3:
		var short := 0.0
		var ahead := Vector3.ZERO
		for side in hands:
			var hold: Dictionary = hands[side]
			if not is_instance_valid(hold.thing) or (hold.carry and not hold.has("place")): continue
			var goal: Transform3D = into * (hold.place if hold.carry else hold.thing.global_transform)
			var way: Vector3 = goal * hold.grip.origin - _global(_bone[side + "UpperArm"]).origin
			var arm := (_at(side + "LowerArm") - _at(side + "UpperArm")).length() + (_at(side + "Hand") - _at(side + "LowerArm")).length() * 0.96 + 0.05
			var miss: float = (way.length() - arm * 0.985) * smoothstep(0.0, 1.0, hold.weight) * (smoothstep(0.0, 1.0, hold.along) if hold.carry else 1.0)
			if miss > short:
				short = miss
				ahead = way
		if short <= 0.001: return
		var up := _global(_bone.UpperChest).origin - _global(_bone.Hips).origin
		var axis := up.cross(ahead).normalized()
		var angle := minf(short / up.length(), 0.35)
		for bone in ["Spine", "Chest", "UpperChest"]: _turn(bone, Basis(axis, angle * 0.33) * _global(_bone[bone]).basis)
		_turn("Neck", Basis(axis, -angle * 0.6) * _global(_bone.Neck).basis)


## A hand at rest lies on the thigh, not in it.
func _off_lap(side: String) -> void:
	if not about.measures.has("thigh"): return
	var hip := _global(_bone[side + "UpperLeg"]).origin
	var bone := _global(_bone[side + "LowerLeg"]).origin - hip
	var hand := _global(_bone[side + "Hand"])
	var palm := _palm(side)
	var skin: Vector3 = palm[1] + palm[0].z * 0.0
	var points := [hand * skin, _global(_bone[side + "MiddleProximal"]).origin, _global(_bone[side + "MiddleDistal"]).origin, _global(_bone[side + "IndexDistal"]).origin]
	var push := Vector3.ZERO
	for i in points.size():
		var point: Vector3 = points[i] + push
		var t := clampf((point - hip).dot(bone) / bone.length_squared(), 0.0, 1.0)
		var off := point - hip - bone * t
		var thick := lerpf(about.measures.thigh[0], about.measures.thigh[1], t) + (0.006 if i == 0 else 0.012)
		if off.length() < thick: push += off.normalized() * (thick - off.length())
	# A hand the clip leaves deep in this wearer's leg is laid on top of it.
	if push.length() > 0.012 and _seated >= 1.0 and not _lap.has(side): _lap[side] = 0.0
	if _lap.has(side):
		var way := bone.normalized()
		var over := (Vector3.UP - way * way.y).normalized()
		var t := 0.66
		var top := hip + bone * t + over * (lerpf(about.measures.thigh[0], about.measures.thigh[1], t) + under * 0.5)
		var f := (way + (Vector3.LEFT if side == "Left" else Vector3.RIGHT) * 0.25).normalized()
		f = (f - over * f.dot(over)).normalized()
		var frame: Basis = palm[0]
		var flat := Basis(f, (-over).cross(f) if side == "Left" else f.cross(-over), -over) * frame.transposed()
		_lap[side] = move_toward(_lap[side], 1.0, 0.05)
		var share := smoothstep(0.0, 1.0, _lap[side])
		_bend(side + "UpperArm", side + "LowerArm", side + "Hand", hand.origin.lerp(top - flat * skin, share), Vector3(0.5 if side == "Left" else -0.5, -0.6, -1.0), 1.0)
		_turn(side + "Hand", Basis(hand.basis.get_rotation_quaternion().slerp(flat.get_rotation_quaternion(), share)))
		return
	if push == Vector3.ZERO: return
	var elbow := _global(_bone[side + "LowerArm"]).origin
	var shoulder := _global(_bone[side + "UpperArm"]).origin
	_bend(side + "UpperArm", side + "LowerArm", side + "Hand", hand.origin + push, elbow - (shoulder + hand.origin) * 0.5, 1.0)
	_turn(side + "Hand", hand.basis)


func _hand(side: String, into: Transform3D, dt: float) -> void:
	var hold: Dictionary = hands[side]
	hold.weight = move_toward(hold.weight, hold.to, dt * hold.speed)
	if hold.weight <= 0.0 and hold.to <= 0.0:
		hands.erase(side)
		return
	if not is_instance_valid(hold.thing):
		hands.erase(side)
		return
	var share: float = smoothstep(0.0, 1.0, hold.weight)
	if hold.has("brings") and hold.weight >= 1.0:       # closed on it: now it comes along
		hold.merge({"carry": true, "place": hold.thing.global_transform, "along": 1.0, "pace": -1.0 / hold.brings}, true)
		hold.erase("brings")
	var thing: Transform3D = _carried(side, hold) if hold.carry else into * hold.thing.global_transform
	if hold.carry and hold.has("place"):
		hold.along = clampf(hold.along + dt * hold.pace, 0.0, 1.0)
		var there: Transform3D = into * (hold.place as Transform3D)
		var t := smoothstep(0.0, 1.0, hold.along)
		thing = Transform3D(Basis(thing.basis.get_rotation_quaternion().slerp(there.basis.get_rotation_quaternion(), t)), thing.origin.lerp(there.origin, t) + Vector3(0, 0.05 * sin(PI * t), 0))
		if hold.pace < 0.0 and hold.along <= 0.0:
			hold.erase("place")
			finished.emit("PickUp")
		elif hold.pace > 0.0 and hold.along >= 1.0:
			hold.thing.global_transform = hold.place
			hold.carry = false
			hold.erase("place")
			drop(side, 0.45)
			finished.emit("PutDown")
			thing = there
	var grip: Transform3D = (thing * hold.grip).orthonormalized()
	var palm := _palm(side)
	var frame: Basis = palm[0]
	var centre: Vector3 = hold.get("centre", palm[1])
	var shoulder := _global(_bone[side + "UpperArm"]).origin
	var elbow: Vector3 = hold.elbow if hold.elbow != Vector3.ZERO else Vector3(0.45 if side == "Left" else -0.45, -1.0, -0.35)
	if seat: elbow = (into.basis * seat.global_basis * seat_at.basis).orthonormalized() * elbow
	# Turn the hand about what it holds until the wrist is as straight as it can be.
	var ahead := grip.origin - shoulder
	var turned := Basis.IDENTITY
	var wrist := Vector3.ZERO
	for i in 4:
		if hold.flat:
			var out := grip.basis.y
			var f := (ahead - out * ahead.dot(out)).normalized()
			var n := -out
			turned = Basis(f, n.cross(f) if side == "Left" else f.cross(n), n) * frame.transposed()
			wrist = grip.origin - turned * palm[1]
		else:
			var s := grip.basis.y
			var f := (ahead - s * ahead.dot(s)).normalized()
			turned = Basis(f, s, f.cross(s) if side == "Left" else s.cross(f)) * frame.transposed()
			wrist = grip.origin - turned * centre
		var a := (_at(side + "LowerArm") - _at(side + "UpperArm")).length()
		var b := (_at(side + "Hand") - _at(side + "LowerArm")).length()
		var way := wrist - shoulder
		var far := clampf(way.length(), absf(a - b) + 0.002, (a + b) * 0.9995)
		way = way.normalized()
		var c := (a * a + far * far - b * b) / (2.0 * a * far)
		var pole := (elbow - way * elbow.dot(way)).normalized()
		ahead = shoulder + way * far - (shoulder + way * a * c + pole * a * sqrt(maxf(1.0 - c * c, 0.0)))
	var before := _global(_bone[side + "Hand"])
	_bend(side + "UpperArm", side + "LowerArm", side + "Hand", before.origin.lerp(wrist, share), elbow, minf(share * 3.0, 1.0))
	_turn(side + "Hand", Basis(before.basis.get_rotation_quaternion().slerp(turned.get_rotation_quaternion(), share)))
	for bone in hold.curl:
		var i: int = _bone[bone]
		rig.set_bone_pose_rotation(i, rig.get_bone_pose_rotation(i).slerp(hold.curl[bone], share))
	if hold.carry:
		# The thing goes where the hand really got to.
		var hand := _global(_bone[side + "Hand"])
		var held := Transform3D(hand.basis * turned.inverse() * grip.basis, hand * centre)
		hold.thing.global_transform = rig.global_transform * held * hold.grip.orthonormalized().affine_inverse()


## Where a carried thing is to be, skeleton space: before the chest or at the lips.
func _carried(side: String, hold: Dictionary) -> Transform3D:
	var out := 1.0 if side == "Left" else -1.0
	var trunk := _global(_bone.Hips).basis
	var way := Basis(Vector3.UP, atan2(trunk.z.x, trunk.z.z))
	var arm := (_at(side + "LowerArm") - _at(side + "UpperArm")).length()
	var shoulder := _global(_bone[side + "UpperArm"]).origin
	# From the captured drink: hand .04 m inside the shoulder, .30 below, .19 ahead of it.
	var level := shoulder + way * Vector3(-0.035 * out, -1.07 * arm, 0.78 * arm)
	if seat: level += way * Vector3(-0.02 * out, 0.02, 0.05)
	var held := Transform3D(way, level - way * (hold.grip as Transform3D).origin)
	if _sip < 0.0: return held
	var up := smoothstep(0.0, 0.3, _sip) * (1.0 - smoothstep(0.7, 1.0, _sip))
	var tip := smoothstep(0.26, 0.42, _sip) * (1.0 - smoothstep(0.6, 0.74, _sip))
	var head := _global(_bone.Head)
	var lips := head * (_vector(about.measures.lips) - _at("Head"))
	var face := head.basis.orthonormalized()
	var facing := Basis(Vector3.UP, atan2(face.z.x, face.z.z))
	var tilted := facing * Basis(Vector3.RIGHT, -0.42 * up - 0.42 * tip)
	# The near side of the rim meets the lower lip.
	var near: Vector3 = hold.rim + Vector3(0, 0, -hold.mouth)
	var drink := Transform3D(tilted, lips - tilted * near)
	var turn := way.get_rotation_quaternion().slerp(tilted.get_rotation_quaternion(), up)
	var middle := held.origin.lerp(drink.origin, up) + way.z * 0.05 * sin(PI * up)
	return Transform3D(Basis(turn), middle)


## How a hand lies round a bar of this radius: `centre`, the bar's middle from
## the wrist, and `curl`, a turn for every finger bone. Found once for a body and
## a radius by moving points of its own skin until they touch.
func _close(side: String, radius: float) -> Dictionary:
	var key := "%s %s %.4f" % [about.name, side, radius]
	if _grips.has(key): return _grips[key]
	var palm := _palm(side)
	var frame: Basis = palm[0]
	var wrist := _at(side + "Hand")
	var skin: Dictionary = about.measures[side].skin
	# Down onto the palm, which gives a little.
	var bar := [wrist + palm[1] + frame.z * (radius + 0.03)]      # boxed: a lambda copies plain values
	var away := func(p: Vector3) -> float:
		var d: Vector3 = p - bar[0]
		return (d - frame.y * d.dot(frame.y)).length() - radius
	for i in 60:
		var near := INF
		for p in skin.Hand: near = minf(near, away.call(_vector(p)))
		if near <= -GIVE: break
		bar[0] -= frame.z * maxf((near + GIVE) * 0.6, 0.0003)
	var curl := {}
	for finger in FINGERS:
		var joints := [_at(side + finger + "Proximal"), _at(side + finger + "Intermediate"), _at(side + finger + "Distal"), _vector(about.tips[side + finger])]
		var axis: Vector3 = (joints[1] - joints[0]).cross(frame.z).normalized()
		var flesh := []
		for k in 3:
			var points := []
			for p in skin[finger + PARTS[k]]:
				var at: Vector3 = _vector(p) - joints[k]
				# The root of the finger is pressed on the bar already.
				if k > 0 or at.dot(joints[1] - joints[0]) > 0.45 * joints[0].distance_squared_to(joints[1]): points.append(at)
			flesh.append(points)
		var bend := [0.0, 0.0, 0.0]
		for k in 3:
			for step in [0.12, 0.015]:
				while bend[k] < [1.5, 1.8, 1.2][k]:
					bend[k] += step
					if _touch(joints, axis, bend, flesh, k, away) <= -0.0005:
						bend[k] -= step
						break
			curl[side + finger + PARTS[k]] = Quaternion(axis, bend[k])
	# The thumb swings out of the way and closes from the other side.
	var thumb := [_at(side + "ThumbMetacarpal"), _at(side + "ThumbProximal"), _at(side + "ThumbDistal"), _vector(about.tips[side + "Thumb"])]
	var flesh := []
	for k in 3: flesh.append(skin["Thumb" + ["Metacarpal", "Proximal", "Distal"][k]].map(func(p): return _vector(p) - thumb[k]))
	var best := INF
	var index: float = (_at(side + "IndexProximal") - bar[0]).dot(frame.y)
	for swing in range(-30, 110, 10):
		for spread in range(-20, 30, 10):
			var across := Quaternion(frame.x * (1.0 if side == "Left" else -1.0), deg_to_rad(swing)) * Quaternion(frame.z, deg_to_rad(spread))
			var deep := 0.0
			for p in flesh[0]: deep = maxf(deep, -away.call(thumb[0] + across * p) - GIVE)
			if deep * 3.0 > best: continue
			var root: Vector3 = thumb[0] + across * (thumb[1] - thumb[0])
			var axis: Vector3 = (across * (thumb[1] - thumb[0])).cross(frame.z * 0.4 + frame.x).normalized()
			for one in range(-20, 60, 10):
				var q := Quaternion(axis, deg_to_rad(one)) * across
				var bad := deep
				for p in flesh[1]: bad = maxf(bad, -away.call(root + q * p))
				if bad * 3.0 > best: continue
				var next: Vector3 = root + q * (thumb[2] - thumb[1])
				for two in range(0, 80, 10):
					var tip := Quaternion(axis, deg_to_rad(two)) * q
					var near := INF
					for p in flesh[2]: near = minf(near, away.call(next + tip * p))
					# Its tip belongs opposite the palm, no higher than the index finger.
					var end: Vector3 = next + tip * (thumb[3] - thumb[2]) - bar[0]
					var high := end.dot(frame.y)
					var round_it := (end - frame.y * high).normalized().dot(frame.z * 0.8 - frame.x * 0.6)
					var cost := absf(near) * (3.0 if near < 0.0 else 1.0) + 3.0 * bad + 0.012 * (1.0 - round_it) + 0.4 * maxf(high - index, 0.0) + 0.00002 * (absf(one) + two + absf(swing) + absf(spread))
					if cost < best:
						best = cost
						curl[side + "ThumbMetacarpal"] = across
						curl[side + "ThumbProximal"] = across.inverse() * q
						curl[side + "ThumbDistal"] = q.inverse() * tip
	_grips[key] = {"centre": bar[0] - wrist, "curl": curl}
	return _grips[key]


## Nearest approach of a finger's skin from joint `from` on, at these bends.
static func _touch(joints: Array, axis: Vector3, bend: Array, flesh: Array, from: int, away: Callable) -> float:
	var out := INF
	var at: Vector3 = joints[0]
	var angle := 0.0
	for k in 3:
		angle += bend[k]
		var q := Quaternion(axis, angle)
		if k >= from:
			for p in flesh[k]: out = minf(out, away.call(at + q * p))
		at += q * (joints[k + 1] - joints[k])
	return out


## An open hand laid on something.
func _open() -> Dictionary:
	var out := {}
	for side in SIDES:
		for finger in FINGERS:
			for part in ["Proximal", "Intermediate", "Distal"]: out[side + finger + part] = Quaternion.IDENTITY
	return out


# --- head, eyes and the captured sip ------------------------------------------

func _sipping(dt: float) -> void:
	if _sip < 0.0: return
	if _sip_for != INF:
		_sip += dt / _sip_for
		if _sip >= 1.0:
			_sip = -1.0
			finished.emit("Sip")
			return
	if not player.has_animation("Drink"): return
	# A captured sip's own neck, head and shoulder, at the same point of the sip.
	var clip := player.get_animation("Drink")
	var marks: Array = moves.Drink.marks
	var spot: float = [0.0, 0.3, 0.7, 1.0].bsearch(_sip)
	var i := clampi(int(spot) - 1, 0, 2)
	var at := lerpf(marks[i], marks[i + 1], inverse_lerp([0.0, 0.3, 0.7][i], [0.3, 0.7, 1.0][i], _sip)) * clip.length
	var share := smoothstep(0.0, 0.2, _sip) * (1.0 - smoothstep(0.8, 1.0, _sip))
	for bone in ["Neck", "Head", "RightShoulder"]:
		if not _head_layer.has(bone): _head_layer[bone] = clip.find_track(NodePath("Skeleton3D:" + bone), Animation.TYPE_ROTATION_3D)
		if _head_layer[bone] < 0: continue
		var b: int = _bone[bone]
		rig.set_bone_pose_rotation(b, rig.get_bone_pose_rotation(b).slerp(clip.rotation_track_interpolate(_head_layer[bone], at), share))


func _heads(into: Transform3D, dt: float) -> void:
	if seat and _seated > 0.0:         # a reclined seat tips the back, not the eyes
		var up := (into.basis * seat.global_basis * seat_at.basis).orthonormalized().y
		var level := Quaternion(up, Vector3.UP)
		for step in [["Neck", 0.4], ["Head", 0.6]]:
			_turn(step[0], Basis(Quaternion.IDENTITY.slerp(level, step[1] * _seated)) * _global(_bone[step[0]]).basis)
	var want := Vector2.ZERO
	var head := _global(_bone.Head)
	var middle := (_global(_bone.LeftEye).origin + _global(_bone.RightEye).origin) * 0.5
	var chest := _global(_bone.UpperChest).basis.orthonormalized()
	if gaze is Vector3:
		var to := chest.inverse() * (into * (gaze as Vector3) - middle)
		var ahead := chest.inverse() * head.basis.z
		want = Vector2(clampf(wrapf(atan2(to.x, to.z) - atan2(ahead.x, ahead.z), -PI, PI), -1.25, 1.25),
			clampf(atan2(to.y, Vector2(to.x, to.z).length()) - asin(clampf(ahead.y, -1.0, 1.0)), -0.6, 0.6))
	var nod := 0.0
	if _nod >= 0.0:
		_nod += dt / 0.9
		nod = sin(_nod * TAU) * 0.14 * sin(clampf(_nod, 0.0, 1.0) * PI)
		if _nod >= 1.0: _nod = -1.0
	_look = _look.lerp(want, 1.0 - exp(-dt * 7.0) if dt > 0.0 else 1.0)
	if _look.length() > 0.001 or nod != 0.0:
		# Neck a third, head most of the rest, eyes what is left.
		for step in [["Neck", 0.32], ["Head", 0.45]]:
			var now := _global(_bone[step[0]]).basis
			_turn(step[0], chest * Basis(Vector3.UP, _look.x * step[1]) * Basis(Vector3.RIGHT, -_look.y * step[1] + nod * 0.5) * chest.inverse() * now)
	for side in SIDES:
		var eye: int = _bone[side + "Eye"]
		if gaze is Vector3 and _look.length() > 0.001:
			var skull := _global(_bone.Head)
			var to := skull.basis.inverse() * (into * (gaze as Vector3) - _global(eye).origin)
			rig.set_bone_pose_rotation(eye, Quaternion(Vector3.UP, clampf(atan2(to.x, to.z), -0.55, 0.55)) * Quaternion(Vector3.RIGHT, clampf(-atan2(to.y, Vector2(to.x, to.z).length()), -0.35, 0.45)))
		else:
			rig.set_bone_pose_rotation(eye, Quaternion.IDENTITY)


func _eyes(dt: float) -> void:
	_blink -= dt
	# Shut in 80 ms, open again in 160.
	var shut := smoothstep(0.08, 0.0, _blink) if _blink > 0.0 else 1.0 - smoothstep(0.0, 0.16, -_blink)
	if _blink > 0.08: shut = 0.0
	if _blink < -0.16: _blink = maxf(-log(1.0 - _random.randf()) * 45.0 / BLINKS, 0.4) + 0.6
	for node: MeshInstance3D in _face:
		for name in ["blink_l", "blink_r"]:
			var i := node.find_blend_shape_by_name(name)
			if i >= 0: node.set_blend_shape_value(i, shut)


# --- twist ----------------------------------------------------------------------

## Skin between two joints turns a share of the way. MHR's own shares.
func _twists() -> void:
	for side in SIDES:
		for limb in [["UpperArm", "LowerArm"], ["UpperLeg", "LowerLeg"]]:
			var along := (_at(side + limb[1]) - _at(side + limb[0])).normalized()
			var turn := _twist(rig.get_bone_pose_rotation(_bone[side + limb[0]]), along)
			rig.set_bone_pose_rotation(_bone[side + limb[0] + "Twist0"], Quaternion(along, -turn))
			rig.set_bone_pose_rotation(_bone[side + limb[0] + "Twist1"], Quaternion(along, -turn * 0.5))
		var fore := (_at(side + "Hand") - _at(side + "LowerArm")).normalized()
		var wrist := _twist(rig.get_bone_pose_rotation(_bone[side + "Hand"]), fore)
		rig.set_bone_pose_rotation(_bone[side + "LowerArmTwist1"], Quaternion(fore, wrist * 0.4))
		rig.set_bone_pose_rotation(_bone[side + "LowerArmTwist2"], Quaternion(fore, wrist * 0.8))
		var shin := (_at(side + "Foot") - _at(side + "LowerLeg")).normalized()
		rig.set_bone_pose_rotation(_bone[side + "LowerLegTwist"], Quaternion(shin, _twist(rig.get_bone_pose_rotation(_bone[side + "Foot"]), shin) * 0.8))
	var nape := (_at("Head") - _at("Neck")).normalized()
	rig.set_bone_pose_rotation(_bone.NeckTwist, Quaternion(nape, -_twist(rig.get_bone_pose_rotation(_bone.Neck), nape)))


static func _twist(q: Quaternion, along: Vector3) -> float:
	return wrapf(2.0 * atan2(Vector3(q.x, q.y, q.z).dot(along), q.w), -PI, PI)


static func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
