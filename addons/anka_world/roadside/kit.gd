extends RefCounted
## Street furniture out of numbers: every maker takes a style over its defaults and returns one mesh in metres.
## The origin is on the ground, +Z faces the street or the user. COLOR.a is what ware.gdshader reads as roughness.

const Shapes := preload("../props/shapes.gd")
const GLASS := 0.0
const STEEL := 0.25


static func tone(name: String, rough := 0.55) -> Color:
	var c := Color(name)
	c.a = rough
	return c


static func _done(s: Shapes) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	s.add_to(mesh)
	return mesh


static func _pole(s: Shapes, at: Vector3, high: float, foot: float, top: float, colour: Color, sides := 10) -> void:
	s.tube(PackedVector3Array([at, at + Vector3(0, high * 0.5, 0), at + Vector3(0, high, 0)]), PackedFloat32Array([foot, (foot + top) * 0.5, top]), sides, colour)


static func _box(s: Shapes, middle: Vector3, size: Vector3, colour: Color, turn := Basis.IDENTITY, bevel := 0.006) -> void:
	s.bar(Transform3D(turn, middle), size, colour, bevel)


## A lamp post with one or two arms over the road (+Z). `head` is the LED plate, and `lamp_at` below says where its light starts.
const LAMP := {"height": 8.0, "foot": 0.085, "top": 0.045, "arms": 1, "arm": 1.4, "rise": 0.35, "tone": "8f9496", "rough": 0.45, "head": Vector3(0.26, 0.09, 0.62), "base": 0.36, "globe": 0.0}

static func lamp(style := {}) -> ArrayMesh:
	var p := LAMP.merged(style, true)
	var s := Shapes.new()
	var c := tone(p.tone, p.rough)
	_box(s, Vector3(0, 0.02, 0), Vector3(p.base, 0.04, p.base), c)
	_pole(s, Vector3.ZERO, 0.55, p.foot * 1.35, p.foot * 1.3, c, 8)
	_pole(s, Vector3.ZERO, p.height, p.foot, p.top, c, 8)
	if p.globe > 0.0:
		s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(0, p.height, 0)), PackedVector2Array([Vector2(0.03, 0), Vector2(p.globe * 0.8, p.globe * 0.35), Vector2(p.globe, p.globe), Vector2(p.globe * 0.7, p.globe * 1.7), Vector2(0.0, p.globe * 2)]), 10, tone("ffffff", GLASS))
		return _done(s)
	for k in int(p.arms):
		var way := 1.0 if k == 0 else -1.0
		var foot := Vector3(0, p.height - 0.25, 0)
		var tip := Vector3(0, p.height + p.rise, way * p.arm)
		s.tube(PackedVector3Array([foot, foot.lerp(tip, 0.4) + Vector3(0, p.rise * 0.35, 0), tip]), PackedFloat32Array([p.top * 0.9, p.top * 0.7, p.top * 0.6]), 6, c)
		var tilt := Basis(Vector3.RIGHT, -way * 0.12)
		_box(s, tip + Vector3(0, 0, way * p.head.z * 0.4), p.head, tone("4a4d50", 0.5), tilt, 0.02)
		_box(s, tip + Vector3(0, -p.head.y * 0.52, way * p.head.z * 0.45), Vector3(p.head.x * 0.78, 0.012, p.head.z * 0.6), tone("ffffff", GLASS), tilt, 0.002)
	return _done(s)


## Only its arm and head, for a pole that is already there. The style is that of a lamp, and `lamp_at` says where it shines.
static func lamp_arm(style := {}) -> ArrayMesh:
	var p := LAMP.merged(style, true)
	var s := Shapes.new()
	var tip := Vector3(0, p.height + p.rise, p.arm)
	s.tube(PackedVector3Array([Vector3(0, p.height - 0.25, 0.1), Vector3(0, p.height + p.rise * 0.6, p.arm * 0.5), tip]), PackedFloat32Array([0.028]), 6, tone(p.tone, p.rough))
	_box(s, tip + Vector3(0, 0, p.head.z * 0.4), p.head, tone("4a4d50", 0.5), Basis(Vector3.RIGHT, -0.12), 0.02)
	_box(s, tip + Vector3(0, -p.head.y * 0.52, p.head.z * 0.45), Vector3(p.head.x * 0.78, 0.012, p.head.z * 0.6), tone("ffffff", GLASS), Basis(Vector3.RIGHT, -0.12), 0.002)
	return _done(s)


static func lamp_at(style := {}, arm := 0) -> Vector3:
	var p := LAMP.merged(style, true)
	if p.globe > 0.0: return Vector3(0, p.height + p.globe, 0)
	return Vector3(0, p.height + p.rise - 0.1, (1.0 if arm == 0 else -1.0) * (p.arm + p.head.z * 0.4))


## A traffic light: three lamps on the post and three over the lanes on an arm toward -X (over the road from the kerb on the right).
const SIGNAL := {"height": 6.2, "arm": 5.5, "tone": "b9bcbd", "low": 2.6}

static func signal_post(style := {}) -> ArrayMesh:
	var p := SIGNAL.merged(style, true)
	var s := Shapes.new()
	var c := tone(p.tone, 0.4)
	_pole(s, Vector3.ZERO, p.height, 0.11, 0.075, c)
	s.tube(PackedVector3Array([Vector3(0, p.height - 0.2, 0), Vector3(-p.arm * 0.5, p.height + 0.1, 0), Vector3(-p.arm, p.height + 0.15, 0)]), PackedFloat32Array([0.07, 0.055, 0.04]), 8, c)
	for at in signal_lamps(p): _signal_box(s, at)
	return _done(s)


static func signal_lamps(style := {}) -> Array[Vector3]:
	var p := SIGNAL.merged(style, true)
	return [Vector3(0, p.low + 0.45, 0.17), Vector3(-p.arm + 0.2, p.height - 0.35, 0.12)]


static func _signal_box(s: Shapes, at: Vector3) -> void:
	_box(s, at, Vector3(0.36, 1.02, 0.18), tone("16181a", 0.6), Basis.IDENTITY, 0.02)
	for k in 3:
		var hood := at + Vector3(0, 0.32 - 0.32 * k, 0.09)
		s.tube(PackedVector3Array([hood, hood + Vector3(0, 0, 0.16)]), PackedFloat32Array([0.145, 0.15]), 10, tone("16181a", 0.7))


## A post for plates at the kerb.
static func post(high := 2.75, radius := 0.038, banded := false) -> ArrayMesh:
	var s := Shapes.new()
	if banded:
		var n := roundi(high / 0.25)
		for k in n: _pole(s, Vector3(0, high * k / n, 0), high / n, radius, radius, tone("c41f26" if k % 2 else "ecebe6", 0.5), 8)
	else: _pole(s, Vector3.ZERO, high, radius, radius, tone("a9adaf", 0.4), 8)
	return _done(s)


## A waiting shelter: roof on two posts, a bench, a side board. Its glass is `shelter_glass`.
const SHELTER := {"long": 3.6, "deep": 1.5, "high": 2.55, "tone": "e8ebea", "trim": "14785a", "seat": "b9bdbc"}

static func shelter(style := {}) -> ArrayMesh:
	var p := SHELTER.merged(style, true)
	var s := Shapes.new()
	var c := tone("5c6164", 0.45)
	for x in [-1.0, 1.0]:
		_box(s, Vector3(x * (p.long * 0.5 - 0.25), p.high * 0.5, -p.deep * 0.5 + 0.12), Vector3(0.1, p.high, 0.1), c)
		_box(s, Vector3(x * (p.long * 0.5 - 0.25), p.high - 0.08, 0.0), Vector3(0.07, 0.1, p.deep * 0.9), c)
	_box(s, Vector3(0, p.high + 0.03, 0.02), Vector3(p.long, 0.09, p.deep), tone(p.tone, 0.5), Basis(Vector3.RIGHT, 0.05), 0.02)
	_box(s, Vector3(0, p.high + 0.02, p.deep * 0.5 + 0.02), Vector3(p.long, 0.2, 0.03), tone(p.trim, 0.45))
	_box(s, Vector3(0, 0.45, -p.deep * 0.5 + 0.38), Vector3(p.long * 0.62, 0.05, 0.36), tone(p.seat, 0.5), Basis.IDENTITY, 0.012)
	for x in [-1.0, 1.0]: _box(s, Vector3(x * p.long * 0.24, 0.22, -p.deep * 0.5 + 0.38), Vector3(0.06, 0.44, 0.3), c)
	_box(s, Vector3(p.long * 0.5 - 0.07, 1.25, 0.05), Vector3(0.09, 1.9, 1.1), tone("3a3f42", 0.5), Basis.IDENTITY, 0.02)
	_box(s, Vector3(0, p.high - 0.02, 0), Vector3(p.long * 0.6, 0.02, 0.08), tone("ffffff", GLASS))
	return _done(s)


static func bin(style := {}) -> ArrayMesh:
	var p := {"tones": ["2f7d3b", "d08a1e"], "high": 0.98}.merged(style, true)
	var s := Shapes.new()
	for k in p.tones.size():
		var x: float = (k - (p.tones.size() - 1) * 0.5) * 0.46
		_box(s, Vector3(x, p.high * 0.46, 0), Vector3(0.4, p.high * 0.7, 0.36), tone(p.tones[k], 0.55), Basis.IDENTITY, 0.03)
		_box(s, Vector3(x, p.high * 0.86, 0), Vector3(0.43, 0.09, 0.39), tone("3d4144", 0.5), Basis.IDENTITY, 0.03)
		_box(s, Vector3(x, p.high * 0.72, 0.182), Vector3(0.28, 0.1, 0.01), tone("141516", 0.8))
	for x in [-1.0, 1.0]: _box(s, Vector3(x * 0.46, p.high * 0.5, -0.05), Vector3(0.05, p.high, 0.05), tone("585d60", 0.45))
	return _done(s)


## A car charger: a tall cabinet with a screen and two leads. The screen's plate is laid on by the place.
static func charger(style := {}) -> ArrayMesh:
	var p := {"high": 1.95, "wide": 0.62, "deep": 0.5, "tone": "eef0f0", "trim": "1aa784"}.merged(style, true)
	var s := Shapes.new()
	_box(s, Vector3(0, 0.06, 0), Vector3(p.wide + 0.2, 0.12, p.deep + 0.2), tone("8d8c88", 0.85))
	_box(s, Vector3(0, 0.12 + p.high * 0.5, 0), Vector3(p.wide, p.high, p.deep), tone(p.tone, 0.4), Basis.IDENTITY, 0.04)
	_box(s, Vector3(0, p.high * 0.94, p.deep * 0.5), Vector3(p.wide * 0.92, 0.1, 0.02), tone(p.trim, 0.4))
	for x in [-1.0, 1.0]:
		var a := Vector3(x * (p.wide * 0.5 + 0.02), 1.25, 0.1)
		s.tube(PackedVector3Array([a, a + Vector3(x * 0.1, -0.35, 0.05), a + Vector3(x * 0.1, -0.85, 0.05), a + Vector3(x * 0.03, -0.95, 0.12), a + Vector3(x * 0.02, -0.3, 0.16)]), PackedFloat32Array([0.018]), 6, tone("17191a", 0.7))
		_box(s, a + Vector3(x * 0.03, -0.15, 0.17), Vector3(0.07, 0.22, 0.08), tone("26292b", 0.6))
	return _done(s)


## A round iron cover that lies in the road, and a grate at the kerb.
static func manhole(style := {}) -> ArrayMesh:
	var p := {"radius": 0.36, "tone": "4f4a45", "ring": "8b8880"}.merged(style, true)
	var s := Shapes.new()
	var flat := Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3.ZERO)
	s.turned(flat, PackedVector2Array([Vector2(p.radius + 0.09, 0.0), Vector2(p.radius + 0.08, 0.007), Vector2(p.radius, 0.008)]), 20, tone(p.ring, 0.9))
	s.turned(flat, PackedVector2Array([Vector2(p.radius, 0.004), Vector2(p.radius - 0.03, 0.009), Vector2(0.0, 0.009)]), 20, tone(p.tone, 0.42))
	for k in 7:
		var x: float = (k - 3) * p.radius * 0.26
		_box(s, Vector3(x, 0.01, 0), Vector3(0.03, 0.006, 2.0 * sqrt(maxf(pow(p.radius * 0.84, 2) - x * x, 0.0))), tone(p.tone, 0.36), Basis.IDENTITY, 0.001)
	return _done(s)


static func drain(style := {}) -> ArrayMesh:
	var p := {"long": 0.8, "wide": 0.36, "tone": "55504a"}.merged(style, true)
	var s := Shapes.new()
	_box(s, Vector3(0, 0.003, 0), Vector3(p.long, 0.006, p.wide), tone("121212", 0.95), Basis.IDENTITY, 0.001)
	for z in [-1.0, 1.0]: _box(s, Vector3(0, 0.006, z * p.wide * 0.5), Vector3(p.long, 0.012, 0.04), tone(p.tone, 0.45), Basis.IDENTITY, 0.001)
	for k in 11: _box(s, Vector3((k - 5) * p.long / 10.0, 0.006, 0), Vector3(0.028, 0.011, p.wide), tone(p.tone, 0.45), Basis.IDENTITY, 0.001)
	return _done(s)


static func bollard(style := {}) -> ArrayMesh:
	var p := {"high": 0.7, "radius": 0.075, "tone": "9a9c9b"}.merged(style, true)
	var s := Shapes.new()
	_pole(s, Vector3.ZERO, p.high, p.radius, p.radius, tone(p.tone, 0.55), 12)
	s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(0, p.high, 0)), PackedVector2Array([Vector2(p.radius, 0), Vector2(p.radius * 0.7, 0.04), Vector2(0, 0.055)]), 12, tone(p.tone, 0.55))
	return _done(s)


static func planter(style := {}) -> ArrayMesh:
	var p := {"size": Vector3(1.4, 0.55, 0.7), "tone": "c9c5bc"}.merged(style, true)
	var s := Shapes.new()
	for z in [-1.0, 1.0]: _box(s, Vector3(0, p.size.y * 0.5, z * (p.size.z * 0.5 - 0.03)), Vector3(p.size.x, p.size.y, 0.06), tone(p.tone, 0.85))
	for x in [-1.0, 1.0]: _box(s, Vector3(x * (p.size.x * 0.5 - 0.03), p.size.y * 0.5, 0), Vector3(0.06, p.size.y, p.size.z - 0.12), tone(p.tone, 0.85))
	_box(s, Vector3(0, p.size.y - 0.08, 0), Vector3(p.size.x - 0.1, 0.02, p.size.z - 0.1), tone("40321f", 0.95))
	return _done(s)


## The square of earth that a street tree stands in, with its stone edging.
static func pit(style := {}) -> ArrayMesh:
	var p := {"size": 0.95, "tone": "76736b", "earth": "2b2016"}.merged(style, true)
	var s := Shapes.new()
	_box(s, Vector3(0, 0.004, 0), Vector3(p.size, 0.012, p.size), tone(p.earth, 0.97), Basis.IDENTITY, 0.001)
	for k in 4:
		var turn := Basis(Vector3.UP, k * PI / 2)
		_box(s, turn * Vector3(0, 0.02, p.size * 0.5), Vector3(p.size + 0.07, 0.04, 0.07), tone(p.tone, 0.9), turn, 0.006)
	return _done(s)


## A round pot of fired clay with earth in it, 0.42 m high at size 1.
static func tub(style := {}) -> ArrayMesh:
	var p := {"high": 0.42, "radius": 0.25, "tone": "94583d"}.merged(style, true)
	var s := Shapes.new()
	var flat := Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3.ZERO)
	s.turned(flat, PackedVector2Array([Vector2(p.radius * 0.68, 0.0), Vector2(p.radius * 0.95, p.high * 0.86), Vector2(p.radius * 1.06, p.high * 0.87), Vector2(p.radius * 1.06, p.high), Vector2(p.radius * 0.9, p.high), Vector2(p.radius * 0.88, p.high * 0.9)]), 14, tone(p.tone, 0.85))
	s.turned(flat, PackedVector2Array([Vector2(p.radius * 0.9, p.high * 0.9), Vector2(0.0, p.high * 0.92)]), 14, tone("35281b", 0.97))
	return _done(s)


## A guard's booth with windows on all sides.
static func booth(style := {}) -> ArrayMesh:
	var p := {"size": Vector3(1.6, 2.5, 1.6), "tone": "e9e7e0", "roof": "6d3b2c"}.merged(style, true)
	var s := Shapes.new()
	var h: Vector3 = p.size
	_box(s, Vector3(0, 0.55, 0), Vector3(h.x, 1.1, h.z), tone(p.tone, 0.6))
	_box(s, Vector3(0, 1.55, 0), Vector3(h.x - 0.12, 0.95, h.z - 0.12), tone("1c2a30", 0.31))
	for x in [-1.0, 1.0]:
		for z in [-1.0, 1.0]: _box(s, Vector3(x * (h.x * 0.5 - 0.05), 1.6, z * (h.z * 0.5 - 0.05)), Vector3(0.1, 1.05, 0.1), tone(p.tone, 0.6))
	_box(s, Vector3(0, 2.2, 0), Vector3(h.x, 0.26, h.z), tone(p.tone, 0.6))
	_box(s, Vector3(0, h.y, 0), Vector3(h.x + 0.5, 0.12, h.z + 0.5), tone(p.roof, 0.6))
	return _done(s)


## A lift gate whose arm reaches toward -X, closed or up.
static func lift_gate(style := {}) -> ArrayMesh:
	var p := {"arm": 3.4, "up": 0.0}.merged(style, true)
	var s := Shapes.new()
	_box(s, Vector3(0, 0.5, 0), Vector3(0.32, 1.0, 0.3), tone("d97a18", 0.5), Basis.IDENTITY, 0.02)
	var turn := Basis(Vector3.BACK, -p.up)
	var n := 8
	for k in n: _box(s, Vector3(0, 0.88, 0.19) + turn * Vector3(-p.arm * (k + 0.5) / n, 0, 0), Vector3(p.arm / n, 0.1, 0.045), tone("c5222a" if k % 2 else "efeee9", 0.5), turn, 0.002)
	return _done(s)


# One bar of wood, 62 by 7 by 2 cm, without its ends: eight triangles, where a beach has hundreds of loungers.
static func _slat(s: Shapes, at: Transform3D, colour: Color) -> void:
	var c := [Vector2(-0.035, 0.011), Vector2(0.035, 0.011), Vector2(0.035, -0.011), Vector2(-0.035, -0.011)]
	for k in 4:
		var a: Vector2 = c[k]
		var b: Vector2 = c[(k + 1) % 4]
		s.skin([PackedVector3Array([at * Vector3(-0.31, a.y, a.x), at * Vector3(0.31, a.y, a.x)]), PackedVector3Array([at * Vector3(-0.31, b.y, b.x), at * Vector3(0.31, b.y, b.x)])], colour, false, [], -1.0)


## A lounger, its head at -Z.
static func lounger(style := {}) -> ArrayMesh:
	var p := {"tone": "f2f0ea", "frame": "8a6a48", "slats": false}.merged(style, true)
	var s := Shapes.new()
	for x in [-1.0, 1.0]:
		_box(s, Vector3(x * 0.3, 0.26, 0.15), Vector3(0.05, 0.07, 1.85), tone(p.frame, 0.7))
		for z in [-0.6, 0.9]: _box(s, Vector3(x * 0.3, 0.12, z), Vector3(0.05, 0.24, 0.05), tone(p.frame, 0.7))
	var back := Transform3D(Basis(Vector3.RIGHT, 0.65), Vector3(0, 0.53, -0.48))
	if p.slats:
		# Bars of wood across, a finger apart, and two that carry those of the back.
		for i in 14: _slat(s, Transform3D(Basis.IDENTITY, Vector3(0, 0.31, -0.18 + i * 0.094)), tone(p.tone, 0.8).darkened(0.09 * (i * 7 % 3)))
		for i in 8: _slat(s, back * Transform3D(Basis.IDENTITY, Vector3(0, 0, -0.33 + i * 0.094)), tone(p.tone, 0.8).darkened(0.09 * (i * 5 % 3)))
		for x in [-0.24, 0.24]: _box(s, back * Vector3(x, -0.03, 0), Vector3(0.035, 0.035, 0.74), tone(p.frame, 0.7), back.basis, 0.004)
	else:
		_box(s, Vector3(0, 0.33, 0.42), Vector3(0.62, 0.08, 1.3), tone(p.tone, 0.9), Basis.IDENTITY, 0.03)
		_box(s, back.origin, Vector3(0.62, 0.08, 0.72), tone(p.tone, 0.9), back.basis, 0.03)
	return _done(s)


## A parasol of cloth, or a hut of palm leaf: a steep cone laid in tiers on a thick post, ragged at the hem of each.
static func parasol(style := {}) -> ArrayMesh:
	var p := {"radius": 1.35, "high": 2.35, "drop": 0.5, "tone": "f4f1e8", "thatch": false}.merged(style, true)
	if p.thatch: return _hut({"radius": 1.5, "high": 3.5, "drop": 1.5, "tone": "86664e", "post": 0.1, "tiers": 4}.merged(style, true))
	var s := Shapes.new()
	_pole(s, Vector3.ZERO, p.high, 0.025, 0.022, tone("e4e2dc", 0.6), 8)
	var c := tone(p.tone, 0.95)
	var rows := []
	for r in [[0.0, 0.0], [0.5, 0.42], [1.0, 1.0], [0.985, 1.22]]:
		var ring := PackedVector3Array()
		for k in 9: ring.append(Vector3(cos(TAU * k / 8) * p.radius * r[0], p.high + 0.08 - p.drop * r[1], sin(TAU * k / 8) * p.radius * r[0]))
		rows.append(ring)
	s.skin(rows, c, true, [], -1.0)
	var under := []
	for row: PackedVector3Array in rows:
		var ring := PackedVector3Array()
		for v in row: ring.append(v - Vector3(0, 0.012, 0))
		under.append(ring)
	s.skin(under, c.darkened(0.25), true, [], 1.0)
	return _done(s)


# `high` is the tip, `drop` from there to the hem.
static func _hut(p: Dictionary) -> ArrayMesh:
	var s := Shapes.new()
	_pole(s, Vector3.ZERO, p.high - 0.06, p.post, p.post * 0.9, tone("7a5c3d", 0.8), 9)
	var c := tone(p.tone, 0.97)
	var dice := RandomNumberGenerator.new()
	dice.seed = 4
	const SIDES := 72
	var tiers := int(p.tiers)
	for t in tiers:
		# Each tier hangs over the next one below it, which begins a little under its hem.
		var top := maxf(float(t) / tiers - 0.07, 0.0)
		var hem := float(t + 1) / tiers
		var rows: Array[PackedVector3Array] = [PackedVector3Array(), PackedVector3Array()]
		var tints: Array[PackedColorArray] = [PackedColorArray(), PackedColorArray()]
		for k in SIDES + 1:
			var a := TAU * k / SIDES
			var way := Vector3(cos(a), 0, sin(a))
			# The last is the first again.
			# Every second one hangs lower: the hem frays.
			var long := 0.0 if k == SIDES else dice.randf_range(0.02, 0.085) if k % 2 else dice.randf_range(-0.035, 0.01)
			var shade := 0.0 if k == SIDES else dice.randf()
			if k == SIDES:
				rows[0].append(rows[0][0])
				rows[1].append(rows[1][0])
				tints[0].append(tints[0][0])
				tints[1].append(tints[1][0])
				continue
			rows[0].append(way * (p.radius * top + 0.02) + Vector3.UP * (p.high - p.drop * top - 0.02 * t))
			rows[1].append(way * p.radius * (hem + long * 0.6) + Vector3.UP * (p.high - p.drop * (hem + long)))
			# Bundles are lighter and darker, and dark where the tier above covers them.
			tints[0].append(c.darkened(0.42 if t else 0.12))
			tints[1].append(c.darkened(0.30 * shade).lightened(0.10 * (1.0 - shade)))
		s.skin(rows, c, true, tints, 1.0)
	# From below: rafters in the dark.
	var under := []
	for r in [[0.03, 0.03], [0.97, 1.0]]:
		var ring := PackedVector3Array()
		for k in 13: ring.append(Vector3(cos(TAU * k / 12) * p.radius * r[0], p.high - 0.05 - p.drop * r[1], sin(TAU * k / 12) * p.radius * r[0]))
		under.append(ring)
	s.skin(under, c.darkened(0.55), true, [], -1.0)
	return _done(s)


## One bay of a railing along X.
static func railing(style := {}) -> ArrayMesh:
	var p := {"long": 2.0, "high": 1.05, "tone": "c8cbcb", "bars": 0.12, "rails": 0}.merged(style, true)
	var s := Shapes.new()
	var c := tone(p.tone, 0.4)
	_box(s, Vector3(-p.long * 0.5, p.high * 0.5, 0), Vector3(0.06, p.high, 0.06), c)
	_box(s, Vector3(0, p.high, 0), Vector3(p.long, 0.05, 0.06), c)
	_box(s, Vector3(0, 0.14, 0), Vector3(p.long, 0.035, 0.03), c, Basis.IDENTITY, 0.002)
	if p.rails: for k in int(p.rails): _box(s, Vector3(0, lerpf(0.14, p.high, (k + 1.0) / (p.rails + 1)), 0), Vector3(p.long, 0.025, 0.025), c, Basis.IDENTITY, 0.002)
	else: for k in range(1, int(p.long / p.bars)): _box(s, Vector3(-p.long * 0.5 + k * p.bars, p.high * 0.57, 0), Vector3(0.016, p.high * 0.86, 0.016), c, Basis.IDENTITY, 0.001)
	return _done(s)


## Posts and rails of a court fence, one bay along X. The mesh between them is `pane`.
static func fence(style := {}) -> ArrayMesh:
	var p := {"long": 3.0, "high": 4.0, "tone": "1f5c3c", "pillar": 0.0, "pillar_tone": "e8e9e5"}.merged(style, true)
	var s := Shapes.new()
	var c := tone(p.tone, 0.5)
	# A masonry pillar instead of a post, a little higher than the mesh.
	if p.pillar > 0.0: _box(s, Vector3(-p.long * 0.5, p.high * 0.53, 0), Vector3(p.pillar, p.high * 1.06, p.pillar), tone(p.pillar_tone, 0.7), Basis.IDENTITY, 0.0)
	else: _pole(s, Vector3(-p.long * 0.5, 0, 0), p.high, 0.035, 0.035, c, 6)
	for y in [0.08, p.high * 0.5, p.high - 0.03]: _box(s, Vector3(0, y, 0), Vector3(p.long, 0.035, 0.035), c, Basis.IDENTITY, 0.002)
	return _done(s)


## An upright pane whose layout runs in metres, for mesh_fence.gdshader or a plate.
static func pane(wide: float, high: float, low := 0.0, unit := false) -> ArrayMesh:
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	var w := wide * 0.5
	data[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-w, low + high, 0), Vector3(w, low + high, 0), Vector3(w, low, 0), Vector3(-w, low, 0)])
	data[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	data[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]) if unit else PackedVector2Array([Vector2(0, high), Vector2(wide, high), Vector2(wide, 0), Vector2(0, 0)])
	data[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	return mesh


## A basketball stand, its board facing +Z. The ring hangs at 3.05 m.
static func hoop() -> ArrayMesh:
	var s := Shapes.new()
	var c := tone("2b4d86", 0.45)
	_box(s, Vector3(0, 0.15, -1.6), Vector3(0.9, 0.3, 1.2), tone("2d3134", 0.6))
	s.tube(PackedVector3Array([Vector3(0, 0.2, -1.5), Vector3(0, 2.5, -1.35), Vector3(0, 3.2, -0.5), Vector3(0, 3.35, -0.05)]), PackedFloat32Array([0.09, 0.08, 0.06, 0.05]), 8, c)
	_box(s, Vector3(0, 3.43, 0), Vector3(1.8, 1.05, 0.04), tone("f0f1ef", 0.35))
	_box(s, Vector3(0, 3.28, 0.022), Vector3(0.6, 0.46, 0.006), tone("c5222a", 0.5))
	_box(s, Vector3(0, 3.28, 0.026), Vector3(0.52, 0.38, 0.006), tone("f0f1ef", 0.4))
	var ring := PackedVector3Array()
	for k in 17: ring.append(Vector3(cos(TAU * k / 16) * 0.23, 3.05, 0.38 + sin(TAU * k / 16) * 0.23))
	s.tube(ring, PackedFloat32Array([0.01]), 5, tone("d9541e", 0.5))
	return _done(s)


## A football goal, its mouth facing +Z.
static func goal(wide := 3.0, high := 2.0) -> ArrayMesh:
	var s := Shapes.new()
	var c := tone("f1f1ee", 0.45)
	for x in [-1.0, 1.0]:
		_box(s, Vector3(x * wide * 0.5, high * 0.5, 0), Vector3(0.08, high, 0.08), c)
		s.tube(PackedVector3Array([Vector3(x * wide * 0.5, high, 0), Vector3(x * wide * 0.5, 0.05, -1.0)]), PackedFloat32Array([0.025]), 5, c)
	_box(s, Vector3(0, high, 0), Vector3(wide + 0.08, 0.08, 0.08), c)
	_box(s, Vector3(0, 0.04, -1.0), Vector3(wide, 0.05, 0.05), c)
	return _done(s)


## Two posts of a net across a court.
static func net_posts(wide: float, high: float) -> ArrayMesh:
	var s := Shapes.new()
	for x in [-1.0, 1.0]: _pole(s, Vector3(x * wide * 0.5, 0, 0), high, 0.04, 0.04, tone("23303a", 0.5), 8)
	_box(s, Vector3(0, high - 0.03, 0), Vector3(wide, 0.06, 0.02), tone("f1f1ee", 0.8), Basis.IDENTITY, 0.002)
	return _done(s)


## A climbing tower with a slide and a roof, and a pair of swings: what stands on a playground.
static func play_tower() -> ArrayMesh:
	var s := Shapes.new()
	for x in [-0.6, 0.6]:
		for z in [-0.6, 0.6]: _pole(s, Vector3(x, 0, z), 2.9, 0.05, 0.05, tone("2f6fb3", 0.45), 8)
	_box(s, Vector3(0, 1.3, 0), Vector3(1.25, 0.08, 1.25), tone("d99a1c", 0.6))
	for x in [-1.0, 1.0]: _box(s, Vector3(x * 0.32, 2.98, 0), Vector3(0.85, 0.05, 1.5), tone("c23a2c", 0.5), Basis(Vector3.BACK, -x * 0.6))
	for z in [-0.6]: _box(s, Vector3(0, 1.72, z), Vector3(1.2, 0.7, 0.04), tone("3a9a4c", 0.5))
	var path := []
	for k in 9:
		var t := k / 8.0
		var y := lerpf(1.36, 0.28, smoothstep(0.0, 0.95, t))
		var row := PackedVector3Array()
		for q in [Vector2(-0.26, 0.22), Vector2(-0.2, 0.02), Vector2(0, 0), Vector2(0.2, 0.02), Vector2(0.26, 0.22)]: row.append(Vector3(q.x, y + q.y, 0.62 + t * 2.3))
		path.append(row)
	s.skin(path, tone("e2b01f", 0.35))
	s.skin(path, tone("e2b01f", 0.35), false, [], -1.0)
	for k in 5: _box(s, Vector3(-0.95 + 0.07 * k, 0.24 + 0.26 * k, 0), Vector3(0.05, 0.05, 0.9), tone("d99a1c", 0.5))
	return _done(s)


static func swings() -> ArrayMesh:
	var s := Shapes.new()
	for x in [-1.0, 1.0]:
		for z in [-1.0, 1.0]: s.tube(PackedVector3Array([Vector3(x * 1.7, 0, z * 0.8), Vector3(x * 1.55, 2.3, 0)]), PackedFloat32Array([0.04]), 8, tone("c23a2c", 0.45))
	_box(s, Vector3(0, 2.32, 0), Vector3(3.2, 0.08, 0.08), tone("2f6fb3", 0.45))
	for x in [-0.7, 0.7]:
		for k in [-0.2, 0.2]: s.tube(PackedVector3Array([Vector3(x + k, 2.3, 0), Vector3(x + k, 0.5, 0)]), PackedFloat32Array([0.008]), 4, tone("707577", 0.4))
		_box(s, Vector3(x, 0.48, 0), Vector3(0.46, 0.035, 0.18), tone("1d1f21", 0.8))
	return _done(s)


## A concrete pole that carries cables, square and narrower at the top, with its cross arm.
static func cable_pole(style := {}) -> ArrayMesh:
	var p := {"high": 8.5, "foot": 0.3, "top": 0.19, "tone": "a5a199"}.merged(style, true)
	var s := Shapes.new()
	s.tube(PackedVector3Array([Vector3.ZERO, Vector3(0, p.high, 0)]), PackedFloat32Array([p.foot * 0.7, p.top * 0.7]), 4, tone(p.tone, 0.9))
	for y in [p.high - 0.3, p.high - 1.4]: _box(s, Vector3(0, y, 0), Vector3(1.3, 0.07, 0.07), tone("6b6e6f", 0.6))
	for x in [-0.55, 0.0, 0.55]: _pole(s, Vector3(x, p.high - 0.27, 0), 0.16, 0.035, 0.03, tone("8f4a32", 0.35), 6)
	_box(s, Vector3(0.22, 3.4, 0), Vector3(0.35, 0.55, 0.22), tone("7f8486", 0.5))
	return _done(s)


## Cables from pole to pole that sag, as one mesh of thin strips. `spans` are pairs of points.
static func cables(spans: Array, sag := 0.02, thick := 0.022) -> ArrayMesh:
	var s := Shapes.new()
	for span in spans:
		var line := PackedVector3Array()
		var far: float = span[0].distance_to(span[1])
		for k in 7:
			var t := k / 6.0
			line.append(span[0].lerp(span[1], t) - Vector3(0, 4.0 * t * (1.0 - t) * sag * far, 0))
		s.tube(line, PackedFloat32Array([thick]), 3, tone("1a1b1c", 0.7))
	return _done(s)


## A flat roof on two rows of posts, open on all sides: bus depots, markets, petrol stations. It is `long` along X and `high` to its underside.
const OPEN_ROOF := {"long": 24.0, "deep": 12.0, "high": 5.0, "thick": 0.42, "every": 8.0, "in": 0.22, "post": 0.32, "tone": "4b4f54", "top": "8d9194", "lamps": true}

static func open_roof(style := {}) -> ArrayMesh:
	var p := OPEN_ROOF.merged(style, true)
	var s := Shapes.new()
	var c := tone(p.tone, 0.5)
	_box(s, Vector3(0, p.high + p.thick * 0.5, 0), Vector3(p.long, p.thick, p.deep), c, Basis.IDENTITY, 0.02)
	_box(s, Vector3(0, p.high + p.thick + 0.03, 0), Vector3(p.long + 0.24, 0.06, p.deep + 0.24), tone(p.top, 0.45))
	for at in open_roof_posts(p):
		_box(s, Vector3(at.x, p.high * 0.5, at.y), Vector3(p.post, p.high, p.post), c, Basis.IDENTITY, 0.0)
		_box(s, Vector3(at.x, p.high - 0.18, at.y), Vector3(p.post * 1.3, 0.36, p.post * 2.6), c, Basis.IDENTITY, 0.0)
	var bays := maxi(1, roundi(p.long / p.every))
	for i in bays + 1:
		_box(s, Vector3((i / float(bays) - 0.5) * (p.long - 0.6), p.high - 0.13, 0), Vector3(0.2, 0.26, p.deep - 0.4), c, Basis.IDENTITY, 0.0)
	if p.lamps:
		for i in bays: _box(s, Vector3(((i + 0.5) / bays - 0.5) * (p.long - 0.6), p.high - 0.03, 0), Vector3(1.2, 0.05, 0.16), tone("ffffff", GLASS), Basis.IDENTITY, 0.0)
	return _done(s)


## Where the posts of open_roof() stand, x and z, for whoever makes them solid.
static func open_roof_posts(style := {}) -> PackedVector2Array:
	var p := OPEN_ROOF.merged(style, true)
	var out := PackedVector2Array()
	var bays := maxi(1, roundi(p.long / p.every))
	for i in bays + 1:
		for z in [-1.0, 1.0]: out.append(Vector2((i / float(bays) - 0.5) * (p.long - 0.6), z * p.deep * (0.5 - p["in"])))
	return out


## A tower crane: `high` to its jib, which reaches along +X. Lattice in square tubes, coarse, since it is seen from a street away.
const CRANE := {"high": 60.0, "jib": 50.0, "tail": 14.0, "wide": 1.9, "bay": 3.8, "tone": "d9a21b", "hook": 0.62, "drop": 0.35}

static func crane(style := {}) -> ArrayMesh:
	var p := CRANE.merged(style, true)
	var s := Shapes.new()
	var c := tone(p.tone, 0.55)
	var w: float = p.wide * 0.5
	var bar := func(a: Vector3, b: Vector3, thick: float) -> void: s.tube(PackedVector3Array([a, b]), PackedFloat32Array([thick, thick]), 4, c)
	_box(s, Vector3(0, 0.6, 0), Vector3(5.0, 1.2, 5.0), tone("a9a59c", 0.85))
	for x in [-w, w]:
		for z in [-w, w]: bar.call(Vector3(x, 1.0, z), Vector3(x, p.high, z), 0.11)
	var many := int(p.high / p.bay)
	for i in many:
		var y0: float = 1.2 + i * p.bay
		var y1: float = minf(y0 + p.bay, p.high)
		var turn := 1.0 if i % 2 else -1.0
		for side in 4:
			var b := Basis(Vector3.UP, side * PI / 2)
			bar.call(b * Vector3(-w * turn, y0, w), b * Vector3(w * turn, y1, w), 0.055)
	var top := Vector3(0, p.high + 6.5, 0)
	for z in [-0.6, 0.6]:
		bar.call(Vector3(-p.tail, p.high + 0.4, z), Vector3(p.jib, p.high + 0.4, z), 0.1)
		bar.call(Vector3(0, p.high, z), top, 0.09)
	bar.call(Vector3(0, p.high + 1.7, 0), Vector3(p.jib - 1.0, p.high + 1.4, 0), 0.08)
	var pieces := int(p.jib / 2.4)
	for i in pieces:
		var x: float = i * p.jib / pieces
		var z := 0.6 if i % 2 else -0.6
		bar.call(Vector3(x, p.high + 0.4, z), Vector3(x + p.jib / pieces * 0.5, p.high + 1.6, 0), 0.04)
		bar.call(Vector3(x + p.jib / pieces * 0.5, p.high + 1.6, 0), Vector3(x + p.jib / pieces, p.high + 0.4, -z), 0.04)
	bar.call(top, Vector3(p.jib * 0.68, p.high + 1.6, 0), 0.03)
	bar.call(top, Vector3(-p.tail + 1.0, p.high + 0.5, 0), 0.04)
	_box(s, Vector3(-p.tail + 1.8, p.high - 0.9, 0), Vector3(3.0, 2.4, 1.3), tone("8f8b84", 0.85))
	_box(s, Vector3(1.3, p.high - 0.7, 1.4), Vector3(1.6, 1.9, 1.2), tone("e6e6e2", 0.4))
	_box(s, Vector3(1.75, p.high - 0.5, 1.4), Vector3(0.75, 1.0, 1.24), tone("1c2a30", 0.31))
	var hook: float = p.jib * p.hook
	bar.call(Vector3(hook, p.high + 0.3, 0), Vector3(hook, p.high * (1.0 - p.drop), 0), 0.025)
	_box(s, Vector3(hook, p.high * (1.0 - p.drop), 0), Vector3(0.5, 0.8, 0.35), tone("2b2d2f", 0.5))
	return _done(s)


## One panel of the hoarding round a building site, `long` along X, with its posts behind it.
static func hoarding(style := {}) -> ArrayMesh:
	var p := {"long": 6.0, "high": 2.4, "tone": "1f7a53", "band": "e9eae6"}.merged(style, true)
	var s := Shapes.new()
	_box(s, Vector3(0, p.high * 0.5 + 0.05, 0), Vector3(p.long, p.high - 0.1, 0.05), tone(p.tone, 0.45), Basis.IDENTITY, 0.0)
	_box(s, Vector3(0, p.high * 0.72, 0.03), Vector3(p.long, p.high * 0.22, 0.012), tone(p.band, 0.45), Basis.IDENTITY, 0.0)
	for i in int(p.long / 0.5): _box(s, Vector3(-p.long * 0.5 + 0.25 + i * 0.5, p.high * 0.3, 0.032), Vector3(0.05, p.high * 0.56, 0.016), tone(p.tone, 0.5), Basis.IDENTITY, 0.0)
	for x in [-0.5, 0.0]: _box(s, Vector3(p.long * x + 0.05, p.high * 0.5, -0.09), Vector3(0.07, p.high, 0.09), tone("7d8184", 0.45), Basis.IDENTITY, 0.0)
	return _done(s)


## Site cabins: steel boxes of six metres, `storeys` on each other.
static func cabin(style := {}) -> ArrayMesh:
	var p := {"storeys": 2, "size": Vector3(6.06, 2.6, 2.44), "tone": "dfe3e2", "trim": "2f6da8"}.merged(style, true)
	var s := Shapes.new()
	var z: Vector3 = p.size
	for k in int(p.storeys):
		var y: float = k * z.y
		_box(s, Vector3(0, y + z.y * 0.5, 0), Vector3(z.x, z.y - 0.06, z.z), tone(p.tone, 0.5), Basis.IDENTITY, 0.02)
		for h in [0.09, z.y - 0.09]: _box(s, Vector3(0, y + h, 0), Vector3(z.x + 0.05, 0.16, z.z + 0.05), tone(p.trim, 0.45), Basis.IDENTITY, 0.0)
		for x in [-1.6, 0.4]: _box(s, Vector3(x, y + 1.45, z.z * 0.5 + 0.01), Vector3(1.15, 0.95, 0.03), tone("223038", 0.31), Basis.IDENTITY, 0.0)
		_box(s, Vector3(2.1, y + 1.12, z.z * 0.5 + 0.01), Vector3(0.85, 2.0, 0.03), tone("8f979b", 0.45), Basis.IDENTITY, 0.0)
		if k: _box(s, Vector3(0, y + 0.05, z.z * 0.5 + 0.5), Vector3(z.x, 0.08, 1.0), tone("6a6e70", 0.45), Basis.IDENTITY, 0.0)
	return _done(s)
