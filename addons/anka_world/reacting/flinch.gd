extends SkeletonModifier3D
# Pain for a moment: draws the back, the head and the arms towards those of somebody recorded while hurt, a hand on the belly or bent down
# over a leg. Muscles of the neck and the back start some 60 ms after a start, those of the arms about 80, as studies of startled people say.
const LATE := 0.07 # seconds until it shows
const IN := 0.16 # seconds until it is all there. ESTIMATE
const BONES := ["Spine", "Chest", "UpperChest", "Neck", "Head", "LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand"]

var hold := 0.9 # seconds at the full, for a pain of 1. ESTIMATE
var out := 0.8 # seconds until it has gone. ESTIMATE
var _poses := {} # clip -> {bone index -> turn}, the middle of it. The lowest bone's is counted from the ground, not from the hips
var _pose := {}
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
		if BONES.has(bone): pose[sk.find_bone(bone)] = turn
		elif bone == "Hips": under = turn
	if pose.has(_low): pose[_low] = under * pose[_low]
	_poses[clip] = pose


func go(clip: String, much: float) -> void:
	if not _poses.has(clip): return
	_from = weight() if _pose == _poses[clip] else 0.0
	_pose = _poses[clip]
	_much = maxf(much, _from)
	_since = 0.0


func stop() -> void: _since = INF


func weight() -> float:
	var t := _since - LATE
	if _since == INF or t > IN + hold * _much + out: return 0.0
	if t < IN: return lerpf(_from, _much, smoothstep(0.0, IN, t))
	return _much * (1.0 - smoothstep(IN + hold * _much, IN + hold * _much + out, t))


func _process_modification_with_delta(dt: float) -> void:
	if _since == INF: return
	_since += dt
	var k := weight()
	if k <= 0.0:
		if _since > LATE + IN: _since = INF
		return
	var sk := get_skeleton()
	for i in _pose:
		var to: Quaternion = sk.get_bone_pose_rotation(_hips).inverse() * _pose[i] if i == _low else _pose[i]
		sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i).slerp(to, k))


# The same once more behind the physical body: its elbows cannot fold across the chest, so arms and head are shown as recorded while it hurts.
class Shown extends SkeletonModifier3D:
	var of: SkeletonModifier3D
	var off := false # while the arms are needed to catch a fall

	func _process_modification_with_delta(_dt: float) -> void:
		var k: float = of.weight()
		if k <= 0.0 or off: return
		var sk := get_skeleton()
		for i in of._pose:
			var bone := sk.get_bone_name(i)
			if bone == "Head" or bone.ends_with("Arm"): sk.set_bone_pose_rotation(i, sk.get_bone_pose_rotation(i).slerp(of._pose[i], k))
