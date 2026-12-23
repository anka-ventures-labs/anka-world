extends MultiMeshInstance3D
# Spent cases: thrown out, falling, bouncing off what lies below and staying there. They are points with a size, traced by
# rays, not physics bodies: a magazine a few seconds long would be thirty of those. One mesh and one draw for all.

signal landed(at: Vector3, speed: float) # each time one strikes something, for its sound

const GRAVITY := 9.81
const BOUNCE := 0.35 # ESTIMATE, brass on concrete
const GRIP := 0.6 # what is left of the speed along the ground after a bounce. ESTIMATE

var mask := 0xFFFFFFFF
var away := Vector3(2.9, 1.25, 0.35) # m/s to the right, up and back. ESTIMATE. Some guns throw forward
var radius := 0.0
var places: Array[Transform3D] = [] # where each case is, for saving or picking up
var _flying: Array[Dictionary] = []
var _next := 0
var _rng := RandomNumberGenerator.new()


# `profile` is [metres from the base, radius] from base to mouth. The oldest of `most` cases goes when a new one needs room.
# `hull` {from, colour} makes everything more than `from` metres from the base plastic, as on a shotgun's shell.
func _init(profile: Array, most := 60, seed := 1, hull := {}) -> void:
	_rng.seed = seed
	top_level = true
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = lathe(profile, 14, hull)
	multimesh.instance_count = most
	places.resize(most)
	multimesh.visible_instance_count = 0
	# A MultiMesh is culled as one box, and the cases may lie anywhere the shooter went.
	custom_aabb = AABB(Vector3.ONE * -1e4, Vector3.ONE * 2e4)
	for row in profile: radius = maxf(radius, row[1])


# `port` is the model's `Ejection` node in the world, its -Z along the barrel. `carried` is the gun's own speed.
func throw(port: Transform3D, carried := Vector3.ZERO) -> void:
	var b := port.basis.orthonormalized()
	var way := b * (away + Vector3(_rng.randf_range(-0.5, 0.5), _rng.randf_range(-0.35, 0.35), _rng.randf_range(-0.55, 0.55)))
	var spin := b * Vector3(_rng.randf_range(-6, 6), _rng.randf_range(15, 35), _rng.randf_range(-6, 6))
	var i := _next % multimesh.instance_count
	_next += 1
	_flying = _flying.filter(func(c): return c.i != i)
	_flying.append({"i": i, "at": port.origin, "speed": way + carried, "spin": spin, "turn": b})
	multimesh.visible_instance_count = mini(_next, multimesh.instance_count)
	_put(i, Transform3D(b, port.origin))


# Call each physics frame, like `Flight.tick`.
func tick(dt: float, space: PhysicsDirectSpaceState3D) -> void:
	for case in _flying:
		var from: Vector3 = case.at
		var to: Vector3 = from + case.speed * dt + Vector3.DOWN * 0.5 * GRAVITY * dt * dt
		case.speed += Vector3.DOWN * GRAVITY * dt
		var ray := PhysicsRayQueryParameters3D.create(from, to, mask)
		var hit := space.intersect_ray(ray)
		if hit and hit.normal != Vector3.ZERO:
			var n: Vector3 = hit.normal
			var into: float = -case.speed.dot(n)
			landed.emit(hit.position, into)
			case.speed = (case.speed + n * into) * GRIP + n * into * BOUNCE
			case.spin *= 0.5
			to = hit.position + n * radius
			if n.y > 0.7 and into * BOUNCE < 0.35: # too slow to leave the ground again: lies down on its side
				var along: Vector3 = case.turn.z.slide(n)
				along = along.normalized() if along.length() > 0.1 else n.cross(Vector3.RIGHT).normalized()
				case.turn = Basis(n.cross(along), n, along)
				case.done = true
		if case.spin.length() > 0.01 and not case.has("done"):
			case.turn = Basis(case.spin.normalized(), case.spin.length() * dt) * case.turn
		case.at = to
		if to.y < -1e3: case.done = true # fell out of the world
		_put(case.i, Transform3D(case.turn.orthonormalized(), to))
	_flying = _flying.filter(func(c): return not c.has("done"))


func _put(i: int, place: Transform3D) -> void:
	places[i] = place
	multimesh.set_instance_transform(i, place)


func flying() -> int:
	return _flying.size()


# Turned from its profile, mouth to -Z and open, the origin half way.
static func lathe(profile: Array, sides := 14, hull := {}) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var brass := StandardMaterial3D.new()
	brass.albedo_color = Color(0.78, 0.6, 0.3)
	brass.metallic = 1.0
	brass.roughness = 0.32
	_turn(mesh, profile, sides, 0.0, hull.get("from", INF), brass)
	if hull:
		var plastic := StandardMaterial3D.new()
		plastic.albedo_color = Color(hull.colour[0], hull.colour[1], hull.colour[2])
		plastic.roughness = 0.45
		_turn(mesh, profile, sides, hull.from, INF, plastic)
	return mesh


static func _turn(mesh: ArrayMesh, profile: Array, sides: int, from: float, to: float, look: StandardMaterial3D) -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var middle: float = profile[-1][0] / 2.0
	var rows := [[0.0, 0.0]] + profile
	for r in rows.size() - 1:
		var a: Array = rows[r]
		var b: Array = rows[r + 1]
		if (a[0] + b[0]) / 2.0 < from or (a[0] + b[0]) / 2.0 >= to: continue
		var lean := Vector2(b[0] - a[0], a[1] - b[1]).normalized() # outward, and towards the base as -Z runs forward
		for s in sides:
			var p := []
			for q in [[a, s], [b, s], [b, s + 1], [a, s], [b, s + 1], [a, s + 1]]:
				var angle: float = TAU * q[1] / sides
				var out := Vector3(cos(angle), sin(angle), 0)
				p.append([out * q[0][1] + Vector3(0, 0, middle - q[0][0]), out * lean.x + Vector3(0, 0, -lean.y)])
			for v in p:
				tool.set_normal(v[1])
				tool.add_vertex(v[0])
	look.cull_mode = BaseMaterial3D.CULL_DISABLED # one looks into the mouth
	tool.set_material(look)
	tool.commit(mesh)
