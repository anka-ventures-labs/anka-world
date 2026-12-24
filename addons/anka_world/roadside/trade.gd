extends RefCounted
## What people sit on, eat at and sell from on a pavement, and what hangs on the walls behind them: makers like those of kit.gd, for ware.gdshader.
## The origin is on the ground, +Z faces the street. Where a part is white, it takes the colour of its copy: see TONES and gather.gd.

const Kit := preload("kit.gd")
const Shapes := preload("../props/shapes.gd")

## Plastic as it is sold: red and blue most of all.
const TONES := ["b3261e", "b3261e", "1f56a3", "1f56a3", "2b7a4b", "d9a32b", "c9472b"]


static func tone(name: String, rough := 0.55) -> Color: return Kit.tone(name, rough)


static func _legs(s: Shapes, wide: float, deep: float, high: float, thick: float, colour: Color, spread := 0.0) -> void:
	for x in [-1.0, 1.0]:
		for z in [-1.0, 1.0]:
			var top := Vector3(x * wide * 0.5, high, z * deep * 0.5)
			s.tube(PackedVector3Array([top + Vector3(x, 0, z) * spread - Vector3(0, high, 0), top]), PackedFloat32Array([thick * 0.85, thick]), 5, colour)


## A plastic stool, low as they are at a street kitchen, or 0.46 m high.
static func stool(style := {}) -> ArrayMesh:
	var p := {"high": 0.29, "wide": 0.27}.merged(style, true)
	var s := Shapes.new()
	var c := tone("ffffff", 0.42)
	_legs(s, p.wide - 0.06, p.wide - 0.06, p.high - 0.02, 0.017, c, 0.03)
	Kit._box(s, Vector3(0, p.high - 0.012, 0), Vector3(p.wide, 0.024, p.wide), c, Basis.IDENTITY, 0.01)
	for x in [-1.0, 1.0]:
		Kit._box(s, Vector3(x * p.wide * 0.47, p.high - 0.05, 0), Vector3(0.012, 0.07, p.wide * 0.86), c)
		Kit._box(s, Vector3(0, p.high - 0.05, x * p.wide * 0.47), Vector3(p.wide * 0.86, 0.07, 0.012), c)
	return Kit._done(s)


## A stacking chair of one piece.
static func chair(style := {}) -> ArrayMesh:
	var p := {"seat": 0.44, "wide": 0.5}.merged(style, true)
	var s := Shapes.new()
	var c := tone("ffffff", 0.45)
	_legs(s, p.wide - 0.08, 0.4, p.seat - 0.01, 0.02, c, 0.03)
	Kit._box(s, Vector3(0, p.seat, 0), Vector3(p.wide - 0.04, 0.025, 0.44), c, Basis(Vector3.RIGHT, -0.06), 0.01)
	# People look along -Z of their own, and so does a chair: its back is at +Z.
	var back := Basis(Vector3.RIGHT, 0.2)
	for k in 5: Kit._box(s, Vector3((k - 2) * 0.085, p.seat + 0.22, 0.25), Vector3(0.05, 0.38, 0.014), c, back, 0.004)
	Kit._box(s, Vector3(0, p.seat + 0.41, 0.29), Vector3(p.wide - 0.08, 0.07, 0.02), c, back, 0.008)
	for x in [-1.0, 1.0]:
		var a := Vector3(x * p.wide * 0.48, p.seat + 0.2, 0.26)
		s.tube(PackedVector3Array([a, a + Vector3(0, 0.01, -0.36), Vector3(a.x, p.seat, -0.17)]), PackedFloat32Array([0.018]), 5, c)
	return Kit._done(s)


static func _bowl(s: Shapes, at: Vector3, wide: float, high: float, colour: Color, what: Color) -> void:
	var up := Transform3D(Basis(Vector3.RIGHT, -PI / 2), at)
	s.turned(up, PackedVector2Array([Vector2(wide * 0.45, 0), Vector2(wide, high), Vector2(wide * 0.93, high), Vector2(wide * 0.8, high * 0.75)]), 9, colour)
	s.turned(up, PackedVector2Array([Vector2(wide * 0.86, high * 0.78), Vector2(0, high * 0.86)]), 9, what)


static func _bottle(s: Shapes, at: Vector3, high: float, wide: float, colour: Color, cap: Color) -> void:
	s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), at), PackedVector2Array([Vector2(wide, 0), Vector2(wide, high * 0.62), Vector2(wide * 0.36, high * 0.82), Vector2(wide * 0.36, high)]), 8, colour)
	s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), at), PackedVector2Array([Vector2(wide * 0.4, high * 0.94), Vector2(wide * 0.4, high), Vector2(0, high)]), 8, cap)


# Dishes, sauces and a box of tissues, as they stand on a table while people eat.
static func _laid(s: Shapes, high: float, wide: float, deep: float, drinks: bool) -> void:
	var white := tone("e9e6dc", 0.35)
	if drinks:
		for a in [Vector2(-0.3, 0.25), Vector2(0.28, -0.22), Vector2(0.05, 0.3)]:
			var at := Vector3(a.x * wide, high, a.y * deep)
			s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), at), PackedVector2Array([Vector2(0.024, 0), Vector2(0.033, 0.11)]), 8, tone("c8d3d2", 0.32))
			s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), at), PackedVector2Array([Vector2(0.03, 0.085), Vector2(0, 0.086)]), 8, tone("3b2114", 0.35))
	else:
		_bowl(s, Vector3(-wide * 0.27, high, deep * 0.24), 0.085, 0.07, white, tone("b98a4e", 0.4))
		_bowl(s, Vector3(wide * 0.25, high, -deep * 0.2), 0.085, 0.07, white, tone("a9723a", 0.4))
		_bowl(s, Vector3(wide * 0.02, high, deep * 0.3), 0.045, 0.03, white, tone("7c2513", 0.4))
		s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(-wide * 0.05, high, -deep * 0.05)), PackedVector2Array([Vector2(0.11, 0.0), Vector2(0.12, 0.012), Vector2(0.0, 0.03)]), 9, tone("4f7d34", 0.7))
		Kit._box(s, Vector3(-wide * 0.2, high + 0.055, deep * 0.21), Vector3(0.24, 0.006, 0.006), tone("8c5d33"), Basis(Vector3.UP, 0.5) * Basis(Vector3.BACK, 0.12), 0.001)
	_bottle(s, Vector3(wide * 0.32, high, deep * 0.28), 0.2, 0.026, tone("8a2a14", 0.32), tone("2e7a3a"))
	_bottle(s, Vector3(wide * 0.37, high, deep * 0.16), 0.17, 0.024, tone("3a1f12", 0.32), tone("c43a22"))
	Kit._box(s, Vector3(-wide * 0.36, high + 0.035, -deep * 0.28), Vector3(0.12, 0.07, 0.1), tone("e4e0d4", 0.6))


## A table with what is on it. 0.45 m high it goes with the low stools, and 0.74 m high with chairs. `drinks`: glasses of coffee, else bowls.
static func table(style := {}) -> ArrayMesh:
	var p := {"high": 0.46, "wide": 0.62, "deep": 0.46, "tone": "ffffff", "top": "", "drinks": false, "round": false}.merged(style, true)
	var s := Shapes.new()
	var c := tone(p.tone, 0.45)
	var top := tone(p.top if p.top else p.tone, 0.4)
	if p.round:
		s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(0, p.high - 0.025, 0)), PackedVector2Array([Vector2(p.wide * 0.5 - 0.01, 0), Vector2(p.wide * 0.5, 0.012), Vector2(p.wide * 0.5 - 0.006, 0.025), Vector2(0, 0.025)]), 18, top)
		Kit._pole(s, Vector3.ZERO, p.high - 0.02, 0.026, 0.026, c, 8)
		for k in 3: Kit._box(s, Basis(Vector3.UP, k * TAU / 3) * Vector3(0, 0.02, 0.13), Vector3(0.05, 0.025, 0.28), c, Basis(Vector3.UP, k * TAU / 3))
	else:
		Kit._box(s, Vector3(0, p.high - 0.012, 0), Vector3(p.wide, 0.024, p.deep), top, Basis.IDENTITY, 0.008)
		_legs(s, p.wide - 0.08, p.deep - 0.08, p.high - 0.02, 0.02, c, 0.02)
	_laid(s, p.high, p.wide, p.deep, p.drinks)
	return Kit._done(s)


## A kitchen on wheels: a box of steel and glass, a pot, bowls, and a sunshade. Whoever cooks stands behind it, at -Z.
static func cart(style := {}) -> ArrayMesh:
	var p := {"long": 1.35, "deep": 0.62, "shade": "", "tone": "a9adae"}.merged(style, true)
	var s := Shapes.new()
	var steel := tone(p.tone, 0.26)
	Kit._box(s, Vector3(0, 0.56, 0), Vector3(p.long, 0.5, p.deep), steel, Basis.IDENTITY, 0.01)
	Kit._box(s, Vector3(0, 0.82, 0), Vector3(p.long + 0.08, 0.03, p.deep + 0.08), steel, Basis.IDENTITY, 0.006)
	# A painted front with a white band: the place's boards say the rest.
	Kit._box(s, Vector3(0, 0.56, p.deep * 0.5 + 0.004), Vector3(p.long * 0.94, 0.42, 0.006), tone("ffffff", 0.5))
	Kit._box(s, Vector3(0, 0.6, p.deep * 0.5 + 0.009), Vector3(p.long * 0.8, 0.14, 0.004), tone("e8e2cf", 0.5))
	for x in [-1.0, 1.0]:
		s.turned(Transform3D(Basis(Vector3.UP, PI / 2), Vector3(x * p.long * 0.36, 0.17, p.deep * 0.42)), PackedVector2Array([Vector2(0.17, -0.02), Vector2(0.17, 0.02), Vector2(0.1, 0.022), Vector2(0, 0.022)]), 12, tone("1b1b1c", 0.8))
		s.turned(Transform3D(Basis(Vector3.UP, -PI / 2), Vector3(x * p.long * 0.36, 0.17, p.deep * 0.42)), PackedVector2Array([Vector2(0.17, -0.02), Vector2(0.1, 0.022), Vector2(0, 0.022)]), 12, tone("1b1b1c", 0.8))
		s.tube(PackedVector3Array([Vector3(x * p.long * 0.45, 0.0, -p.deep * 0.4), Vector3(x * p.long * 0.45, 0.35, -p.deep * 0.4)]), PackedFloat32Array([0.018]), 5, steel)
	# The case: posts, shelves of food, a roof. No pane is drawn, for glass that thin is not seen.
	for x in [-1.0, 1.0]:
		for z in [-1.0, 1.0]: Kit._box(s, Vector3(-p.long * 0.2 + x * p.long * 0.27, 1.08, z * p.deep * 0.4 + 0.02), Vector3(0.022, 0.5, 0.022), steel)
	Kit._box(s, Vector3(-p.long * 0.2, 1.34, 0.02), Vector3(p.long * 0.58, 0.022, p.deep * 0.86), steel)
	Kit._box(s, Vector3(-p.long * 0.2, 1.08, 0.02), Vector3(p.long * 0.54, 0.012, p.deep * 0.8), steel)
	var foods := ["c98c3d", "e6dcb8", "7a8f3c", "a4452b", "d6b15a", "8f5a2e"]
	for level in [0.845, 1.09]:
		for k in 6:
			var at := Vector3(-p.long * 0.42 + (k % 3) * p.long * 0.2, level, -p.deep * 0.16 + (k / 3) * p.deep * 0.38)
			_bowl(s, at, 0.1, 0.05, tone("b9bdbd", 0.28), tone(foods[(k + int(level * 7.0)) % 6], 0.6))
	# The pot, half a man's arm wide, with its lid ajar.
	var up := Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(p.long * 0.3, 0.835, 0))
	s.turned(up, PackedVector2Array([Vector2(0.17, 0), Vector2(0.18, 0.02), Vector2(0.18, 0.3), Vector2(0.19, 0.31), Vector2(0.17, 0.3)]), 14, steel)
	s.turned(up, PackedVector2Array([Vector2(0.17, 0.27), Vector2(0, 0.27)]), 12, tone("6d4322", 0.35))
	# The shade.
	Kit._pole(s, Vector3(p.long * 0.02, 0.8, -p.deep * 0.1), 1.45, 0.018, 0.016, steel, 6)
	var top := Vector3(p.long * 0.02, 2.25, -p.deep * 0.1)
	var cloth := tone(p.shade if p.shade else "ffffff", 0.85)
	var over := Transform3D(Basis(Vector3.RIGHT, -PI / 2), top)
	s.turned(over, PackedVector2Array([Vector2(1.15, -0.32), Vector2(0.6, -0.1), Vector2(0, 0)]), 8, cloth)
	# From below it is seen as well.
	s.turned(over, PackedVector2Array([Vector2(0, -0.01), Vector2(0.6, -0.11), Vector2(1.15, -0.33)]), 8, cloth)
	return Kit._done(s)


## A trestle to lay trays on, sloping to whoever buys. `slots()` says where the trays go.
static func stand(style := {}) -> ArrayMesh:
	var p := {"across": 3, "rows": 2, "low": 0.52, "rise": 0.2, "tone": "7c5a3a"}.merged(style, true)
	var s := Shapes.new()
	for at in slots(p):
		var frame: Transform3D = at
		for k in 4:
			var turn := Basis(Vector3.UP, k * PI / 2)
			var long := 0.6 if k % 2 == 0 else 0.45
			var off := 0.225 if k % 2 == 0 else 0.3
			s.bar(frame * Transform3D(turn, turn * Vector3(0, -0.02, off)), Vector3(long, 0.13, 0.014), tone(p.tone, 0.8), 0.002)
		s.bar(frame * Transform3D(Basis.IDENTITY, Vector3(0, -0.08, 0)), Vector3(0.6, 0.012, 0.45), tone(p.tone, 0.8), 0.001)
	var wide: float = p.across * 0.62
	for x in [-1.0, 1.0]:
		Kit._box(s, Vector3(x * (wide * 0.5 - 0.05), p.low * 0.42, 0.18), Vector3(0.045, p.low * 0.84, 0.045), tone("4f3b28", 0.85))
		Kit._box(s, Vector3(x * (wide * 0.5 - 0.05), (p.low + p.rise) * 0.44, -0.45), Vector3(0.045, (p.low + p.rise) * 0.88, 0.045), tone("4f3b28", 0.85))
	return Kit._done(s)


static func slots(style := {}) -> Array[Transform3D]:
	var p := {"across": 3, "rows": 2, "low": 0.52, "rise": 0.2}.merged(style, true)
	var out: Array[Transform3D] = []
	for j in int(p.rows):
		for i in int(p.across): out.append(Transform3D(Basis(Vector3.RIGHT, 0.24), Vector3((i - (p.across - 1) * 0.5) * 0.62, p.low + j * p.rise, 0.12 - j * 0.46)))
	return out


## Something heaped on a tray of 0.6 by 0.45 m, for goods.gdshader: the picture on it is seen from above.
static func heap() -> ArrayMesh:
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var index := PackedInt32Array()
	var dice := RandomNumberGenerator.new()
	dice.seed = 3
	for j in 6:
		for i in 8:
			var u := Vector2(i / 7.0, j / 5.0)
			var edge := minf(minf(u.x, 1.0 - u.x), minf(u.y, 1.0 - u.y))
			at.append(Vector3((u.x - 0.5) * 0.585, 0.03 + 0.085 * smoothstep(0.0, 0.4, edge) + (dice.randf_range(-0.012, 0.012) if edge > 0.0 else 0.0), (u.y - 0.5) * 0.435))
			uv.append(u)
	for j in 5:
		for i in 7:
			var k := j * 8 + i
			index.append_array([k, k + 1, k + 8, k + 1, k + 9, k + 8])
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in index:
		tool.set_uv(uv[i])
		tool.add_vertex(at[i])
	tool.index()
	tool.generate_normals()
	tool.generate_tangents()
	return tool.commit()


## A stack of plastic crates of bottles.
static func crates(style := {}) -> ArrayMesh:
	var p := {"many": 3}.merged(style, true)
	var s := Shapes.new()
	var c := tone("ffffff", 0.5)
	for k in int(p.many):
		var y := k * 0.27
		var turn := Basis(Vector3.UP, [0.0, 0.05, -0.04][k % 3])
		for a in 4:
			var side := Basis(Vector3.UP, a * PI / 2)
			var long := 0.42 if a % 2 == 0 else 0.3
			var off := 0.15 if a % 2 == 0 else 0.21
			for h in [0.07, 0.215]: Kit._box(s, turn * (side * Vector3(0, y + h, off)), Vector3(long, 0.055 if h > 0.2 else 0.1, 0.014), c, turn * side, 0.003)
			for x in ([-0.5, 0.0] if a % 2 == 0 else [-0.5]): Kit._box(s, turn * (side * Vector3(x * long, y + 0.12, off)), Vector3(0.03, 0.24, 0.016), c, turn * side, 0.003)
		if k == int(p.many) - 1:
			for i in 4:
				for j in 3: s.turned(Transform3D(Basis(Vector3.RIGHT, -PI / 2), turn * Vector3((i - 1.5) * 0.1, y + 0.12, (j - 1) * 0.095)), PackedVector2Array([Vector2(0.032, 0), Vector2(0.03, 0.06), Vector2(0.013, 0.1), Vector2(0.013, 0.145), Vector2(0, 0.146)]), 6, tone("2f4a24" if (i + j) % 5 else "6b3a18", 0.32))
	return Kit._done(s)


## A folding board with two faces of 0.55 by 0.85 m, for menus. `face()` is what is written on it.
static func easel(style := {}) -> ArrayMesh:
	var p := {"tone": "5b3d25"}.merged(style, true)
	var s := Shapes.new()
	for z in [-1.0, 1.0]:
		var tilt := Basis(Vector3.RIGHT, -z * 0.2)
		Kit._box(s, Vector3(0, 0.5, z * 0.1), Vector3(0.6, 0.98, 0.018), tone(p.tone, 0.7), tilt, 0.004)
	return Kit._done(s)


static func face() -> Mesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var frame := Transform3D(Basis(Vector3.RIGHT, -0.2), Vector3(0, 0.52, 0.111))
	for k in [0, 1, 2, 1, 3, 2]:
		var u := Vector2(k % 2, k / 2)
		tool.set_uv(u)
		tool.set_normal(frame.basis.z)
		tool.add_vertex(frame * Vector3((u.x - 0.5) * 0.54, (0.5 - u.y) * 0.84, 0))
	return tool.commit()


# On walls. +Z looks away from the wall, which stands at z = 0.

## A metre of downpipe with its bracket. Copies are stretched to the height of their wall.
static func downpipe(style := {}) -> ArrayMesh:
	var p := {"radius": 0.045}.merged(style, true)
	var s := Shapes.new()
	s.tube(PackedVector3Array([Vector3(0, 0, p.radius + 0.02), Vector3(0, 1, p.radius + 0.02)]), PackedFloat32Array([p.radius]), 7, tone("ffffff", 0.6))
	for y in [0.12, 0.45, 0.8]: Kit._box(s, Vector3(0, y, p.radius * 0.5 + 0.01), Vector3(p.radius * 2.5, 0.006, p.radius * 2.0 + 0.03), tone("ffffff", 0.6), Basis.IDENTITY, 0.001)
	return Kit._done(s)


## Its foot, which throws the water on the pavement.
static func spout(style := {}) -> ArrayMesh:
	var p := {"radius": 0.045}.merged(style, true)
	var s := Shapes.new()
	var z: float = p.radius + 0.02
	s.tube(PackedVector3Array([Vector3(0, 0.36, z), Vector3(0, 0.18, z), Vector3(0, 0.1, z + 0.05), Vector3(0, 0.07, z + 0.14)]), PackedFloat32Array([p.radius * 1.06]), 7, tone("ffffff", 0.6))
	return Kit._done(s)


## A metre of gutter under an eave, stretched along it.
static func gutter(style := {}) -> ArrayMesh:
	var p := {"radius": 0.07}.merged(style, true)
	var s := Shapes.new()
	var c := tone("ffffff", 0.5)
	for k in 5:
		var a := PI * (k + 0.5) / 5.0
		var out := Vector3(0, -sin(a), -cos(a))
		s.bar(Transform3D(Basis(Vector3.RIGHT, a - PI / 2), Vector3(0, 0, p.radius + 0.01) + out * p.radius), Vector3(1.0, 0.006, p.radius * 0.66), c, 0.001)
	return Kit._done(s)


## Meters in their boxes with the pipes that feed them, 1.5 m up. `kind` 0: electricity, 1: gas or water.
static func meters(style := {}) -> ArrayMesh:
	var p := {"many": 2, "high": 1.5}.merged(style, true)
	var s := Shapes.new()
	for k in int(p.many):
		var x: float = (k - (p.many - 1) * 0.5) * 0.24
		Kit._box(s, Vector3(x, p.high, 0.07), Vector3(0.19, 0.28, 0.14), tone("bfc2bd", 0.55), Basis.IDENTITY, 0.02)
		Kit._box(s, Vector3(x, p.high + 0.05, 0.142), Vector3(0.11, 0.08, 0.004), tone("20262a", 0.32))
		Kit._box(s, Vector3(x, p.high - 0.07, 0.142), Vector3(0.09, 0.03, 0.004), tone("c9b23a", 0.6))
		s.tube(PackedVector3Array([Vector3(x, p.high - 0.13, 0.05), Vector3(x, 0.05, 0.03)]), PackedFloat32Array([0.012]), 5, tone("8d9090", 0.5))
	s.tube(PackedVector3Array([Vector3(0, p.high + 0.13, 0.05), Vector3(0.02, p.high + 0.7, 0.025), Vector3(-0.05, p.high + 1.7, 0.025)]), PackedFloat32Array([0.011]), 5, tone("17181a", 0.7))
	return Kit._done(s)


## A step of worn stone, 1 m wide and 1 m high, stretched to its door.
static func step() -> ArrayMesh:
	var s := Shapes.new()
	Kit._box(s, Vector3(0, 0.5, 0.17), Vector3(1.0, 1.0, 0.34), tone("ffffff", 0.88), Basis.IDENTITY, 0.012)
	return Kit._done(s)


## Two leaves of steel bars that close off a yard or a front, one of them a little open.
static func gate(style := {}) -> ArrayMesh:
	var p := {"long": 2.4, "high": 2.1, "open": 0.35}.merged(style, true)
	var s := Shapes.new()
	var c := tone("ffffff", 0.5)
	for side in [-1.0, 1.0]:
		var leaf := Transform3D(Basis(Vector3.UP, side * (p.open if side > 0 else 0.0)), Vector3(side * p.long * 0.5, 0, 0))
		var wide: float = p.long * 0.5 - 0.02
		for y in [0.08, 0.95, p.high - 0.02]: s.bar(leaf * Transform3D(Basis.IDENTITY, Vector3(-side * wide * 0.5, y, 0)), Vector3(wide, 0.035, 0.03), c, 0.003)
		var many := int(wide / 0.105)
		for k in many + 1: s.bar(leaf * Transform3D(Basis.IDENTITY, Vector3(-side * wide * k / many, p.high * 0.52, 0)), Vector3(0.016, p.high * 0.98, 0.016), c, 0.002)
		s.bar(leaf * Transform3D(Basis.IDENTITY, Vector3(-side * wide * 0.5, 0.5, 0.004)), Vector3(wide * 0.96, 0.82, 0.008), c, 0.001)
		Kit._box(s, Vector3(side * (p.long * 0.5 + 0.09), p.high * 0.53, 0), Vector3(0.16, p.high * 1.06, 0.16), tone("c9c3b4", 0.88), Basis.IDENTITY, 0.01)
	return Kit._done(s)


## A climbing plant that has grown up a corner, 1.1 m wide and 3.4 m high. Make it larger, but do not stretch it: leaves are as large as they are.
## `bloom`: the share of leaves in flower.
static func creeper(style := {}) -> ArrayMesh:
	var p := {"leaves": 1500, "bloom": 0.0, "tones": ["3c5a25", "4f7030", "2f4a20"], "flower": "b0326e", "leaf": 0.04, "wide": 1.1, "high": 3.4, "seed": 2}.merged(style, true)
	var dice := RandomNumberGenerator.new()
	dice.seed = p.seed
	var s := Shapes.new()
	# Stems fan out from the foot, and leaves follow them, thickest a little below the top.
	var stems := []
	for k in 6:
		var path := PackedVector3Array([Vector3(dice.randfn(0.0, 0.05) * p.wide, 0, 0.012)])
		var lean := dice.randf_range(-0.55, 0.55)
		for i in 7: path.append(path[-1] + Vector3((lean * 0.1 + dice.randfn(0.0, 0.035)) * p.wide, 0.14 * p.high, 0.0))
		stems.append(path)
		s.tube(path, PackedFloat32Array([0.008, 0.007, 0.006, 0.005, 0.004, 0.004, 0.003, 0.003]), 4, tone("5a4632", 0.9))
	for i in int(p.leaves):
		var path: PackedVector3Array = stems[i % 6]
		var t := pow(dice.randf(), 0.6) * 6.99
		var at := path[int(t)].lerp(path[int(t) + 1], fmod(t, 1.0)) + Vector3(dice.randfn(0.0, 0.11) * p.wide, dice.randfn(0.0, 0.05) * p.high, absf(dice.randfn(0.0, 0.03)) + 0.015)
		if at.y < 0.03: continue
		var turn := Basis(Vector3.BACK, dice.randf() * TAU) * Basis(Vector3.RIGHT, dice.randf_range(-0.9, 0.5))
		var size: float = p.leaf * dice.randf_range(0.6, 1.3)
		var colour := tone(p.flower if dice.randf() < p.bloom else p.tones[dice.randi() % p.tones.size()], 0.6)
		colour = Color(colour.r * dice.randf_range(0.8, 1.2), colour.g * dice.randf_range(0.8, 1.2), colour.b, 0.6)
		s.skin([PackedVector3Array([at + turn * Vector3(0, -size, 0), at + turn * Vector3(size * 0.6, 0, size * 0.18)]), PackedVector3Array([at + turn * Vector3(-size * 0.6, 0, size * 0.18), at + turn * Vector3(0, size, 0)])], colour)
	return Kit._done(s)
