extends RefCounted
## One cell of a front as geometry: a wall with an opening, what lies in it and what stands out of it.
## Every point is `share * size + metres`, so one mesh fits every width and height and a rail keeps its thickness.
## Local x runs to the right as seen from outside, y up, z out of the wall.

# What may be said of a kind, in the order in which the shaders read it: four numbers a row.
const TABLE := [
	["left", "right", "sill", "head"],                      # the opening, metres in from each edge of the cell
	["deep", "out", "rail", "rail_high"],                   # its depth, how far the balcony stands out
	["door_left", "door_right", "door_sill", "door_head"],  # the glass in the back of the opening
	["panes", "transom", "frame", "arch"],
	["back", "wall", "inner", "room"],                      # what is in the back, and the slots of wall and reveal
	["band", "band_out", "hood", "hood_out"],               # a course along the floor, a sign or lintel over the opening
	["fin", "fin_out", "lit", "slab"],
	["spandrel", "ac", "body", "hood_slot"],
	["cope", "cope_out", "surround", "leaves"],              # a course along the top, a raised border and open shutters round the opening
	["facet", "facet_wide", "facet_high", "shelves"],       # panes folded into diamonds: the slope and size. Share of shops with shelves
	["line", "line_top", "led_wide", "led_high"],           # strips of light up the left edge and along the top, metres wide. Points of light every so far
	["proud", "pleat", "pleat_high", "led"],                # the whole cell stands out of the wall. Panels folded like a sail: width and height. Metres across a point
	["washing", "plants", "shut", "screen"],                # what people add, each as the share of cells that have it: cloths on a line, pots, a blind let down, bars over all of it
	["signs", "cheeks", "courses", "flutes"],               # the share of boards that a shop has written on. 0: no side walls in the opening, for a recess that runs on from cell to cell. Metres between grooves across the wall, and up it
	["panel", "panel_over"],                                # a framed panel of lattice under the window, and one over it, metres high
	["pilaster", "pilaster_out", "capital", "plinth"],      # a flat pillar on each edge of the cell, half of it here and half next door, with a head and a foot of that height
	["course_at", "course_high", "course_out", "quoin"],    # a string course at that height over the floor, or so far under the head if less than nothing. Corner stones, metres long
	["cornice", "cornice_out", "dentil", "crown"],          # a moulding of three steps along the top, with teeth of that width. What stands over the opening: see WORDS
	["awning", "awning_drop", "bracket", "crown_high"],     # a striped sheet over the opening, how far out and down. Stone arms under a balcony, metres high
	["ribs", "rib", "rib_wide", "arms"],                     # so many flat pillars in the middle of the cell, how wide each and all of them are, under one capital. Steel arms under the hood, or under a course that stands out as far as an awning does, metres high
	["course_slot", "slats", "lights", "lights_up"]]        # what a course is made of: `frame` for a steel sheet over the shops. Metres between the grooves of a shutter: 0.53 in a garage door of four sections. Small lights that thin bars cut each pane into, across and up
const DEFAULTS := {"left": 0.0, "right": 0.0, "sill": 0.0, "head": 0.0, "deep": 0.0, "out": 0.0, "rail": 0, "rail_high": 1.15,
	"door_left": 0.0, "door_right": 0.0, "door_sill": 0.0, "door_head": 0.0, "panes": 1, "transom": 0.0, "frame": 0.05, "arch": 0.0,
	"back": 0, "wall": 0, "inner": 0, "room": 4.5, "band": 0.0, "band_out": 0.03, "hood": 0.0, "hood_out": 0.1,
	"fin": 0.0, "fin_out": 0.0, "lit": 1.0, "slab": 0.16, "spandrel": 0.0, "ac": 0.0, "body": 0, "hood_slot": 2,
	"cope": 0.0, "cope_out": 0.12, "surround": 0.0, "leaves": 0.0,
	"facet": 0.0, "facet_wide": 12.0, "facet_high": 16.0, "shelves": 0.5, "line": 0.0, "line_top": 0.0, "led_wide": 0.0, "led_high": 0.0, "proud": 0.0, "pleat": 0.0, "pleat_high": 5.0, "led": 0.3,
	"washing": 0.0, "plants": 0.0, "shut": 0.0, "screen": 0.0, "signs": 1.0, "cheeks": 1.0, "courses": 0.0, "flutes": 0.0, "panel": 0.0, "panel_over": 0.0,
	"pilaster": 0.0, "pilaster_out": 0.1, "capital": 0.0, "plinth": 0.0, "course_at": 0.0, "course_high": 0.0, "course_out": 0.08, "quoin": 0.0,
	"cornice": 0.0, "cornice_out": 0.45, "dentil": 0.0, "crown": 0, "awning": 0.0, "awning_drop": 0.55, "bracket": 0.0, "crown_high": 0.4, "ribs": 0, "rib": 0.3, "rib_wide": 0.0, "arms": 0.0, "course_slot": 2, "slats": 0.08, "lights": 1, "lights_up": 1}
const WORDS := {
	"rail": {"none": 0, "glass": 1, "bars": 2, "solid": 3, "balusters": 4, "iron": 5},
	"crown": {"none": 0, "flat": 1, "triangle": 2, "arch": 3},
	"back": {"glass": 0, "louvre": 1, "shutter": 2, "blind": 3, "open": 4},
	"body": {"": 0, "box": 1, "hip": 2, "tank": 3, "canopy": 4, "shed": 5, "mansard": 6, "dormer": 7, "lean": 8, "cone": 9}}
# Metres across a bar between small lights.
const BAR := 0.024
const SLOTS := {"wall": 0, "accent": 1, "trim": 2, "frame": 3, "rail": 4, "base": 5, "roof": 6, "sign": 7, "door": 8, "louvre": 9,
	"glass": 10, "clear": 11, "deck": 12, "plant": 13, "steel": 14, "light": 19, "led": 20, "led b": 21}
# Things that only some cells have: the shader folds them away by dice.
const ALWAYS := 0
const AC := 1
const WASHING := 2
const PLANTS := 3
const SHUT := 4
const SCREEN := 5


## A kind as the shaders read it, rows of four.
static func numbers(kind: Dictionary) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for row in TABLE:
		for key in row: out.append(said(kind, key))
		while out.size() % 4: out.append(0.0)
	return out


static func said(kind: Dictionary, key: String) -> float:
	var v = kind.get(key, DEFAULTS[key])
	if not v is String: return float(v)
	if WORDS.has(key): return WORDS[key][v]
	return SLOTS[v]


## What only a shader reads, and what a cell may or may not have. Kinds that differ in nothing else share one mesh: the shader knows each cell's kind.
const LOOKS := ["lit", "room", "shelves", "signs", "courses", "flutes", "panel", "panel_over", "slats"]
const OPTIONS := ["ac", "washing", "plants", "shut", "screen"]


## For each kind which mesh it wears, and those meshes: [PackedInt32Array, Array[ArrayMesh]].
static func shared(kinds: Array) -> Array:
	var which := PackedInt32Array()
	var by := {}
	var wholes: Array[Dictionary] = []
	for kind: Dictionary in kinds:
		var bare := []
		for row in TABLE:
			for key in row:
				if not key in LOOKS and not key in OPTIONS: bare.append(said(kind, key))
		bare.append(kind.get("inset", 0.0))
		bare.append(kind.get("slot", ""))
		var key := str(bare)
		if not by.has(key):
			by[key] = wholes.size()
			wholes.append(kind.duplicate())
		var whole: Dictionary = wholes[by[key]]
		for option in OPTIONS: whole[option] = maxf(said(whole, option), said(kind, option))
		which.append(by[key])
	var meshes: Array[ArrayMesh] = []
	for whole in wholes: meshes.append(mesh(whole))
	return [which, meshes]


var _at := PackedVector3Array()
var _normal := PackedVector3Array()
var _anchor := PackedFloat32Array()
var _index := PackedInt32Array()


# Four corners in turn, each as share and metres, seen from the side to which `normal` points.
func quad(p: Array, normal: Vector3, slot: int, option := ALWAYS) -> void:
	var first := _at.size()
	var probe := Vector3(30.0, 30.0, 30.0)
	var real := p.map(func(c): return c[0] * probe + c[1])
	var turned: bool = (real[2] - real[0]).cross(real[3] - real[1]).dot(normal) > 0.0      # by its diagonals, as two corners may fall together
	for c in p:
		_at.append(c[1])
		_normal.append(normal)
		_anchor.append_array([c[0].x, c[0].y, c[0].z, slot + option * 32.0])
	# The engine shows the side from which corners run clockwise.
	_index.append_array([first, first + 2, first + 1, first, first + 3, first + 2] if turned else [first, first + 1, first + 2, first, first + 2, first + 3])


func leaf(p: Array, normal: Vector3, slot: int, option := ALWAYS) -> void:
	var first := _at.size()
	var turned: bool = (p[1][1] - p[0][1]).cross(p[2][1] - p[0][1]).dot(normal) > 0.0
	for c in p:
		_at.append(c[1])
		_normal.append(normal)
		_anchor.append_array([c[0].x, c[0].y, c[0].z, slot + option * 32.0])
	_index.append_array([first, first + 2, first + 1] if turned else [first, first + 1, first + 2])


# An upright rectangle facing out, from its lower left corner to its upper right.
func face(a0: Vector3, o0: Vector3, a1: Vector3, o1: Vector3, slot: int, option := ALWAYS) -> void:
	quad([[a0, o0], [Vector3(a1.x, a0.y, a0.z), Vector3(o1.x, o0.y, o0.z)], [a1, o1], [Vector3(a0.x, a1.y, a1.z), Vector3(o0.x, o1.y, o1.z)]], Vector3.BACK, slot, option)


## A box between two corners. `sides` names the faces that anybody can see: r l t b f k.
func box(a0: Vector3, o0: Vector3, a1: Vector3, o1: Vector3, slot: int, sides := "rltbf", option := ALWAYS) -> void:
	var c := func(x: int, y: int, z: int) -> Array:
		return [Vector3(a1.x if x else a0.x, a1.y if y else a0.y, a1.z if z else a0.z), Vector3(o1.x if x else o0.x, o1.y if y else o0.y, o1.z if z else o0.z)]
	if "f" in sides: quad([c.call(0, 0, 1), c.call(1, 0, 1), c.call(1, 1, 1), c.call(0, 1, 1)], Vector3.BACK, slot, option)
	if "k" in sides: quad([c.call(0, 0, 0), c.call(1, 0, 0), c.call(1, 1, 0), c.call(0, 1, 0)], Vector3.FORWARD, slot, option)
	if "r" in sides: quad([c.call(1, 0, 0), c.call(1, 0, 1), c.call(1, 1, 1), c.call(1, 1, 0)], Vector3.RIGHT, slot, option)
	if "l" in sides: quad([c.call(0, 0, 0), c.call(0, 0, 1), c.call(0, 1, 1), c.call(0, 1, 0)], Vector3.LEFT, slot, option)
	if "t" in sides: quad([c.call(0, 1, 0), c.call(1, 1, 0), c.call(1, 1, 1), c.call(0, 1, 1)], Vector3.UP, slot, option)
	if "b" in sides: quad([c.call(0, 0, 0), c.call(1, 0, 0), c.call(1, 0, 1), c.call(0, 0, 1)], Vector3.DOWN, slot, option)


func surface() -> Array:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _at
	arrays[Mesh.ARRAY_NORMAL] = _normal
	arrays[Mesh.ARRAY_CUSTOM0] = _anchor
	arrays[Mesh.ARRAY_INDEX] = _index
	return arrays


## The mesh of a kind: surface 0 is solid, surface 1 its clear rails, if it has any.
static func mesh(kind: Dictionary) -> ArrayMesh:
	var solid := new()
	var clear := new()
	var v := func(key: String) -> float: return said(kind, key)
	if v.call("body") > 0: _body(solid, kind)
	else: _cell(solid, clear, v)
	var made := ArrayMesh.new()
	for part in [solid, clear]:
		if part._at.size():
			made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, part.surface(), [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return made


static func _cell(s: RefCounted, clear: RefCounted, v: Callable) -> void:
	var l: float = v.call("left"); var r: float = v.call("right"); var sill: float = v.call("sill"); var head: float = v.call("head")
	var deep: float = v.call("deep"); var out: float = v.call("out"); var arch: float = v.call("arch")
	var wall := int(v.call("wall")); var inner := int(v.call("inner")); var back := int(v.call("back"))
	var o := Vector3.ZERO; var x := Vector3.RIGHT; var y := Vector3.UP; var xy := Vector3(1, 1, 0)
	var at := func(a: float, b: float, c := 0.0) -> Vector3: return Vector3(a, b, c)
	if back == 3 and v.call("pleat") > 0.0:
		# Two turns of sails. A pale leaf hangs with its point down, a leaf of the second tone leans under it, and a steep one leads back to the wall.
		# The ridge stands out most at the head, so that every tier has a ledge over it.
		var one := v.call("pleat") as float
		for i in 2:
			var a := i * 0.5; var b := a + 0.5
			var foot := [Vector3(a, 0, 0), o]; var head_ := [Vector3(a, 1, 0), o]
			var low_ := [Vector3(a + 0.38, 0, 0), at.call(0, 0, 0.14 * one)]; var high_ := [Vector3(a + 0.35, 1, 0), at.call(0, 0, 0.32 * one)]
			s.quad([foot, high_, head_, foot], Vector3(-0.32, 0, 0.7).normalized(), wall)
			s.quad([foot, low_, high_, foot], Vector3(-0.12, -0.07, 0.76).normalized(), 1)
			s.quad([low_, [Vector3(b, 0, 0), o], [Vector3(b, 1, 0), o], high_], Vector3(0.23, -0.03, 0.27).normalized(), 1)
			s.quad([head_, high_, [Vector3(b, 1, 0), o], head_], Vector3.UP, wall)
	elif back == 3:
		s.face(o, o, xy, o, wall)
	else:
		if l > 0.0: s.face(o, o, y, at.call(l, 0), wall)
		if r > 0.0: s.face(x, at.call(-r, 0), xy, o, wall)
		if sill > 0.0: s.face(o, at.call(l, 0), x, at.call(-r, sill), wall)
		if head > 0.0: s.face(y, at.call(l, -head), xy, at.call(-r, 0), wall)
		if arch > 0.0:
			# The wall over a round head, and the round itself.
			var points := []
			for i in 9:
				var t := i / 8.0
				points.append([Vector3(t, 1, 0), Vector3(l * (1.0 - t) - r * t, -head - arch * (1.0 - sqrt(maxf(0.0, 1.0 - pow(2.0 * t - 1.0, 2.0)))), 0.0)])
			for i in 8:
				var a: Array = points[i]; var b: Array = points[i + 1]
				s.quad([a, b, [b[0], Vector3(b[1].x, -head, 0)], [a[0], Vector3(a[1].x, -head, 0)]], Vector3.BACK, wall)
				var t := (i + 0.5) / 4.0 - 1.0
				s.quad([a, b, [b[0], b[1] + Vector3(0, 0, -deep)], [a[0], a[1] + Vector3(0, 0, -deep)]], Vector3(-t, -0.7, 0).normalized(), inner)
		if deep > 0.02:
			if v.call("cheeks") > 0.0:
				s.quad([[o, at.call(l, sill)], [y, at.call(l, -head)], [y, at.call(l, -head, -deep)], [o, at.call(l, sill, -deep)]], Vector3.RIGHT, inner)
				s.quad([[x, at.call(-r, sill)], [xy, at.call(-r, -head)], [xy, at.call(-r, -head, -deep)], [x, at.call(-r, sill, -deep)]], Vector3.LEFT, inner)
			s.quad([[o, at.call(l, sill)], [x, at.call(-r, sill)], [x, at.call(-r, sill, -deep)], [o, at.call(l, sill, -deep)]], Vector3.UP, 12 if sill < 0.05 else 2)
			if arch <= 0.0: s.quad([[y, at.call(l, -head)], [xy, at.call(-r, -head)], [xy, at.call(-r, -head, -deep)], [y, at.call(l, -head, -deep)]], Vector3.DOWN, inner)
		var bl: float = l + v.call("door_left"); var br: float = r + v.call("door_right")
		var bs: float = sill + v.call("door_sill"); var bh: float = head + v.call("door_head")
		if bl > l: s.face(o, at.call(l, sill, -deep), y, at.call(bl, -head, -deep), inner)
		if br > r: s.face(x, at.call(-br, sill, -deep), xy, at.call(-r, -head, -deep), inner)
		if bs > sill: s.face(o, at.call(bl, sill, -deep), x, at.call(-br, bs, -deep), inner)
		if bh > head: s.face(y, at.call(bl, -bh, -deep), xy, at.call(-br, -head, -deep), inner)
		var glass := -deep - 0.04
		if back == 0:
			var spandrel: float = v.call("spandrel")
			s.face(o, at.call(bl, bs, glass), xy, at.call(-br, -bh, glass), 10)
			var f: float = v.call("frame")
			if f > 0.0:
				var z0 := -deep - 0.03
				var z1 := -deep + 0.03
				s.box(o, at.call(bl, bs, z0), y, at.call(bl + f, -bh, z1), 3, "rf")
				s.box(x, at.call(-br - f, bs, z0), xy, at.call(-br, -bh, z1), 3, "lf")
				s.box(o, at.call(bl + f, bs, z0), x, at.call(-br - f, bs + f, z1), 3, "tf")
				s.box(y, at.call(bl + f, -bh - f, z0), xy, at.call(-br - f, -bh, z1), 3, "bf")
				var panes := int(v.call("panes"))
				for i in range(1, panes):
					var t := float(i) / panes
					var mid := bl * (1.0 - t) - br * t
					s.box(at.call(t, 0), at.call(mid - f * 0.5, bs + f, z0), at.call(t, 1), at.call(mid + f * 0.5, -bh - f, z1), 3, "rlf")
				# Thin bars show from the front only: nobody sees two centimetres from the side.
				var wide := maxi(int(v.call("lights")), 1) * maxi(panes, 1)
				for i in range(1, wide):
					if i * maxi(panes, 1) % wide == 0: continue
					var t := float(i) / wide
					var mid := bl * (1.0 - t) - br * t
					s.box(at.call(t, 0), at.call(mid - BAR * 0.5, bs + f, z0), at.call(t, 1), at.call(mid + BAR * 0.5, -bh - f, z1 - 0.015), 3, "f")
				var up := int(v.call("lights_up"))
				for i in range(1, up):
					var t := float(i) / up
					var mid := bs * (1.0 - t) - bh * t
					s.box(at.call(0, t), at.call(bl + f, mid - BAR * 0.5, z0), at.call(1, t), at.call(-br - f, mid + BAR * 0.5, z1 - 0.015), 3, "f")
				var transom: float = v.call("transom")
				if transom > 0.0: s.box(o, at.call(bl + f, transom, z0), x, at.call(-br - f, transom + f, z1), 3, "tbf")
				if spandrel > 0.0: s.box(o, at.call(bl + f, bs + spandrel, z0), x, at.call(-br - f, bs + spandrel + f, z1), 3, "tbf")
		elif back == 1: s.face(o, at.call(bl, bs, -deep), xy, at.call(-br, -bh, -deep), 9)
		elif back == 2: s.face(o, at.call(bl, bs, -deep), xy, at.call(-br, -bh, -deep), 8)
		if sill > 0.3 and out <= 0.0 and back == 0 and l > 0.0: s.box(o, at.call(l - 0.05, sill - 0.06), x, at.call(-r + 0.05, sill, 0.06), 2, "rltbf")
	var slab: float = v.call("slab")
	if out > 0.0:
		s.box(o, at.call(l, -slab), x, at.call(-r, 0.02, out), 2, "rlbf")
		s.quad([[o, at.call(l, 0.021)], [x, at.call(-r, 0.021)], [x, at.call(-r, 0.021, out)], [o, at.call(l, 0.021, out)]], Vector3.UP, 12)
	var rail := int(v.call("rail"))
	if rail:
		var high: float = v.call("rail_high")
		var z := out - 0.06 if out > 0.0 else -0.08
		var from := maxf(l, 0.0)
		var low := sill if out <= 0.0 else 0.02
		var part: RefCounted = s if rail == 3 else clear           # bars are gaps in a sheet, which only blending draws calmly
		var slot: int = {1: 11, 2: 4, 3: 4, 4: 4, 5: 4}[rail]
		var kept := {2: 16, 4: 17, 5: 18}.get(rail, slot) as int          # drawn with gaps
		if rail == 3:
			s.box(o, at.call(from, low, z), x, at.call(-r, low + high, z + 0.1), slot, "rltfk")
		else:
			# Wrought iron swells towards the street below the knee: a sheet in five strips.
			var swell := [[0.06, 0.0], [0.2, 0.09], [0.36, 0.12], [0.55, 0.07], [0.8, 0.01], [high, 0.0]] if rail == 5 else []
			for i in maxi(swell.size() - 1, 0):
				var a: Array = swell[i]; var b: Array = swell[i + 1]
				part.quad([[o, at.call(from, low + minf(a[0], high), z + a[1])], [x, at.call(-r, low + minf(a[0], high), z + a[1])], [x, at.call(-r, low + minf(b[0], high), z + b[1])], [o, at.call(from, low + minf(b[0], high), z + b[1])]], Vector3(0, a[1] - b[1], b[0] - a[0]).normalized(), kept)
			for turned in [Vector3.BACK] if rail != 5 else []:
				part.quad([[o, at.call(from, low + 0.06, z)], [x, at.call(-r, low + 0.06, z)], [x, at.call(-r, low + high, z)], [o, at.call(from, low + high, z)]], turned, kept)
			s.box(o, at.call(from, low + high - 0.02, z - 0.025), x, at.call(-r, low + high + 0.03, z + 0.025), 4, "tbfk")
			if rail == 2 or rail == 4 or rail == 5: s.box(o, at.call(from, low + 0.05, z - 0.02), x, at.call(-r, low + 0.09, z + 0.02), 4, "tfk")
		if out > 0.0:
			for side in [0, 1]:
				var a := x if side else o
				var at_x := -r - 0.05 if side else l + 0.05
				var normal := Vector3.RIGHT if side else Vector3.LEFT
				if rail == 3: s.box(a, at.call(at_x - 0.05, low), a, at.call(at_x + 0.05, low + high, z), slot, "rlt")
				else:
					for turned in [normal]:
						part.quad([[a, at.call(at_x, low + 0.06)], [a, at.call(at_x, low + 0.06, z)], [a, at.call(at_x, low + high, z)], [a, at.call(at_x, low + high)]], turned, kept)
					s.box(a, at.call(at_x - 0.025, low + high - 0.02), a, at.call(at_x + 0.025, low + high + 0.03, z), 4, "rlt")
	var band: float = v.call("band")
	if band > 0.0: s.box(o, at.call(0, 0), x, at.call(0, band, v.call("band_out")), 2, "tbf")
	var cope: float = v.call("cope")
	if cope > 0.0: s.box(y, at.call(0, -cope), xy, at.call(0, 0, v.call("cope_out")), 2, "tbf")
	var border: float = v.call("surround")
	if border > 0.0 and back != 3:
		var top := -head
		s.box(o, at.call(l - border, sill), y, at.call(l, top, 0.045), 2, "rlf")
		s.box(x, at.call(-r, sill), xy, at.call(-r + border, top, 0.045), 2, "rlf")
		if arch <= 0.0: s.box(y, at.call(l - border, top), xy, at.call(-r + border, top + border * 1.3, 0.07), 2, "rltbf")
		elif arch > 0.0:
			for i in 8:
				var bow := func(t: float, more: float) -> Array:
					return [Vector3(t, 1, 0), Vector3(l * (1.0 - t) - r * t + (2.0 * t - 1.0) * more, -head - arch * (1.0 - sqrt(maxf(0.0, 1.0 - pow(2.0 * t - 1.0, 2.0)))) + more, 0.045)]
				s.quad([bow.call(i / 8.0, 0.0), bow.call((i + 1) / 8.0, 0.0), bow.call((i + 1) / 8.0, border), bow.call(i / 8.0, border)], Vector3.BACK, 2)
	var leaves: float = v.call("leaves")
	if leaves > 0.0:
		s.box(o, at.call(l - border - leaves, sill + 0.02), y, at.call(l - border - 0.02, -head - arch, 0.05), 8, "rltbf")
		s.box(x, at.call(-r + border + 0.02, sill + 0.02), xy, at.call(-r + border + leaves, -head - arch, 0.05), 8, "rltbf")
	var hood: float = v.call("hood")
	if hood > 0.0:
		var hang: float = v.call("hood_out")
		s.box(y, at.call(maxf(l - 0.1, 0.0), -head - arch * 0.0), xy, at.call(-maxf(r - 0.1, 0.0), -head + hood, hang), int(v.call("hood_slot")), "rltbf")
	var fin: float = v.call("fin")
	if fin > 0.0: s.box(o, at.call(-fin * 0.5, 0), y, at.call(fin * 0.5, 0, v.call("fin_out")), 2, "rlf")
	if v.call("ac") > 0.0:
		# The outdoor half of a split unit: on the balcony's floor, or on brackets under the window.
		var floor_ := deep > 0.7 or out > 0.7
		var fz := -deep + 0.45 if deep > 0.7 else (0.42 if out > 0.7 else 0.36)
		var foot := 0.08 + (0.02 if out > 0.7 else sill) if floor_ else maxf(sill - 0.85, 0.25)
		var fx := l + 0.12
		s.box(o, at.call(fx, foot, fz - 0.3), o, at.call(fx + 0.8, foot + 0.56, fz), 18, "rltbf", AC)


	_classical(s, v, l, r, head, out)
	if back != 3: _added(s, clear, v, l, r, sill, head, deep, out)
	var proud: float = v.call("proud")
	if proud > 0.0:
		for part in [s, clear]:
			for i in part._at.size(): part._at[i].z += proud
		s.quad([[o, o], [y, o], [y, at.call(0, 0, proud)], [o, at.call(0, 0, proud)]], Vector3.LEFT, wall)
		s.quad([[x, o], [xy, o], [xy, at.call(0, 0, proud)], [x, at.call(0, 0, proud)]], Vector3.RIGHT, wall)
		s.quad([[o, o], [x, o], [x, at.call(0, 0, proud)], [o, at.call(0, 0, proud)]], Vector3.DOWN, wall)
		s.quad([[y, o], [xy, o], [xy, at.call(0, 0, proud)], [y, at.call(0, 0, proud)]], Vector3.UP, wall)
	var line: float = v.call("line")
	if line > 0.0: s.box(o, at.call(0, 0, proud), y, at.call(line, 0, proud + 0.05), 19, "rlf")
	var over: float = v.call("line_top")
	if over > 0.0: s.box(y, at.call(0, -over, proud), xy, at.call(0, 0, proud + 0.05), 19, "tbf")


# Stone and plaster in relief: pillars, courses, mouldings, corner stones, what stands over a window, arms under a balcony. And the awning of a shop.
static func _classical(s: RefCounted, v: Callable, l: float, r: float, head: float, out: float) -> void:
	var o := Vector3.ZERO; var x := Vector3.RIGHT; var y := Vector3.UP; var xy := Vector3(1, 1, 0)
	var at := func(a: float, b: float, c := 0.0) -> Vector3: return Vector3(a, b, c)
	var top := 0.0
	var cornice: float = v.call("cornice")
	if cornice > 0.0:
		# Three steps, each further out than the one below, and a thin lid.
		var far: float = v.call("cornice_out")
		for step in [[1.0, 0.68, 0.36], [0.68, 0.34, 0.66], [0.34, 0.06, 1.0]]: s.box(y, at.call(0, -cornice * step[0]), xy, at.call(0, -cornice * step[1], far * step[2]), 2, "tbf")
		s.box(y, at.call(0, -cornice * 0.06), xy, at.call(0, 0, far * 1.06), 2, "tbf")
		var tooth: float = v.call("dentil")
		if tooth > 0.0:
			var many := clampi(int(3.0 / (tooth * 2.1)), 4, 16)
			for i in many:
				var t := (i + 0.5) / many
				s.box(at.call(t, 1), at.call(-tooth * 0.5, -cornice * 0.92, far * 0.36), at.call(t, 1), at.call(tooth * 0.5, -cornice * 0.68, far * 0.36 + tooth), 2, "rlbf")
		top = -cornice
	var thick: float = v.call("pilaster_out")
	var foot: float = v.call("plinth")
	var cap: float = v.call("capital")
	# One pillar between two points of the wall, `a` and `b` metres from the share `t`. `faces`: which of its sides are seen.
	var pillar := func(t: float, a: float, b: float, faces: String) -> void:
		s.box(at.call(t, 0), at.call(a, foot), at.call(t, 1), at.call(b, top - cap, thick), 2, faces)
	var head_ := func(t: float, a: float, b: float, faces: String, left: float, right: float) -> void:
		if foot > 0.0: s.box(at.call(t, 0), at.call(a - left, 0), at.call(t, 0), at.call(b + right, foot, thick + 0.05), 2, faces + "t")
		if cap > 0.0:
			s.box(at.call(t, 1), at.call(a - left, top - cap), at.call(t, 1), at.call(b + right, top - cap * 0.78, thick + 0.03), 2, faces + "tb")
			s.box(at.call(t, 1), at.call(a, top - cap * 0.78), at.call(t, 1), at.call(b, top - cap * 0.3, thick + 0.01), 2, faces)
			s.box(at.call(t, 1), at.call(a - left * 1.6, top - cap * 0.3), at.call(t, 1), at.call(b + right * 1.6, top, thick + 0.08), 2, faces + "b")
	var wide: float = v.call("pilaster")
	if wide > 0.0:
		pillar.call(0.0, 0.0, wide * 0.5, "rf")
		head_.call(0.0, 0.0, wide * 0.5, "rf", 0.0, 0.05)
		pillar.call(1.0, -wide * 0.5, 0.0, "lf")
		head_.call(1.0, -wide * 0.5, 0.0, "lf", 0.05, 0.0)
	var ribs := int(v.call("ribs"))
	if ribs > 0:
		var one: float = v.call("rib")
		var all := maxf(v.call("rib_wide"), one)
		for i in ribs:
			var a := -all * 0.5 + ((all - one) * i / (ribs - 1) if ribs > 1 else (all - one) * 0.5)
			pillar.call(0.5, a, a + one, "rlf")
		head_.call(0.5, -all * 0.5, all * 0.5, "rlf", 0.05, 0.05)
	var high: float = v.call("course_high")
	# Counted down from the head where it is less than nothing, as boards are: the lowest storey reaches below the ground.
	var from_top: bool = v.call("course_at") < 0.0
	if high > 0.0: s.box(y if from_top else o, at.call(0, v.call("course_at")), y + x if from_top else x, at.call(0, v.call("course_at") + high, v.call("course_out")), int(v.call("course_slot")), "tbf")
	var stone: float = v.call("quoin")
	if stone > 0.0:
		for i in 10:
			var long := stone if i % 2 else stone * 0.64
			s.box(at.call(0, i / 10.0), at.call(0, 0.012), at.call(0, (i + 1) / 10.0), at.call(long, -0.012, 0.035), 2, "rtbf")
			s.box(at.call(1, i / 10.0), at.call(-long, 0.012), at.call(1, (i + 1) / 10.0), at.call(0, -0.012, 0.035), 2, "ltbf")
	var crown := int(v.call("crown"))
	if crown > 0:
		var border: float = v.call("surround")
		var low := -head + border * 1.3
		var up: float = v.call("crown_high")
		var a := l - border - 0.1
		var b := -r + border + 0.1
		s.box(y, at.call(a, low), xy, at.call(b, low + 0.09, 0.2), 2, "rltbf")
		var many := {2: 2, 3: 6}.get(crown, 0) as int
		var bow := func(t: float) -> float: return 1.0 - absf(2.0 * t - 1.0) if crown == 2 else sqrt(maxf(1.0 - pow(2.0 * t - 1.0, 2.0), 0.0))
		var p := func(t: float, lift: float, z: float) -> Array: return [Vector3(t, 1, 0), at.call(a * (1.0 - t) + b * t, low + 0.09 + (up - 0.09) * bow.call(t) + lift, z)]
		var base := func(t: float) -> Array: return [Vector3(t, 1, 0), at.call(a * (1.0 - t) + b * t, low + 0.09, 0.07)]
		for i in many:
			# The raking moulding, piece by piece from left to right, and the field under it.
			var t0 := float(i) / many
			var t1 := float(i + 1) / many
			var lean := 0.4 if t1 > 0.5 else -0.4
			s.quad([base.call(t0), base.call(t1), p.call(t1, 0.0, 0.07), p.call(t0, 0.0, 0.07)], Vector3.BACK, 0)
			s.quad([p.call(t0, 0.0, 0.18), p.call(t1, 0.0, 0.18), p.call(t1, 0.08, 0.2), p.call(t0, 0.08, 0.2)], Vector3.BACK, 2)
			s.quad([p.call(t0, 0.08, 0.0), p.call(t1, 0.08, 0.0), p.call(t1, 0.08, 0.2), p.call(t0, 0.08, 0.2)], Vector3(lean, 1, 0).normalized(), 2)
			s.quad([p.call(t0, 0.0, 0.06), p.call(t1, 0.0, 0.06), p.call(t1, 0.0, 0.18), p.call(t0, 0.0, 0.18)], Vector3(-lean, -1, 0).normalized(), 2)
	var arm: float = v.call("bracket")
	if arm > 0.0 and out > 0.0:
		var under: float = -v.call("slab")
		for side in [0, 1]:
			var a := x if side else o
			var from := -r - 0.42 if side else l + 0.28
			s.box(a, at.call(from, under - arm * 0.5), a, at.call(from + 0.14, under, out * 0.72), 2, "rlbf")
			s.box(a, at.call(from, under - arm), a, at.call(from + 0.14, under - arm * 0.5, out * 0.36), 2, "rlbf")
	var steel: float = v.call("arms")
	var sheet: bool = high > 0.0 and v.call("course_out") > 0.5
	if steel > 0.0 and (sheet or v.call("hood") > 0.0):
		var far: float = v.call("course_out") if sheet else v.call("hood_out")
		var hung := o if sheet and v.call("course_at") >= 0.0 else y
		var up: float = v.call("course_at") if sheet else -head
		for i in 4:
			var t := (i + 0.5) / 4.0
			var from := l * (1.0 - t) - r * t
			# A flat bar that rises from the wall to the edge.
			for side in [-1.0, 1.0]:
				var z: float = from + side * 0.012
				s.quad([[hung + x * t, at.call(z, up - steel, 0.0)], [hung + x * t, at.call(z, up - 0.05, far * 0.92)], [hung + x * t, at.call(z, up, far * 0.92)], [hung + x * t, at.call(z, up, 0.0)]], Vector3(side, 0, 0), 3)
			s.quad([[hung + x * t, at.call(from - 0.012, up - steel, 0.0)], [hung + x * t, at.call(from + 0.012, up - steel, 0.0)], [hung + x * t, at.call(from + 0.012, up - 0.05, far * 0.92)], [hung + x * t, at.call(from - 0.012, up - 0.05, far * 0.92)]], Vector3(0, -far, steel).normalized(), 3)
	var shade: float = v.call("awning")
	if shade > 0.0:
		var drop: float = v.call("awning_drop")
		var z0 := 0.06
		var from := l - 0.12
		var to := -r + 0.12
		var hang := -head + 0.05
		for side in [1.0, -1.0]:
			var lift := 0.0 if side > 0.0 else -0.012
			s.quad([[y, at.call(from, hang - drop + lift, shade)], [xy, at.call(to, hang - drop + lift, shade)], [xy, at.call(to, hang + lift, z0)], [y, at.call(from, hang + lift, z0)]], Vector3(0, shade, drop).normalized() * side, 27)
			s.quad([[y, at.call(from, hang - drop - 0.2, shade)], [xy, at.call(to, hang - drop - 0.2, shade)], [xy, at.call(to, hang - drop, shade)], [y, at.call(from, hang - drop, shade)]], Vector3(0, 0, side), 27)
		for a in [[y, from + 0.03], [xy, to - 0.03]]: s.box(a[0], at.call(a[1] - 0.012, hang - drop - 0.02, z0), a[0], at.call(a[1] + 0.012, hang - drop + 0.004, shade), 14, "rltb")


# What people hang, stand and screw on. The shader folds away what a cell does not have.
static func _added(s: RefCounted, clear: RefCounted, v: Callable, l: float, r: float, sill: float, head: float, deep: float, out: float) -> void:
	var o := Vector3.ZERO; var x := Vector3.RIGHT; var y := Vector3.UP; var xy := Vector3(1, 1, 0)
	var at := func(a: float, b: float, c := 0.0) -> Vector3: return Vector3(a, b, c)
	# On a balcony or a loggia one stands. A window has only its sill.
	var stands := out > 0.6 or deep > 0.6
	var low := 0.02 if out > 0.6 else sill
	var edge := out if out > 0.6 else 0.0
	if stands and v.call("washing") > 0.0:
		var z := edge - 0.32
		s.box(o, at.call(l + 0.1, low + 1.86, z - 0.012), x, at.call(-r - 0.1, low + 1.884, z + 0.012), 14, "tbfk", WASHING)
		for i in 7:
			var t := (i + 0.5) / 7.0
			var mid := (l + 0.2) * (1.0 - t) - (r + 0.2) * t
			var drop: float = [0.62, 0.86, 0.5, 0.95, 0.7, 0.42, 0.8][i]
			var half: float = [0.2, 0.17, 0.24, 0.16, 0.22, 0.13, 0.19][i]
			var sway: float = [0.03, -0.02, 0.05, 0.0, -0.04, 0.02, 0.03][i]
			var p := [[at.call(t, 0), at.call(mid - half, low + 1.87 - drop, z + sway)], [at.call(t, 0), at.call(mid + half, low + 1.87 - drop, z + sway)], [at.call(t, 0), at.call(mid + half * 0.92, low + 1.87, z)], [at.call(t, 0), at.call(mid - half * 0.92, low + 1.87, z)]]
			s.quad(p, Vector3.BACK, 24, WASHING)
			s.quad(p, Vector3.FORWARD, 24, WASHING)
	if v.call("plants") > 0.0:
		var z := edge - 0.24 if stands else 0.13
		var dice := RandomNumberGenerator.new()
		dice.seed = 11
		for i in 4 if stands else 3:
			var t: float = [0.08, 0.36, 0.66, 0.93][i]
			var mid := (l + 0.18) * (1.0 - t) - (r + 0.18) * t
			var big: float = [1.0, 0.75, 1.15, 0.85][i] if stands else 0.6
			var foot := low if stands else sill
			s.box(at.call(t, 0), at.call(mid - 0.1 * big, foot, z - 0.1 * big), at.call(t, 0), at.call(mid + 0.1 * big, foot + 0.2 * big, z + 0.1 * big), 23, "rltf", PLANTS)
			for k in 26 if stands else 16:
				var turn := Basis.from_euler(Vector3(dice.randf_range(-0.7, 0.7), dice.randf_range(-1.2, 1.2), dice.randf() * TAU))
				var middle := Vector3(mid + dice.randfn(0.0, 0.09) * big, foot + (0.24 + dice.randf() * 0.4 * (1.0 if stands else 0.55)) * big, z + dice.randfn(0.0, 0.07) * big)
				var leaf := 0.062 * big * dice.randf_range(0.7, 1.5)
				# One triangle a leaf: every cell that might have pots carries them, and most fold them away.
				s.leaf([Vector3(-leaf * 0.6, -leaf * 0.5, 0), Vector3(leaf * 0.6, -leaf * 0.35, 0), Vector3(leaf * 0.1, leaf, 0)].map(func(c): return [at.call(t, 0), middle + turn * c]), (turn * Vector3.BACK + Vector3(0, 0.3, 0)).normalized(), 25, PLANTS)
	if v.call("shut") > 0.0:
		# Rolled down to a hand above the rail, at the edge of a balcony or before the glass.
		var z := edge - 0.1 if stands else minf(-deep + 0.03, 0.02)
		var p := [[y, at.call(l + 0.04, -head - 0.02 - 1.35 if stands else -head - 0.75, z)], [xy, at.call(-r - 0.04, -head - 0.02 - 1.35 if stands else -head - 0.75, z)], [xy, at.call(-r - 0.04, -head - 0.02, z)], [y, at.call(l + 0.04, -head - 0.02, z)]]
		s.quad(p, Vector3.BACK, 26, SHUT)
		s.quad(p, Vector3.FORWARD, 26, SHUT)
	if v.call("screen") > 0.0:
		var z := edge - 0.05 if stands else 0.05
		var from: float = low + v.call("rail_high") + 0.04 if stands and v.call("rail") > 0.0 else sill + 0.02
		clear.quad([[o, at.call(l + 0.02, from, z)], [x, at.call(-r - 0.02, from, z)], [xy, at.call(-r - 0.02, -head - 0.02, z)], [y, at.call(l + 0.02, -head - 0.02, z)]], Vector3.BACK, 16, SCREEN)
		for up in [0.35, 0.99]:
			s.box(o + y * up, at.call(l + 0.02, from * (1.0 - up) - head * up - 0.015, z - 0.015), x + y * up, at.call(-r - 0.02, from * (1.0 - up) - head * up + 0.015, z + 0.015), 14, "tbfk", SCREEN)


static func _body(s: RefCounted, kind: Dictionary) -> void:
	var o := Vector3.ZERO; var one := Vector3.ONE
	var slot := int(said({"wall": kind.get("slot", "wall")}, "wall"))
	match kind.body:
		"box": s.box(o, o, one, o, slot, "rltfk")
		"hip":
			# The ridge lies along x, `inset` of the length in from each end. 0 is a gable.
			var inset: float = kind.inset
			var e := 0.16
			var a := [Vector3(0, 0, 0), o]; var b := [Vector3(1, 0, 0), o]; var c := [Vector3(1, 0, 1), o]; var d := [Vector3(0, 0, 1), o]
			var p := [Vector3(inset, 1, 0.5), o]; var q := [Vector3(1.0 - inset, 1, 0.5), o]
			s.quad([d, c, q, p], Vector3(0, 1, 0.8).normalized(), 6)
			s.quad([b, a, p, q], Vector3(0, 1, -0.8).normalized(), 6)
			s.quad([a, d, p, p], Vector3(-1, 1, 0).normalized(), 6 if inset > 0.0 else 0)
			s.quad([c, b, q, q], Vector3(1, 1, 0).normalized(), 6 if inset > 0.0 else 0)
			# The eaves have a thickness and an underside.
			s.box(o, Vector3(0, -e, 0), Vector3(1, 0, 1), o, 2, "rlbfk")
		"cone":
			# Over a round house: from the middle of the box to a circle that fills it.
			var many := 24
			var e := 0.16
			var top := [Vector3(0.5, 1, 0.5), o]
			for i in many:
				var at := [i, i + 1].map(func(k: int) -> Vector3: return Vector3(0.5 + 0.5 * cos(TAU * k / many), 0, 0.5 + 0.5 * sin(TAU * k / many)))
				var out := Vector3(cos(TAU * (i + 0.5) / many), 0, sin(TAU * (i + 0.5) / many))
				var low := Vector3(0, -e, 0)
				s.quad([[at[1], o], [at[0], o], top, top], (out + Vector3.UP * 1.25).normalized(), 6)
				s.quad([[at[1], low], [at[0], low], [at[0], o], [at[1], o]], out, 2)
				s.quad([[at[0], low], [at[1], low], [Vector3(0.5, 0, 0.5), low], [Vector3(0.5, 0, 0.5), low]], Vector3.DOWN, 2)
		"shed":
			s.quad([[Vector3(0, 0, 1), o], [Vector3(1, 0, 1), o], [Vector3(1, 1, 0), o], [Vector3(0, 1, 0), o]], Vector3(0, 1, 0.3).normalized(), slot)
			s.quad([[Vector3(0, 0, 1), o], [Vector3(1, 0, 1), o], [Vector3(1, 1, 0), o], [Vector3(0, 1, 0), o]], Vector3(0, -1, -0.3).normalized(), slot)
		"lean":
			# A roof with one slope on walls of its own: it rises from z = 1 to z = 0 and is closed all round, where `shed` is a sheet on posts.
			var e := 0.16
			var a := [Vector3(0, 0, 0), o]; var b := [Vector3(1, 0, 0), o]; var c := [Vector3(1, 0, 1), o]; var d := [Vector3(0, 0, 1), o]
			var h := [Vector3(0, 1, 0), o]; var g := [Vector3(1, 1, 0), o]
			s.quad([d, c, g, h], Vector3(0, 1, 0.3).normalized(), 6)
			s.quad([b, a, h, g], Vector3.FORWARD, slot)
			s.quad([a, d, h, h], Vector3.LEFT, slot)
			s.quad([c, b, g, g], Vector3.RIGHT, slot)
			s.box(o, Vector3(0, -e, 0), Vector3(1, 0, 1), o, 2, "rlbfk")
		"mansard":
			# Four steep slopes and a lid. `inset` of the width and `inset_deep` of the depth lie behind the edge at the top.
			var i: float = kind.get("inset", 0.08)
			var j: float = kind.get("inset_deep", 0.14)
			var a := [Vector3(0, 0, 0), o]; var b := [Vector3(1, 0, 0), o]; var c := [Vector3(1, 0, 1), o]; var d := [Vector3(0, 0, 1), o]
			var e := [Vector3(i, 1, j), o]; var f := [Vector3(1.0 - i, 1, j), o]; var g := [Vector3(1.0 - i, 1, 1.0 - j), o]; var h := [Vector3(i, 1, 1.0 - j), o]
			s.quad([d, c, g, h], Vector3(0, 0.35, 1).normalized(), 6)
			s.quad([b, a, e, f], Vector3(0, 0.35, -1).normalized(), 6)
			s.quad([a, d, h, e], Vector3(-1, 0.35, 0).normalized(), 6)
			s.quad([c, b, f, g], Vector3(1, 0.35, 0).normalized(), 6)
			s.quad([h, g, f, e], Vector3.UP, 6)
			s.box(Vector3(i, 1, 1.0 - j), Vector3(-0.06, -0.1, -0.06), Vector3(1.0 - i, 1, 1.0 - j), Vector3(0.06, 0.06, 0.08), 2, "rltbf")
		"dormer":
			# A window with cheeks and a lid of its own that stands out of a slope. Its front is at z = 1.
			s.quad([[Vector3(0, 0, 1), o], [Vector3(1, 0, 1), o], [Vector3(1, 1, 1), o], [Vector3(0, 1, 1), o]], Vector3.BACK, 2)
			s.quad([[Vector3(0, 0, 1), Vector3(0.14, 0.12, 0.012)], [Vector3(1, 0, 1), Vector3(-0.14, 0.12, 0.012)], [Vector3(1, 1, 1), Vector3(-0.14, -0.14, 0.012)], [Vector3(0, 1, 1), Vector3(0.14, -0.14, 0.012)]], Vector3.BACK, 10)
			s.box(Vector3(0.5, 0, 1), Vector3(-0.03, 0.12, 0.0), Vector3(0.5, 1, 1), Vector3(0.03, -0.14, 0.03), 3, "rlf")
			s.box(Vector3(0, 0.6, 1), Vector3(0.14, -0.025, 0.0), Vector3(1, 0.6, 1), Vector3(-0.14, 0.025, 0.03), 3, "tbf")
			s.quad([[Vector3(0, 0, 0), o], [Vector3(0, 0, 1), o], [Vector3(0, 1, 1), o], [Vector3(0, 1, 0), o]], Vector3.LEFT, 6)
			s.quad([[Vector3(1, 0, 1), o], [Vector3(1, 0, 0), o], [Vector3(1, 1, 0), o], [Vector3(1, 1, 1), o]], Vector3.RIGHT, 6)
			s.box(Vector3(0, 1, 0), Vector3(-0.1, 0, 0), Vector3(1, 1, 1), Vector3(0.1, 0.09, 0.14), 2, "rltbf")
		"canopy":
			# A sheet roof on four posts, as over a roof terrace.
			for turned in [1, -1]:
				s.quad([[Vector3(0, 1, 1), Vector3(-0.3, -0.35, 0.3)], [Vector3(1, 1, 1), Vector3(0.3, -0.35, 0.3)], [Vector3(1, 1, 0), Vector3(0.3, 0, -0.2)], [Vector3(0, 1, 0), Vector3(-0.3, 0, -0.2)]], Vector3(0, turned, 0.15 * turned).normalized(), slot)
			for i in 4:
				var a := Vector3(i % 2, 0, i / 2)
				var shift := Vector3(0.1 if i % 2 == 0 else -0.1, 0, 0.1 if i < 2 else -0.1)
				s.box(a, shift - Vector3(0.04, 0, 0.04), a + Vector3.UP, shift + Vector3(0.04, -0.2 if i < 2 else -0.36, 0.04), 14, "rlfk")
		"tank":
			# A steel water tank lying on its frame.
			var n := 12
			for i in n:
				var a0 := TAU * i / n; var a1 := TAU * (i + 1) / n
				var ring := func(t: float, x: float) -> Array: return [Vector3(x, 0.6 + 0.4 * sin(t), 0.5 + 0.5 * cos(t)), o]
				var m := (a0 + a1) * 0.5
				s.quad([ring.call(a0, 0.0), ring.call(a0, 1.0), ring.call(a1, 1.0), ring.call(a1, 0.0)], Vector3(0, sin(m), cos(m)), 14)
				for x in [0.0, 1.0]:
					s.quad([ring.call(a0, x), ring.call(a1, x), [Vector3(x, 0.6, 0.5), Vector3(-0.12 + 0.24 * x, 0, 0)], [Vector3(x, 0.6, 0.5), Vector3(-0.12 + 0.24 * x, 0, 0)]], Vector3(-1.0 + 2.0 * x, 0, 0), 14)
			for x in [0.15, 0.85]: s.box(Vector3(x, 0, 0.1), Vector3(-0.03, 0, 0), Vector3(x, 0.35, 0.9), Vector3(0.03, 0, 0), 14, "rlfk")
