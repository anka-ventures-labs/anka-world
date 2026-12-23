extends MeshInstance3D
# The air behind a bullet, as a spotter sees it through a telescope: a thin line of bent light that opens and drifts away. One node
# for a whole scene. It shows where a shot went that hit nothing. The real one is a hand wide at most, and is only seen from close
# to the line of fire, so here it is never drawn thinner than `least` pixels.
#
#   flight.fire(...) or each of flight.volley(...):  wake.follow(shot)
#   wake.tick(dt, camera, flight.wind)               once a drawn frame, after flight.tick
const LOOK := preload("res://addons/anka_world/weapons/wake.gdshader")

var most := 6 # shots at once. The oldest goes first
var lasts := 0.6 # seconds. By eye
var least := 9.0 # pixels
var strength := 1.0
var _trails: Array[Dictionary] = []
var _mesh := ImmediateMesh.new()
var _paint := ShaderMaterial.new()


func _init() -> void:
	mesh = _mesh
	_paint.shader = LOOK
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	top_level = true
	custom_aabb = AABB(Vector3.ONE * -1e4, Vector3.ONE * 2e4) # what is far is not to vanish


func follow(shot: Dictionary) -> void:
	if _trails.size() >= most: _trails.pop_front()
	_trails.append({"shot": shot, "points": PackedVector3Array([shot.position]), "ages": PackedFloat32Array([0.0]), "last": shot.position})


func count() -> int:
	return _trails.size()


func tick(dt: float, camera: Camera3D, wind := Vector3.ZERO) -> void:
	for t in _trails.duplicate():
		var n: int = t.points.size()
		for i in n:
			t.ages[i] += dt
			t.points[i] += wind * dt
		if t.shot.position != t.last: # by the bullet's own place: the wind moves the points when it has long stopped
			t.last = t.shot.position
			# A long step is cut up, so that every part has its own age.
			var a: Vector3 = t.points[n - 1]
			var parts := clampi(ceili(a.distance_to(t.shot.position) / 8.0), 1, 12)
			for i in parts:
				t.points.append(a.lerp(t.shot.position, (i + 1.0) / parts))
				t.ages.append(dt * (1.0 - (i + 1.0) / parts))
		while t.points.size() > 1 and t.ages[1] > lasts:
			t.points.remove_at(0)
			t.ages.remove_at(0)
		if t.ages[-1] > lasts: _trails.erase(t)
	_draw_all(camera)


func _draw_all(camera: Camera3D) -> void:
	_mesh.clear_surfaces()
	if not camera: return
	var eye := camera.global_position
	var ahead := -camera.global_basis.z
	var tall := maxf(camera.get_viewport().get_visible_rect().size.y, 1.0)
	var pixel := 2.0 * tan(deg_to_rad(camera.fov) / 2.0) / tall # of a metre, a metre away
	for t in _trails:
		var n: int = t.points.size()
		if n < 2: continue
		_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP, _paint)
		for i in n:
			var at: Vector3 = t.points[i]
			var along: Vector3 = t.points[mini(i + 1, n - 1)] - t.points[maxi(i - 1, 0)]
			var side := along.cross(eye - at).normalized()
			var far := maxf((at - eye).dot(ahead), 0.05)
			var age: float = clampf(t.ages[i] / lasts, 0.0, 1.0)
			var half := maxf(0.02 + 0.07 * age, pixel * far * least * (0.6 + age)) * 0.5
			# Not in the shooter's face, and gone at its end.
			var there := (1.0 - age) * smoothstep(4.0, 25.0, far) * strength
			for s in [-1.0, 1.0]:
				_mesh.surface_set_uv(Vector2(s, i * 0.37))
				_mesh.surface_set_color(Color(1, 1, 1, there))
				_mesh.surface_add_vertex(at + side * half * s)
		_mesh.surface_end()
