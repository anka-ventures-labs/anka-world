extends MultiMeshInstance3D
# The smoke behind a rocket: puffs left standing along its way, which grow, take up the wind and thin out. One node and one draw for a
# scene. Drawn as burst.gd draws its smoke. What a sheet gives as `trail`:
#   every    metres between two puffs           size, last     metres and seconds of each
#   colour   [r, g, b], as the scene's light finds it           dense    0 to 1
#
#   var trail := Trail.new(); add_child(trail)
#   thrown item of a sheet with `trail`: trail.follow(item, sheet.trail, sheet.throw)        then trail.tick(dt) after thrown.tick
const Burst := preload("res://addons/anka_world/weapons/burst.gd")
const Thrown := preload("res://addons/anka_world/weapons/thrown.gd")
const MOST := 256 # puffs at once. The oldest go first

var wind := Vector3.ZERO # m/s, where it blows to
var _puffs: Array[Array] = [] # [place, born, size, last, colour, dense, number]
var _heads: Array[Dictionary] = []
var _clock := 0.0
var _made := 0


func _init() -> void:
	Burst.prepare()
	var paint := ShaderMaterial.new()
	paint.shader = Burst.LOOK
	paint.set_shader_parameter("noise", Burst._noise)
	material_override = paint
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	top_level = true
	custom_aabb = AABB(Vector3.ONE * -1e4, Vector3.ONE * 2e4)
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.use_custom_data = true
	multimesh.mesh = QuadMesh.new()
	multimesh.instance_count = MOST
	multimesh.visible_instance_count = 0


# `throw` says when its motor burns: `thrust {delay, time}`. Without one it smokes as long as it flies.
func follow(item: Dictionary, trail: Dictionary, throw := {}) -> void:
	var burn: Dictionary = throw.get("thrust", {})
	var from: float = burn.get("delay", 0.0)
	_heads.append({"item": item, "trail": trail, "at": item.place.origin, "age": 0.0, "from": from, "till": from + burn.get("time", 1e9), "left": 0.0})


func count() -> int:
	return _puffs.size()


func tick(dt: float) -> void:
	_clock += dt
	for h in _heads.duplicate():
		var now: Vector3 = h.item.place.origin
		var way: Vector3 = now - h.at
		var long := way.length()
		# Every so many metres, wherever the frames fall.
		var next: float = h.left
		while next <= long and long > 0.0:
			var share := next / long
			var age: float = h.age + dt * share
			if age >= h.from and age <= h.till: _leave(h.at + way * share, _clock - dt * (1.0 - share), h.trail)
			next += h.trail.every
		h.left = next - long
		h.at = now
		h.age += dt
		if h.item.state != "flying" or h.age > h.till: _heads.erase(h)
	_puffs = _puffs.filter(func(p): return _clock - p[1] < p[3])
	_show()


func _leave(at: Vector3, born: float, trail: Dictionary) -> void:
	_made += 1
	if _puffs.size() >= MOST: _puffs.pop_front()
	_puffs.append([at, born, trail.size, trail.last, Color(trail.colour[0], trail.colour[1], trail.colour[2]), trail.dense, fposmod(_made * 0.618034, 1.0)])


func _show() -> void:
	multimesh.visible_instance_count = _puffs.size()
	for i in _puffs.size():
		var p := _puffs[i]
		var age: float = _clock - p[1]
		var share: float = age / p[3]
		var wide: float = p[2] * (0.35 + 0.65 * (1.0 - exp(-age * 9.0)) + 1.1 * sqrt(share))
		# Hot smoke rises a little and is no longer straight after a while.
		var stray: Vector3 = Vector3(sin(p[6] * 40.0), sin(p[6] * 70.0) + 0.5, cos(p[6] * 55.0)) * 0.22 * p[2] * age
		multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * wide), p[0] + stray + wind * maxf(age - 0.2, 0.0)))
		multimesh.set_instance_color(i, Color(p[4], p[5] * pow(1.0 - share, 1.4)))
		multimesh.set_instance_custom_data(i, Color(p[6], 0.0, age, 0.0))
