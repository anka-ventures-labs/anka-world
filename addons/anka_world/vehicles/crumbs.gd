extends Node3D
## What a side window leaves: it bursts into crumbs as large as itself, which fall and lie about. One draw for each window. The graphics card moves them, so they cost nothing afterwards.
##
##   crumbs.fall(box, place, velocity, ground)     # the pane's box in the car's space, how the car stands and moves, metres of the ground there

const Look := preload("crumbs.gdshader")
const MANY := 700 # of a large window. In truth there are some ten thousand: this is what one sees of them. ESTIMATE
const SIZE := 0.009 # metres. The rule for safety glass, UN R43, asks for 40 to 400 crumbs in a square of 5 cm: 2.5 to 8 mm wide. A little larger, for there are fewer. From memory

## Windows whose crumbs lie about at once. The oldest go first.
var most := 10
var _heaps: Array[MultiMeshInstance3D] = []
var _clock := 0.0
var _rng := RandomNumberGenerator.new()


func fall(box: AABB, place: Transform3D, velocity := Vector3.ZERO, ground := 0.0) -> void:
	var many := clampi(int(MANY * box.size.y * maxf(box.size.x, box.size.z) / 0.45), 40, MANY)
	var heap := MultiMeshInstance3D.new()
	heap.multimesh = MultiMesh.new()
	heap.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	heap.multimesh.use_custom_data = true
	var crumb := BoxMesh.new()
	crumb.size = Vector3(1.0, 0.75, 0.6) * SIZE
	heap.multimesh.mesh = crumb
	heap.multimesh.instance_count = many
	# The pane stands across the box, along whichever two sides are long.
	var thin := box.size.min_axis_index()
	var middle := box.get_center()
	for i in many:
		var p := box.position + box.size * Vector3(_rng.randf(), _rng.randf(), _rng.randf())
		# It leans inwards towards the top.
		if thin == 0: p.x = lerpf(box.position.x, box.end.x, (0.0 if middle.x < 0.0 else 1.0) + signf(-middle.x) * (p.y - box.position.y) / maxf(box.size.y, 0.01))
		var away := Vector3(_rng.randfn(signf(middle.x) * 0.25, 0.45), _rng.randfn(0.1, 0.35), _rng.randfn(0.0, 0.45)) if thin == 0 else Vector3(_rng.randfn(0.0, 0.45), _rng.randfn(0.1, 0.35), _rng.randfn(signf(middle.z) * 0.25, 0.45))
		var v := place.basis * away + velocity * _rng.randf_range(0.55, 0.95)
		heap.multimesh.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(_rng.randf(), _rng.randf(), _rng.randf()) * TAU), place * p))
		heap.multimesh.set_instance_custom_data(i, Color(v.x, v.y, v.z, _rng.randf()))
	var look := ShaderMaterial.new()
	look.shader = Look
	look.set_shader_parameter("ground", ground)
	heap.material_override = look
	heap.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	heap.custom_aabb = AABB(place * middle - Vector3.ONE * 12.0, Vector3.ONE * 24.0)
	heap.set_meta("born", _clock)
	add_child(heap)
	_heaps.append(heap)
	while _heaps.size() > most: _heaps.pop_front().queue_free()


## Seconds go on. Call it once a frame.
func tick(dt: float) -> void:
	_clock += dt
	for heap in _heaps: heap.material_override.set_shader_parameter("since", _clock - heap.get_meta("born"))


func clear() -> void:
	for heap in _heaps: heap.queue_free()
	_heaps.clear()


## The whole world moves by that much.
func carry_over(by: Vector3) -> void:
	for heap in _heaps:
		heap.position += by
		heap.material_override.set_shader_parameter("ground", heap.material_override.get_shader_parameter("ground") + by.y)
