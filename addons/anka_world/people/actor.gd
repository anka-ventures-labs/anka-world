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
## Clips from before the maker marked those whose feet stay where they stand.
const STANDING := ["Idle", "Drink"]
## A foot further than this from where it is to stand takes a step there.
const SHUFFLE := 0.04

## The clips step to a chair. Past a sill the last step is this much longer.
const STEP_OUT := 0.3

## A clip that ends has ended; and what was asked for by name: "PickUp",
## "PutDown", "Drop", "Sip", "SitDown", "Rise". Each of those is answered once:
## by its name, or by its name and " stopped" if something else came between.
signal finished(action: String)
## Other clothes or hair are on: there are new `materials()`.
signal dressed

## How much is solved, see `care`.
enum {AUTO = -1, HIPS, LIGHT, FULL}

var rig: Skeleton3D
var player: AnimationPlayer
var about: Dictionary
var moves: Dictionary
## Thickness of the shoe's sole.
var lift := 0.0
## The worn sole by side, see people.gd.
var tread := {}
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
## Whether clips that go somewhere, such as turns, starts and stops, take the
## actor along. If not, the game reads `went()` and moves the actor itself.
var walks := true
## How loudly the mouth moves, 0 to 1. It follows no sound: a game that has the
## sound drives `express("jaw", ...)` itself.
var speaking := 0.0
## FULL solves everything. LIGHT, for somebody across the street, leaves out
## what is smaller than a pixel there: eyes, blinks, the thickness of a tread, hands off
## the lap. HIPS, for somebody out of view, only keeps the hips where they belong and all
## that goes on going on: hands arrive, sips end, things are carried. AUTO chooses by
## the camera of the viewport the actor is in; without a camera it is FULL.
var care := AUTO
## Up to here somebody in view gets everything, metres.
var near := 12.0
## The moving thing this person rides in. Hair hangs still in it. `drive` sets it.
var ride: Node3D:
	set(value):
		ride = value
		var hair := get_node_or_null("Hair")
		if hair: hair.frame = value

## The description they were made from, with every change since. people.gd keeps it.
var wants := {}
var changes := 0

## The body's own surface, for finding where a hand touches.
var flesh := []

var _bone := {}
var _rest: PackedVector3Array = []
var _solver: SkeletonModifier3D
var _seated := 0.0
var _above := 0.12
var _sip := -1.0
var _sip_for := 4.0
var _sip_side := "Right"
var _planted := {}
var _steps := {}
var _lap := {}
var _board := {}
var _face: Array = []
var _blink := 2.0
var _nod := -1.0
var _look := Vector2.ZERO
var _action := ""
var _sat := ""
var _here := {}
var _ease := {}
var _low := 0.0
var _arms := {}
var _snap := false
var _level := FULL
var _round := INF
var _due := false
var _lids := -1.0
var _head_layer := {}
var _ankles := {}
var _shift := {}
var _went := Transform3D.IDENTITY
var _last_step: Variant = null
var _reached := 0.0
var _group := ""
var _base := "Idle"
var _pause := Vector2(4.0, 10.0)
var _wait := 0.0
var _bags := {}
var _mood := {}
var _dart := Vector2.ZERO
var _dart_in := 1.0
var _talk := 0.0
var _bearing := {}
static var _grips := {}
static var _people := 0
static var _lock := Mutex.new()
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
	player.root_motion_track = NodePath(".")
	player.mixer_applied.connect(_go)
	player.animation_finished.connect(_ended)
	_above = float(about.measures.seat)
	_solver = Solver.new()
	_solver.name = "Contacts"
	_solver.actor = self
	rig.add_child(_solver)
	for node in rig.get_children():
		if node is MeshInstance3D and node.mesh.get_blend_shape_count() > 0: _face.append(node)
	_bearing = _own_bearing()
	seeded(_people)
	_people += 1


## What this person does by chance: when they blink, where they glance, which clip comes
## next. Everybody gets another number in the order they were made; the same number
## does the same again.
func seeded(number: int) -> void:
	_random.seed = hash([about.name, number])
	_blink = _random.randf_range(0.2, 60.0 / BLINKS)
	_dart_in = _random.randf_range(0.1, 1.5)
	_talk = 0.0
	_bags.clear()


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

## Play a clip by name. The clip keeps its own pace unless told otherwise. With
## no `fade` given the change takes longer the further the hips have to go.
## Somebody seated stays so for a clip made for sitting, and any other clip gets them up
## there and then: the actor is put under its hips and hands and feet let go.
## `stand_up` does it the way people do.
func play(action: String, fade := -1.0, speed := 1.0) -> void:
	_group = ""
	if _board.get("timed", false) and _sits(action) and _down(_board.action):
		_board.then = action            # still on the way down
		return
	_play(action, fade, speed)


func _play(action: String, fade := -1.0, speed := 1.0, stays := false) -> void:
	if not _knows(action): return
	if fade < 0.0:
		var hips: Vector3 = rig.get_bone_pose_position(_bone.Hips)
		fade = clampf(0.3 + absf(hips.y - _hips(player.get_animation(action), 0.0).origin.y) * 0.9, 0.3, 0.9)
	if action != _action:
		_switch(fade > 0.0)
		if not stays and not (seat and _sits(action)): _leave(action, fade)
	_action = action
	_round = INF
	player.speed_scale = 1.0
	player.play(action, fade, speed)


func _knows(action: String) -> bool:
	if player.has_animation(action): return true
	push_error("No such action: " + action)
	return false


# A clip for somebody on a seat, or the one they sat down with.
func _sits(action: String) -> bool:
	return action == _sat or moves.get(action, {}).has("seat") or moves.get(action, {}).get("group", "") == "sit idle"


# Asked for and answered: later in the frame, so that a listener may call anything.
func _tell(what: String) -> void:
	finished.emit.call_deferred(what)


## Off the seat, or out of the way onto or off one, wherever that is just now. What
## the hands and feet had there they let go, not what they carry. The actor goes
## before the chair if the hips are still low, else, and in a car, under them, unless
## the game has moved it since. From where they were the hips find their way into the clip.
func _leave(action: String, fade: float) -> void:
	if is_same(seat, null) and _board.is_empty(): return
	if _board.get("timed", false): _tell(_board.action + " stopped")
	var was := _hips_there()
	var on := {} if was == null or not _there(_here.where) or not is_same(ride, null) or not player.has_animation("Rise") else {"where": _here.where, "at": seat_at if seat else _board.at}
	if not _board.is_empty() and not _board.get("timed", false): on = {}
	_let_go()
	_seated = 0.0
	_board = {}
	if was == null: return
	if not on.is_empty() and was.origin.y - global_position.y > _hips(player.get_animation("Rise"), INF).origin.y * global_basis.get_scale().y * 0.88: on = {}
	if not transform.is_equal_approx(_here.stood): pass
	elif not on.is_empty():
		_move_to(stand_point(on.where, on.at, "Rise"))
		fade = maxf(fade, 0.7) if fade > 0.0 else 0.0
	else:
		var start := _hips(player.get_animation(action), 0.0)
		var scale_ := global_basis.get_scale()
		var a := start.basis.z
		var b: Vector3 = was.basis.z
		var turn := Basis(Vector3.UP, atan2(b.x, b.z) - atan2(a.x, a.z))
		var under_: Vector3 = was.origin - turn * (start.origin * scale_)
		_move_to(Transform3D(turn * Basis.from_scale(scale_), Vector3(under_.x, global_position.y, under_.z)))
	if fade > 0.0 and was.origin.distance_to(global_position) < 2.0: _easing(was, fade)


# Whose hands and feet had to do with the seat lets go of it.
func _let_go() -> void:
	if is_same(ride, seat): ride = null
	seat = null
	soles.clear()
	for side in hands.keys():
		if not hands[side].carry and hands[side].task == "": _free(side, 0.3)


# The actor is put elsewhere, its feet stay.
func _move_to(place: Transform3D) -> void:
	var back := rig.global_transform
	global_transform = place
	back = rig.global_transform.affine_inverse() * back
	for side in _ankles: _ankles[side] = back * _ankles[side]
	for side in _shift: _shift[side].from = back * _shift[side].from
	for side in _arms: _arms[side] = back * _arms[side]
	for side in hands:
		if hands[side].has("last"): hands[side].last = back * hands[side].last
		if hands[side].has("leaves"): hands[side].leaves.hand = back * hands[side].leaves.hand


# The hips as last drawn, in the world, or null.
func _hips_there() -> Variant:
	if _here.is_empty(): return null
	if is_instance_valid(_here.where) and _here.where.is_inside_tree(): return (_here.where as Node3D).global_transform * _here.hips
	return _here.world


func _easing(hips: Transform3D, seconds: float) -> void:
	_ease = {"from": (rig.global_transform.affine_inverse() * hips).orthonormalized(), "time": 0.0, "for": maxf(seconds, 0.001)}


# Another clip takes over: feet go from where they are now.
func _switch(softly: bool) -> void:
	_planted.clear()
	_shift.clear()
	if not softly: return
	for side in _ankles: _shift[side] = {"from": _ankles[side], "time": 0.0}


## Which clips there are of a kind: "idle", "talk", "listen", "answer", "dance"
## or "sit idle", as the maker sorted them.
func kinds(group: String) -> Array:
	return moves.keys().filter(func(n): return moves[n].get("group", "") == group)


## One clip of a kind by chance. All of them come before any comes again, and
## none comes twice in a row. "" and a warning if there is no such kind.
func any_of(group: String) -> String:
	var bag: Array = _bags.get_or_add(group, [])
	var last: String = _bags.get(group + " last", "")
	if bag.is_empty():
		bag.append_array(kinds(group))
		for i in range(bag.size() - 1, 0, -1):
			var k := _random.randi_range(0, i)
			var held: String = bag[i]
			bag[i] = bag[k]
			bag[k] = held
		if bag.size() > 1 and bag[-1] == last: bag.push_front(bag.pop_back())
	if bag.is_empty():
		push_warning("No clips of the kind \"%s\"" % group)
		return ""
	_bags[group + " last"] = bag[-1]
	return bag.pop_back()


## Keep somebody busy: `base` for some seconds out of `pause`, then one of the
## kind, and so on until something else is played. mingle("idle") for a bystander,
## mingle("talk", "Listen", Vector2(1, 4)) for one in company, mingle("sit idle", "Sit").
## Asked while they sit down or get up, it begins once they have. Asking for what goes on
## already changes nothing.
func mingle(group: String, base := "Idle", pause := Vector2(4.0, 10.0)) -> void:
	if group == _group and base == _base and pause == _pause: return
	if not _knows(base): return
	if kinds(group).is_empty():
		push_warning("No clips of the kind \"%s\"" % group)
		return
	_base = base
	_pause = pause
	_wait = _random.randf_range(pause.x, pause.y)
	if not _board.is_empty() and _board.get("timed", false):
		if _down(_board.action) != _sits(base):
			push_warning("%s does not go with %s" % [base, _board.action])
			return
		_board.then = base
	elif not _board.is_empty(): _due = true
	elif _action != base or not player.is_playing():
		_play(base)
		# Those who stand about together do not breathe together.
		if moves.get(base, {}).get("loop", false): player.seek(_random.randf() * player.get_animation(base).length)
	_group = group


func _process(delta: float) -> void:
	if _group == "" or not _board.is_empty(): return
	if _due:
		_due = false
		if seat and not _sits(_base): _group = ""
		else: _back()
		return
	if _action != _base:
		# A loop goes round once.
		_round -= delta * player.speed_scale
		if _round <= 0.0: _back()
		return
	_wait -= delta
	if _wait > 0.0: return
	var next := any_of(_group)
	_play(next)
	if moves[next].get("loop", false): _round = player.get_animation(next).length - 0.3


func _back() -> void:
	_play(_base)
	_wait = _random.randf_range(_pause.x, _pause.y)


func _ended(name: StringName) -> void:
	# The engine forgets the way of the frame in which a clip ends.
	if moves.get(String(name), {}).has("turns"): _last_step = _rest_of_way(player.get_animation(name), _reached)
	if _board.get("timed", false) and _board.action == String(name): _seated_or_up()
	elif _group != "" and String(name) == _action and _action != _base: _back()
	finished.emit(String(name))


func _rest_of_way(clip: Animation, since: float) -> Transform3D:
	var turn := clip.find_track(NodePath("."), Animation.TYPE_ROTATION_3D)
	var way := clip.find_track(NodePath("."), Animation.TYPE_POSITION_3D)
	if turn < 0 or way < 0: return Transform3D.IDENTITY
	var from := clip.rotation_track_interpolate(turn, since).inverse()
	return Transform3D(Basis(from * clip.rotation_track_interpolate(turn, clip.length)),
		from * (clip.position_track_interpolate(way, clip.length) - clip.position_track_interpolate(way, since)) * rig.motion_scale)


## What the clip went since the last frame, in the actor's own space.
func went() -> Transform3D:
	return _went


# The mixer has put this frame's pose on.
func _go() -> void:
	if _last_step != null:
		_went = _last_step
		_last_step = null
		if walks and _board.is_empty() and seat == null: transform = transform * _went
		return
	var turn := player.get_root_motion_rotation()
	var way := (player.get_root_motion_rotation_accumulator().inverse() * player.get_root_motion_position()) * rig.motion_scale
	_went = Transform3D(Basis(turn), way)
	_reached = player.current_animation_position if player.current_animation != "" else 0.0
	if walks and moves.get(_action, {}).has("turns") and _board.is_empty() and seat == null: transform = transform * _went


## Hold a clip at a share of its length, for motion the game steers itself. The
## actor stays where it is, also in a clip that turns or goes somewhere.
func pose(action: String, amount: float) -> void:
	if not _knows(action): return
	if action != _action and not (seat and _sits(action)): _leave(action, 0.3)
	_hold(action, amount)


func _hold(action: String, amount: float) -> void:
	_group = ""
	if action != _action:
		_planted.clear()
		_shift.clear()
	_action = action
	player.play(action)
	player.seek(clampf(amount, 0.0, 0.9999) * player.get_animation(action).length, true)
	player.pause()


## The next frame is where all of this was going: hands arrived, feet planted, the head
## turned. For a still picture, or somebody put into the scene in the middle of things.
func snap() -> void:
	_snap = true


## Stand, walk or run so that the feet match this speed over the ground.
func pace(metres_per_second: float) -> void:
	if metres_per_second < 0.12:
		if seat or not _board.is_empty(): return
		if _action != "Idle" and _group == "": play("Idle")
		return
	var action := "Run" if metres_per_second > 1.9 else "Walk"
	if _action != action: play(action, 0.18)
	player.speed_scale = metres_per_second / speed_of(action)


## Metres a second at which a clip's feet do not slide on this body. Most go
## ahead; WalkBack and WalkSide say another `way` in `moves`, x and z.
func speed_of(action: String) -> float:
	return moves[action].get("speed", 0.0) * stature() * global_basis.get_scale().y


## Metres travelled in one turn of a walk or run. On stairs the game moves the
## actor's origin along the line through the treads and gives `floor_at` the treads.
func stride(action: String) -> float:
	return moves[action].get("stride", 0.0) * stature() * global_basis.get_scale().y


# Clips were fitted on a body with hips at this height.
func stature() -> float:
	return float(about.at[0][1]) / 0.870


## Sit with the hips on `at` in the space of `where`: the middle of the
## contact on top of the cushion, +Z the way the sitter faces.
func sit(where: Node3D, at := Transform3D.IDENTITY, action := "Sit") -> void:
	if not _knows(action): return
	if not _due: _group = ""
	if _board.get("timed", false): _tell(_board.action + " stopped")
	_sit_on(where, at, action)


func _sit_on(where: Node3D, at: Transform3D, action: String) -> void:
	var was: Variant = _hips_there() if seat or not _board.is_empty() else null
	if seat != where or not _board.is_empty(): _let_go()
	# Off one seat or half way onto it, the hips go on from where they are.
	if was != null:
		_seated = 1.0
		_easing(was, 0.3)
	seat = where
	seat_at = at
	_sat = action
	_board = {}
	_play(action, 0.3, 1.0, true)


## Off the seat at once: standing where the hips are, idle. `stand_up` takes its time.
func rise() -> void:
	if seat or not _board.is_empty(): play("Idle")


## Sit down on a seat from standing before it, back to it, and stay seated in
## `then`. `stand_point(where, at, action)` says where to stand; from a little
## off the hips find their way. SitDownLeft and SitDownRight begin beside it.
func sit_down(where: Node3D, at := Transform3D.IDENTITY, action := "SitDown", then := "Sit") -> void:
	if not _knows(action) or not _knows(then): return
	_group = ""
	_leave(action, 0.3)
	_play(action, -1.0, 1.0, true)
	_board = {"where": where, "at": at, "action": action, "amount": 0.0, "timed": true, "then": then, "from": global_transform}


## Get up from the seat. The actor then stands at the clip's end and idles.
func stand_up(action := "Rise") -> void:
	if seat == null or not _knows(action): return
	var on := {"where": seat, "at": seat_at, "action": action, "amount": 0.0, "timed": true, "then": "Idle"}
	var was: Variant = _hips_there()
	_group = ""
	_let_go()
	_seated = 0.0
	_play(action, 0.3, 1.0, true)
	_board = on
	if was != null: _easing(was, 0.3)


func _seated_or_up() -> void:
	var done := _board
	if _down(done.action):
		_sit_on(done.where, done.at, done.then)
		return
	_move_to(stand_point(done.where, done.at, done.action))
	_board = {}
	_play(done.then, 0.0)


# A clip that ends lower than it begins.
func _down(action: String) -> bool:
	var clip := player.get_animation(action)
	return _hips(clip, clip.length).origin.y < _hips(clip, 0.0).origin.y


## Bring a hand to a thing and close it. `grip` is in the thing's space: its
## origin on the middle of what is held, its Y the way the index finger's side
## of the hand points. `radius` is half the thickness there, in metres. With `flat` the
## open palm rests on a surface at the grip instead, whose Y points out of it.
func reach(side: String, thing: Node3D, grip := Transform3D.IDENTITY, radius := 0.02, how := {}) -> void:
	_give_up(side)
	var hold := {"thing": thing, "grip": grip, "radius": radius, "weight": 0.0, "to": 1.0, "speed": 1.0 / maxf(how.get("seconds", 0.35), 0.001),
		"carry": false, "flat": how.get("flat", false), "elbow": how.get("elbow", Vector3.ZERO), "task": ""}
	# From one thing to the next without going by the clip.
	if hands.has(side) and _arms.has(side): hold.leaves = {"hand": _arms[side], "share": smoothstep(0.0, 1.0, hands[side].weight)}
	hands[side] = hold
	if hold.flat:
		hold.curl = _open()
	else:
		hold.merge(_close(side, radius))


# What this hand was told to do will not be finished.
func _give_up(side: String) -> void:
	if not hands.has(side): return
	var hold: Dictionary = hands[side]
	if hold.task != "": _tell(hold.task + " stopped")
	if hold.has("next"): _tell("PutDown stopped")
	if hold.has("says"): _tell(hold.says)
	hold.task = ""
	hold.erase("next")
	hold.erase("says")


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
## to the chest. Emits finished("PickUp"), or "PickUp stopped".
func pick_up(thing: Node3D, grip := Transform3D.IDENTITY, radius := 0.036, how := {}) -> void:
	var side: String = how.get("side", "Right")
	carry(thing, grip, radius, how.merged({"seconds": how.get("seconds", 0.8) * 0.5}, true))
	hands[side].merge({"carry": false, "brings": how.get("seconds", 0.8) * 0.5, "task": "PickUp"}, true)


## Set what is carried down at a place in the world, let go and draw back.
## Emits finished("PutDown") when it stands; the thing stays where it was put. While
## the hand is still picking up, that is finished first. With nothing in the hand, or if
## something else is asked of it meanwhile, it is "PutDown stopped".
func put_down(place: Transform3D, side := "Right", seconds := 0.7) -> void:
	if not hands.has(side) or not (hands[side].carry or hands[side].task == "PickUp"):
		_tell("PutDown stopped")
		return
	var hold: Dictionary = hands[side]
	if hold.task == "PickUp":
		if hold.has("next"): _tell("PutDown stopped")
		hold.next = [place, seconds]
		return
	if hold.task == "PutDown": _tell("PutDown stopped")       # another place
	hold.merge({"place": place, "along": hold.get("along", 0.0) if hold.has("place") else 0.0, "pace": 1.0 / maxf(seconds, 0.001), "task": "PutDown"}, true)


## Let go. What was carried stays where it is from this moment on, for the game to let
## fall, and the arm goes back to the clip. Emits finished("Drop") when it has.
func drop(side := "Right", seconds := 0.3) -> void:
	_give_up(side)
	if not hands.has(side):
		_tell("Drop")
		return
	_free(side, seconds)
	hands[side].says = "Drop"


func _free(side: String, seconds: float) -> void:
	var hold: Dictionary = hands[side]
	hold.carry = false
	hold.erase("place")
	hold.erase("brings")
	hold.to = 0.0
	hold.speed = 1.0 / maxf(seconds, 0.001)


## Drink from what is carried, with the head and shoulder of a captured sip. With a thing
## in each hand say which `side`; otherwise it is the hand that has one. Emits finished("Sip").
func sip(seconds := 4.0, side := "") -> void:
	if _sip >= 0.0 and _sip_for != INF: _tell("Sip stopped")
	_sip = 0.0
	_sip_for = seconds
	_sip_side = _drinks(side)


func _drinks(side: String) -> String:
	if side != "": return side
	var left: bool = hands.has("Left") and hands.Left.has("rim")
	return "Left" if left and not (hands.has("Right") and hands.Right.has("rim")) else "Right"


## Hold the sip at a share of its length. -1 ends it.
func sip_at(amount: float, side := "") -> void:
	if _sip >= 0.0 and _sip_for != INF: _tell("Sip stopped")
	if _sip < 0.0 or side != "": _sip_side = _drinks(side)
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
	ride = where


## Get into a seat from its left (action BoardIn) or out of it to the left
## (BoardOut). The game steers `amount` from 0 to 1. The clip is laid so that its
## seated end is on the seat; `stand_point` says where its other end stands. Give
## `floor_at` the sill and the car's floor, and call `drive` or `sit` at the end.
## Hands and feet let go of wheel and pedals by themselves.
func board(where: Node3D, at: Transform3D, amount: float, action := "BoardIn") -> void:
	if not _knows(action): return
	var from: Variant = _hips_there() if seat else null
	if seat:
		_let_go()
		_seated = 0.0
	_hold(action, amount)
	_board = {"where": where, "at": at, "action": action, "amount": amount}
	if from != null:
		_easing(from, 0.3)
		_switch(true)


## Where a walker is to stand, and face, to begin a BoardIn or end a BoardOut.
func stand_point(where: Node3D, at: Transform3D, action := "BoardIn") -> Transform3D:
	var clip := player.get_animation(action)
	var size := global_basis.get_scale()
	var end := _hips(clip, 0.0 if _down(action) else clip.length)
	end.origin *= size
	var spot := _laid(where.global_transform * at, action, size) * end
	if action.begins_with("Board"): spot.origin += (where.global_transform * at).basis.x.normalized() * STEP_OUT * size.x
	var way := spot.basis.z
	return Transform3D(Basis(Vector3.UP, atan2(way.x, way.z)) * Basis.from_scale(size), Vector3(spot.origin.x, global_position.y, spot.origin.z))


# The clip's hips at a time, sized for this body.
func _hips(clip: Animation, time: float) -> Transform3D:
	time = minf(time, clip.length)
	var spot := clip.position_track_interpolate(clip.find_track(NodePath("Skeleton3D:Hips"), Animation.TYPE_POSITION_3D), time) * rig.motion_scale
	return Transform3D(Basis(clip.rotation_track_interpolate(clip.find_track(NodePath("Skeleton3D:Hips"), Animation.TYPE_ROTATION_3D), time)), spot)


# --- bearing ----------------------------------------------------------------

## Clips come from a few people, and everybody else would stand with their round back and
## raised shoulders. A body whose library says how its owner stands (`measures.bearing`:
## which way trunk, neck and collarbones point, and which way the face looks) is held so, and the clip moves about that:
## what is turned is the difference between the owner and the middle of the Idle clip.
const TIPS := {"Spine": "Chest", "Chest": "UpperChest", "UpperChest": "Neck", "Neck": "Head", "LeftShoulder": "LeftUpperArm", "RightShoulder": "RightUpperArm"}
## No bearing is further from a clip than this. More is a mistake in the measures.
const BEARS := 0.30


func _own_bearing(standing := "Idle") -> Dictionary:
	if not about.measures.has("bearing") or not player.has_animation(standing): return {}
	var clip := player.get_animation(standing)
	var sum := {}
	# every bone from the root to the tips, those between the named ones too: one that was
	# passed over lost the tilt of the hips, and people stooped with one shoulder up
	var chain := []
	for name in TIPS:
		var bone: int = _bone.get(TIPS[name], -1)
		while bone >= 0:
			if not bone in chain: chain.append(bone)
			bone = rig.get_bone_parent(bone)
	chain.sort()          # a parent comes before its children
	var tracks := {}
	for bone in chain: tracks[bone] = clip.find_track(NodePath("Skeleton3D:" + rig.get_bone_name(bone)), Animation.TYPE_ROTATION_3D)
	for i in 16:
		var held := {}
		for bone in chain:
			var rest := rig.get_bone_rest(bone)
			if tracks[bone] >= 0: rest.basis = Basis(clip.rotation_track_interpolate(tracks[bone], clip.length * (i + 0.5) / 16.0))
			held[bone] = held.get(rig.get_bone_parent(bone), Transform3D.IDENTITY) * rest
		var hips: Basis = held[_bone.Hips].basis
		var level := Basis(Vector3.UP, atan2(hips.z.x, hips.z.z)).inverse()
		for name in TIPS:
			if not _bone.has(name) or not _bone.has(TIPS[name]): continue
			sum[name] = sum.get(name, Vector3.ZERO) + (level * (held[_bone[TIPS[name]]].origin - held[_bone[name]].origin)).normalized()
		if held.has(_bone.get("Head", -1)): sum["Head"] = sum.get("Head", Vector3.ZERO) + level * held[_bone.Head].basis.z          # not where it ends but where it faces
	var out := {}
	for name in sum:
		if not about.measures.bearing.has(name): continue
		var now: Vector3 = sum[name]
		var own := _vector(about.measures.bearing[name])
		if not name.ends_with("Shoulder"):          # to the side a trunk sways as the clip has it
			now.x = 0.0
			own.x = 0.0
		var turn := Quaternion(now.normalized(), own.normalized())
		out[name] = Quaternion.IDENTITY.slerp(turn, minf(BEARS / maxf(turn.get_angle(), 1e-4), 1.0))
	return out


func _bear() -> void:
	if _bearing.is_empty() or not _board.is_empty(): return
	var hips := _global(_bone.Hips)
	var share := smoothstep(0.80, 0.95, (_global(_bone.UpperChest).origin - hips.origin).normalized().y) * (1.0 - _seated)
	if share <= 0.0: return
	var ahead := Basis(Vector3.UP, atan2(hips.basis.z.x, hips.basis.z.z))
	var held := {}
	for name in ["Spine", "Chest", "UpperChest", "Neck", "Head", "LeftShoulder", "RightShoulder", "LeftUpperArm", "RightUpperArm"]:
		if _bone.has(name): held[name] = _global(_bone[name]).basis
	for name in held:          # arms keep the way they point, and so does a head whose own tilt nobody measured, and go along
		var turn: Quaternion = _bearing.get(name, Quaternion.IDENTITY)
		_turn(name, ahead * Basis(Quaternion.IDENTITY.slerp(turn, share)) * ahead.inverse() * held[name])


# From the clip's space to the space of `place`, seated ends together, level.
func _laid(place: Transform3D, action: String, size := Vector3.ONE) -> Transform3D:
	var clip := player.get_animation(action)
	var end := _hips(clip, clip.length if _down(action) else 0.0)
	var a := end.basis.z
	var b := place.basis.z
	var turn := Basis(Vector3.UP, atan2(b.x, b.z) - atan2(a.x, a.z))
	var offset := place.origin - turn * (end.origin * size)
	return Transform3D(turn, Vector3(offset.x, 0.0, offset.z))


func _boarding(into: Transform3D) -> void:
	var place: Transform3D = _board.where.global_transform * _board.at
	var clip := player.get_animation(_board.action)
	var laid := _laid(into * place, _board.action)
	var spot := Transform3D(Basis(rig.get_bone_pose_rotation(_bone.Hips)), rig.get_bone_pose_position(_bone.Hips))
	var sinks := _down(_board.action)
	if _board.get("timed", false): _board.amount = clampf(player.current_animation_position / clip.length, 0.0, 1.0) if player.current_animation == _board.action else 1.0
	var low := _hips(clip, clip.length if sinks else 0.0).origin.y
	var high := _hips(clip, 0.0 if sinks else clip.length).origin.y
	# The lower the hips, the more they belong to the seat's height and tilt.
	var down := smoothstep(0.0, 1.0, inverse_lerp(high, low, spot.origin.y))
	var frame := (into * place).basis.orthonormalized()
	var level := Basis(Vector3.UP, atan2(frame.z.x, frame.z.z))
	var goal := laid * spot
	var away: float = 1.0 - _board.amount if sinks else _board.amount
	if _board.action.begins_with("Board"): goal.origin += (into * place).basis.x.normalized() * STEP_OUT * smoothstep(0.35, 0.9, away)
	# Over a reclined seat the hips lie back from its middle as well as above it.
	var above := into * place * Vector3(0, _above, 0)
	goal.origin += Vector3(above.x - (into * place).origin.x, above.y - low, above.z - (into * place).origin.z) * down
	goal.basis = Basis(Quaternion.IDENTITY.slerp((frame * level.inverse()).get_rotation_quaternion(), down)) * goal.basis
	if _board.has("from"):           # stood a little off the mark
		var found := smoothstep(0.0, 0.3, _board.amount)
		goal = Transform3D(Basis(spot.basis.get_rotation_quaternion().slerp(goal.basis.orthonormalized().get_rotation_quaternion(), found)), spot.origin.lerp(goal.origin, found))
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


## Let the face go to an expression and stay there: smile, purse or jaw.
func feel(name: String, amount: float, seconds := 0.4) -> void:
	var now: float = _mood[name].now if _mood.has(name) else 0.0
	if _shape_missing(name): return
	_mood[name] = {"now": now, "to": amount, "pace": absf(amount - now) / maxf(seconds, 0.001)}


## An open expression from 0 to 1: jaw, smile, purse, blink_l, blink_r. One that `feel`
## has set stays with it until that has faded to 0.
func express(name: String, amount: float) -> void:
	if not _shape_missing(name): _show(name, amount)


func _shape_missing(name: String) -> bool:
	if _face.is_empty() or _face.any(func(node): return node.find_blend_shape_by_name(name) >= 0): return false
	push_warning("No such expression: " + name)
	return true


func _show(name: String, amount: float) -> void:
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
	socket.set_meta("made", true)
	get_node("Skeleton3D").add_child(socket)
	socket.bone_name = piece.about.bone
	for name in meshes:
		var node := MeshInstance3D.new()
		node.name = name
		node.mesh = meshes[name]
		socket.add_child(node)


## Take over everything drawn from another actor made for the same body: skin, clothes, hair
## and what they wear. The other one is left empty, to be freed. people.gd calls it for `change`.
func take_clothes(from: Node3D) -> void:
	var shapes := {}
	for node: MeshInstance3D in _face:
		for i in node.mesh.get_blend_shape_count(): shapes[node.mesh.get_blend_shape_name(i)] = node.get_blend_shape_value(i)
	var skin: MeshInstance3D = rig.get_node("Body") if rig.has_node("Body") else null
	var keeps := {}
	if skin: keeps = {"layers": skin.layers, "gi_mode": skin.gi_mode, "visibility_range_end": skin.visibility_range_end, "visibility_range_begin": skin.visibility_range_begin}
	# A game's own things on the skeleton, and what the hands hold, are not marked and stay.
	for node in rig.get_children():
		if not node.has_meta("made"): continue
		rig.remove_child(node)
		node.queue_free()
	_face.clear()
	for node in from.get_node("Skeleton3D").get_children():
		if not node.has_meta("made"): continue
		node.owner = null
		node.get_parent().remove_child(node)
		rig.add_child(node)
		for mesh in ([node] if node is MeshInstance3D else node.get_children()):
			for what in keeps: mesh.set(what, keeps[what])
		if node is MeshInstance3D and node.mesh.get_blend_shape_count() > 0: _face.append(node)
	for shape in shapes: _show(shape, shapes[shape])
	var old := get_node_or_null("Hair")
	var new := from.get_node_or_null("Hair")
	if old:
		remove_child(old)
		old.rig = null
		old.queue_free()
	if new:
		from.remove_child(new)
		new.rig = rig
		new.frame = ride
		add_child(new)
	rig.position.y += from.lift - lift
	lift = from.lift
	tread = from.tread
	under = from.under
	dressed.emit()


# --- contacts ---------------------------------------------------------------

func _solve(dt: float) -> void:
	_check()
	var time := dt
	if _snap: dt = 1000.0           # long enough for everything to arrive
	var into := rig.global_transform.affine_inverse()
	_level = _care()
	_seated = move_toward(_seated, 1.0 if seat else 0.0, dt / 0.3)
	if seat: _sit(into)
	elif not _board.is_empty(): _boarding(into)
	if not _ease.is_empty(): _eased(dt)
	if lean != Vector3.ZERO:
		for bone in ["Spine", "Chest", "UpperChest"]:
			var up := _global(rig.get_bone_parent(_bone[bone])).basis
			_turn(bone, up * Basis.from_euler(lean / 3.0) * up.inverse() * _global(_bone[bone]).basis)
	_bear()
	_lower(into, dt)
	_remember()
	if _level == HIPS:
		_steps.clear()
		_shift.clear()
		_sipping(time)
		for side in SIDES:
			if hands.has(side): _hand(side, into, dt)
	else:
		for side in SIDES: _foot(side, into, dt)
		if seat: _settle(into * seat.global_transform * seat_at, 1.0 if _seated >= 1.0 else minf(dt * 15.0, 1.0))
		elif not _board.is_empty() and _board.amount > 0.75 and _down(_board.action): _settle(into * _board.where.global_transform * _board.at, minf(dt * 8.0, 1.0))
		if not hands.is_empty(): _forward(into)
		_sipping(time)
		_heads(into, dt, time)
		for side in SIDES:
			if hands.has(side): _hand(side, into, dt)
			elif _level == FULL: _off_lap(side, dt)
		_twists()
	_eyes(time)
	_snap = false


## What was freed or taken out of the scene is let go of.
func _check() -> void:
	# A freed node counts as null, but is not the same.
	if not is_same(seat, null) and not _there(seat) or not _board.is_empty() and not _there(_board.where): play("Idle")
	if not is_same(ride, null) and not _there(ride): ride = null
	for side in soles.keys():
		if not _there(soles[side].where): soles.erase(side)
	for side in hands.keys():
		if is_same(hands[side].thing, null) or _there(hands[side].thing): continue
		_give_up(side)
		_free(side, 0.3)
		hands[side].thing = null


static func _there(node: Variant) -> bool:
	return is_instance_valid(node) and node.is_inside_tree()


## How much to solve: by distance and by what the camera sees, with a margin for limbs
## and shadows. A little stickiness keeps somebody on the line from changing over and over.
func _care() -> int:
	if care != AUTO: return care
	var camera := get_viewport().get_camera_3d()
	if camera == null: return FULL
	var middle := rig.global_transform * _global(_bone.Hips).origin
	var away := camera.global_position.distance_to(middle)
	if away < 3.0: return FULL
	if not camera.is_position_in_frustum(middle):
		var margin := 1.5 * global_basis.get_scale().y
		if camera.get_frustum().any(func(side: Plane): return side.distance_to(middle) > margin): return HIPS
	return FULL if away < near * (1.0 if _level < FULL else 1.15) else LIGHT


# Where the hips are drawn, for whoever takes over from here.
func _remember() -> void:
	var hips := rig.global_transform * _global(_bone.Hips)
	var where: Variant = seat if seat else _board.get("where")
	_here = {"world": hips, "where": where, "hips": (where.global_transform.affine_inverse() * hips) if where else hips, "stood": transform}


# From where the hips were to where the clip has them.
func _eased(dt: float) -> void:
	_ease.time += dt
	var t := smoothstep(0.0, 1.0, _ease.time / _ease.for)
	var now := Transform3D(Basis(rig.get_bone_pose_rotation(_bone.Hips)), rig.get_bone_pose_position(_bone.Hips))
	now = (_ease.from as Transform3D).interpolate_with(now, t)
	rig.set_bone_pose_position(_bone.Hips, now.origin)
	rig.set_bone_pose_rotation(_bone.Hips, now.basis.get_rotation_quaternion())
	if _ease.time >= _ease.for: _ease = {}


# Height of the ground under a point of the skeleton's space, in that space.
func _ground(into: Transform3D, point: Vector3) -> float:
	if not floor_at.is_valid(): return -lift
	var world: Vector3 = rig.global_transform * point
	return (into * Vector3(world.x, floor_at.call(world), world.z)).y


## Somebody who stands on a step, a kerb or a slope goes down until the lower foot
## stands, and bends the other knee. Walkers are led along the ground by the game.
func _lower(into: Transform3D, dt: float) -> void:
	var to := 0.0
	var about_: Dictionary = moves.get(_action, {})
	if floor_at.is_valid() and seat == null and _board.is_empty() and not (about_.has("stride") or about_.has("turns") or about_.has("climb") or about_.has("marks") and _action == "Jump"):
		to = INF
		for side in SIDES:
			var foot: Vector3 = _planted[side].origin if _planted.has(side) else _global(_bone[side + "Foot"]).origin
			to = minf(to, _under(side, into, Transform3D(Basis(Vector3.UP, 0.0), foot))[0] + lift)
		to = clampf(to, -0.5, 0.5)
	_low = lerpf(_low, to, 1.0 - exp(-dt * 9.0))
	if absf(_low) > 0.0002: rig.set_bone_pose_position(_bone.Hips, rig.get_bone_pose_position(_bone.Hips) + Vector3(0, _low, 0))


# The ground a level foot finds at its place: how high, and how much it falls from
# heel to ball. Over an edge it stands on the higher side, level.
func _under(side: String, into: Transform3D, foot: Transform3D) -> Array:
	if not floor_at.is_valid(): return [-lift, 0.0]
	var sole := _sole(side, foot)
	var heel := _ground(into, sole[0])
	var ball := _ground(into, sole[1])
	if absf(heel - ball) > 0.06: return [maxf(heel, ball), 0.0]
	return [(heel + ball) * 0.5, atan2(heel - ball, (sole[1] - sole[0]).length())]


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
## Coming down it is found bit by bit, `share` at a time.
func _settle(place: Transform3D, share: float) -> void:
	# Hips still on their way are not there yet: what counts is how they will lie.
	var off := 0.0
	if seat: off = (place.affine_inverse() * _global(_bone.Hips).origin).y - _above
	var low := INF
	var back := place.affine_inverse()
	for p in about.measures.sits:
		var at := Vector3(p[0], p[1], p[2])
		var spot := back * (_global(_bone[p[3]]) * (at - _at(p[3])) * float(p[4]) + _global(_bone[p[5]]) * (at - _at(p[5])) * (1.0 - float(p[4])))
		if absf(spot.z) < 0.12: low = minf(low, spot.y)
	if low < INF: _above += (under - low + off) * share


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
	elif seat or _action in STANDING or moves.get(_action, {}).get("stand", false):
		# Flat on the floor where the clip's feet stand, or first stood.
		var feet: Array = moves.get(_action, {}).get("feet", [])
		if not _planted.has(side) and not feet.is_empty():
			var k := 0 if side == "Left" else 3
			_planted[side] = Transform3D(Basis(Vector3.UP, feet[k + 2]), Vector3(feet[k] * rig.motion_scale, _at(side + "Foot").y, feet[k + 1] * rig.motion_scale))
		if not _planted.has(side):
			if player.is_playing() and player.current_animation_position < 0.0: return
			var z := now.basis.z
			var yaw := Basis(Vector3.UP, atan2(z.x, z.z))
			_planted[side] = Transform3D(yaw, Vector3(now.origin.x, _at(side + "Foot").y, now.origin.z))
		var planted: Transform3D = _planted[side]
		if seat:
			planted = Transform3D(Basis(Vector3.UP, atan2(now.basis.z.x, now.basis.z.z)), Vector3(now.origin.x, _at(side + "Foot").y, now.origin.z))
			planted.origin = planted.origin.lerp(now.origin, 1.0 - smoothstep(0.0, 1.0, _seated))
		want = _set_down(side, into, planted)
	else:
		if _shift.has(side): now = _shifted(side, now, dt)
		want = now
		_step(side, now, dt)
		want.origin = into * (rig.global_transform * now.origin + _steps[side].slip)
		var sole := _sole(side, want)
		var need := -INF
		var toes := _at(side + "Toes")           # the foot rolls over this line
		sole.append(want * (Vector3(toes.x, -lift, toes.z) - _at(side + "Foot")))
		for point: Vector3 in sole:
			need = maxf(need, _ground(into, point) - point.y)
		# On stairs a foot that bears stands on its step, not over it.
		var step: Dictionary = _steps[side]
		step.firm = move_toward(step.get("firm", 0.0), 1.0 if step.on != "" and floor_at.is_valid() and moves[_action].has("climb") else 0.0, dt * 9.0)
		want.origin.y += maxf(need, need * step.firm if need > -0.15 else 0.0)
	if _planted.has(side) and _shift.has(side): want = _shifted(side, want, dt)
	_ankles[side] = want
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
	# A shoe is not flat, and bends over a stretch, not at a line: the foot is lifted
	# by what dips into the ground, and let down on it while it bears.
	if _level < FULL or seat or soles.has(side) or tread.get(side, []).is_empty(): return
	var foot := _global(_bone[side + "Foot"])
	var toe := _global(_bone[side + "Toes"])
	var dip := -INF
	for point: Array in tread[side]:
		var p: Vector3 = (foot * (point[0] - _at(side + "Foot"))).lerp(toe * (point[0] - _at(side + "Toes")), point[1])
		dip = maxf(dip, _ground(into, p) - p.y)
	var step: Dictionary = _steps.get(side, {})
	var bears: bool = step.get("on", "") != "" and dip < 0.0 and dip > -0.035 and not _planted.has(side)
	step.low = move_toward(step.get("low", 0.0), -dip if bears else 0.0, dt * 0.3)
	dip = maxf(dip, 0.0) - (minf(step.low, -dip) if dip < 0.0 else 0.0)
	if dip < 0.0:           # no further than the leg is long, or it would be drawn back
		var leg := ((_at(side + "LowerLeg") - _at(side + "UpperLeg")).length() + (_at(side + "Foot") - _at(side + "LowerLeg")).length()) * 0.999
		var out := Vector2(want.origin.x - hip.x, want.origin.z - hip.z).length()
		dip = maxf(dip, minf(hip.y - sqrt(maxf(leg * leg - out * out, 0.0)) - want.origin.y, 0.0))
	if absf(dip) < 0.0003 or dip > 0.05: return
	want.origin.y += dip
	_ankles[side] = want
	_bend(side + "UpperLeg", side + "LowerLeg", side + "Foot", want.origin, toward, 1.0)
	_turn(side + "Foot", foot.basis)
	_turn(side + "Toes", toe.basis)


## A level foot onto the ground under it, along a slope.
func _set_down(side: String, into: Transform3D, foot: Transform3D) -> Transform3D:
	if not floor_at.is_valid(): return foot
	var ground := _under(side, into, foot)
	var sole := _sole(side, foot)
	var middle: Vector3 = (sole[0] + sole[1]) * 0.5
	var tilt := Basis(foot.basis.x.normalized(), ground[1])
	return Transform3D(tilt * foot.basis, Vector3(middle.x, ground[0], middle.z) + tilt * (foot.origin - middle))


## From where the last clip left a foot to where this one wants it: a small gap is
## glided over, a wide one is stepped, left foot first.
func _shifted(side: String, want: Transform3D, dt: float) -> Transform3D:
	var shift: Dictionary = _shift[side]
	var from: Transform3D = shift.from
	var gap := Vector2(want.origin.x - from.origin.x, want.origin.z - from.origin.z).length()
	var stands: bool = _planted.has(side) and not seat
	if not shift.has("steps"): shift.steps = stands and gap > SHUFFLE
	shift.time += dt
	var late := 0.24 if shift.steps and side == "Right" else 0.0
	var t := clampf((shift.time - late) / (0.32 if shift.steps else 0.3), 0.0, 1.0)
	if t >= 1.0: _shift.erase(side)
	var out := from.interpolate_with(want, smoothstep(0.0, 1.0, t))
	if shift.steps: out.origin.y += sin(PI * t) * minf(0.02 + gap * 0.15, 0.07)
	return out


## A foot that bears weight stays where it came down while the game moves the
## walker. The clip says when heel and ball are down.
func _step(side: String, foot: Transform3D, dt: float) -> void:
	if not _steps.has(side): _steps[side] = {"on": "", "slip": Vector3.ZERO, "at": Vector3.ZERO}
	var step: Dictionary = _steps[side]
	var down: PackedByteArray = moves.get(_action, {}).get("down", PackedByteArray())
	var on := ""
	if player.current_animation == _action and (moves.get(_action, {}).has("stride") or moves.get(_action, {}).has("turns")) and not down.is_empty():
		var frame := clampi(roundi(player.current_animation_position * float(moves[_action].fps)), 0, down.size() / 4 - 1) * 4 + (0 if side == "Left" else 2)
		on = "ball" if down[frame + 1] else ("heel" if down[frame] else "")
	if on == "": step.lost = false
	if on == "" or step.get("lost", false):
		step.slip *= exp(-dt * 9.0)
		step.on = ""
		return
	var under := _sole(side, foot)
	var place: Vector3 = rig.global_transform * under[0 if on == "heel" else 1]
	if step.on != on:
		step.on = on
		step.at = place + step.slip
	step.slip = (step.at - place) * Vector3(1, 0, 1)
	if step.slip.length() > 0.15:           # cannot hold it: let it slide back, and hold again at the next step
		step.slip = step.slip.limit_length(0.15)
		step.on = ""
		step.lost = true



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
			if hold.thing == null or (hold.carry and not hold.has("place")): continue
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


## A hand at rest lies on the thigh, not in it. Where the clip has it deep in a
## sitter's leg it is laid on top, until the clip lifts it off again. Anywhere
## else it is only pushed out, off either leg.
func _off_lap(side: String, dt: float) -> void:
	if not about.measures.has("thigh"): return
	var hand := _global(_bone[side + "Hand"])
	var palm := _palm(side)
	var skin: Vector3 = palm[1]
	var points := [hand * skin, _global(_bone[side + "MiddleProximal"]).origin, _global(_bone[side + "MiddleDistal"]).origin, _global(_bone[side + "IndexDistal"]).origin]
	var push := Vector3.ZERO
	var free := INF
	for leg: String in [side, "Right" if side == "Left" else "Left"]:
		var root := _global(_bone[leg + "UpperLeg"]).origin
		var way := _global(_bone[leg + "LowerLeg"]).origin - root
		# Hanging arms brush the outside of the legs, which is flatter than the front.
		var slack := 0.0 if way.normalized().y > -0.75 else 0.018
		for i in points.size():
			var point: Vector3 = points[i] + push
			var t := clampf((point - root).dot(way) / way.length_squared(), 0.0, 1.0)
			var off := point - root - way * t
			var thick: float = lerpf(about.measures.thigh[0], about.measures.thigh[1], t) + (0.006 if i == 0 else 0.012) - slack
			if leg == side: free = minf(free, off.length() - thick)
			if off.length() < thick: push += off.normalized() * (thick - off.length())
	# Nor does it go through the ground, for those who crouch or lie on it.
	var lowest := INF
	for point: Vector3 in points: lowest = minf(lowest, point.y + push.y)
	var ground := -lift
	if floor_at.is_valid():
		var world: Vector3 = rig.global_transform * hand.origin
		ground = (rig.global_transform.affine_inverse() * Vector3(world.x, floor_at.call(world), world.z)).y
	push.y += maxf(ground + 0.012 - lowest, 0.0)
	var hip := _global(_bone[side + "UpperLeg"]).origin
	var bone := _global(_bone[side + "LowerLeg"]).origin - hip
	var level := bone.normalized().y > -0.55
	if level and free < -0.012 and not _lap.has(side): _lap[side] = {"now": 0.0, "to": 1.0}
	if _lap.has(side):
		var lap: Dictionary = _lap[side]
		if not level or free > 0.035: lap.to = 0.0
		elif free < -0.012: lap.to = 1.0
		lap.now = move_toward(lap.now, lap.to, dt * 3.0)
		if lap.now <= 0.0 and lap.to <= 0.0: _lap.erase(side)
	var elbow := _global(_bone[side + "LowerArm"]).origin
	var shoulder := _global(_bone[side + "UpperArm"]).origin
	if push != Vector3.ZERO:
		if push.length() > 0.09: push = push.normalized() * 0.09
		_bend(side + "UpperArm", side + "LowerArm", side + "Hand", hand.origin + push, elbow - (shoulder + hand.origin) * 0.5, 1.0)
		_turn(side + "Hand", hand.basis)
		hand.origin = _global(_bone[side + "Hand"]).origin
	if not _lap.has(side): return
	var ahead := bone.normalized()
	var over := (Vector3.UP - ahead * ahead.y).normalized()
	var t := 0.66
	var top := hip + bone * t + over * (lerpf(about.measures.thigh[0], about.measures.thigh[1], t) + under * 0.5)
	var f := (ahead + (Vector3.LEFT if side == "Left" else Vector3.RIGHT) * 0.25).normalized()
	f = (f - over * f.dot(over)).normalized()
	var frame: Basis = palm[0]
	var flat := Basis(f, (-over).cross(f) if side == "Left" else f.cross(-over), -over) * frame.transposed()
	var share := smoothstep(0.0, 1.0, _lap[side].now)
	var pole := (elbow - (shoulder + hand.origin) * 0.5).normalized().lerp(Vector3(0.5 if side == "Left" else -0.5, -0.6, -1.0).normalized(), share)
	# Round the leg rather than through it.
	var middle := hand.origin.lerp(top - flat * skin, share) + over * 0.06 * sin(PI * share)
	_bend(side + "UpperArm", side + "LowerArm", side + "Hand", middle, pole, 1.0)
	_turn(side + "Hand", Basis(hand.basis.get_rotation_quaternion().slerp(flat.get_rotation_quaternion(), share)))


func _hand(side: String, into: Transform3D, dt: float) -> void:
	var hold: Dictionary = hands[side]
	hold.weight = move_toward(hold.weight, hold.to, dt * hold.speed)
	if hold.weight <= 0.0 and hold.to <= 0.0:
		hands.erase(side)
		_arms.erase(side)
		if hold.has("says"): _tell(hold.says)
		return
	var share: float = smoothstep(0.0, 1.0, hold.weight)
	if hold.thing: _sized(hold)
	if hold.has("brings") and hold.weight >= 1.0:       # closed on it: now it comes along
		hold.merge({"carry": true, "place": hold.thing.global_transform, "along": 1.0, "pace": -1.0 / hold.brings}, true)
		hold.erase("brings")
	# Where the grip is to be, in the skeleton's space and size.
	var grip: Transform3D
	if hold.thing == null: grip = hold.last
	elif hold.carry:
		grip = _carried(side, hold) * hold.fits
		if hold.has("place"):
			hold.along = clampf(hold.along + dt * hold.pace, 0.0, 1.0)
			var there: Transform3D = (into * (hold.place as Transform3D) * (hold.grip as Transform3D)).orthonormalized()
			var t := smoothstep(0.0, 1.0, hold.along)
			grip = Transform3D(Basis(grip.basis.get_rotation_quaternion().slerp(there.basis.get_rotation_quaternion(), t)), grip.origin.lerp(there.origin, t) + Vector3(0, 0.05 * sin(PI * t), 0))
			if hold.pace < 0.0 and hold.along <= 0.0:
				hold.erase("place")
				hold.task = ""
				_tell("PickUp")
				if hold.has("next"):
					var next: Array = hold.next
					hold.erase("next")
					put_down(next[0], side, next[1])
			elif hold.pace > 0.0 and hold.along >= 1.0:
				hold.thing.global_transform = Transform3D(hold.place.basis.orthonormalized() * Basis.from_scale(hold.size), hold.place.origin)
				hold.task = ""
				_free(side, 0.45)
				_tell("PutDown")
				grip = there
	else: grip = (into * hold.thing.global_transform * (hold.grip as Transform3D)).orthonormalized()
	hold.last = grip
	if _level == HIPS:
		if hold.carry: _take(hold, grip)
		return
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
	if hold.has("leaves"): before = before.interpolate_with(hold.leaves.hand, hold.leaves.share)
	_bend(side + "UpperArm", side + "LowerArm", side + "Hand", before.origin.lerp(wrist, share), elbow, maxf(minf(share * 3.0, 1.0), hold.leaves.share if hold.has("leaves") else 0.0))
	_turn(side + "Hand", Basis(before.basis.get_rotation_quaternion().slerp(turned.get_rotation_quaternion(), share)))
	for bone in hold.curl:
		var i: int = _bone[bone]
		rig.set_bone_pose_rotation(i, rig.get_bone_pose_rotation(i).slerp(hold.curl[bone], share))
	var hand := _global(_bone[side + "Hand"])
	_arms[side] = hand
	# The thing goes where the hand really got to.
	if hold.carry: _take(hold, Transform3D(hand.basis * turned.inverse() * grip.basis, hand * centre))


# The size of the thing, and its grip and rim as they are in the skeleton's space.
func _sized(hold: Dictionary) -> void:
	var size: Vector3 = hold.thing.global_basis.get_scale()
	# Read once, or rounding would creep in frame by frame; unless the game changes it.
	if not hold.has("size") or (size - hold.size).length() > 0.01 * size.length(): hold.size = size
	var fit: Vector3 = hold.size / rig.global_basis.get_scale()
	hold.fit = fit
	hold.fits = Transform3D((hold.grip as Transform3D).basis.orthonormalized(), (hold.grip as Transform3D).origin * fit)


# The thing with its grip at `grip`, skeleton space, in its own size.
func _take(hold: Dictionary, grip: Transform3D) -> void:
	var place := (rig.global_transform * grip).orthonormalized()
	place.origin = rig.global_transform * grip.origin
	var basis_ := place.basis * (hold.grip as Transform3D).basis.orthonormalized().inverse() * Basis.from_scale(hold.size)
	hold.thing.global_transform = Transform3D(basis_, place.origin - basis_ * (hold.grip as Transform3D).origin)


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
	var held := Transform3D(way, level - way * hold.fits.origin)
	if _sip < 0.0 or side != _sip_side: return held
	var up := smoothstep(0.0, 0.3, _sip) * (1.0 - smoothstep(0.7, 1.0, _sip))
	var tip := smoothstep(0.26, 0.42, _sip) * (1.0 - smoothstep(0.6, 0.74, _sip))
	var head := _global(_bone.Head)
	var lips := head * (_vector(about.measures.lips) - _at("Head"))
	var face := head.basis.orthonormalized()
	var facing := Basis(Vector3.UP, atan2(face.z.x, face.z.z))
	var tilted := facing * Basis(Vector3.RIGHT, -0.42 * up - 0.42 * tip)
	# The near side of the rim meets the lower lip.
	var edge: Vector3 = (hold.rim + Vector3(0, 0, -hold.mouth)) * hold.fit
	var drink := Transform3D(tilted, lips - tilted * edge)
	var turn := way.get_rotation_quaternion().slerp(tilted.get_rotation_quaternion(), up)
	var middle := held.origin.lerp(drink.origin, up) + way.z * 0.05 * sin(PI * up)
	return Transform3D(Basis(turn), middle)


## How a hand lies round a bar of this radius: `centre`, the bar's middle from
## the wrist, and `curl`, a turn for every finger bone. Found once for a body and
## a radius by moving points of its own skin until they touch.
func _close(side: String, radius: float) -> Dictionary:
	var key := "%s %s %.4f" % [about.name, side, radius]
	_lock.lock()
	if not _grips.has(key): _grips[key] = _closed(side, radius)
	_lock.unlock()
	return _grips[key]


func _closed(side: String, radius: float) -> Dictionary:
	var palm := _palm(side)
	var frame: Basis = palm[0]
	var wrist := _at(side + "Hand")
	var skin: Dictionary = about.measures[side].skin
	var flesh_of := _flesh(side)
	var firm: Array = flesh_of[0] if flesh_of[0].size() > 40 else skin.Hand.map(func(p): return _vector(p))
	var web: Array = flesh_of[1]
	# Down onto the palm, which gives a little.
	var bar := [Vector3.ZERO]      # boxed: a lambda copies plain values
	var away := func(p: Vector3) -> float:
		var d: Vector3 = p - bar[0]
		return (d - frame.y * d.dot(frame.y)).length() - radius
	# Toward the fingers as far as the ball of the thumb asks for.
	for out in range(0, 5):
		bar[0] = wrist + palm[1] + frame.z * (radius + 0.03) + frame.x * 0.006 * out
		for i in 60:
			var near := INF
			for p in firm: near = minf(near, away.call(p))
			if near <= -GIVE: break
			bar[0] -= frame.z * maxf((near + GIVE) * 0.6, 0.0003)
		var press := INF
		for p in web: press = minf(press, away.call(p[0]))
		if press > -0.003: break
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
			# Skin between hand and thumb goes a share of the way with it.
			for p in web: deep = maxf(deep, -away.call(p[0].lerp(thumb[0] + across * (p[0] - thumb[0]), p[1])) - GIVE)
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
	return {"centre": bar[0] - wrist, "curl": curl}


## The drawn skin of the hand on the palm's side: what goes with the palm, and
## what lies between it and the thumb with the thumb's share.
func _flesh(side: String) -> Array:
	var key := "%s %s flesh" % [about.name, side]
	if _grips.has(key): return _grips[key]
	var firm := []
	var web := []
	if not flesh.is_empty():
		var arrays := flesh
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		var hand: int = _bone[side + "Hand"]
		var edge: int = _bone.get(side + "LittleMetacarpal", -1)
		var thumb := ["ThumbMetacarpal", "ThumbTwist", "ThumbProximal", "ThumbDistal"].map(func(n): return _bone.get(side + n, -1))
		var frame: Basis = _palm(side)[0]
		var middle := _at(side + "Hand").lerp(_at(side + "MiddleProximal"), 0.75)
		for v in at.size():
			var own := 0.0
			var of_thumb := 0.0
			for k in range(v * 4, v * 4 + 4):
				if bones[k] == hand or bones[k] == edge: own += weights[k]
				elif bones[k] in thumb: of_thumb += weights[k]
			if (at[v] - middle).dot(frame.z) < 0.0: continue
			if own > 0.7: firm.append(at[v])
			elif own > 0.15 and of_thumb > 0.15: web.append([at[v], of_thumb])
	_grips[key] = [firm, web]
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
			_tell("Sip")
			return
	if _level == HIPS: return
	if not player.has_animation("Drink"): return
	# A captured sip's own neck, head and shoulder, at the same point of the sip.
	var clip := player.get_animation("Drink")
	var marks: Array = moves.Drink.marks
	var spot: float = [0.0, 0.3, 0.7, 1.0].bsearch(_sip)
	var i := clampi(int(spot) - 1, 0, 2)
	var at := lerpf(marks[i], marks[i + 1], inverse_lerp([0.0, 0.3, 0.7][i], [0.3, 0.7, 1.0][i], _sip)) * clip.length
	var share := smoothstep(0.0, 0.2, _sip) * (1.0 - smoothstep(0.8, 1.0, _sip))
	# It was drunk with the right hand; from the left it is the same in a mirror.
	var left := _sip_side == "Left"
	for bone in ["Neck", "Head", "RightShoulder"]:
		if not _head_layer.has(bone): _head_layer[bone] = clip.find_track(NodePath("Skeleton3D:" + bone), Animation.TYPE_ROTATION_3D)
		if _head_layer[bone] < 0: continue
		var b: int = _bone[bone.replace("Right", "Left") if left else bone]
		var turn := clip.rotation_track_interpolate(_head_layer[bone], at)
		if left: turn = Quaternion(turn.x, -turn.y, -turn.z, turn.w)
		rig.set_bone_pose_rotation(b, rig.get_bone_pose_rotation(b).slerp(turn, share))


func _heads(into: Transform3D, dt: float, time: float) -> void:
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
		_nod += time / 0.9
		nod = sin(_nod * TAU) * 0.14 * sin(clampf(_nod, 0.0, 1.0) * PI)
		if _nod >= 1.0: _nod = -1.0
	_look = _look.lerp(want, 1.0 - exp(-dt * 7.0))
	if _look.length() > 0.001 or nod != 0.0:
		# Neck a third, head most of the rest, eyes what is left.
		for step in [["Neck", 0.32], ["Head", 0.45]]:
			var now := _global(_bone[step[0]]).basis
			_turn(step[0], chest * Basis(Vector3.UP, _look.x * step[1]) * Basis(Vector3.RIGHT, -_look.y * step[1] + nod * 0.5) * chest.inverse() * now)
	if _level < FULL: return
	for side in SIDES:
		var eye: int = _bone[side + "Eye"]
		if gaze is Vector3 and _look.length() > 0.001:
			var skull := _global(_bone.Head)
			var to := skull.basis.inverse() * (into * (gaze as Vector3) - _global(eye).origin)
			rig.set_bone_pose_rotation(eye, Quaternion(Vector3.UP, clampf(atan2(to.x, to.z), -0.55, 0.55)) * Quaternion(Vector3.RIGHT, clampf(-atan2(to.y, Vector2(to.x, to.z).length()), -0.35, 0.45)))
		else:
			rig.set_bone_pose_rotation(eye, Quaternion(Vector3.UP, _dart.x) * Quaternion(Vector3.RIGHT, _dart.y))


func _eyes(dt: float) -> void:
	_blink -= dt
	# Shut in 80 ms, open again in 160.
	var shut := smoothstep(0.08, 0.0, _blink) if _blink > 0.0 else 1.0 - smoothstep(0.0, 0.16, -_blink)
	if _blink > 0.08: shut = 0.0
	if _blink < -0.16: _blink = maxf(-log(1.0 - _random.randf()) * 45.0 / BLINKS, 0.4) + 0.6
	if _level < FULL: shut = 0.0
	# Nobody's lids rest as wide as they can open. How far down they are belongs to the person.
	var low := clampf(about.measures.get("lids", 0.0), -0.15, 0.5)
	shut = low + (1.0 - low) * shut
	if shut != _lids:
		_lids = shut
		_show("blink_l", shut)
		_show("blink_r", shut)
	# Eyes at rest are never still: a small jump every second or so.
	_dart_in -= dt
	if _dart_in <= 0.0:
		_dart_in = _random.randf_range(0.4, 2.4)
		if _level == FULL: _dart = Vector2(_random.randfn(0.0, 0.045), _random.randfn(0.0, 0.022)).limit_length(0.12)
	for name in _mood.keys():
		var mood: Dictionary = _mood[name]
		mood.now = move_toward(mood.now, mood.to, (1000.0 if _snap else dt) * mood.pace)
		_show(name, mood.now)
		if mood.now == 0.0 and mood.to == 0.0: _mood.erase(name)       # over: `express` has the face again
	if speaking > 0.0 and _level > HIPS:
		# Three to five openings a second, in phrases.
		_talk += dt
		var beat := absf(sin(_talk * 11.0 + 1.7 * sin(_talk * 3.1))) * clampf(0.55 + 0.75 * sin(_talk * 1.3) + 0.35 * sin(_talk * 0.47), 0.0, 1.0)
		_show("jaw", beat * 0.45 * speaking)
		_show("purse", maxf(sin(_talk * 5.3), 0.0) * 0.35 * beat * speaking)
	elif _talk > 0.0:
		_talk = 0.0
		for name in ["jaw", "purse"]:
			if not _mood.has(name): _show(name, 0.0)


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
