extends SkeletonModifier3D
# Pain for a moment: draws the back, the head and the arms towards those of somebody recorded while hurt, a hand on the belly or bent down
# over a leg. Muscles of the neck and the back start some 60 ms after a start, those of the arms about 80, as studies of startled people say.
const LATE := 0.07 # seconds until it shows
const IN := 0.16 # seconds until it is all there. ESTIMATE
const BONES := ["Spine", "Chest", "UpperChest", "Neck", "Head", "LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand"]

const SOFT := 0.1 # seconds in which it lets go when something else comes, a fall or pain elsewhere

var hold := 0.9 # seconds at the full, for a pain of 1. ESTIMATE
var out := 0.8 # seconds until it has gone. ESTIMATE
var level := 0.0 # how much of it is there now
var _poses := {} # clip -> {bone index -> turn}, the middle of it. The lowest bone's is counted from the ground, not from the hips
var _pose := {} # where it goes
var _now := {} # where it is
var _low := -1 # that bone
var _hips := -1
var _since := INF
var _much := 0.0
var _from := 0.0


func take(player: AnimationPlayer, clip: String) -> void:
	var sk: Skeleton3D = get_parent()
	if not player.has_animation(clip): return
	_hips = sk.find_bone("Hips")
	_low = sk.find_bone(BONES[0])
	var a := player.get_animation(clip)
	var pose := {}
	var under := Quaternion.IDENTITY
	for t in a.get_track_count():
		if a.track_get_type(t) != Animation.TYPE_ROTATION_3D: continue
		var bone := a.track_get_path(t).get_concatenated_subnames()
		var turn := a.rotation_track_interpolate(t, a.length * 0.5)
		if bone == "Hips": under = turn
		elif BONES.has(bone) and sk.find_bone(bone) >= 0: pose[sk.find_bone(bone)] = turn
	if pose.has(_low): pose[_low] = under * pose[_low]
	_poses[clip] = pose


func go(clip: String, much: float) -> void:
	if not _poses.has(clip): return
	_pose = _poses[clip]
	if level <= 0.0: _now = _pose.duplicate()
	_from = level
	_much = maxf(much, level)
	_since = 0.0


func stop() -> void: _since = INF


# How much of it there should be.
func weight() -> float:
	var t := _since - LATE
	if _since == INF or t > IN + hold * _much + out: return 0.0
	if t < IN: return lerpf(_from, _much, smoothstep(0.0, IN, t))
	return _much * (1.0 - smoothstep(IN + hold * _much, IN + hold * _much + out, t))


func _process_modification_with_delta(dt: float) -> void:
	_since += dt
	level = move_toward(level, weight(), dt / SOFT)
	if level <= 0.0: return
	var sk := get_skeleton()
	for i in _now:
		_now[i] = _now[i].slerp(_pose.get(i, _now[i]), 1.0 - exp(-dt * 12.0))
	draw(sk, level)


func draw(sk: Skeleton3D, much: float) -> void:
	for i in _now:
		var to: Quaternion = sk.get_bone_pose_rotation(_hips).inverse() * _now[i] if i == _low else _now[i]
		sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i).slerp(to, much))


# The same once more behind the physical body: its elbows cannot fold across the chest nor its back bend so far, so from the belt up it is shown
# as recorded while it hurts. Hips and legs are the body's.
# Also holds the drawn body where it lay while the character is moved under it.
class Shown extends SkeletonModifier3D:
	var of: SkeletonModifier3D
	var off := false # while the arms are needed to catch a fall
	var moved := -1 # the tick in which the character was moved
	var level := 0.0
	var _lay: Transform3D

	func stay(hips: Transform3D) -> void:
		_lay = hips
		moved = Engine.get_physics_frames()

	func _process_modification_with_delta(dt: float) -> void:
		var sk := get_skeleton()
		if moved == Engine.get_physics_frames(): sk.set_bone_global_pose(sk.find_bone("Hips"), sk.global_transform.affine_inverse() * _lay)
		level = move_toward(level, 0.0 if off else of.level, dt / SOFT)
		if level > 0.0: of.draw(sk, level)
