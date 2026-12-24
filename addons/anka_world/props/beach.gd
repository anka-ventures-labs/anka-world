extends RefCounted
## What people bring to a beach: parasols, towels, folding chairs, cool boxes and surfboards.
##
##   Beach.lay(self, things, ground)          # ground.call(Vector2(x, z)) -> height, NAN where nothing may lie
##       things: [{"what": "parasol", "at": [x, z], "yaw": 0.4, "across": 2.0, "colours": ["2f6fb0", "f2efe6"]}, ...]
##
## Everything within one square becomes one mesh with two surfaces, cloth and hard parts, so a full beach costs a few draws and not a few hundred.
## What stands where comes from the caller: tools/measuring/scattered.py reads it off an aerial photograph. Sizes left out are the usual ones, in metres.
## Yaw 0 looks north, towards -Z: a sitter looks ahead, a board's nose and a towel's head point there.

const Shapes := preload("shapes.gd")
const STEEL := Color("8b8f92")
const SAG := 0.035

## Things that are hard to get past, as a radius to keep off. A towel stops nobody.
const STOPS := {"parasol": 0.1, "chair": 0.34, "box": 0.3}


# A towel over the edge of the ground would hang in the air.
static func _rests(thing: Dictionary, at: Vector2, ground: Callable) -> bool:
	if is_nan(ground.call(at)): return false
	if thing.what != "towel": return true
	var size := Vector2(thing.get("wide", 0.8), thing.get("long", 1.6)) * 0.56
	for x in [-1.0, 0.0, 1.0]:
		for z in [-1.0, 0.0, 1.0]:
			if is_nan(ground.call(at + Vector2(x * size.x, z * size.y).rotated(-thing.get("yaw", 0.0)))): return false
	return true


## The things as meshes under `parent`, one for each square of `cell` metres, seen from as far as `far`. Returns what lies there: the rows with ground under them.
static func lay(parent: Node3D, things: Array, ground: Callable, cell := 40.0, far := 320.0) -> Array:
	var squares := {}
	var laid := []
	for thing in things:
		var at := Vector2(thing.at[0], thing.at[1])
		if not _rests(thing, at, ground): continue
		var key := Vector2i((at / cell).floor())
		if not squares.has(key): squares[key] = []
		squares[key].append(thing)
		laid.append(thing)
	var cloth := ShaderMaterial.new()
	cloth.shader = preload("sailcloth.gdshader")
	var hard := StandardMaterial3D.new()
	hard.vertex_color_use_as_albedo = true
	hard.roughness = 0.42
	for key in squares:
		var middle := (Vector2(key) + Vector2.ONE * 0.5) * cell
		var part := MeshInstance3D.new()
		part.position = Vector3(middle.x, ground.call(Vector2(squares[key][0].at[0], squares[key][0].at[1])), middle.y)
		part.mesh = build(squares[key], ground, part.position, cloth, hard)
		part.visibility_range_end = far
		parent.add_child(part)
	return laid


## One mesh of many things, measured from `origin`. Surface 0 is the cloth and surface 1 what is hard, where there is any.
static func build(things: Array, ground: Callable, origin := Vector3.ZERO, cloth: Material = null, hard: Material = null) -> ArrayMesh:
	var soft := Shapes.new()
	var firm := Shapes.new()
	for thing in things:
		var at := Vector2(thing.at[0], thing.at[1])
		var frame := Transform3D(Basis(Vector3.UP, thing.get("yaw", 0.0)), Vector3(at.x, ground.call(at), at.y) - origin)
		var colours: Array = thing.get("colours", ["d8d2c4"])
		var tints: Array = colours.map(func(c): return Color(c))
		match thing.what:
			"parasol": parasol(soft, firm, frame, tints, thing.get("across", 2.0), thing.get("lean", 0.0))
			"towel": towel(soft, frame, tints, Vector2(thing.get("wide", 0.8), thing.get("long", 1.6)), func(p: Vector2) -> float: return ground.call(p + Vector2(origin.x, origin.z)) - origin.y)
			"chair": chair(soft, firm, frame, tints[0])
			"box": box(firm, frame, tints)
			"board": board(firm, frame, tints, thing.get("long", 2.75), thing.get("wide", 0.57))
			_: push_error("Nobody brings this to a beach: " + str(thing.what))
	var mesh := ArrayMesh.new()
	soft.add_to(mesh, cloth)
	firm.add_to(mesh, hard)
	return mesh


## Eight panels between eight ribs, coloured in turn, with a hem that hangs. `lean` tips the upper half ahead, in radians, about the joint in the pole.
static func parasol(cloth: Shapes, hard: Shapes, frame: Transform3D, tints: Array, across := 2.0, lean := 0.0) -> void:
	var r := across * 0.5
	var rise := r * 0.42
	var rim := 1.72 if across < 2.6 else 1.95
	var joint := frame * Vector3(0, 1.15, 0)
	var top := Transform3D(frame.basis * Basis(Vector3.RIGHT, -lean), joint)
	var tip := Vector3(0, rim - 1.15 + rise, 0)
	hard.tube([frame * Vector3(0, -0.1, 0), joint, top * (tip + Vector3.UP * 0.09)], [0.017, 0.016, 0.011], 8, Color("d9d9d4"))
	var rib := func(k: int, u: float) -> Vector3:
		var a := TAU * k / 8.0
		return Vector3(cos(a) * r * u, tip.y - rise * pow(u, 1.55), sin(a) * r * u)
	for k in 8:
		var rows := []
		for j in 7:
			var row := PackedVector3Array()
			# The last row is the hem.
			var u := [0.0, 0.2, 0.42, 0.64, 0.84, 1.0, 1.0][j] as float
			for i in 5:
				var v := i / 4.0
				# Cloth stretched between two ribs hangs a little in the middle.
				var p: Vector3 = rib.call(k, u).lerp(rib.call(k + 1, u), v) - Vector3.UP * SAG * r * u * 4.0 * v * (1.0 - v)
				if j == 6: p += Vector3(0, -0.13 + 0.02 * cos(TAU * v), 0) + Vector3(p.x, 0, p.z) * 0.012
				row.append(top * p)
			rows.append(row)
		cloth.skin(rows, tints[k % tints.size()])
		var line := PackedVector3Array()
		for u in [0.04, 0.5, 1.0]: line.append(top * (rib.call(k, u) - Vector3.UP * 0.012))
		hard.tube(line, [0.0035], 4, STEEL)
		# The stay from the slide on the pole to the rib.
		hard.tube([top * Vector3(0, tip.y - rise * 1.05, 0), top * (rib.call(k, 0.5) - Vector3.UP * 0.014)], [0.003], 4, STEEL)


## Lies on the ground as it is, creased, with a corner turned up here and there. The colours are bands across it.
static func towel(cloth: Shapes, frame: Transform3D, tints: Array, size: Vector2, ground: Callable) -> void:
	var bands := tints.size()
	# Two rows to a band's edge keep it sharp.
	var each := maxi(2, ceili(18.0 / bands))
	var number := fposmod(sin(frame.origin.x * 12.9 + frame.origin.z * 78.2) * 437.6, 100.0)
	var crease := FastNoiseLite.new()
	crease.seed = int(number * 100.0)
	crease.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	crease.frequency = 1.5
	crease.domain_warp_enabled = true
	crease.domain_warp_amplitude = 0.35
	crease.domain_warp_frequency = 1.1
	var corner := int(number) % 6
	var rows := []
	var colours := []
	for b in bands:
		for e in each + 1:
			var row := PackedVector3Array()
			var dye := PackedColorArray()
			var v := (b + float(e) / each) / bands
			for i in 13:
				var u := i / 12.0
				var x := (u - 0.5) * size.x
				var z := (v - 0.5) * size.y
				# Creases run where the noise crosses nought, and pull the edge in a little.
				var fold := pow(1.0 - minf(1.0, absf(crease.get_noise_2d(x, z)) * 5.0), 3.0)
				var bulge := maxf(0.0, crease.get_noise_2d(x * 0.8 + 31.0, z * 0.8))
				x += 0.05 * crease.get_noise_2d(z * 1.3, 7.0) - 0.012 * fold * signf(x)
				z += 0.05 * crease.get_noise_2d(x * 1.3, 19.0) - 0.012 * fold * signf(z)
				var lift := 0.012 + 0.03 * fold + 0.045 * bulge
				# One corner in four or so lies folded over.
				var off := Vector2(u if corner & 1 else 1.0 - u, v if corner & 2 else 1.0 - v) * size
				var over := maxf(0.0, 0.32 - off.x - off.y) if corner < 4 else 0.0
				if over > 0.0:
					var back := Vector2(-1.0 if corner & 1 == 0 else 1.0, -1.0 if corner & 2 == 0 else 1.0)
					x += back.x * over
					z += back.y * over
					lift += 0.03 * minf(1.0, over * 12.0)
				var p := frame * Vector3(x, 0, z)
				var high: float = ground.call(Vector2(p.x, p.z))
				row.append(Vector3(p.x, (frame.origin.y if is_nan(high) else high) + lift, p.z))
				# Loops of cotton lie this way and that.
				var worn: float = 0.93 + 0.14 * crease.get_noise_2d(x * 9.0, z * 9.0) - 0.16 * fold
				var tint: Color = tints[b]
				dye.append(Color(tint.r * worn, tint.g * worn, tint.b * worn))
			rows.append(row)
			colours.append(dye)
	cloth.skin(rows, Color.WHITE, false, colours, -1.0)


## The folding kind with crossed legs and a slung seat, for somebody whose seat is 0.46 m high. The sitter's hips are over the origin.
static func chair(cloth: Shapes, hard: Shapes, frame: Transform3D, tint: Color) -> void:
	var w := 0.27
	var ahead := -0.27
	var back := 0.2
	var tube := func(a: Vector3, b: Vector3) -> void: hard.tube([frame * a, frame * b], [0.009], 6, STEEL.darkened(0.55))
	for side in [-1.0, 1.0]:
		# Crossed legs ahead, behind and at the side.
		tube.call(Vector3(side * w, 0.0, ahead - 0.03), Vector3(-side * w, 0.5, ahead))
		tube.call(Vector3(side * w, 0.0, back + 0.05), Vector3(-side * w, 0.5, back))
		tube.call(Vector3(side * w, 0.0, ahead - 0.03), Vector3(side * w, 0.5, back))
		tube.call(Vector3(side * w, 0.0, back + 0.05), Vector3(side * w, 0.5, ahead))
		tube.call(Vector3(side * w, 0.0, ahead - 0.03), Vector3(side * w * 1.12, 0.68, ahead + 0.02))
		tube.call(Vector3(side * w, 0.3, back + 0.03), Vector3(side * w * 1.04, 0.95, back + 0.15))
		# The strap for the arm.
		var arm := []
		for i in 5:
			var v := i / 4.0
			var z := lerpf(ahead - 0.02, back + 0.1, v)
			var y := lerpf(0.68, 0.7, v) - 0.05 * 4.0 * v * (1.0 - v)
			arm.append(PackedVector3Array([frame * Vector3(side * w * 1.1 - 0.035, y, z), frame * Vector3(side * w * 1.1 + 0.035, y, z)]))
		cloth.skin(arm, tint, false, [], -1.0)
	var seat := []
	for j in 6:
		var row := PackedVector3Array()
		var v := j / 5.0
		for i in 7:
			var u := i / 3.0 - 1.0
			row.append(frame * Vector3(u * w, 0.5 - (0.045 + 0.03 * sin(PI * v)) * (1.0 - u * u), lerpf(ahead, back, v)))
		seat.append(row)
	cloth.skin(seat, tint, false, [], -1.0)
	var rest := []
	for j in 6:
		var row := PackedVector3Array()
		var v := j / 5.0
		for i in 7:
			var u := i / 3.0 - 1.0
			row.append(frame * Vector3(u * w * 1.03, lerpf(0.46, 0.94, v), lerpf(back, back + 0.15, v) + 0.06 * (1.0 - u * u)))
		rest.append(row)
	cloth.skin(rest, tint, false, [], -1.0)


## A cool box: the tub, the lid over it and a handle.
static func box(hard: Shapes, frame: Transform3D, tints: Array) -> void:
	hard.bar(frame * Transform3D(Basis.IDENTITY, Vector3(0, 0.15, 0)), Vector3(0.52, 0.32, 0.33), tints[0], 0.03)
	hard.bar(frame * Transform3D(Basis.IDENTITY, Vector3(0, 0.34, 0)), Vector3(0.55, 0.07, 0.36), tints[1] if tints.size() > 1 else Color("eceae4"), 0.025)
	hard.tube([frame * Vector3(-0.28, 0.27, 0), frame * Vector3(-0.27, 0.41, 0), frame * Vector3(0.27, 0.41, 0), frame * Vector3(0.28, 0.27, 0)], [0.011], 6, Color("eceae4"))


## A surfboard on its deck, as one lays it so that the sun does not melt the wax: its bottom and the fins are up. A second colour paints the rails.
static func board(hard: Shapes, frame: Transform3D, tints: Array, long := 2.75, wide := 0.57) -> void:
	var rows := []
	var colours := []
	for j in 17:
		var v := j / 16.0
		# Half width from nose to tail: round ahead, narrower and cut off behind.
		var half := wide * 0.5 * pow(sin(PI * clampf(lerpf(0.0, 0.88, pow(v, 0.8)), 0.0, 1.0)), 0.55)
		var thick := 0.075 * pow(sin(PI * clampf(lerpf(0.05, 0.93, v), 0.0, 1.0)), 0.5)
		# Turned over, nose and tail bend down.
		var y := 0.115 - 0.1 * pow(absf(v - 0.55) / 0.55, 2.4)
		var ring := PackedVector3Array()
		var dye := PackedColorArray()
		for k in 15:
			var a := TAU * k / 14.0
			var x := signf(cos(a)) * pow(absf(cos(a)), 0.55) * half
			ring.append(frame * Vector3(x, y + signf(sin(a)) * pow(absf(sin(a)), 0.9) * thick * 0.5, (v - 0.5) * long))
			dye.append(tints[1] if tints.size() > 1 and absf(x) > half * 0.86 else tints[0])
		rows.append(ring)
		colours.append(dye)
	hard.skin(rows, tints[0], true, colours)
	var fin := PackedVector2Array([Vector2(-0.09, 0.0), Vector2(0.03, 0.12), Vector2(0.1, 0.2), Vector2(0.12, 0.2), Vector2(0.08, 0.1), Vector2(0.07, 0.0)])
	hard.plate(frame * Transform3D(Basis.IDENTITY, Vector3(0, 0.11, long * 0.5 - 0.3)), fin, 0.009, Color("2b2d30"), 0.003)
