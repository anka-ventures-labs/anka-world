extends "res://addons/anka_world/weapons/eruption.gd"
## Visual heat and soot at one *stationary* ignition point. The caller owns
## ignition, world position and tick(dt). Free when finished. All rates and
## durations are visual estimates. Reuses Eruption's sorted plume and light.
const LAST_FLAME := 12.
const STEP := .067
var _born := 0.
var _index := 0

func _ready() -> void:
	_rng.seed = 313
	finished = false
	visible = true
	wind = Vector3(.46, 0., -.11)
	_light.light_color = Color("ff7828")
	_light.omni_range = 3.5

func _heat(t: float) -> float:
	return (.15 + .85 * smoothstep(0., 1.7, t)) * (1. - smoothstep(8.5, LAST_FLAME, t))

func tick(dt: float) -> void:
	if finished: return
	clock += dt
	floor_y = global_position.y - .16
	# Two short tongues each step and a longer cool roll on alternate
	# steps. At most 2 * ceil(.8/.067) + ceil(4.5/.134) = 58 of 64 slots.
	while _born <= clock and _born < LAST_FLAME:
		var power := _heat(_born)
		var start := _radial() * _rng.randf_range(.02, .245) * power
		for i in 2:
			var v := _radial() * .72 + Vector3.UP * _rng.randf_range(.75, 3.6)
			_cloud(SOOT, start, v * power, _rng.randf_range(.43, .75) * power,
					_born, .35 + .45 * power, _rng.randf_range(.7, .98), .97 * power)
		if _index % 2 == 0:
			var loft := Vector3.UP * (1.8 + 2.2 * power) + _radial() * .84
			_cloud(SOOT, start + Vector3.UP * .53 * power, loft,
					_rng.randf_range(.8, 1.18), _born, _rng.randf_range(3., 4.5),
					.07, (.12 + .42 * smoothstep(0., 3., _born)) * power)
		_index += 1
		_born += STEP
	var level := _heat(clock)
	_light.visible = level > .01
	_light.position.y = .25 + level * .44
	_light.light_energy = level * (3.1 + .44 * sin(22. * clock) + .42 * sin(37. * clock))
	var camera := get_viewport().get_camera_3d()
	_draw_smoke(camera.global_position - global_position if camera else Vector3(0., 2., 8.))
	finished = _puffs.is_empty() and clock >= LAST_FLAME
	visible = not finished
