extends Node
## Lets long hair trail behind the head. One damped spring stands for all of
## it: this node follows the drawn head, and the hair's shader moves each
## vertex by the spring's lag, more towards the tips (COLOR.b) and never
## towards the body, so it needs no collision. people.gd adds one to a person
## whose hair can swing. Cost: one uniform for each material and frame.
##
## Only a change of speed pulls at it: setting off, stopping, turning, each step.
## At a steady pace, or riding along, it hangs. There is no wind.

## Metres the tips may lag, times a second they swing, how fast it dies down.
const REACH := 0.07
const PACE := 1.7
const DAMPING := 0.32
## A head whose speed changes by more than this from one frame to the next, metres
## a second, was put somewhere else.
const JUMP := 8.0

@export var on := true:
	set(value):
		on = value
		if not on: _show(Vector3.ZERO)
## What the person rides in. The head's way is then taken as seen from there, so that neither
## the car's speed nor the unevenness of its steps reaches the hair. Nor does its braking.
var frame: Node3D
var rig: Skeleton3D:
	set(value):
		if rig and rig.skeleton_updated.is_connected(_drawn): rig.skeleton_updated.disconnect(_drawn)
		rig = value
		if rig:
			_bone = rig.find_bone("Head")
			rig.skeleton_updated.connect(_drawn)
var materials: Array[ShaderMaterial] = []
## The lag now, world space.
var lag := Vector3.ZERO
var _bone := -1
var _time := 0.0
var _speed := Vector3.ZERO
var _head := Vector3.INF
var _went := Vector3.INF
var _from: Node3D


func _process(dt: float) -> void:
	_time += dt


# The skeleton has its last pose of this frame, contacts and all.
func _drawn() -> void:
	if not on or _time <= 0.0 or not rig.is_inside_tree() or not is_processing(): return
	follow(rig.global_transform * rig.get_bone_global_pose(_bone).origin, _time)
	_time = 0.0


## One step, `dt` seconds after the last.
func follow(head: Vector3, dt: float) -> void:
	if dt <= 0.0: return
	var riding: bool = is_instance_valid(frame) and frame.is_inside_tree()
	if riding: head = frame.global_transform.affine_inverse() * head
	if _from != (frame if riding else null):        # got in or out
		_from = frame if riding else null
		_head = Vector3.INF
		_went = Vector3.INF
	var went := (head - _head) / dt if _head.is_finite() else Vector3.INF
	var pull := went - _went if went.is_finite() and _went.is_finite() else Vector3.ZERO
	_head = head
	if pull.length() > JUMP:
		lag = Vector3.ZERO
		_speed = Vector3.ZERO
		_went = Vector3.INF
		_show(lag)
		return
	_went = went
	if riding: pull = frame.global_basis.orthonormalized() * pull
	# The head's gain in speed is the hair's loss. Small steps keep the
	# spring steady through a slow frame.
	var steps := clampi(ceili(dt * 120.0), 1, 12)
	var h := minf(dt, 0.1) / steps
	var w := TAU * PACE
	_speed -= pull * Vector3(1.0, 0.35, 1.0)
	for i in steps:
		_speed += (-w * w * lag - 2.0 * DAMPING * w * _speed) * h
		lag += _speed * h
	if lag.length() > REACH:
		lag = lag.normalized() * REACH
		_speed = _speed.slide(lag.normalized())
	_show(lag)


func _show(value: Vector3) -> void:
	for material in materials: material.set_shader_parameter("swing", value)
