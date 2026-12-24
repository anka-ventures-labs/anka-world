extends Node3D
## Playing fields out of rows: {"sport", "at", "turn", "size": [long, wide], "ring"}. Surface, lines, nets, goals and fences.
## Sizes of the lines are those of the games' rules, squeezed where a field is smaller.

const Kit := preload("kit.gd")
const Shapes := preload("../props/shapes.gd")
const LOOK := {
	# Field, surround and lines, whether a mesh fence stands round it, its height.
	"tennis": ["2f6c9c", "2f7a52", "f2f2ee", 4.0], "badminton": ["2c7a4c", "2c7a4c", "f2f2ee", 0.0], "basketball": ["b5533a", "2f7a52", "f2f2ee", 0.0],
	"volleyball": ["c9793a", "2f7a52", "f2f2ee", 0.0], "pickleball": ["2f6c9c", "2f7a52", "f2f2ee", 3.0], "soccer": ["3f7d34", "3f7d34", "f2f2ee", 5.0],
	"table_tennis": ["8d8f8c", "8d8f8c", "f2f2ee", 0.0], "playground": ["c2563c", "3f78b0", "e8b43a", 0.0], "": ["8d8f8c", "8d8f8c", "f2f2ee", 0.0]}
## Real length and width of the marked field.
const FIELD := {"tennis": Vector2(23.77, 10.97), "badminton": Vector2(13.4, 6.1), "basketball": Vector2(28, 15), "volleyball": Vector2(18, 9), "pickleball": Vector2(13.4, 6.1), "soccer": Vector2(0, 0)}
var _seen := 420.0


func setup(rows: Array, ware: Material, more := {}) -> void:
	_seen = more.get("seen", _seen)
	var net := ShaderMaterial.new()
	net.shader = preload("mesh_fence.gdshader")
	net.set_shader_parameter("tone", Color("1c2022"))
	net.set_shader_parameter("open", 0.045)
	net.set_shader_parameter("slanted", false)
	var wire := ShaderMaterial.new()
	wire.shader = preload("mesh_fence.gdshader")
	wire.set_shader_parameter("tone", Color("2a6b47"))
	for row in rows:
		var made := Node3D.new()
		made.position = Vector3(row.at[0], row.at[1], row.at[2])
		made.rotation.y = row.turn
		add_child(made)
		_court(made, row, row.get("look", more.get("look", {}).get(row.sport, LOOK.get(row.sport, LOOK[""]))), ware, net, wire)


func _add(to: Node3D, mesh: Mesh, look: Material, at := Transform3D(), shade := true, seen := 0.0) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = look
	node.transform = at
	node.visibility_range_end = seen if seen else _seen
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shade else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	to.add_child(node)


static func _flat(s: Shapes, a: Vector2, b: Vector2, y: float, tone: Color) -> void:
	var first := s.points.size()
	for p in [Vector2(a.x, a.y), Vector2(b.x, a.y), Vector2(b.x, b.y), Vector2(a.x, b.y)]: s._corner(Vector3(p.x, y, p.y), Vector3.UP, tone, p)
	s._quad(first, first + 1, first + 2, first + 3)


static func _line(s: Shapes, a: Vector2, b: Vector2, wide: float, y: float, tone: Color) -> void:
	var w := Vector2.ONE * wide * 0.5
	_flat(s, a.min(b) - w, a.max(b) + w, y, tone)


static func _arc(s: Shapes, middle: Vector2, r: float, from: float, to: float, wide: float, y: float, tone: Color) -> void:
	var n := maxi(6, ceili(absf(to - from) * r / 0.5))
	var first := s.points.size()
	for k in n + 1:
		var a := lerpf(from, to, float(k) / n)
		for q in [r - wide * 0.5, r + wide * 0.5]: s._corner(Vector3(middle.x + cos(a) * q, y, middle.y + sin(a) * q), Vector3.UP, tone, Vector2.ZERO)
	for k in n: s._quad(first + k * 2, first + k * 2 + 1, first + k * 2 + 3, first + k * 2 + 2)


func _court(to: Node3D, row: Dictionary, look: Array, ware: Material, net: Material, wire: Material) -> void:
	var size := Vector2(row.size[0], row.size[1])
	var half := size * 0.5
	var field := Kit.tone(look[0], 0.86)
	var around := Kit.tone(look[1], 0.86)
	var white := Kit.tone(look[2], 0.7)
	var s := Shapes.new()
	if row.sport == "playground":
		_playground(to, row, field, around, Kit.tone(look[2], 0.86), ware)
		return
	_flat(s, -half, half, 0.012, around)
	var real: Vector2 = FIELD.get(row.sport, Vector2.ZERO)
	if real == Vector2.ZERO: real = size - Vector2(2, 2)
	var fit := minf(1.0, minf((size.x - 0.6) / real.x, (size.y - 0.6) / real.y))
	# Half a basketball court is what fits on most of these.
	var half_court: bool = row.sport == "basketball" and size.x < 23.0
	if half_court:
		real = Vector2(14, 15)
		if size.x < size.y: fit = minf((size.x - 0.4) / 14.0, (size.y - 0.4) / 15.0)
		else: fit = minf(1.0, minf((size.x - 0.4) / 14.0, (size.y - 0.4) / 15.0))
	var f := real * fit * 0.5
	_flat(s, -f, f, 0.018, field)
	var y := 0.024
	var w := 0.05
	for q in [[Vector2(-f.x, -f.y), Vector2(f.x, -f.y)], [Vector2(-f.x, f.y), Vector2(f.x, f.y)], [Vector2(-f.x, -f.y), Vector2(-f.x, f.y)], [Vector2(f.x, -f.y), Vector2(f.x, f.y)]]:
		_line(s, q[0], q[1], w if row.sport != "soccer" else 0.1, y, white)
	match row.sport:
		"tennis":
			for side in [-1.0, 1.0]:
				_line(s, Vector2(-f.x, side * 4.115 * fit), Vector2(f.x, side * 4.115 * fit), w, y, white)
				_line(s, Vector2(side * 6.4 * fit, -4.115 * fit), Vector2(side * 6.4 * fit, 4.115 * fit), w, y, white)
			_line(s, Vector2(-6.4 * fit, 0), Vector2(6.4 * fit, 0), w, y, white)
			_net(to, f.y * 2 + 1.2, 1.0, 0.0, ware, net)
		"badminton", "pickleball":
			for side in [-1.0, 1.0]:
				_line(s, Vector2(-f.x, side * 2.59 * fit), Vector2(f.x, side * 2.59 * fit), w, y, white)
				_line(s, Vector2(side * 1.98 * fit, -f.y), Vector2(side * 1.98 * fit, f.y), w, y, white)
				_line(s, Vector2(side * 1.98 * fit, 0), Vector2(side * f.x, 0), w, y, white)
			_net(to, f.y * 2, 1.55 if row.sport == "badminton" else 0.9, 0.79 if row.sport == "badminton" else 0.0, ware, net)
		"volleyball":
			for side in [-1.0, 0.0, 1.0]: _line(s, Vector2(side * 3 * fit, -f.y), Vector2(side * 3 * fit, f.y), w, y, white)
			_net(to, f.y * 2 + 1.0, 2.43, 1.43, ware, net)
		"basketball":
			for side in ([1.0] if half_court else [-1.0, 1.0]):
				var x: float = side * f.x
				var ring: float = x - side * 1.575 * fit
				_line(s, Vector2(x, -2.45 * fit), Vector2(x - side * 5.8 * fit, -2.45 * fit), w, y, white)
				_line(s, Vector2(x, 2.45 * fit), Vector2(x - side * 5.8 * fit, 2.45 * fit), w, y, white)
				_line(s, Vector2(x - side * 5.8 * fit, -2.45 * fit), Vector2(x - side * 5.8 * fit, 2.45 * fit), w, y, white)
				var toward: float = PI if side > 0 else 0.0
				_arc(s, Vector2(x - side * 5.8 * fit, 0), 1.8 * fit, toward - PI / 2, toward + PI / 2, w, y, white)
				_arc(s, Vector2(ring, 0), 6.75 * fit, toward - 1.36, toward + 1.36, w, y, white)
				_add(to, Kit.hoop(), ware, Transform3D(Basis(Vector3.UP, -side * PI / 2), Vector3(ring + side * 0.38, 0, 0)))
			if not half_court:
				_line(s, Vector2(0, -f.y), Vector2(0, f.y), w, y, white)
				_arc(s, Vector2.ZERO, 1.8 * fit, 0, TAU, w, y, white)
		"soccer":
			_line(s, Vector2(0, -f.y), Vector2(0, f.y), 0.1, y, white)
			_arc(s, Vector2.ZERO, f.y * 0.27, 0, TAU, 0.1, y, white)
			var big := size.x > 85.0
			for side in [-1.0, 1.0]:
				var box := Vector2(16.5, 20.15) if big else Vector2(6.0, minf(7.5, f.y * 0.7))
				_line(s, Vector2(side * f.x, -box.y), Vector2(side * (f.x - box.x), -box.y), 0.1, y, white)
				_line(s, Vector2(side * f.x, box.y), Vector2(side * (f.x - box.x), box.y), 0.1, y, white)
				_line(s, Vector2(side * (f.x - box.x), -box.y), Vector2(side * (f.x - box.x), box.y), 0.1, y, white)
				_add(to, Kit.goal(7.32, 2.44) if big else Kit.goal(3.0, 2.0), ware, Transform3D(Basis(Vector3.UP, -side * PI / 2), Vector3(side * f.x, 0, 0)))
		"table_tennis":
			var t := Shapes.new()
			var many := maxi(1, floori(size.x / 4.5))
			for k in many:
				var x := (k - (many - 1) * 0.5) * 4.4
				Kit._box(t, Vector3(x, 0.745, 0), Vector3(2.74, 0.03, 1.525), Kit.tone("1f5b8c", 0.4))
				Kit._box(t, Vector3(x, 0.83, 0), Vector3(0.012, 0.15, 1.7), Kit.tone("e8e8e4", 0.7))
				for a in [-1.0, 1.0]: Kit._box(t, Vector3(x + a * 0.9, 0.36, 0), Vector3(0.08, 0.72, 1.1), Kit.tone("4a5054", 0.5))
			_add(to, Kit._done(t), ware)
	_add(to, Kit._done(s), ware, Transform3D(), false, 900.0)
	if look[3] > 0.0 and row.get("inside", true): _fence(to, half, look[3], ware, wire)


func _net(to: Node3D, wide: float, high: float, low: float, ware: Material, net: Material) -> void:
	var turn := Basis(Vector3.UP, PI / 2)
	_add(to, Kit.net_posts(wide, high), ware, Transform3D(turn, Vector3.ZERO))
	_add(to, Kit.pane(wide, high - low - 0.04, low), net, Transform3D(turn, Vector3.ZERO), false, 120.0)


func _fence(to: Node3D, half: Vector2, high: float, ware: Material, wire: Material) -> void:
	var s := Shapes.new()
	var c := Kit.tone("1f5c3c", 0.5)
	for side in [-1.0, 1.0]:
		for along in 2:
			var long: float = half.x * 2 if along == 0 else half.y * 2
			var n := maxi(1, roundi(long / 3.0))
			var turn: Basis = Basis(Vector3.UP, 0.0 if along == 0 else PI / 2)
			var at: Vector3 = Vector3(0, 0, side * half.y) if along == 0 else Vector3(side * half.x, 0, 0)
			for k in n: Kit._pole(s, at + turn * Vector3(-long * 0.5 + long * k / n, 0, 0), high, 0.032, 0.032, c, 6)
			for y in [0.08, high * 0.5, high - 0.03]: Kit._box(s, at + Vector3(0, y, 0), Vector3(long, 0.035, 0.035), c, turn, 0.002)
			_add(to, Kit.pane(long, high - 0.1, 0.06), wire, Transform3D(turn, at), false, 260.0)
	_add(to, Kit._done(s), ware)


func _playground(to: Node3D, row: Dictionary, field: Color, around: Color, dots: Color, ware: Material) -> void:
	var s := Shapes.new()
	var ring := PackedVector2Array()
	var back := to.transform.affine_inverse()
	for p in row.ring:
		var q := back * Vector3(p[0], to.position.y, p[1])
		ring.append(Vector2(q.x, q.z))
	var faces := Geometry2D.triangulate_polygon(ring)
	if faces.is_empty(): return
	var first := 0
	for p in ring: s._corner(Vector3(p.x, 0.02, p.y), Vector3.UP, field, p)
	for t in range(0, faces.size(), 3): s._face(first + faces[t], first + faces[t + 1], first + faces[t + 2])
	# Islands of other colours poured into the rubber.
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(row.id)
	var spots := PackedVector2Array()
	for k in 60:
		var p := Vector2(dice.randf_range(-0.5, 0.5) * row.size[0], dice.randf_range(-0.5, 0.5) * row.size[1])
		var r := dice.randf_range(1.0, 2.8)
		var inside := true
		for q in 8: inside = inside and Geometry2D.is_point_in_polygon(p + Vector2.from_angle(q * TAU / 8) * r, ring)
		for q in spots: inside = inside and q.distance_to(p) > 4.5
		if not inside: continue
		spots.append(p)
		_arc(s, p, r * 0.5, 0, TAU, r, 0.026, around if spots.size() % 2 else dots)
		if spots.size() > 6: break
	_add(to, Kit._done(s), ware, Transform3D(), false, 900.0)
	for k in mini(3, spots.size()):
		_add(to, Kit.play_tower() if k != 1 else Kit.swings(), ware, Transform3D(Basis(Vector3.UP, dice.randf() * TAU), Vector3(spots[k].x, 0, spots[k].y)))
