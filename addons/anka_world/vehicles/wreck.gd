extends RefCounted
## What blows have done to one car: how far its metal went in, which panes, lamps and tyres are gone, and how it drives after that. It draws nothing: car.gd wears it, and whoever wants to know
## where a place of the car is now asks `at()`.
##
##   var wreck := Wreck.new("res://assets/cars/model_y")
##   car.wear(wreck)                                                   # from now on it shows
##   wreck.press(Vector3(0, 0.5, -2.4), Vector3.BACK, energy)          # joules that are left in the metal, in the car's own space: something came from the front
##   wreck.hit(blow, place)                                            # a blow of ../blow.gd on a car that stands at `place`
##   wreck.limits()                                                    # {top, drag, pull, dead} for whoever drives it
##   wreck.heal(); wreck.state(); wreck.restore(state)
##
## The metal: a thing as wide as `wide` is pressed in until the work is done. Each metre of the car's width gives way with A + B * depth newtons, the rule by which crashes are reconstructed
## (Campbell 1974, CRASH3), so 56 km/h into a wall takes 41 cm off the nose of a Model Y as in its test. Behind what is pressed the car is squeezed over three times that depth, but not beyond the
## windscreen as long as there is room before it. See README.md for the tests.

const Bodywork := preload("../dressing/bodywork.gd")
const Folder := preload("folder.gd")

signal changed
## what: "tempered", "laminated", "lens", "tyre". `box` in the car's space.
signal broke(what: String, box: AABB)

enum {FRONT, REAR, LEFT, RIGHT, TOP}
# Newtons a metre of width, and newtons a metre of width for each metre of depth. A sheet's `crush` has a car's own: {"front": [A, B]}.
# front: mean of 2,072 barrier tests 1973 to 2014, 83.8 kg/cm and 12.2 kg/cm2 (J. S. Held, as quoted by a search; spread 27 and 5.9). The Model Y's own test gives 83.3e3 and 1.227e6.
# rear: from one car that a barrier of 1797 kg struck at 47.8 km/h, 14.1 cm deep (NHTSA test 5088). STAND-IN for all others.
# side: from what is left for the car in one test at 62 km/h, 19 cm deep (NHTSA test 10083). ESTIMATE. top: ESTIMATE.
const CRUSH := {"front": [82.2e3, 1.197e6], "rear": [117e3, 2.55e6], "side": [60e3, 0.5e6], "top": [30e3, 0.4e6]}
# Those numbers are for a car as flat as a box. Ours curve away at their corners, so they take this much more for the same depth: fitted to the same three tests.
const CURVED := {"front": 1.3, "rear": 0.75, "side": 0.66, "top": 1.0}
const NAMES := ["front", "rear", "side", "side", "top"]
const STEP := 0.18 # metres between the places of the grid, about
const SQUEEZED := 3.7 # times the depth, along the car: the front axle of the Model Y went back 9.5 cm of 41
const TIGHT := 0.65 # metal cannot be squeezed by more than this share. ESTIMATE
const DRAGS := [0.6, 0.6, 0.5, 0.5, 1.2] # share of the depth that is lost a metre to the side of what was pressed. The sides from test 10083, the others ESTIMATE
const NARROW := 1.7 # the same for a post. ESTIMATE
const HANGS := [0.6, 0.6, 1.6, 1.6, 1.2] # and a metre up or down
const RAILS := Vector2(0.25, 0.75) # metres above the road between which nearly all the strength of a car lies. ESTIMATE
const BEHIND := 0.25 # metres. ESTIMATE
const LIFT := 0.8 # of the height that a bonnet would fold up to if it had one crease. From the photographs of test 11288
const LID := 0.76 # of the car's half width that the bonnet reaches. From the photographs
const SPLITS := 0.015 # metres by which the frame of a pane has to be bent before it cracks. None did with the nose 41 cm in, small cracks came with 58 cm, in another car (tests 11288 and 14439)
const BURSTS := 0.06 # the same for a side window: that of the driver broke with its sill 10.7 cm in and its top 1 cm
const LAMP := 0.05 # ESTIMATE
const TAP := 5.0 # J on a pane of a side window. ESTIMATE
const ROOM := 0.05 # metres between a tyre and what has been pushed against it. ESTIMATE
const SAG := 0.075 # metres that a wheel without air stands lower. ESTIMATE
const TYRE := 0.3 # metres of bending across a wheel that tear its tyre. ESTIMATE
const SKIN := 190e3 # N/m of a door's skin pressed in at one place: 4 cm for 150 J. ESTIMATE
const DOOR := 0.16 # metres that a panel can go in before it lies on what is behind it. ESTIMATE
const POPS := 8.0 # J after which it springs back into its shape. ESTIMATE
const PANEL := 12.0 # kg of a door's skin that a blast sets in motion. ESTIMATE
const MOST := 2.5 # m/s2 that broken wheels hold it back at most: it can always pull itself free. ESTIMATE
const ENDS := 0.3 # metres into the front after which it drives no more. ESTIMATE: airbags fire far below that, and an electric car then cuts its battery off

var folder := ""
var form: Dictionary
## Metres that the nose, tail, left, right and roof are in, at most.
var depth := PackedFloat32Array([0, 0, 0, 0, 0])
## Numbers of the panes and lamps in `form` that are gone.
var gone := {}
## Cracks in what holds together: Vector4(place, how far they run).
var cracks: Array[Vector4] = []
## Wheels without air, by name.
var flat := {}
## False for a game in which a car always drives on, however slowly.
var mortal := true
var _k := [] # five faces, what was pressed at each place of each
var _field := PackedFloat32Array() # x, y, z, w of each place of the grid
var _picture: ImageTexture3D
static var _forms := {}


func _init(of := "") -> void:
	if of: setup(of)


func setup(of: String) -> void:
	folder = of
	form = shape_of(of)
	heal()


## Whole again.
func heal() -> void:
	_k.clear()
	for face in 5:
		var none := PackedFloat32Array()
		none.resize(_columns(face).x * _columns(face).y)
		_k.append(none)
	depth.fill(0.0)
	gone.clear()
	cracks.clear()
	flat.clear()
	_field.clear()
	changed.emit()


func whole() -> bool: return _field.is_empty() and gone.is_empty() and cracks.is_empty() and flat.is_empty()


## For a saved game, and back.
func state() -> Dictionary: return {} if whole() else {"pressed": _k.duplicate(true), "depth": depth.duplicate(), "gone": gone.keys(), "cracks": cracks.duplicate(), "flat": flat.keys()}


func restore(from: Dictionary) -> void:
	heal()
	if from.is_empty(): return
	var pressed: Array = from.get("pressed", [])
	# A grid of another size is that of another car, or of the same after its model changed.
	if pressed.size() == 5 and range(5).all(func(i): return pressed[i].size() == _k[i].size()):
		_k = pressed.duplicate(true)
		depth = PackedFloat32Array(from.get("depth", depth))
	for i in from.get("gone", []): if i < form.panes.size(): gone[i] = true
	cracks.assign(from.get("cracks", []))
	for key in from.get("flat", []): flat[key] = true
	_bend()
	changed.emit()


# --- the blows

## A blow as blow.gd has it, on a car that stands at `place` (its transform). Says what came of it: {crush, broke: [what], flat: [wheel]}.
func hit(blow: Dictionary, place: Transform3D) -> Dictionary:
	var to := place.affine_inverse()
	var at := to * (blow.at as Vector3)
	var way := (to.basis * (blow.way as Vector3)).normalized()
	var came := {"crush": 0.0, "broke": [], "flat": []}
	var energy: float = blow.energy
	match blow.kind:
		"car": came.crush = _press(at, way, energy, blow.get("press", {"wide": maxf(blow.wide, 0.1)}), came)
		"blast":
			# The wave pushes a whole side, and takes every pane that sees it.
			came.crush = _press(at, way, blow.push * blow.push / (2.0 * PANEL), {"wide": 0.5, "low": at.y - 0.4, "high": at.y + 0.4, "skin": true}, came)
			# Seen from where it went off, if that is said, or else from where it met the car, which only the nearest panes face.
			var eye: Vector3 = to * (blow.from as Vector3) if blow.has("from") else at
			for i in form.panes.size():
				var pane: Dictionary = form.panes[i]
				if (pane.box.get_center() - eye).normalized().dot(pane.normal) < 0.0 and blow.get("share", 0.0) > (0.12 if pane.what == "tempered" else 0.4): _lose(i, came)
		"blunt": came.crush = _point(at, way, energy, came)
		_: _point(at, way, energy, came, true)
	if came.crush > 0.0 or came.broke or came.flat: changed.emit()
	return came


# A place that was struck by something small. What pierces leaves its hole to impact.gd and bends nothing.
func _point(at: Vector3, way: Vector3, energy: float, came: Dictionary, pierces := false) -> float:
	for key in form.wheels:
		var wheel: Dictionary = form.wheels[key]
		var off: Vector3 = at - wheel.at
		if pierces and not flat.has(key) and energy > 20.0 and absf(off.x) < 0.2 and Vector2(off.y, off.z).length() < wheel.radius + 0.04 and Vector2(off.y, off.z).length() > wheel.radius * 0.62:
			_let_out(key, came)
			return 0.0
	for i in form.panes.size():
		var pane: Dictionary = form.panes[i]
		if not pane.box.grow(0.03).has_point(at): continue
		if gone.has(i): return 0.0
		if energy < (0.5 if pierces else TAP): return 0.0
		if pane.what == "laminated":
			crack(at, clampf(0.05 + 0.012 * sqrt(energy), 0.08, 0.6) if not pierces else clampf(0.07 + 0.0012 * sqrt(energy), 0.08, 0.16))
			came.broke.append(pane.what)
		else: _lose(i, came)
		return 0.0
	return 0.0 if pierces else _press(at, way, energy, {"wide": 0.06, "low": at.y - 0.06, "high": at.y + 0.06, "skin": true}, came)


## Something comes into the car along `way` at `at` and leaves `energy` joules in it. `patch`: `wide` metres to each side (INF: a wall), `low` and `high` above the road, `normal` of its face
## towards the car if it stands askew. Returns the metres that it went in further than before.
func press(at: Vector3, way: Vector3, energy: float, patch := {}, came := {"broke": [], "flat": []}) -> float:
	var further := _press(at, way, energy, patch, came)
	if further > 0.0: changed.emit()
	return further


func _press(at: Vector3, way: Vector3, energy: float, patch: Dictionary, came: Dictionary) -> float:
	if not energy > 0.0 or form.is_empty() or not (at.is_finite() and way.is_finite()) or way.length() < 0.1: return 0.0
	var face := face_of(way)
	var many := _columns(face)
	var a := _along(face)
	var u := 2 if a == 0 else 0
	var h := 2 if a == 1 else 1
	var law: Array = form.crush.get(NAMES[face], CRUSH[NAMES[face]]).map(func(x): return x * CURVED[NAMES[face]])
	var wide: float = patch.get("wide", INF)
	var low: float = patch.get("low", 0.0) if h == 1 else at.z - wide
	var high: float = patch.get("high", INF) if h == 1 else at.z + wide
	var step: Vector3 = form.step
	# How much further back each place of a crooked wall begins.
	var into: Vector3 = patch.normal if patch.has("normal") else way
	var tilt := 0.0
	if wide > 0.3 and absf(into[a]) > 0.2: tilt = clampf(-into[u] / absf(into[a]), -1.5, 1.5)
	var rows := [] # column, how far its metal is from the face, share of the strength, how much later it is met, its depth now
	var lead := -INF
	for i in many.x:
		var there: float = form.from[u] + i * step[u]
		if absf(there - at[u]) > wide + step[u] * 0.5: continue
		var strong := 0.0
		# What lies far behind the front of its column, such as the back of a grille, bears nothing.
		var first := INF
		for j in many.y: if _strength(j, h) == 1.0 or h != 1: first = minf(first, form.near[face][i + j * many.x])
		for j in many.y: strong += _strength(j, h) if form.near[face][i + j * many.x] < first + BEHIND else 0.0
		if strong <= 0.0: continue
		for j in many.y:
			var col := i + j * many.x
			var near: float = form.near[face][col]
			var up: float = form.from[h] + j * step[h]
			if not is_finite(near) or up < low - step[h] * 0.5 or up > high + step[h] * 0.5: continue
			var k: float = _k[face][col]
			rows.append([col, near, (_strength(j, h) / strong if near < first + BEHIND else 0.0) * step[u], tilt * there, k * _share(near, k, face)])
			lead = maxf(lead, tilt * there - near)
	if rows.is_empty(): return 0.0
	var least := 0.0
	if patch.get("skin", false):
		# Between what carries it a panel is only a millimetre of steel.
		var was := 0.0
		for row in rows: if lead - row[3] + row[1] < 0.03: was = maxf(was, row[4])
		if energy <= POPS: return 0.0
		least = maxf(minf(sqrt(was * was + 2.0 * (energy - POPS) / SKIN), DOOR), was)
		return _pushed(face, rows, least, lead, came)
	# What springs back again.
	var width := {}
	for row in rows: if row[1] < 0.35: width[row[0] % many.x] = row[2]
	var left: float = energy - 0.5 * law[0] * law[0] / law[1] * step[u] * width.size() * (0.2 if wide < 0.3 else 1.0)
	if left <= 0.0: return 0.0
	var most: float = form.size[a] * (0.42 if a == 2 else 0.6 if a == 0 else 0.5)
	# What came in from the other side is in the way.
	if a != 1: most = clampf(form.size[a] * 0.75 - depth[face ^ 1], 0.0, most)
	for i in 18:
		var mid := (least + most) * 0.5
		var work := 0.0
		for row in rows:
			var c: float = mid + row[3] - lead - row[1]
			if c > row[4]: work += row[2] * (law[0] * (c - row[4]) + 0.5 * law[1] * (c * c - row[4] * row[4]))
		if work < left: least = mid
		else: most = mid
	return _pushed(face, rows, least, lead, came)


func _pushed(face: int, rows: Array, deep: float, lead: float, came: Dictionary) -> float:
	var further := 0.0
	for row in rows:
		var c: float = deep + row[3] - lead - row[1]
		if c <= row[4] + 1e-4: continue
		further = maxf(further, c - row[4])
		_k[face][row[0]] = maxf(_k[face][row[0]], _deep(c, row[1], face))
		depth[face] = maxf(depth[face], c)
	if further <= 0.0: return 0.0
	_bend()
	_judge(came)
	return further


static func face_of(way: Vector3) -> int:
	var size := way.abs()
	if size.y > size.x and size.y > size.z: return TOP
	if size.z >= size.x: return FRONT if way.z > 0.0 else REAR
	return LEFT if way.x > 0.0 else RIGHT


static func _along(face: int) -> int: return 2 if face <= REAR else 0 if face <= RIGHT else 1


func _columns(face: int) -> Vector2i:
	if form.is_empty(): return Vector2i.ZERO
	var n: Vector3i = form.many
	return Vector2i(n.x, n.y) if face <= REAR else Vector2i(n.z, n.y) if face <= RIGHT else Vector2i(n.x, n.z)


func _strength(j: int, h: int) -> float:
	if h != 1: return 1.0
	var up: float = form.from.y + j * form.step.y
	return 1.0 if up >= RAILS.x - 0.05 and up <= RAILS.y + 0.05 else 0.12


# How far the squeezing reaches behind a face that is `k` in.
func _reach(k: float, face: int) -> float:
	var room: float = form.room[face]
	return maxf(maxf(minf(SQUEEZED * k, room), k / TIGHT), 0.05)


# Share of the face's own depth that a place `d` metres behind it moves by.
func _share(d: float, k: float, face: int) -> float: return clampf(1.0 - d / _reach(k, face), 0.0, 1.0)


# How deep the face would be in where metal that lies `d` behind it has gone by `c`: _share the other way round.
func _deep(c: float, d: float, face: int) -> float:
	var room: float = form.room[face]
	return minf(maxf(c + d / SQUEEZED, c / (1.0 - d / room) if d < room * 0.98 else INF), c + d * TIGHT)


# What was pressed pulls its neighbours along.
func _dragged(face: int) -> PackedFloat32Array:
	var many := _columns(face)
	var a := _along(face)
	# A wall takes the whole nose along. A post goes through what lies between its strong places.
	var struck := {}
	for col in _k[face].size(): if _k[face][col] > 0.0: struck[col % many.x] = true
	# The longest stretch without a break: two posts are not a wall.
	var run := 0
	var longest := 0
	for i in many.x:
		run = run + 1 if struck.has(i) else 0
		longest = maxi(longest, run)
	var broad: float = longest * form.step[2 if a == 0 else 0]
	var lose := Vector2(lerpf(maxf(NARROW, DRAGS[face]), DRAGS[face], smoothstep(0.5, 1.0, broad)) * form.step[2 if a == 0 else 0], HANGS[face] * form.step[2 if a == 1 else 1])
	var out: PackedFloat32Array = _k[face].duplicate()
	for pass_ in 2:
		var from := out.duplicate()
		var n: int = many[pass_]
		var by := 1 if pass_ == 0 else many.x
		for i in out.size():
			var here: int = i % many.x if pass_ == 0 else i / many.x
			for other in n:
				var pulled := from[i + (other - here) * by] * (1.0 - absf(other - here) * lose[pass_])
				if pulled > out[i]: out[i] = pulled
	return out


# The grid from what was pressed.
func _bend() -> void:
	var n: Vector3i = form.many
	_field.resize(n.x * n.y * n.z * 4)
	_field.fill(0.0)
	var any := false
	for face in 5:
		if depth[face] <= 0.0: continue
		any = true
		var many := _columns(face)
		var a := _along(face)
		var sign_ := 1.0 if face in [FRONT, LEFT] else -1.0
		var k := _dragged(face)
		for col in k.size():
			var deep := k[col]
			if deep < 0.002: continue
			var i := col % many.x
			var j := col / many.x
			var reach := _reach(deep, face)
			var struck: bool = _k[face][col] > 0.0
			for q in n[a]:
				var d: float = q * form.step[a]
				var share := 1.0 - d / reach
				if share <= 0.0: break
				var slice := q if sign_ > 0.0 else n[a] - 1 - q
				var cell := Vector3i(i, j, slice) if a == 2 else Vector3i(slice, j, i) if a == 0 else Vector3i(i, slice, j)
				var at_ := (cell.x + (cell.y + cell.z * n.y) * n.x) * 4
				_field[at_ + a] += sign_ * deep * share
				if a == 2:
					# The plastic of a bumper springs back, and the bonnet has its one great fold. The wings take the rest.
					var up: float = form.from.y + j * form.step.y
					var side: float = absf(form.from.x + i * form.step.x) / (form.size.x * 0.5)
					var soft := lerpf(0.22, 1.0, smoothstep(0.15, 0.4, d)) if up < 0.8 else lerpf(0.65, 1.0, smoothstep(0.6, 0.85, side))
					_field[at_ + 3] = maxf(_field[at_ + 3], minf(deep / reach, 1.0) * smoothstep(0.0, 0.1, deep) * soft)
				elif struck and d < form.near[face][col] + form.step[a] * 1.5: _field[at_ + 3] = minf(_field[at_ + 3], -minf(deep * 6.0, 1.0))
		if a == 2: _fold(face, k)
	if not any: _field.clear()


# The lid before the windscreen, or behind the rear one, folds up: its length stays, and the room for it does not.
func _fold(face: int, k: PackedFloat32Array) -> void:
	# It ends a little before the glass.
	var room: float = form.room[face] - 0.17
	if room < 0.5: return
	var n: Vector3i = form.many
	var half: float = form.size.x * 0.5
	for i in n.x:
		var deep := 0.0
		for j in n.y: deep = maxf(deep, k[i + j * n.x])
		if deep < 0.01: continue
		var long := room - 0.15
		var short := long - deep * (_share(0.15, deep, face) - _share(room, deep, face))
		var high := 0.5 * sqrt(maxf(long * long - short * short, 0.0)) * LIFT
		var x: float = form.from.x + i * form.step.x
		# The wings beside it stay down.
		if absf(x) > half * LID: high *= 0.12
		for q in n.z:
			var t: float = (q * form.step.z - 0.15) / long
			if t <= 0.0 or t >= 1.0: continue
			var rise := high * minf(t / 0.55, (1.0 - t) / 0.45)
			var slice := q if face == FRONT else n.z - 1 - q
			var top: float = form.top[i + slice * n.x]
			for j in n.y: _field[(i + (j + slice * n.y) * n.x) * 4 + 1] += rise * smoothstep(top - 0.32, top - 0.1, form.from.y + j * form.step.y)


## Where a place of the whole car has gone, as a difference in metres. In its own space.
func at(p: Vector3) -> Vector3:
	if _field.is_empty(): return Vector3.ZERO
	var n: Vector3i = form.many
	var f: Vector3 = ((p - form.from) / form.step).clamp(Vector3.ZERO, Vector3(n - Vector3i.ONE))
	var c := Vector3i(f).min(n - Vector3i.ONE * 2)
	f -= Vector3(c)
	var out := Vector3.ZERO
	for corner in 8:
		var x := corner & 1
		var y := (corner >> 1) & 1
		var z := corner >> 2
		var i := (c.x + x + (c.y + y + (c.z + z) * n.y) * n.x) * 4
		out += Vector3(_field[i], _field[i + 1], _field[i + 2]) * ((f.x if x else 1.0 - f.x) * (f.y if y else 1.0 - f.y) * (f.z if z else 1.0 - f.z))
	return out


## The same grid by itself, for another thread to ask while this one goes on.
func snapshot() -> RefCounted:
	var out = get_script().new()
	out.folder = folder
	out.form = form
	out._field = _field.duplicate()
	return out


# --- what is bent breaks

func _judge(came: Dictionary) -> void:
	for i in form.panes.size():
		var pane: Dictionary = form.panes[i]
		if gone.has(i): continue
		var least := Vector3.ONE * INF
		var most := -least
		var worst := Vector3.ZERO
		var far := 0.0
		for corner in 9:
			var p: Vector3 = pane.box.get_endpoint(corner) if corner < 8 else pane.box.get_center()
			var by := at(p)
			least = least.min(by)
			most = most.max(by)
			if by.length() > far:
				far = by.length()
				worst = p
		var bent := (most - least).length()
		match pane.what:
			"laminated":
				if bent < SPLITS: continue
				# From the corners that were pushed, further the more they were.
				var runs := clampf(0.18 + (bent - SPLITS) * 5.0, 0.0, 1.6)
				var middle: Vector3 = pane.box.get_center()
				var fresh := crack(worst.lerp(middle, 0.08), runs)
				var other := at(Vector3(2.0 * middle.x - worst.x, worst.y, worst.z))
				if other.length() > far * 0.7: crack(Vector3(2.0 * middle.x - worst.x, worst.y, worst.z).lerp(middle, 0.08), runs * 0.8)
				if fresh: came.broke.append(pane.what)
			"tempered": if bent > BURSTS: _lose(i, came)
			_: if far > LAMP: _lose(i, came)
	for key in form.wheels:
		var wheel: Dictionary = form.wheels[key]
		if not flat.has(key) and at(wheel.at + Vector3(0, 0, wheel.radius)).distance_to(at(wheel.at - Vector3(0, 0, wheel.radius))) > TYRE: _let_out(key, came)


## A crack in glass that holds together, or one that runs further. False if it was there already.
func crack(p: Vector3, runs: float) -> bool:
	for i in cracks.size():
		if Vector3(cracks[i].x, cracks[i].y, cracks[i].z).distance_to(p) < 0.05:
			var further := runs > cracks[i].w + 0.05
			cracks[i].w = maxf(cracks[i].w, runs)
			return further
	if cracks.size() >= 8: cracks.remove_at(0)
	cracks.append(Vector4(p.x, p.y, p.z, runs))
	return true


func _lose(i: int, came: Dictionary) -> void:
	if gone.has(i): return
	gone[i] = true
	came.broke.append(form.panes[i].what)
	broke.emit(form.panes[i].what, form.panes[i].box)


func _let_out(key: String, came: Dictionary) -> void:
	flat[key] = true
	came.flat.append(key)
	var wheel: Dictionary = form.wheels[key]
	broke.emit("tyre", AABB(wheel.at, Vector3.ZERO).grow(wheel.radius))


# --- how it stands and drives

## How far a wheel went with the metal round it.
func wheel(key: String) -> Vector3:
	if _field.is_empty() or not form.wheels.has(key): return Vector3.ZERO
	var one: Dictionary = form.wheels[key]
	var by := at(one.at) * Vector3(1, 0, 1)
	# The bumper that reaches it pushes it along.
	var ahead: bool = one.at.z < 0.0
	var i := clampi(roundi((one.at.x - form.from.x) / form.step.x), 0, form.many.x - 1)
	var j := clampi(roundi((0.5 - form.from.y) / form.step.y), 0, form.many.y - 1)
	var near: float = form.near[FRONT if ahead else REAR][i + j * form.many.x]
	if not is_finite(near): return by
	var bumper := Vector3(one.at.x, 0.5, form.from.z + near if ahead else form.from.z + form.size.z - near)
	var face: float = bumper.z + at(bumper).z
	var tyre: float = one.at.z + (-one.radius if ahead else one.radius)
	# On some cars no metal lies before the tyre at that height.
	if (tyre - bumper.z) * (1.0 if ahead else -1.0) < ROOM: return by
	if ahead: by.z = maxf(by.z, face + ROOM - tyre)
	else: by.z = minf(by.z, face - ROOM - tyre)
	return by


## The body leans to where the air is out: a transform to put under it.
func lean() -> Transform3D:
	if flat.is_empty(): return Transform3D()
	var down := 0.0
	var nose := 0.0
	var side := 0.0
	for key in flat:
		var p: Vector3 = form.wheels[key].at
		down += SAG * 0.25
		nose += SAG * 0.5 * signf(p.z) / maxf(absf(p.z) * 2.0, 0.5)
		side += SAG * 0.5 * signf(p.x) / maxf(absf(p.x) * 2.0, 0.5)
	return Transform3D(Basis.from_euler(Vector3(nose, 0, -side)), Vector3(0, -down, 0))


## `top` m/s, `drag` m/s2 that slow it down, `pull` of the wheel to the left (1 is the whole lock), `dead` if it drives no more. All ESTIMATE.
func limits() -> Dictionary:
	var out := {"top": INF, "drag": 0.0, "pull": 0.0, "dead": false}
	if whole(): return out
	for key in flat:
		out.top = minf(out.top, 22.0)
		out.drag += 0.5
		out.pull += -signf(form.wheels[key].at.x) * (0.05 if form.wheels[key].at.z < 0.0 else 0.015)
	for key in form.wheels:
		var by := wheel(key)
		# It rubs in its arch, and points where it was pushed to.
		if by.length() < 0.06: continue
		out.top = minf(out.top, lerpf(20.0, 6.0, clampf(by.length() / 0.3, 0.0, 1.0)))
		out.drag += by.length() * 3.0
		if form.wheels[key].at.z < 0.0: out.pull += clampf(-signf(form.wheels[key].at.x) * by.z * 0.4, -0.1, 0.1)
	out.drag = minf(out.drag, MOST)
	out.dead = mortal and depth[FRONT] > ENDS
	return out


## Which lamps are out: "fl", "fr", "rl", "rr".
func dark() -> Dictionary:
	var out := {}
	for i in gone:
		var pane: Dictionary = form.panes[i]
		if pane.what != "lamp": continue
		var p: Vector3 = pane.box.get_center()
		out[("f" if p.z < 0.0 else "r") + ("l" if p.x < 0.0 else "r")] = true
	return out


# --- for the drawing

## Gives a car's materials what they need, those of bodywork.gd. `spins` are its wheels: their own copies stay round.
func dress(finishes: Dictionary) -> void:
	var bends := not _field.is_empty()
	if bends: _draw()
	var at_ := PackedVector3Array()
	var half := PackedVector3Array()
	# The side windows first: there may be more pieces of lamps than fit.
	var all := gone.keys()
	all.sort_custom(func(a, b): return form.panes[a].box.get_volume() > form.panes[b].box.get_volume())
	for i in all.slice(0, 16):
		at_.append(form.panes[i].box.get_center())
		half.append(form.panes[i].box.size * 0.5 + Vector3.ONE * 0.012)
	var runs := PackedVector4Array(cracks)
	for finish in finishes:
		var mat: ShaderMaterial = finishes[finish]
		mat.set_shader_parameter("bends", bends)
		if bends:
			mat.set_shader_parameter("bent_grid", _picture)
			mat.set_shader_parameter("bent_from", form.from)
			mat.set_shader_parameter("bent_step", form.step)
			mat.set_shader_parameter("bent_lid", form.lid)
		if mat.shader not in [Bodywork.Glazing, Bodywork.Lamp]: continue
		mat.set_shader_parameter("gones", at_.size())
		if at_: mat.set_shader_parameter("gone_at", at_)
		if at_: mat.set_shader_parameter("gone_half", half)
		mat.set_shader_parameter("cracks", 0 if finish not in form.get("holds", []) else runs.size())
		if runs: mat.set_shader_parameter("crack", runs)


func _draw() -> void:
	var n: Vector3i = form.many
	# A new one each time: cars that copy each other's look would share a changed one.
	_picture = ImageTexture3D.new()
	_picture.create(Image.FORMAT_RGBAH, n.x, n.y, n.z, false, _pages())


func _pages() -> Array[Image]:
	var n: Vector3i = form.many
	var bytes := _field.to_byte_array()
	var layer := n.x * n.y * 16
	var pages: Array[Image] = []
	for z in n.z:
		var page := Image.create_from_data(n.x, n.y, false, Image.FORMAT_RGBAF, bytes.slice(z * layer, (z + 1) * layer))
		page.convert(Image.FORMAT_RGBAH)
		pages.append(page)
	return pages


# --- what a car is made of, once for each folder

## From the light copy of a car, whose nodes have the names of wheels, hubs and doors (tools/vehicles/parts.py), and its sheet: {from, step, many: the grid, size, near: how far the metal of each column is from each face, top, room: from each face to the cabin,
## panes: [{finish, what, box, normal}], holds: finishes of glass that cracks and stays, wheels, crush}.
static func shape_of(folder: String) -> Dictionary:
	if _forms.has(folder): return _forms[folder]
	# One that builds on another has its own copy, or else the base's.
	var path := "" if Folder.wrong(folder) else Folder.files(folder, "far.glb.bin")[0]
	var out := {}
	_forms[folder] = out
	if not FileAccess.file_exists(path):
		push_error("No light copy of %s, so nothing bends it" % folder)
		return out
	var sheet := Folder.sheet(folder)
	var model := Bodywork.read(path)
	Folder.fit(model, sheet, null)
	var points := PackedVector3Array()
	out.panes = []
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var part := String(node.name).get_slice("_", 0)
		var finish := String(node.name).get_slice("_", 1)
		var row: Dictionary = sheet.finishes.get(finish, {"kind": "trim"})
		if sheet.parts.get(part, {}).get("role") in ["wheel", "hub", "steering"] or row.kind == "inside": continue
		var arrays := node.mesh.surface_get_arrays(0)
		var own: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		if row.kind in ["paint", "trim"]: _cover(points, own, arrays[Mesh.ARRAY_INDEX])
		elif row.kind in ["glass", "lamp"] and not finish.begins_with("in-"): _panes(out.panes, finish, row, own, arrays[Mesh.ARRAY_INDEX], arrays[Mesh.ARRAY_NORMAL])
	model.free()
	var box := AABB(points[0], Vector3.ZERO)
	for p in points: box = box.expand(p)
	# A bull bar is too thin for a light copy, but the wall meets it first. far.py writes down how far the metal of the whole car reaches.
	for corner in _said(path).get("box", []): box = box.expand(Vector3(corner[0], corner[1], corner[2]))
	var many := Vector3i((box.size / STEP).ceil()) + Vector3i.ONE
	var step := box.size / Vector3(many - Vector3i.ONE)
	out.merge({"from": box.position, "size": box.size, "many": many, "step": step, "crush": sheet.get("crush", {}), "wheels": {}})
	for key in sheet.parts:
		var part: Dictionary = sheet.parts[key]
		if part.role == "wheel": out.wheels[key] = {"at": Vector3(part.pivot[0], part.pivot[1], part.pivot[2]), "radius": part.radius}
	var near := []
	for size in [many.x * many.y, many.x * many.y, many.z * many.y, many.z * many.y, many.x * many.z]:
		var none := PackedFloat32Array()
		none.resize(size)
		none.fill(INF)
		near.append(none)
	var top := PackedFloat32Array()
	top.resize(many.x * many.z)
	for p in points:
		var q := p - box.position
		var c := Vector3i((q / step).round())
		var i := c.x + c.y * many.x
		near[FRONT][i] = minf(near[FRONT][i], q.z)
		near[REAR][i] = minf(near[REAR][i], box.size.z - q.z)
		i = c.z + c.y * many.z
		near[LEFT][i] = minf(near[LEFT][i], q.x)
		near[RIGHT][i] = minf(near[RIGHT][i], box.size.x - q.x)
		i = c.x + c.z * many.x
		near[TOP][i] = minf(near[TOP][i], box.size.y - q.y)
		top[i] = maxf(top[i], p.y)
	out.near = near
	# Where the bonnet ends: between the last place of the grid that rises and the first that does not.
	out.lid = 0.0
	for i in many.x:
		var x := box.position.x + i * step.x
		if x > 0.0 and x <= box.size.x * 0.5 * LID: out.lid = x + step.x * 0.5
	out.top = top
	# Between bumper and windscreen, and between the rear one and the tail. Beside and above there is none.
	out.room = [0.3, 0.3, 0.35, 0.35, 0.3]
	out.holds = []
	var ahead: Dictionary
	var behind: Dictionary
	for pane in out.panes:
		if pane.what != "tempered": continue
		var middle: Vector3 = pane.box.get_center() - box.get_center()
		# In the middle, or one of two halves that look ahead.
		if absf(pane.normal.z) < absf(pane.normal.x) * 1.5 and absf(middle.x) > 0.25 or pane.box.size.x < 0.35 or pane.box.get_center().y < box.position.y + box.size.y * 0.45: continue
		if absf(pane.normal.z) < 0.15: pane.what = "laminated" # a roof
		elif middle.z < 0.0 and (ahead.is_empty() or pane.box.size.y > ahead.box.size.y): ahead = pane
		elif middle.z > 0.0 and (behind.is_empty() or pane.box.size.y > behind.box.size.y): behind = pane
	for pane in out.panes: if ahead and pane.what == "tempered" and absf(pane.box.position.z - ahead.box.position.z) < 0.1 and pane.finish == ahead.finish and absf(pane.normal.z) > 0.3: pane.what = "laminated"
	if ahead:
		ahead.what = "laminated"
		out.room[FRONT] = maxf(ahead.box.position.z - box.position.z + 0.1, 0.1)
	if behind: out.room[REAR] = maxf(box.end.z - behind.box.end.z + 0.1, 0.1)
	for pane in out.panes: if pane.what == "laminated" and pane.finish not in out.holds: out.holds.append(pane.finish)
	return out


# What the file says about the whole of it.
static func _said(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	file.seek(12)
	var plan = JSON.parse_string(file.get_buffer(file.get_32() + 4).slice(4).get_string_from_utf8())
	return plan.get("asset", {}).get("extras", {}) if plan is Dictionary else {}


# Its corners, and places between them where they lie far apart: the side of a van is two triangles.
static func _cover(all: PackedVector3Array, points: PackedVector3Array, index: PackedInt32Array) -> void:
	all.append_array(points)
	for t in range(0, index.size(), 3):
		var a := points[index[t]]
		var u := points[index[t + 1]] - a
		var v := points[index[t + 2]] - a
		var long := maxf(maxf(u.length(), v.length()), (u - v).length())
		if long < STEP * 0.6: continue
		var n := ceili(long / (STEP * 0.6))
		for i in n + 1: for j in n + 1 - i: all.append(a + u * (float(i) / n) + v * (float(j) / n))


# The separate sheets of one finish: corners that share a triangle belong together, and so do sheets of which one lies in the other.
static func _panes(all: Array, finish: String, row: Dictionary, points: PackedVector3Array, index: PackedInt32Array, normals: PackedVector3Array) -> void:
	var place := {}
	var of := PackedInt32Array()
	of.resize(points.size())
	for i in points.size():
		var key := Vector3i((points[i] * 500.0).round())
		of[i] = place.get_or_add(key, i)
	var root := of.duplicate()
	# How much a corner says about where its pane looks: the area of the triangles at it. Counted one by one, many small triangles along a rim outvoted the glass.
	var weigh := PackedFloat32Array()
	weigh.resize(points.size())
	for t in range(0, index.size(), 3):
		var area := (points[index[t + 1]] - points[index[t]]).cross(points[index[t + 2]] - points[index[t]]).length()
		for k in 3: weigh[index[t + k]] += area
		var a := _root(root, of[index[t]])
		for other in [index[t + 1], index[t + 2]]:
			var b := _root(root, of[other])
			if a != b: root[b] = a
	var found := {}
	for i in points.size():
		var r := _root(root, of[i])
		if not found.has(r): found[r] = {"finish": finish, "box": AABB(points[i], Vector3.ZERO), "normal": Vector3.ZERO, "what": "lamp" if row.kind == "lamp" else "lens" if row.get("lamp", false) else "tempered"}
		found[r].box = found[r].box.expand(points[i])
		found[r].normal += normals[i] * weigh[i]
	var own := []
	for one in found.values():
		var kept := false
		for other in own:
			if other.box.grow(0.03).has_point(one.box.get_center()) or one.box.grow(0.03).has_point(other.box.get_center()):
				other.box = other.box.merge(one.box)
				other.normal += one.normal
				kept = true
				break
		if not kept: own.append(one)
	for one in own:
		var out_: Vector3 = one.box.get_center() - Vector3(0, 0.8, 0)
		one.normal = one.normal.normalized() if one.normal.length() > 0.1 else (out_ * Vector3(1, 0.3, 0.3)).normalized()
		if one.normal.dot(out_) < 0.0: one.normal = -one.normal
		if one.box.size.length() > 0.02: all.append(one)


static func _root(of: PackedInt32Array, i: int) -> int:
	while of[i] != i:
		of[i] = of[of[i]]
		i = of[i]
	return i
