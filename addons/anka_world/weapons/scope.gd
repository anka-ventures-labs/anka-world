extends ColorRect
# The picture through a telescopic sight, over the whole screen: a round eyepiece, marks that measure true angles, a shadow that closes
# in when the eye is not behind the tube, and turrets that click. The camera itself is turned and narrowed, nothing is drawn twice.
#
#   var scope := Scope.new(sheet.scope); a_canvas_layer.add_child(scope)
#   scope.look(camera, aim, 75.0)              each frame, after aim.tick: places the camera's field, shows itself, darkens
#   camera.global_transform = head * aim.through(scope.shown)
#   gun_model.visible = scope.shown < 0.5
#   way of the bullet: scope.bore(aim_basis, zero)     zero from flight.zero
#
# `scope`: power [least, most], click in mil, and optionally pupil (metres, the bright disc behind the eyepiece at 1 power).
# The marks are a plain cross with a stroke every mil and a longer one every five: no maker's pattern.
signal clicked(turret: String, mil: float) # for a sound

const LOOK := preload("res://addons/anka_world/weapons/scope.gdshader")
const MIL := 0.001
const NAKED := 35.0 # degrees. ESTIMATE: a screen 34 cm high seen from 54 cm

var least := 5.0
var most := 25.0
var click := 0.1
var pupil := 0.05
var power := 10.0
var up := 0.0 # mil dialled over the zero
var right := 0.0
var shown := 0.0 # 0 not looking through, 1 looking through
var mirage := 0.35 # how much the air shimmers: 0 on a cold morning, 1 over hot sand. By eye
var _power := 10.0
var _paint := ShaderMaterial.new()


func _init(data: Dictionary) -> void:
	least = data.get("power", [least, most])[0]
	most = data.get("power", [least, most])[1]
	click = data.get("click", click)
	pupil = data.get("pupil", pupil)
	power = clampf(sqrt(least * most), least, most)
	_power = power
	_paint.shader = LOOK
	material = _paint
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	hide()


# One step in or out, by a fifth.
func zoom(steps: float) -> void:
	power = clampf(power * pow(1.2, steps), least, most)


# Turns a turret by whole clicks.
func dial(clicks_up: int, clicks_right := 0) -> void:
	var was := Vector2(up, right)
	up = snappedf(clampf(up + clicks_up * click, -5.0, 30.0), click)
	right = snappedf(clampf(right + clicks_right * click, -10.0, 10.0), click)
	if up != was.x: clicked.emit("up", up)
	if right != was.y: clicked.emit("right", right)


# The clicks that bring the middle of the cross onto a target at `distance`: [up, right]. None if it does not get there.
static func clicks_for(flight: RefCounted, sheet: Dictionary, distance: float, crosswind := 0.0, step := 0.1) -> Vector2i:
	var near: float = flight.zero(sheet.load, sheet.body.zero, sheet.body.sight)
	var far: float = flight.zero(sheet.load, distance, sheet.body.sight)
	if is_nan(far): return Vector2i.ZERO
	var drift: float = flight.solve(sheet.load, distance, far, crosswind).get("drift", 0.0)
	return Vector2i(roundi((far - near) / MIL / step), roundi(-drift / distance / MIL / step))


# Which way the barrel points when the gun is turned as `basis`, with `zero` radians for its zero and what is dialled.
func bore(basis: Basis, zero: float) -> Vector3:
	return -(basis * Basis(Vector3.UP, -right * MIL) * Basis(Vector3.RIGHT, zero + up * MIL)).z.normalized()


# Vertical field of view in degrees. Power 1 is what a screen covers of the player's own view, not the game's wide field:
# otherwise ten power looks like four.
func field() -> float:
	return 2.0 * rad_to_deg(atan(tan(deg_to_rad(NAKED) / 2.0) / _power))


func look(camera: Camera3D, aim: RefCounted, wide: float, dt := 1.0 / 60.0) -> void:
	_power *= pow(power / _power, 1.0 - exp(-dt * 14.0))
	shown = smoothstep(0.8, 1.0, aim.ready)
	visible = shown > 0.0
	# The gun comes up at the usual field. The picture opens once the eye is behind the tube.
	camera.fov = field() if shown > 0.0 else aim.field(wide, wide * 0.85)
	if not visible: return
	var off: Vector3 = aim.off_eye()
	var disc := pupil / _power # metres: a stronger picture forgives less
	_paint.set_shader_parameter("tangent", tan(deg_to_rad(camera.fov) / 2.0))
	_paint.set_shader_parameter("shown", shown)
	_paint.set_shader_parameter("eye", Vector2(off.x, -off.y) / disc) # a picture's y goes down
	_paint.set_shader_parameter("close_in", clampf(absf(off.z) * 11.0, 0.0, 0.6))
	_paint.set_shader_parameter("blur", clampf(aim.shake - 0.05, 0.0, 1.2))
	_paint.set_shader_parameter("mirage", mirage * _power * 0.00002)
	_paint.set_shader_parameter("screen_size", size)
