extends Node3D
## The edge of a street: gutter, kerb and pavement along a line, with the kerb lowered where one drives over it and painted where nobody may stop.
##
##   var kerb := Kerb.new()
##   kerb.finish = {"colour": Color("b9b5ab"), "scan": {"grain": texture, "metres": 1.6}}
##   if kerb.open("res://data/kerb.json"): add_child(kerb)
##   feet.y = kerb.height(x, z)                    # NAN beside it
##
## kerb.json, metres along the line and out from it:
##   line     [[x, z], ...], first   what the beginning of the line is called
##   style    a name of kerb_standards.json and whatever differs from it: `walk` how broad the pavement is behind the kerb, `cross` how much it rises to its back
##   sides    {"left": {"at": 12.5, "runs": [[from, to], ...], "drops": [[from, to] or [from, to, "domes"], ...],
##             "paint": [{"from", "to", "colour": "red", "left": 0.6}, ...]}, "right": {...}}
## tools/streets/kerbs.py reads drops and paint off an aerial photograph. `left` is the share of the paint that is still there. A drop with domes is one for people, with
## the yellow bumps that a cane or a foot can feel. The road at the edge of the gutter is height 0, and to the left is the left of whoever goes along the line.

const Look := preload("kerb.gdshader")
const Lot := preload("lot.gd")
const STANDARDS := "res://addons/anka_world/streets/kerb_standards.json"
const USUAL := {"like": "caltrans A2-6", "walk": 2.4, "cross": 0.015, "stone": 3.0, "slab": 1.5}
const PAINTS := {"red": Color("a5322c"), "yellow": Color("d3a01f"), "white": Color("dcdad2"), "blue": Color("3a6fa8"), "green": Color("4c8a55")}
const DOMES := [0.16, 1.07]     # metres from the face, three feet deep
const PIECE := 144.0            # metres of street in one mesh
const STEP := 3.0
enum {GUTTER, STONE, WALK, BUMPS, SIDE}

## `colour` of the pavement, `tones` how light gutter, kerb and pavement are against that, `scan` {"grain", "metres"}, `strength` as for lot.gd.
var finish := {"colour": Color("b4b0a6")}
## How far away it is drawn.
var reach := 900.0
var style := {}
var material := ShaderMaterial.new()
var plan := {}
var _line := PackedVector2Array()
var _along := PackedFloat32Array()
var _ground: TriangleMesh
var _top := 1.0
var _pieces: Array = []


static func style_of(words: Dictionary) -> Dictionary:
	var known: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(STANDARDS))
	var full := USUAL.merged(words, true)
	return known.get(full.like, {}).merged(full, true)


## How high the ground is `out` metres behind the foot of the kerb's face and `aside` metres along it from the nearest lowered part, INF where there is none.
static func level(how: Dictionary, out: float, aside: float) -> float:
	var whole: float = how.rise - how.dip + how.cross * maxf(out - how.batter, 0.0)
	if aside >= how.wing: return whole
	var lowered: float = how.lip - how.dip + how.ramp * maxf(out - how.batter, 0.0) + maxf(aside, 0.0) * (how.rise - how.lip) / how.wing
	return minf(whole, lowered)


func open(path: String) -> bool:
	var read_ = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not read_ is Dictionary or not setup(read_): return false
	draw()
	return true


## Only the ground, for a game without a picture or before there is one. False if the plan makes no sense, and then it says why.
func setup(words: Dictionary) -> bool:
	if not words.has_all(["line", "sides"]) or words.line.size() < 2:
		push_error("A kerb without a line or without sides")
		return false
	plan = words
	style = style_of(plan.get("style", {}))
	_line.clear()
	_along.clear()
	var far: float = plan.get("first", 0.0)
	for p in plan.line:
		var at := Vector2(p[0], p[1])
		if not _line.is_empty(): far += at.distance_to(_line[-1])
		_line.append(at)
		_along.append(far)
	_pieces.clear()
	var soil := PackedVector3Array()
	_top = -INF
	for side in plan.sides:
		if side not in ["left", "right"]:
			push_error("A kerb is left or right, and not " + str(side))
			return false
		var row: Dictionary = plan.sides[side]
		for run in row.get("runs", [[_along[0], _along[-1]]]):
			if run[1] <= run[0] or run[0] < _along[0] - 0.01 or run[1] > _along[-1] + 0.01:
				push_error("The %s kerb from %s to %s does not lie on a line from %s to %s" % [side, run[0], run[1], _along[0], _along[-1]])
				return false
			_lay(row, 1.0 if side == "left" else -1.0, run[0], run[1], soil)
	if soil.is_empty(): return false
	_ground = TriangleMesh.new()
	return _ground.create_from_faces(soil)


## The height of gutter, kerb and pavement, NAN beside them.
func height(x: float, z: float) -> float:
	if _ground == null: return NAN
	for aside in [Vector3.ZERO, Vector3(0.007, 0, 0.004), Vector3(-0.004, 0, 0.007), Vector3(-0.007, 0, -0.004), Vector3(0.004, 0, -0.007)]:
		var hit := _ground.intersect_ray(Vector3(x, _top + 1.0, z) + aside, Vector3.DOWN)
		if hit: return hit.position.y
	return NAN


func draw() -> void:
	for node in get_children():
		remove_child(node)
		node.queue_free()
	material.shader = Look
	material.set_shader_parameter("colour", finish.get("colour", Color("b4b0a6")))
	material.set_shader_parameter("strength", finish.get("strength", 0.6))
	material.set_shader_parameter("tones", finish.get("tones", Vector3(0.7, 0.92, 1.0)))
	material.set_shader_parameter("joints", Vector3(style.slab, style.stone, style.batter + style.top))
	var scan: Dictionary = finish.get("scan", {})
	if scan.has("grain"):
		material.set_shader_parameter("grain", scan.grain)
		material.set_shader_parameter("mean", scan.get("mean", Lot.mean_of(scan.grain)))
		material.set_shader_parameter("metres", scan.get("metres", 2.0))
	for piece in _pieces:
		var node := MeshInstance3D.new()
		node.name = "kerb_%d" % get_child_count()
		node.mesh = piece.mesh()
		node.material_override = material
		node.visibility_range_end = reach
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)


## Every drawn frame, 0 to 1. `wetness` for what lies there after a shower.
func weather(rain: float, wetness := rain) -> void:
	material.set_shader_parameter("wet", wetness)
	material.set_shader_parameter("falling", rain)
	if rain > 0.0: material.set_shader_parameter("seconds", fmod(Time.get_ticks_msec() * 0.001, 600.0))


## Where a place along the street and `out` metres from its middle lies, to the left counting up.
func at(along: float, left: float) -> Vector2:
	var i := clampi(_along.bsearch(along) - 1, 0, _line.size() - 2)
	return _line[i].lerp(_line[i + 1], (along - _along[i]) / maxf(_along[i + 1] - _along[i], 1e-6)) + _leftwards(i, along) * left


# Between two stretches of the line the kerb goes round the corner, not over it.
func _leftwards(i: int, along: float) -> Vector2:
	var own := (_line[i + 1] - _line[i]).normalized()
	var share := (along - _along[i]) / maxf(_along[i + 1] - _along[i], 1e-6)
	var other := (_line[i] - _line[i - 1]).normalized() if share < 0.5 and i > 0 else ((_line[i + 2] - _line[i + 1]).normalized() if share >= 0.5 and i + 2 < _line.size() else own)
	var way := own.slerp((own + other).normalized(), absf(share - 0.5) * 2.0) if own.dot(other) > -0.9 else own
	return Vector2(way.y, -way.x)


# How far along the street it is from here to the nearest lowered kerb.
static func _aside(drops: Array, along: float) -> float:
	var near := INF
	for drop in drops: near = minf(near, maxf(maxf(drop[0] - along, along - drop[1]), 0.0))
	return near


func _lay(row: Dictionary, sign_: float, from: float, to: float, soil: PackedVector3Array) -> void:
	var drops: Array = row.get("drops", []).filter(func(drop): return drop[1] > from and drop[0] < to)
	# Where something changes there is a row of points, and between those one every few metres.
	var marks := [from, to]
	for drop in drops:
		for share in [1.0, 0.66, 0.33, 0.0]: marks.append_array([drop[0] - share * style.wing, drop[1] + share * style.wing])
	var paint: Array = row.get("paint", [])
	for run in paint: marks.append_array([run.from, run.to])
	for k in range(floori(from / STEP) + 1, ceili(to / STEP)): marks.append(k * STEP)
	for s in _along: marks.append(s)
	marks = marks.filter(func(s): return s >= from and s <= to)
	marks.sort()
	var rows := [from]
	for s in marks: if s > rows[-1] + 0.02: rows.append(s)
	if to - rows[-1] < 0.03: rows[-1] = to
	var piece: Piece
	var full: float = style.batter + style.top
	var back: float = full + style.walk
	# Where the way up from the road reaches the pavement.
	var crest: float = style.batter + (style.rise - style.lip) / maxf(style.ramp - style.cross, 0.01)
	for i in rows.size() - 1:
		var a: float = rows[i]
		var b: float = rows[i + 1]
		var middle := (a + b) * 0.5
		if piece == null or floori(middle / PIECE) != piece.key:
			piece = Piece.new()
			piece.key = floori(middle / PIECE)
			_pieces.append(piece)
		var near := _aside(drops, middle)
		var low: bool = near < style.wing
		var bumps: bool = near == 0.0 and drops.any(func(drop): return drop.size() > 2 and drop[2] == "domes" and middle > drop[0] and middle < drop[1])
		var dye := Color(0, 0, 0, 0)
		for run in paint:
			if middle > run.from and middle < run.to:
				dye = (PAINTS[run.colour] if PAINTS.has(run.colour) else Color(run.colour)).srgb_to_linear()
				dye.a = run.get("left", 1.0)
		# Metres behind the foot of the face.
		var outs := [full, back]
		if low:
			for share in [0.25, 0.45, 0.65, 0.82, 1.0]: if share * crest > full + 0.03 and share * crest < back - 0.05: outs.append(share * crest)
		if bumps: outs.append_array(DOMES)
		outs.sort()
		var ends := [a, b]
		var asides := ends.map(func(s): return _aside(drops, s))
		var over := func(out: float, k: int) -> Vector3:
			var p := at(ends[k], sign_ * (row.at + out))
			return Vector3(p.x, level(style, out, asides[k]), p.y)
		var flat := func(out: float, y: float, k: int) -> Vector3:
			var p := at(ends[k], sign_ * (row.at + out))
			return Vector3(p.x, y, p.y)
		# From the road up: gutter, face, its rounded edge, the kerb's top and the pavement.
		var road := [flat.call(-style.gutter, 0.0, 0), flat.call(-style.gutter, 0.0, 1)]
		var foot := [flat.call(0.0, -style.dip, 0), flat.call(0.0, -style.dip, 1)]
		var edge := []
		var crown := []
		for k in 2:
			var top: Vector3 = over.call(style.batter, k)
			var soft := minf(style.round, (top.y + style.dip) * 0.5)
			edge.append(flat.call(maxf(style.batter - soft * 0.25, 0.0), top.y - soft, k))
			var inward: Vector3 = over.call(style.batter + soft, k)
			crown.append(inward)
		var none := Color(0, 0, 0, 0)
		piece.quad(road, foot, ends, -style.gutter, 0.0, none, GUTTER, near, sign_)
		piece.quad(foot, edge, ends, 0.0, edge[0].y + style.dip, dye, SIDE, near, sign_)
		piece.quad(edge, crown, ends, edge[0].y + style.dip, edge[0].y + style.dip + 0.02, dye, SIDE, near, sign_, true)
		_soil(soil, road, foot)
		_soil(soil, foot, edge)
		_soil(soil, edge, crown)
		var last: Array = crown
		var at_: float = style.batter + style.round
		for out in outs:
			if out <= at_ + 0.004: continue
			var next := [over.call(out, 0), over.call(out, 1)]
			var kind := STONE if out <= full + 0.001 else WALK
			if bumps and at_ >= DOMES[0] - 0.001 and out <= DOMES[1] + 0.001: kind = BUMPS
			piece.quad(last, next, ends, at_, out, dye if kind == STONE else none, kind, near, sign_)
			_soil(soil, last, next)
			last = next
			at_ = out
		# Nobody looks under it.
		var under: Array = last.map(func(p): return p + Vector3.DOWN * 0.25)
		piece.quad(last, under, ends, back, back + 0.25, none, WALK, near, sign_)
		for end in ([0] if i == 0 else []) + ([1] if i == rows.size() - 2 else []): _close(piece, end, ends[end], row, sign_, asides[end])


# The end of a run, seen from beyond it.
func _close(piece: Piece, end: int, along: float, row: Dictionary, sign_: float, aside: float) -> void:
	var steps := [style.batter, style.batter + style.top, style.batter + style.top + style.walk]
	for i in 2:
		var pair := []
		for out in [steps[i], steps[i + 1]]:
			var p := at(along, sign_ * (row.at + out))
			pair.append(Vector3(p.x, level(style, out, aside), p.y))
		piece.quad([pair[0], pair[1]], [pair[0] + Vector3.DOWN * 0.3, pair[1] + Vector3.DOWN * 0.3], [steps[i], steps[i + 1]], 0.0, 0.3, Color(0, 0, 0, 0), WALK, INF, -sign_ if end == 1 else sign_)


func _soil(soil: PackedVector3Array, a: Array, b: Array) -> void:
	for p in [a[0], b[0], b[1], a[0], b[1], a[1]]:
		soil.append(p)
		_top = maxf(_top, p.y)


class Piece:
	var key := 0
	var at := PackedVector3Array()
	var out := PackedVector3Array()
	var lay := PackedVector2Array()
	var what := PackedVector2Array()
	var dye := PackedColorArray()

	# Between two rows of two points each, `a` nearer to the road, both along the street.
	func quad(a: Array, b: Array, ends: Array, from: float, to: float, colour: Color, kind: int, near: float, sign_: float, soft := false) -> void:
		var up: Vector3 = ((b[1] - a[0]) as Vector3).cross(b[0] - a[1]).normalized() * sign_
		if up.is_zero_approx(): return
		var corners := [a[0], b[0], b[1], a[1]]
		var places := [Vector2(ends[0], from), Vector2(ends[0], to), Vector2(ends[1], to), Vector2(ends[1], from)]
		for k in ([0, 1, 2, 0, 2, 3] if sign_ > 0.0 else [0, 2, 1, 0, 3, 2]):
			at.append(corners[k])
			# A rounded edge goes over from the face to the top.
			out.append((up + Vector3.UP * (0.8 if k in [1, 2] else -0.5)).normalized() if soft else up)
			lay.append(places[k])
			what.append(Vector2(kind, 1.0 if near == 0.0 else 0.0))
			dye.append(colour)

	func mesh() -> ArrayMesh:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = at
		arrays[Mesh.ARRAY_NORMAL] = out
		arrays[Mesh.ARRAY_TEX_UV] = lay
		arrays[Mesh.ARRAY_TEX_UV2] = what
		arrays[Mesh.ARRAY_COLOR] = dye
		var made := ArrayMesh.new()
		made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		return made
