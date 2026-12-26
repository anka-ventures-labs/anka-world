extends "res://addons/anka_world/weapons/eruption.gd"
## Rolling masonry dust at a real contact. No hard fragments or extra light.
func settle(at: Vector3, floor_level: float, strength: float) -> void:
	floor_y = floor_level
	_reset(at,false,hash(at))
	wind *= .55
	for i in 9:
		var ray := _radial()
		_cloud(DUST, ray*.15, ray*_rng.randf_range(1.,6.)+Vector3.UP*_rng.randf_range(.4,2.6),
			_rng.randf_range(.92,1.76)*strength, .007*i, _rng.randf_range(1.3,2.7), 0., .43)

func _physics_process(dt: float) -> void:
	tick(dt)
	if finished: queue_free()
