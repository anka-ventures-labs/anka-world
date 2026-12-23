extends Node3D
# The flash at a muzzle: a torn tongue of gas, a ball, and the light they throw. Put it on the model's `Muzzle` node.
# A real one lasts 1 to 3 thousandths of a second, less than a frame. It is drawn for one frame at its full strength
# and gone by the third, or automatic fire would glow.

const LOOK := preload("res://addons/anka_world/weapons/flash.gdshader")

var size := 0.16 # metres of the tongue. By eye: no photograph has been compared yet
var strength := 1.0 # 0 with a suppressor, about 0.3 with a good flash hider
var light := OmniLight3D.new()
var _age := 1.0
var _fresh := false
var _looks: Array[ShaderMaterial] = []
var _planes: Array[MeshInstance3D] = []
var _rng := RandomNumberGenerator.new()


func _init(metres := 0.16, how_strong := 1.0) -> void:
	size = metres
	strength = how_strong
	light.light_color = Color(1.0, 0.72, 0.42)
	light.omni_range = 9.0
	light.shadow_enabled = false # one frame of six shadow maps costs more than it shows
	light.light_energy = 0.0
	light.position.z = -size * 0.4
	add_child(light)
	# Three planes along the bore, and one across it.
	for i in 4:
		var plane := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(size * 0.62, size) if i < 3 else Vector2.ONE * size * 0.85
		plane.mesh = quad
		var look := ShaderMaterial.new()
		look.shader = LOOK
		look.set_shader_parameter("round_shape", float(i == 3))
		plane.material_override = look
		plane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# UV.y of a quad runs down, so down becomes forward.
		if i < 3: plane.transform = Transform3D(Basis(Vector3.BACK, PI * i / 3.0) * Basis(Vector3.RIGHT, PI / 2.0), Vector3(0, 0, -size / 2.0))
		else: plane.position.z = -size * 0.12
		add_child(plane)
		_planes.append(plane)
		_looks.append(look)
	visible = false


func fire() -> void:
	if strength <= 0.0: return
	_age = 0.0
	_fresh = true
	visible = true
	var shot := _rng.randf_range(0.0, 50.0)
	for look in _looks: look.set_shader_parameter("shot", shot)
	rotation.z = _rng.randf_range(0.0, TAU)
	scale = Vector3.ONE * _rng.randf_range(0.75, 1.15)
	_show(1.0)


func _process(dt: float) -> void:
	if not visible: return
	if _fresh: # drawn once whatever the frame rate
		_fresh = false
		return
	_age += dt
	if _age > 0.03: visible = false
	_show(exp(-_age / 0.008))


func _show(share: float) -> void:
	light.light_energy = 3.0 * share * strength
	for look in _looks: look.set_shader_parameter("power", 14.0 * share * strength)
