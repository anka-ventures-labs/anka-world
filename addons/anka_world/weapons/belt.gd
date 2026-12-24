extends MultiMeshInstance3D
# The belt of a belt-fed gun: rounds in links from the box up into the gun. It moves one place with every round that is fed, shakes with every
# shot, ends where the rounds end, and is drawn back into its box when that is changed. Each round that goes in leaves its link behind,
# and `links` lets it fall. Where everything lies follows from the action at that moment, so it is the same at any frame rate. One mesh for all.
#
#   var belt := Belt.new(gun, sheet)       # an action.gd and a sheet with `belt` and `case`
#   model.add_child(belt)                  # its places are the model's own
#   world.add_child(belt.links)            # a cases.gd: `links.landed` for its sound. Freed with the belt if it was put nowhere
#   belt.tick(dt, space)                   # each frame, after gun.tick(dt)
#
# `sheet.belt`, metres in the model:
#   pitch   from one round to the next
#   path    points the middles of the cases go through, from the round that is fed next to a place inside the box where the belt is out of sight
#   free    from which point to which nothing holds it: there it shakes
#   hang    another path, for an end that has left the box. It is as long as the free part or longer
#   bullet  [metres from the base, radius], from the mouth of the case to the point. `tip` {from, colour} paints it
#   link    {from, wide, thick: metres from the base, along the case and off it, at, away: where it falls from and how fast}
#   shake   metres each shot moves it about
#   feed    from and to, as shares of the bolt's stroke, when it moves on
#   leave, enter   the same of the reload: when the old belt goes into its box, and when the new one is drawn out of its own
const Cases := preload("res://addons/anka_world/weapons/cases.gd")
const GRAIN := 0.001 # metres between two points kept of a path
const RATE := 55.0 # rad/s at which it shakes. ESTIMATE
const DAMP := 14.0 # 1/s at which that dies down. ESTIMATE

var gun: RefCounted
var data: Dictionary
var links: MultiMeshInstance3D
var places: Array[Transform3D] = [] # of the rounds that are drawn, in the model, the next one first
var shake := Vector2.ZERO # metres: off the path, and along the cases
var _speed := Vector2.ZERO
var _path: PackedVector3Array
var _hang: PackedVector3Array
var _free := Vector2.ZERO
var _left := 0 # rounds of the old belt while the box is changed
var _shots := 0
var _busy := -1.0 # seconds since the last shot at the last look, below 0 if its stroke was over
var _fed := 0
var _still := false
var _drawn := -1


func _init(action: RefCounted, sheet: Dictionary) -> void:
	gun = action
	data = sheet.belt
	_path = _even(data.path)
	_hang = _even(data.hang) if data.has("hang") else _path
	var corners := []
	for i in data.get("free", [0, data.path.size() - 1]): corners.append(_along(_path, _point(data.path[int(i)])))
	_free = Vector2(corners[0], corners[1])
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = round_mesh(sheet.case, data)
	multimesh.instance_count = floori(length() / data.pitch) + 2
	multimesh.visible_instance_count = 0
	var link: Dictionary = data.link
	links = Cases.new([[0.0, link.wide / 4.0], [link.wide, link.wide / 4.0]], 60, 2)
	links.multimesh.mesh = link_mesh(sheet.case, data)
	links.away = _point(link.get("away", [-0.6, -0.4, 0.3]))
	_shots = gun.shots
	_left = gun.magazine
	gun.fed.connect(_on_fed)
	_draw()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and is_instance_valid(links) and not links.is_inside_tree(): links.free()


func length() -> float:
	return (_path.size() - 1) * GRAIN


func _on_fed() -> void:
	_fed += 1


# Without a `space` the links do not fall.
func tick(dt: float, space: PhysicsDirectSpaceState3D = null) -> void:
	_kicks(dt)
	if _fed > 0 and links.is_inside_tree() and is_inside_tree() and is_visible_in_tree():
		for i in _fed: links.throw(global_transform * Transform3D(Basis.IDENTITY, _point(data.link.at)))
	_fed = 0
	if space and links.is_inside_tree(): links.tick(dt, space)
	if gun.doing != "reload": _left = gun.magazine
	var still: bool = gun.doing == "" and gun.magazine == _drawn and shake == Vector2.ZERO and _speed == Vector2.ZERO
	if not still or not _still: _draw()
	_still = still
	_drawn = gun.magazine


# Every shot since the last look, each at the moment it was fired, whatever the frames did.
func _kicks(dt: float) -> void:
	var beat: float = maxf(gun.sheet.feed.bolt_time, 1e-4)
	var news: int = maxi(gun.shots - _shots, 0)
	var first := 0.0
	if gun.doing == "bolt" and news > 0: first = dt - gun.clock - (news - 1) * beat
	elif _busy >= 0.0: first = beat - _busy
	var done := 0.0
	for i in mini(news, 40):
		var at := clampf(first + (i + maxi(news - 40, 0)) * beat, done, dt)
		_swing(at - done)
		done = at
		# Never twice the same way, and always the same for the same shot.
		_speed += Vector2.from_angle((_shots + i) * 2.4) * Vector2(1.0, 0.35) * float(data.get("shake", 0.002)) * RATE
	_swing(dt - done)
	_shots = gun.shots
	_busy = gun.clock if gun.doing == "bolt" else -1.0


# A spring that dies down, exactly, over any time.
func _swing(dt: float) -> void:
	if dt <= 0.0: return
	var turn := sqrt(RATE * RATE - DAMP * DAMP)
	var c := cos(turn * dt)
	var s := sin(turn * dt)
	var fade := exp(-DAMP * dt)
	var next := fade * (shake * c + (_speed + shake * DAMP) * s / turn)
	_speed = fade * (_speed * c - (_speed * DAMP + shake * RATE * RATE) * s / turn)
	shake = next
	if shake.length() < 2e-5 and _speed.length() < 1e-3:
		shake = Vector2.ZERO
		_speed = Vector2.ZERO


# How many rounds there are, and how far they are from their places towards the box, in metres.
func _state() -> Vector2:
	var out: float = length() + data.pitch
	if gun.doing == "reload":
		var leave: Array = data.get("leave", [0.1, 0.2])
		var enter: Array = data.get("enter", [0.65, 0.8])
		if gun.phase() < enter[0]: return Vector2(_left, out * smoothstep(leave[0], leave[1], gun.phase()))
		return Vector2(gun.coming, out * (1.0 - smoothstep(enter[0], enter[1], gun.phase())))
	if gun.doing != "bolt" or gun.magazine == 0: return Vector2(gun.magazine, 0.0)
	var feed: Array = data.get("feed", [0.1, 0.8])
	return Vector2(gun.magazine, -data.pitch * smoothstep(feed[0], feed[1], gun.phase()))


func _draw() -> void:
	var now := _state()
	var pitch: float = data.pitch
	# What is left outside once the end has come out of the box. It lets go bit by bit.
	var tail := now.x * pitch + now.y
	var loose := 1.0 - smoothstep(_free.y * 0.6, _free.y * 1.05, tail) if now.x * pitch < length() else 0.0
	var spots: Array[Vector3] = []
	for k in mini(int(now.x), multimesh.instance_count): spots.append(_place(k * pitch + now.y, loose))
	places.clear()
	for k in spots.size():
		if k * pitch + now.y > length(): break
		var to := spots[k + 1] - spots[k] if k + 1 < spots.size() else spots[k] - _place(k * pitch + now.y - pitch, loose)
		var x := to.normalized()
		var z := (Vector3.BACK - x * x.z).normalized()
		places.append(Transform3D(Basis(x, z.cross(x), z), spots[k]))
		multimesh.set_instance_transform(k, places[k])
	multimesh.visible_instance_count = places.size()


func _place(s: float, loose: float) -> Vector3:
	var at := _at(_path, s)
	if loose > 0.0: at = at.lerp(_at(_hang, s), loose)
	if shake == Vector2.ZERO: return at
	var share := clampf((s - _free.x) / (_free.y - _free.x), 0.0, 1.0)
	# Held at both ends it bows, let go at one it whips.
	var much := lerpf(sin(share * PI), share * 2.5, loose)
	var side := Vector3.BACK.cross(_at(_path, s + 0.002) - _at(_path, s - 0.002)).normalized()
	return at + (side * shake.x + Vector3.BACK * shake.y) * much


# The place `s` metres along a path, straight on beyond both its ends.
static func _at(path: PackedVector3Array, s: float) -> Vector3:
	var i := clampi(floori(s / GRAIN), 0, path.size() - 2)
	return path[i] + (path[i + 1] - path[i]) * (s / GRAIN - i)


static func _point(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


# How far along a path the nearest place to this one is.
static func _along(path: PackedVector3Array, at: Vector3) -> float:
	var best := 0
	for i in path.size():
		if path[i].distance_squared_to(at) < path[best].distance_squared_to(at): best = i
	return best * GRAIN


# A smooth line through the points, as points a millimetre apart.
static func _even(points: Array) -> PackedVector3Array:
	var fine: Array[Vector3] = []
	for i in points.size() - 1:
		var a := _point(points[i])
		var b := _point(points[i + 1])
		var before := _point(points[i - 1]) if i > 0 else a * 2.0 - b
		var after := _point(points[i + 2]) if i + 2 < points.size() else b * 2.0 - a
		for k in 24: fine.append(a.cubic_interpolate(b, before, after, k / 24.0))
	fine.append(_point(points[-1]))
	var out := PackedVector3Array([fine[0]])
	var left := GRAIN
	for i in fine.size() - 1:
		var step := fine[i + 1] - fine[i]
		var long := step.length()
		while left <= long:
			out.append(fine[i] + step * (left / long))
			left += GRAIN
		left -= long
	return out


# A round in its link, the point to -Z, the next round of the belt towards +X, its origin in the middle of the case.
static func round_mesh(case: Array, belt: Dictionary, sides := 12) -> ArrayMesh:
	var mesh := Cases.lathe(case, sides)
	if belt.has("bullet"):
		var middle: float = belt.bullet[-1][0] / 2.0
		var bullet: ArrayMesh = Cases.lathe(belt.bullet, sides, belt.get("tip", {}))
		(bullet.surface_get_material(0) as StandardMaterial3D).albedo_color = Color(0.72, 0.42, 0.28)
		for i in bullet.get_surface_count(): _add(mesh, bullet, i, Vector3(0, 0, case[-1][0] / 2.0 - middle))
	_add(mesh, link_mesh(case, belt), 0, Vector3.ZERO)
	return mesh


static func _add(mesh: ArrayMesh, other: ArrayMesh, surface: int, by: Vector3) -> void:
	var tool := SurfaceTool.new()
	tool.append_from(other, surface, Transform3D(Basis.IDENTITY, by))
	tool.set_material(other.surface_get_material(surface))
	tool.commit(mesh)


# Two bands round its own case and one between them round the next, and the plate that joins them.
static func link_mesh(case: Array, belt: Dictionary) -> ArrayMesh:
	var from: float = belt.link.from
	var wide: float = belt.link.wide
	var r := 0.0
	for row in case: r = maxf(r, row[1])
	r += belt.link.get("thick", 0.0004)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var base: float = case[-1][0] / 2.0
	# A band begins low between the two cases, goes over the outside of its own and ends under it. -Y is the outside of the belt.
	var low := Vector2.from_angle(deg_to_rad(-30.0)) * r
	for band in [[0.0, 0.3, 0.0, 1.0], [0.7, 1.0, 0.0, 1.0], [0.36, 0.64, belt.pitch, -1.0]]:
		var line := []
		for k in 12:
			var way := Vector2.from_angle(deg_to_rad(-30.0 - 235.0 * k / 11.0)) * Vector2(band[3], 1.0)
			line.append([Vector2(band[2], 0) + way * r, way])
		_strip(tool, line, base - from - wide * band[0], base - from - wide * band[1])
	_strip(tool, [[low, Vector2.UP], [Vector2(belt.pitch - low.x, low.y), Vector2.UP]], base - from, base - from - wide)
	var steel := StandardMaterial3D.new()
	steel.albedo_color = Color(0.21, 0.21, 0.2)
	steel.metallic = 0.85
	steel.roughness = 0.48
	steel.cull_mode = BaseMaterial3D.CULL_DISABLED # it is thinner than anybody can see
	tool.set_material(steel)
	return tool.commit()


static func _strip(tool: SurfaceTool, line: Array, near: float, far: float) -> void:
	for i in line.size() - 1:
		var a: Array = line[i]
		var b: Array = line[i + 1]
		var corners := [[a, near], [b, near], [b, far], [a, near], [b, far], [a, far]]
		var out := Vector3(a[1].x + b[1].x, a[1].y + b[1].y, 0)
		# Clockwise from outside, as Godot has its fronts.
		var way := Vector3(b[0].x - a[0].x, b[0].y - a[0].y, 0).cross(Vector3(0, 0, far - near))
		if way.dot(out) > 0.0: corners.reverse()
		for c in corners:
			tool.set_normal(Vector3(c[0][1].x, c[0][1].y, 0))
			tool.add_vertex(Vector3(c[0][0].x, c[0][0].y, c[1]))
