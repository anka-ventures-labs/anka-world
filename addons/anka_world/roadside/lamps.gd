extends Node3D
## Light of hundreds of street lamps for the price of a few: real lights without shadows for the nearest, and for all others a pool
## on the ground drawn as one picture, which is where nearly all of a lamp's light is seen.
##
##   lamps.setup([[head, height], ...], {"tone": "ffd9a0"})
##   lamps.night = 1.0                                         # 0 by day
##   lamps.update(eye)                                         # every frame

const DEFAULTS := {"lights": 16, "tone": "ffd6a1", "energy": 14.0, "reach": 2.4, "pool": 0.14, "far": 900.0, "block": 250.0}
var profile := {}
var night := 0.0:
	set(value):
		night = value
		_look.set_shader_parameter("night", night * float(profile.get("pool", 0.1)))
		visible = night > 0.001
		# Whoever turns the light on after the eye has come to rest still gets the nearest lamps.
		update(_eye)
var _heads := PackedVector3Array()
var _high := PackedFloat32Array()
var _lights: Array[SpotLight3D] = []
var _look := ShaderMaterial.new()
var _sorted := Vector3.INF
var _eye := Vector3.ZERO


func setup(rows: Array, more := {}) -> void:
	profile = DEFAULTS.merged(more, true)
	for row in rows:
		_heads.append(row[0])
		_high.append(row[1])
	for i in int(profile.lights):
		var light := SpotLight3D.new()
		light.light_color = Color(profile.tone)
		light.spot_angle = 68.0
		light.spot_angle_attenuation = 0.7
		light.spot_attenuation = 1.1
		light.rotation.x = -PI / 2
		light.shadow_enabled = false
		light.light_specular = 0.6
		add_child(light)
		_lights.append(light)
	_look.shader = preload("pool.gdshader")
	_look.set_shader_parameter("tone", Color(profile.tone))
	var blocks := {}
	for i in _heads.size():
		var key := Vector2i(floori(_heads[i].x / profile.block), floori(_heads[i].z / profile.block))
		if not blocks.has(key): blocks[key] = []
		blocks[key].append(i)
	var plane := PlaneMesh.new()
	plane.size = Vector2(2, 2)
	for key in blocks:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = plane
		many.instance_count = blocks[key].size()
		for k in blocks[key].size():
			var i: int = blocks[key][k]
			var wide: float = _high[i] * float(profile.reach)
			many.set_instance_transform(k, Transform3D(Basis.from_scale(Vector3(wide, 1, wide)), Vector3(_heads[i].x, 0.16, _heads[i].z)))
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.material_override = _look
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = profile.far
		add_child(node)
	night = 0.0


func update(eye: Vector3) -> void:
	_eye = eye
	if not visible: return
	if eye.distance_to(_sorted) > 4.0:
		_sorted = eye
		var near := []
		for i in _heads.size():
			var d := eye.distance_squared_to(_heads[i])
			if d < 14400.0: near.append([d, i])
		near.sort_custom(func(a, b): return a[0] < b[0])
		var last := 60.0
		for k in _lights.size():
			_lights[k].visible = k < near.size()
			if not _lights[k].visible: continue
			var i: int = near[k][1]
			_lights[k].position = _heads[i]
			_lights[k].spot_range = _high[i] * 2.6
			_lights[k].set_meta("high", _high[i])
			if k == _lights.size() - 1: last = sqrt(near[k][0])
		# The pools begin where the real lights end.
		_look.set_shader_parameter("begin", Vector2(last * 0.75, last))
		_look.set_shader_parameter("eye", eye)
		for light in _lights:
			if light.visible: light.set_meta("share", smoothstep(last, last * 0.75, eye.distance_to(light.position)))
	for light in _lights:
		if light.visible: light.light_energy = float(profile.energy) * night * pow(float(light.get_meta("high")) / 8.0, 1.3) * float(light.get_meta("share", 1.0))
