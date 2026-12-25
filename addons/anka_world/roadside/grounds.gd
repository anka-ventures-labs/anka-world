extends Node3D
## Schools, hospitals, temples and the like, each on a ground of its own with a wall or a fence, gates and a paved court, out of what tools/grounds has planned.
##
##   var grounds := Grounds.new()
##   if grounds.open("res://data/finish"):                     # grounds.json and grounds.bin
##       add_child(grounds)
##       grounds.build(looks, ware, paving, fonts)             # `looks`: styles of an edge by name, as in finish/packs. `paving`: paving/paving.gd, opened
##       grounds.furnish(footing)                              # nobody walks or drives through the edge
##
## The bays between the piers are laid by whoever lays things: bay() and pier() are what they look like.

const Kit := preload("kit.gd")
const Shapes := preload("../props/shapes.gd")
## A low wall with bars, or a whole one with `base` as high as `high`.
const LOOK := {"high": 2.1, "base": 0.55, "thick": 0.2, "tone": "e9e7e2", "bars": 0.13, "bar": "4a4f55", "pier": 0.42, "pier_high": 2.3, "cap": "dedbd4",
	"gate": {"leaf": "bars", "open": 0.68, "high": 1.9, "tone": "4a4f55", "pier_high": 3.0, "deep": 0.8, "arch": 0.0}, "panel": {"high": 3.2, "deep": 2.6, "tone": "f1f0ec", "ink": "b3161b", "font": "be-vietnam-pro"}}
var book := {}
var _bytes := PackedByteArray()
var _together := []


static func look(said: Dictionary) -> Dictionary:
	var out := LOOK.merged(said, true)
	for key in ["gate", "panel"]: out[key] = LOOK[key].merged(said.get(key, {}), true)
	return out


## One bay of `long` metres along X between two piers, the same seen from both sides.
static func bay(said := {}, long := 3.0) -> ArrayMesh:
	var p := look(said)
	var s := Shapes.new()
	if p.base > 0.0:
		Kit._box(s, Vector3(0, p.base * 0.5 - 0.1, 0), Vector3(long, p.base + 0.2, p.thick), Kit.tone(p.tone, 0.88), Basis.IDENTITY, 0.0)
		Kit._box(s, Vector3(0, p.base + 0.03, 0), Vector3(long, 0.06, p.thick + 0.06), Kit.tone(p.cap, 0.85), Basis.IDENTITY, 0.0)
	if p.high > p.base + 0.2:
		var c := Kit.tone(p.bar, 0.5)
		for y in [p.base + 0.18, p.high - 0.12]: Kit._box(s, Vector3(0, y, 0), Vector3(long, 0.04, 0.03), c, Basis.IDENTITY, 0.0)
		var many := roundi(long / p.bars)
		for k in many: Kit._box(s, Vector3(long * ((k + 0.5) / many - 0.5), (p.base + 0.06 + p.high) * 0.5, 0), Vector3(0.018, p.high - p.base - 0.06, 0.018), c, Basis.IDENTITY, 0.0)
	return Kit._done(s)


static func pier(said := {}) -> ArrayMesh:
	var p := look(said)
	var s := Shapes.new()
	Kit._box(s, Vector3(0, p.pier_high * 0.5 - 0.1, 0), Vector3(p.pier, p.pier_high + 0.2, p.pier), Kit.tone(p.tone, 0.88), Basis.IDENTITY, 0.012)
	Kit._box(s, Vector3(0, p.pier_high + 0.03, 0), Vector3(p.pier + 0.1, 0.07, p.pier + 0.1), Kit.tone(p.cap, 0.85), Basis.IDENTITY, 0.01)
	return Kit._done(s)


## A gate with its piers, +Z towards the street, `row` as grounds.json has it. Leaves of bars stand open inwards, a sliding one leaves the share `open` free.
static func gate(said: Dictionary, row: Dictionary) -> ArrayMesh:
	var p := look(said)
	var g: Dictionary = p.gate
	var s := Shapes.new()
	var half: float = row.wide * 0.5
	var stone := Kit.tone(p.tone, 0.88)
	var high: float = g.pier_high if row.main else p.pier_high + 0.2
	for side in [-1.0, 1.0]:
		Kit._box(s, Vector3(side * (half + row.post * 0.5), high * 0.5 - 0.1, 0), Vector3(row.post, high + 0.2, g.deep if row.main else row.post), stone, Basis.IDENTITY, 0.015)
		Kit._box(s, Vector3(side * (half + row.post * 0.5), high + 0.04, 0), Vector3(row.post + 0.12, 0.08, (g.deep if row.main else row.post) + 0.12), Kit.tone(p.cap, 0.85), Basis.IDENTITY, 0.01)
	# A small gate has two leaves, whatever the large one does.
	if g.leaf == "lattice" and row.wide >= 3.0: _lattice(s, -half, _slid(p, row) - 0.33, g.high, Kit.tone(g.tone, 0.24))
	elif g.leaf != "none":
		# Inwards, away from the street.
		for side in [-1.0, 1.0]:
			var leaf := Transform3D(Basis(Vector3.UP, side * -1.35), Vector3(side * half, 0, 0))
			var wide := half - 0.03
			for y in [0.12, g.high * 0.45, g.high]: s.bar(leaf * Transform3D(Basis.IDENTITY, Vector3(-side * wide * 0.5, y, 0)), Vector3(wide, 0.05, 0.04), Kit.tone(g.tone, 0.5), 0.0)
			var many := maxi(2, int(wide / 0.13))
			for k in many + 1: s.bar(leaf * Transform3D(Basis.IDENTITY, Vector3(-side * wide * k / many, g.high * 0.54, 0)), Vector3(0.02, g.high * 0.94, 0.02), Kit.tone(g.tone, 0.5), 0.0)
	if g.arch > 0.0 and row.main:
		Kit._box(s, Vector3(0, high + 0.08 + g.arch * 0.5, 0), Vector3(row.wide + row.post * 2.0 + 0.5, g.arch, g.deep * 0.8), Kit.tone(p.panel.tone, 0.85), Basis.IDENTITY, 0.02)
	if row.has("panel"):
		var n: Dictionary = p.panel
		var x: float = row.panel.side * (half + row.post + row.panel.long * 0.5)
		var long: float = row.panel.long
		Kit._box(s, Vector3(x, n.high * 0.5 - 0.1, 0), Vector3(long, n.high + 0.2, 0.3), Kit.tone(n.tone, 0.86), Basis.IDENTITY, 0.015)
		if n.deep > 0.0:
			# The guard's room behind it, with a window and a door towards the gate.
			var into: float = -0.15 - n.deep * 0.5
			var near: float = x - row.panel.side * long * 0.5
			Kit._box(s, Vector3(x, (n.high - 0.25) * 0.5, into), Vector3(long - 0.1, n.high - 0.25, n.deep), Kit.tone(n.tone, 0.86), Basis.IDENTITY, 0.0)
			Kit._box(s, Vector3(x, n.high - 0.12, into - 0.1), Vector3(long + 0.35, 0.16, n.deep + 0.5), Kit.tone(p.cap, 0.85), Basis.IDENTITY, 0.01)
			Kit._box(s, Vector3(near + row.panel.side * 0.05, 1.55, into + n.deep * 0.18), Vector3(0.04, 1.0, 1.1), Kit.tone("1c2a30", 0.31), Basis.IDENTITY, 0.0)
			Kit._box(s, Vector3(near + row.panel.side * 0.05, 1.05, into - n.deep * 0.3), Vector3(0.04, 2.1, 0.85), Kit.tone("8d9296", 0.5), Basis.IDENTITY, 0.0)
	return Kit._done(s)


## A way in: a frame that stands out from the wall, with doors of glass in it. Its back is at the origin, +Z leads out.
static func porch(said := {}) -> ArrayMesh:
	var p := {"wide": 4.4, "high": 3.3, "deep": 1.3, "tone": "9b8a82", "door": "1c2a30", "step": 0.12}.merged(said, true)
	var s := Shapes.new()
	var c := Kit.tone(p.tone, 0.85)
	for side in [-1.0, 1.0]: Kit._box(s, Vector3(side * (p.wide * 0.5 - 0.2), p.high * 0.5, p.deep * 0.5), Vector3(0.4, p.high, p.deep), c, Basis.IDENTITY, 0.012)
	Kit._box(s, Vector3(0, p.high - 0.2, p.deep * 0.5), Vector3(p.wide, 0.45, p.deep + 0.1), c, Basis.IDENTITY, 0.012)
	Kit._box(s, Vector3(0, p.step * 0.5, p.deep * 0.75), Vector3(p.wide + 0.8, p.step, p.deep * 1.5 + 0.5), Kit.tone("a8a49b", 0.88), Basis.IDENTITY, 0.012)
	Kit._box(s, Vector3(0, (p.high - 0.4) * 0.5, 0.06), Vector3(p.wide - 0.8, p.high - 0.4, 0.06), Kit.tone(p.door, 0.31), Basis.IDENTITY, 0.0)
	for x in [-0.5, -0.17, 0.17, 0.5]: Kit._box(s, Vector3(x * (p.wide - 0.8), (p.high - 0.4) * 0.5, 0.1), Vector3(0.06, p.high - 0.4, 0.05), Kit.tone("3a3d40", 0.5), Basis.IDENTITY, 0.0)
	Kit._box(s, Vector3(0, 2.25, 0.1), Vector3(p.wide - 0.8, 0.07, 0.05), Kit.tone("3a3d40", 0.5), Basis.IDENTITY, 0.0)
	return Kit._done(s)


## A flagpole on a small step, its cloth hanging in folds. `cloth`: colours from the top down, each as wide as the others.
static func flagpole(said := {}) -> ArrayMesh:
	var p := {"high": 9.0, "cloth": ["b3161b"], "size": Vector2(1.5, 1.0)}.merged(said, true)
	var s := Shapes.new()
	Kit._box(s, Vector3(0, 0.15, 0), Vector3(1.6, 0.3, 1.6), Kit.tone("b9b4aa", 0.88), Basis.IDENTITY, 0.02)
	Kit._pole(s, Vector3(0, 0.3, 0), p.high - 0.3, 0.05, 0.03, Kit.tone("c9cccd", 0.28))
	var many: int = p.cloth.size()
	for k in many:
		var rows := []
		for y in [float(k) / many, float(k + 1) / many]:
			var row := PackedVector3Array()
			for i in 13:
				var t := i / 12.0
				# It droops, more the further out.
				row.append(Vector3(0.04 + p.size.x * t * 0.62, p.high - 0.15 - p.size.y * y - p.size.x * 0.55 * t * t, 0.11 * t * sin(t * 11.0 + y * 1.5)))
			rows.append(row)
		s.skin(rows, Kit.tone(p.cloth[k], 0.9), false, [], 1.0)
		s.skin(rows, Kit.tone(p.cloth[k], 0.9), false, [], -1.0)
	return Kit._done(s)


## Hoops for bicycles, two metres of them along X, wheels go in from +Z.
static func rack(said := {}) -> ArrayMesh:
	var p := {"long": 2.0, "tone": "8f9496"}.merged(said, true)
	var s := Shapes.new()
	var many := int(p.long / 0.5)
	for k in many:
		var x: float = ((k + 0.5) / many - 0.5) * p.long
		var hoop := PackedVector3Array()
		for i in 9: hoop.append(Vector3(x, 0.42 + 0.34 * sin(PI * i / 8.0), -0.32 * cos(PI * i / 8.0)))
		hoop.insert(0, Vector3(x, 0, -0.32))
		hoop.append(Vector3(x, 0, 0.32))
		s.tube(hoop, PackedFloat32Array([0.02]), 6, Kit.tone(p.tone, 0.27))
	return Kit._done(s)


## Three poles that hold a young tree, tied to it at breast height.
static func stakes(said := {}) -> ArrayMesh:
	var p := {"high": 1.7, "foot": 0.55, "thick": 0.055, "tone": "8a6a48"}.merged(said, true)
	var s := Shapes.new()
	for k in 3:
		var out := Basis(Vector3.UP, k * TAU / 3.0 + 0.4) * Vector3(p.foot, 0, 0)
		var top := Vector3(0, p.high, 0) + out.normalized() * 0.09
		var way := top - out
		s.bar(Transform3D(Basis(Quaternion(Vector3.UP, way.normalized())), (top + out) * 0.5), Vector3(p.thick, way.length(), p.thick), Kit.tone(p.tone, 0.9), 0.012)
	return Kit._done(s)


# How far a sliding gate still stands across the way: it is drawn together to one side, and whoever comes walks past its end.
static func _slid(p: Dictionary, row: Dictionary) -> float: return row.wide * (0.5 - clampf(p.gate.open, 0.0, 1.0))


# A sliding gate of crossed steel, on wheels, from x to x.
static func _lattice(s: Shapes, from: float, to: float, high: float, c: Color) -> void:
	var many := maxi(3, roundi((to - from) / 0.42))
	var step := (to - from) / many
	for k in many + 1:
		var x := from + step * k
		for z in [-0.17, 0.17]: s.tube(PackedVector3Array([Vector3(x, 0.08, z), Vector3(x, high - 0.12, z)]), PackedFloat32Array([0.022]), 6, c)
		s.tube(PackedVector3Array([Vector3(x, high - 0.12, -0.17), Vector3(x, high, -0.08), Vector3(x, high, 0.08), Vector3(x, high - 0.12, 0.17)]), PackedFloat32Array([0.022]), 6, c)
		if k == many: break
		for z in [-0.17, 0.17]:
			for j in 3:
				var y := 0.2 + (high - 0.5) * j / 3.0
				var up := (high - 0.5) / 3.0
				for way in [[y, y + up], [y + up, y]]: s.tube(PackedVector3Array([Vector3(x, way[0], z), Vector3(x + step, way[1], z)]), PackedFloat32Array([0.011]), 4, c)
	Kit._box(s, Vector3(to + 0.16, 0.55, 0), Vector3(0.34, 1.1, 0.5), Kit.tone("55595d", 0.4), Basis.IDENTITY, 0.02)


## False if that town has no such grounds.
func open(folder: String) -> bool:
	if not FileAccess.file_exists(folder.path_join("grounds.json")): return false
	book = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("grounds.json")))
	_bytes = FileAccess.get_file_as_bytes(folder.path_join("grounds.bin"))
	return true


## `together`: words that no line may break between.
func build(looks: Dictionary, ware: Material, paving: RefCounted, fonts := {}, seen := 420.0, together := []) -> void:
	_together = together
	var stuff := {}
	for row in book.flats:
		if not stuff.has(row.row): stuff[row.row] = paving.material(row.row)
		_add(_flat(row), stuff[row.row], Transform3D(), false, seen, "court " + row.row)
	var inks := {}
	# All gates and boards of one ground are one draw.
	var stone := {}
	var melt := func(plot: int, mesh: ArrayMesh, at: Transform3D) -> void:
		if not stone.has(plot): stone[plot] = SurfaceTool.new()
		stone[plot].append_from(mesh, 0, at)
	for row in book.gates:
		var p := look(looks.get(row.look, {}))
		var pose := Transform3D(Basis(Vector3.UP, row.turn), Vector3(row.at[0], row.at[1], row.at[2]))
		melt.call(int(row.plot), gate(looks.get(row.look, {}), row), pose)
		if row.name == "" or not (row.has("panel") or p.gate.arch > 0.0): continue
		if not inks.has(p.panel.ink):
			inks[p.panel.ink] = StandardMaterial3D.new()
			inks[p.panel.ink].albedo_color = Color(p.panel.ink)
			inks[p.panel.ink].roughness = 0.45
		var spot: Vector3 = Vector3(row.panel.side * (row.wide * 0.5 + row.post + row.panel.long * 0.5), p.panel.high * 0.56, 0.15) if row.has("panel") else Vector3(0, p.gate.pier_high + 0.08 + p.gate.arch * 0.5, p.gate.deep * 0.4)
		var room := Vector2(row.panel.long * 0.86, p.panel.high * 0.42) if row.has("panel") else Vector2(row.wide * 0.92, p.gate.arch * 0.8)
		if row.has("own") and row.own.has("lines"):
			_lines(row.own.lines, fonts.get(row.own.get("font", p.panel.font)), pose, spot, room, seen * 0.5)
			continue
		_write(row.name.to_upper(), fonts.get(p.panel.font), pose, spot, room, inks[p.panel.ink], seen * 0.5)
	for row in book.get("boards", []):
		var p := look(looks.get(row.look, {}))
		var pose := Transform3D(Basis(Vector3.UP, row.turn), Vector3(row.at[0], row.at[1], row.at[2]))
		if row.get("roof", false):
			var own: Dictionary = row.get("own", {})
			var tall: float = own.get("size", 1.1)
			_lines(own.get("lines", [[[row.name, p.panel.ink]]]), fonts.get(own.get("font", p.panel.font)), pose, Vector3(0, tall * 0.5 + 0.12, 0.0), Vector2(row.long, tall), seen)
			continue
		var s := Shapes.new()
		var high := 0.85
		Kit._box(s, Vector3(0, p.high - high * 0.5 + 0.1, p.thick * 0.5 + 0.03), Vector3(row.long, high, 0.05), Kit.tone(p.panel.tone, 0.6), Basis.IDENTITY, 0.004)
		melt.call(int(row.plot), Kit._done(s), pose)
		if row.has("own") and row.own.has("lines"):
			_lines(row.own.lines, fonts.get(row.own.get("font", p.panel.font)), pose, Vector3(0, p.high - high * 0.5 + 0.1, p.thick * 0.5 + 0.055), Vector2(row.long * 0.92, high * 0.86), seen * 0.5)
			continue
		if not inks.has(p.panel.ink):
			inks[p.panel.ink] = StandardMaterial3D.new()
			inks[p.panel.ink].albedo_color = Color(p.panel.ink)
			inks[p.panel.ink].roughness = 0.45
		_write(row.name.to_upper(), fonts.get(p.panel.font), pose, Vector3(0, p.high - high * 0.5 + 0.1, p.thick * 0.5 + 0.055), Vector2(row.long * 0.92, high * 0.78), inks[p.panel.ink], seen * 0.5)
	for plot in stone: _add(stone[plot].commit(), ware, Transform3D(), true, seen, "gates")
	_bytes = PackedByteArray()


# A name as somebody has seen it: lines of [words, colour, size against the largest], one after the other in a line.
func _lines(rows: Array, font: Font, pose: Transform3D, spot: Vector3, room: Vector2, seen: float) -> void:
	if font == null or DisplayServer.get_name() == "headless": return
	var wide := 0.0
	var high := 0.0
	for row in rows:
		var long := 0.0
		var most := 0.0
		for part in row:
			var size: float = part[2] if part.size() > 2 else 1.0
			long += font.get_string_size(part[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 100).x / 100.0 * size
			most = maxf(most, size)
		wide = maxf(wide, long)
		high += most * 1.25
	var scale_ := minf(room.x / wide, room.y / high * 1.25)
	var y := high * 0.5
	for row in rows:
		var long := 0.0
		var most := 0.0
		for part in row:
			long += font.get_string_size(part[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 100).x / 100.0 * (part[2] if part.size() > 2 else 1.0)
			most = maxf(most, part[2] if part.size() > 2 else 1.0)
		var x := -long * 0.5
		y -= most * 0.625
		for part in row:
			var size: float = part[2] if part.size() > 2 else 1.0
			var own: float = font.get_string_size(part[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 100).x / 100.0 * size
			var ink := StandardMaterial3D.new()
			ink.albedo_color = Color(part[1])
			ink.roughness = 0.45
			_add(_letters(part[0], font, size * scale_), ink, pose * Transform3D(Basis(), spot + Vector3((x + own * 0.5) * scale_, y * scale_, 0.02)), scale_ > 0.6, seen, "name")
			x += own
		y -= most * 0.625


static func _letters(text: String, font: Font, size: float) -> TextMesh:
	var out := TextMesh.new()
	out.font = font
	out.text = text
	out.font_size = 64
	out.pixel_size = size / 64.0
	out.depth = 0.04 + 0.08 * size
	out.curve_step = 6.0
	return out


# Letters that stand off the wall by a finger, on as many lines as fill the room best.
func _write(text: String, font: Font, pose: Transform3D, spot: Vector3, room: Vector2, ink: Material, seen: float) -> void:
	if font == null or DisplayServer.get_name() == "headless": return
	for one: String in _together: text = text.replace(one.to_upper(), one.to_upper().replace(" ", "\u00a0"))
	var words := text.split(" ", false)
	var best := []
	for many in range(1, mini(words.size(), 3) + 1):
		for cut in _cuts(words, many):
			var wide := 0.0
			for line in cut: wide = maxf(wide, font.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 100).x)
			var size := minf(room.x / wide * 100.0, room.y / (many * 1.25))
			if best.is_empty() or size > best[0]: best = [size, cut]
	for k in best[1].size():
		_add(_letters(best[1][k], font, best[0]), ink, pose * Transform3D(Basis(), spot + Vector3(0, ((best[1].size() - 1) * 0.5 - k) * best[0] * 1.25, 0.02)), false, seen, "name")


static func _cuts(words: PackedStringArray, many: int) -> Array:
	if many == 1: return [[" ".join(words)]]
	var out := []
	for k in range(1, words.size() - many + 2):
		for rest in _cuts(words.slice(k), many - 1): out.append([" ".join(words.slice(0, k))] + rest)
	return out


func _flat(row: Dictionary) -> ArrayMesh:
	var from := int(row.at) * 4
	var middle := from + int(row.points) * 12
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	var at := _bytes.slice(from, middle).to_float32_array()
	var points := PackedVector3Array()
	points.resize(int(row.points))
	var up := PackedVector3Array()
	up.resize(points.size())
	var uv := PackedVector2Array()
	uv.resize(points.size())
	for i in points.size():
		points[i] = Vector3(at[i * 3], at[i * 3 + 1], at[i * 3 + 2])
		up[i] = Vector3.UP
		uv[i] = Vector2(at[i * 3], at[i * 3 + 2])
	data[Mesh.ARRAY_VERTEX] = points
	data[Mesh.ARRAY_NORMAL] = up
	data[Mesh.ARRAY_TEX_UV] = uv
	# The tools wind triangles as glTF does, the engine the other way round.
	var corners := _bytes.slice(middle, middle + int(row.corners) * 4).to_int32_array()
	corners.reverse()
	data[Mesh.ARRAY_INDEX] = corners
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	return mesh


func _add(mesh: Mesh, stuff: Material, at: Transform3D, shade: bool, seen: float, title: String) -> void:
	var node := MeshInstance3D.new()
	node.name = title
	node.mesh = mesh
	node.material_override = stuff
	node.transform = at
	node.visibility_range_end = seen + mesh.get_aabb().size.length() * 0.5
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shade else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node, true)


## The edge as walls, and what closes a part of each gate: streets/footing.gd.
func furnish(footing: RefCounted, looks := {}) -> void:
	var walls: Array = book.walls.duplicate()
	var boxes := []
	for row in book.gates:
		var p := look(looks.get(row.look, {}))
		var pose := Transform3D(Basis(Vector3.UP, row.turn), Vector3(row.at[0], row.at[1], row.at[2]))
		var half: float = row.wide * 0.5
		for side in [-1.0, 1.0]:
			var at := pose * Vector3(side * (half + row.post * 0.5), 0, 0)
			boxes.append([at.x, at.z, row.post * 0.5, (p.gate.deep if row.main else row.post) * 0.5, row.turn])
		if p.gate.leaf == "lattice" and row.wide >= 3.0:
			var to := _slid(p, row)
			var at := pose * Vector3((to - half) * 0.5, 0, 0)
			boxes.append([at.x, at.z, (to + half) * 0.5, 0.2, row.turn])
		if row.has("panel"):
			var deep: float = p.panel.deep
			var at := pose * Vector3(row.panel.side * (half + row.post + row.panel.long * 0.5), 0, -deep * 0.5)
			boxes.append([at.x, at.z, row.panel.long * 0.5, 0.15 + deep * 0.5, row.turn])
	footing.add_walls(walls)
	footing.furnish(boxes)
