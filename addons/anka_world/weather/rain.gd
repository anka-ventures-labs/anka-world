extends MeshInstance3D
## Falling rain round the eye. The same drops for whoever stands still and for whoever drives.
##
##   var rain := Rain.new()
##   add_child(rain)
##   rain.setup()                     # rain.setup(roofs) with a shelter.gd: none falls under them
##   rain.sync(dt, camera.global_position, amount, rig.day)

const Shelter := preload("shelter.gd")
const Look := preload("rain.gdshader")
const BOX := Vector3(38, 18, 38)

## How fast drops come down. One of 3 mm, as in a shower, reaches 8 m/s in still air.
var speed := 8.0
## Metres a second, over the ground.
var wind := Vector2(-0.75, 0.25)
var drops := ShaderMaterial.new()
var _time := 0.0
var _fallen := Vector3.ZERO
var _eye := Vector3.INF
var _going := Vector3.ZERO


func setup(roofs: Shelter = null, count := 1850, number := 1234) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = number
	var points := PackedVector3Array()
	var ends := PackedVector2Array()
	for i in count:
		var p := Vector3(dice.randf(), dice.randf(), dice.randf()) * BOX
		points.append_array([p, p])
		ends.append_array([Vector2.ZERO, Vector2.ONE])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = ends
	mesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_LINES, arrays)
	drops.shader = Look
	drops.set_shader_parameter("box", BOX)
	material_override = drops
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	top_level = true
	visible = false
	if roofs: roofs.bind(drops)


## The whole world has moved by `by`, and the drops with it: onward/road.gd.
func carry_over(by: Vector3) -> void:
	_eye += by
	_fallen = (_fallen + by).posmodv(BOX)


## Every drawn frame. `amount` from 0 to 1, `daylight` likewise: at night only lamps would show it.
func sync(dt: float, eye: Vector3, amount: float, daylight := 1.0) -> void:
	visible = amount > 0.015
	if not visible:
		_eye = Vector3.INF
		_going = Vector3.ZERO
		return
	_time += dt
	# A jump of the camera is no wind.
	var went := eye - _eye
	if dt > 0.0: _going = _going.lerp(went / dt if went.length() < 100.0 * dt else Vector3.ZERO, 1.0 - exp(-10.0 * dt))
	_eye = eye
	var fall := Vector3(wind.x + 0.4 * sin(0.62 * _time), -speed, wind.y)
	custom_aabb = AABB(eye - BOX, BOX * 2.0)
	# Wrapped where the pattern repeats by itself, so that hours of rain keep their precision.
	_fallen = (_fallen + fall * dt).posmodv(BOX)
	drops.set_shader_parameter("fallen", _fallen)
	drops.set_shader_parameter("fall", fall)
	drops.set_shader_parameter("eye", eye)
	drops.set_shader_parameter("going", _going)
	drops.set_shader_parameter("amount", amount * lerpf(0.22, 1.0, daylight))

