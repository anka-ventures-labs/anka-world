extends Node3D
## Houses of a town that break: walls that a car or an explosion goes through, the room behind them, storeys that come down when too much below them is gone, and a whole house.
##
##   var ruins := Ruins.new()
##   ruins.looks.wall = plaster; ruins.looks.inside = brick      # materials. The rest is plain
##   add_child(ruins)
##   ruins.take(town, solid)                    # before or after town.fill(). `solid`: a solid.gd, or null
##   ruins.fronts = fronts                      # a fronts.gd that had `breaks` before its setup(), if the houses wear one
##   ruins.join(ride)                           # the player's car goes through walls. Before wrecks.join(), or its metal takes all
##   ruins.impact = impact; ruins.report = report                # weapons/, for dust and noise
##   ruins.broke.connect(func(house, storey, at): ...)
##
## Nothing is made before it is hit. Then a stretch of wall, some 4 m of one storey, is cut out of what is drawn and of what stops a body, blocks of its matter stand in its place
## (breaking/breakable.gd) and a bare room lies behind. Explosions come by themselves through blow.gd's group. What feet and wheels may do follows what still stands.
##
## What falls: over an opening masonry carries itself by an arch, and only what lies in the triangle of 45 degrees above it comes down (textbooks on lintels). Where an opening is wider than
## SPAN the wall above falls as well, and with half of a storey gone the house does. That holds for walls that carry. Of a house on columns, `framed`, only the walls between them go.

const Blow := preload("../blow.gd")
const Breakable := preload("../breaking/breakable.gd")
const Pane := preload("../breaking/pane.gd")
const Carve := preload("../breaking/carve.gd")
const Cells := preload("../breaking/cells.gd")
const Matter := preload("../matter.gd")
const Town := preload("town.gd")
const BAY := 4.0 # metres of a wall that break at a time, about
const STOREY := 3.2 # as tools/streets/rules.json has it
const THICK := 0.2 # metres of a block, and of the floors. ESTIMATE
const DEEP := 4.5 # metres of a room behind a wall, or to the middle of the house. ESTIMATE
const CELL := 0.2 # metres of the grid in which openings are looked for
const OPENS := 1.0e5 # J/m2 at a wall that break it, by the `breaks` of a weapon's sheet, so a grenade has to lie against it. ESTIMATE, by eye
const TEARS := 0.6 # times OPENS that throw a block out: a rocket leaves a hole of about 1.7 m. ESTIMATE, by eye
const PIECES := 320 # of a house that comes down, at most
const THROUGH := 7.0 # m/s straight into a wall of blocks from which on a car goes through. ESTIMATE
const HOLLOW := 0.6 # share of its matter in a block of a house. ESTIMATE
const HIGH := 1.3 # metres of a wall that a car takes along. ESTIMATE
const SPAN := 5.5 # metres that what is left above still bridges, by its floors. ESTIMATE
const HALF := 0.5 # of the walls of a storey without which it falls. ESTIMATE
const FRAMED := 4 # storeys from which on a house stands on columns. STAND-IN: a map does not say
const WALKS := 1.9 # metres of room that a head needs
const UNDER := 0.25 # metres that a floor may lie over the ground outside and be stepped on
const OVER := 1.0 # metres that it may lie below it: rubble makes a ramp, and a head still has room under the ceiling
const LEVEL := 0.4 # the same for a car
const EACH := 6 # physics frames between two looks at what still stands

signal broke(house: int, storey: int, at: Vector3)
## It has begun to fall. Whoever is inside(), the game has to hurt or to put outside, with town.footing.standing(), for nobody walks out of rubble. A car gets out by ride.rescue()
signal fell(house: int, at: Vector3)

## wall, inside (of a wall, where it broke), room, floor, rubble.
var looks := {}
## Enable eccentric loading and toppling for newly opened masonry bays.
var bending := false
## What its walls are, a name of matter.json with `breaks`.
var matter := "brick"
## Whether a house stands on columns: is given its number and how many storeys it has.
var framed := func(_house: int, storeys: int) -> bool: return storeys >= FRAMED
var impact
var report
var fronts:
	set(value):
		fronts = value
		if is_instance_valid(solid):
			for body in solid.bodies.values(): _listen(body)
var town: Town
var solid
## {walls: [wall], storeys, foot, top, high: of a storey, middle, ring, yards: outlines in it that are no house, box, fallen}
var houses: Array[Dictionary] = []
## Vector3i(wall, bay, storey) -> {thing, room, at, size, wall, bay, storey}
var bays := {}
var _walls := {} # wall -> {house, at: its lower left corner as seen from the street, long, many}
var _drawn := {} # section -> {finish: {node, arrays}}
var _busy := {} # houses to be looked at -> frames left
var _frame := 0
var _clouds := [] # [frame, house, which wave]
var _falling := [] # [piece of a house, the frame from which it lies still, how low it may get]
var _plain := {}


func _ready() -> void: add_to_group(Blow.BLASTS)


## One for each town. For another town make another one.
func take(from: Town, bodies = null) -> void:
	if town: return push_error("These ruins have a town already")
	town = from
	solid = bodies
	_read()
	town.came.connect(_came)
	town.left.connect(func(id): _drawn.erase(id))
	for id in town.shown: _came(id, town.shown[id])


func join(ride) -> void: ride.driver.wall_gives = _rammed


## The house in whose outline somebody is, or -1.
func inside(at: Vector3) -> int:
	for i in houses.size():
		if houses[i].box.grow(1.0).has_point(at) and at.y < houses[i].top and _in(houses[i], Vector2(at.x, at.z)): return i
	return -1


static func _in(house: Dictionary, p: Vector2) -> bool:
	return Geometry2D.is_point_in_polygon(p, house.ring) and not house.yards.any(func(yard): return Geometry2D.is_point_in_polygon(p, yard))


# --- what stands where

# Houses out of the outlines that stop feet: rows that go on from one to the next, back to the first.
func _read() -> void:
	houses.clear()
	_walls.clear()
	var ground := town.footing
	var many := ground._walls.size() / 5
	var ring := []
	var yards := []
	for i in many:
		# What was added later, such as railings, has a foot.
		if is_finite(ground._feet[i]): break
		ring.append(i)
		var first: Vector2 = ground.wall(ring[0])[1]
		if ground.wall(i)[0].distance_to(first) > 0.02 and i < many - 1 and ground.wall(i + 1)[1].distance_to(ground.wall(i)[0]) < 0.02: continue
		var corners := PackedVector2Array(ring.map(func(k): return ground.wall(k)[0]))
		if ring.size() >= 3:
			if _yard(corners): yards.append([ring, corners])
			else: _house(ring, corners)
		ring = []
	# A yard belongs to the house round it, the smallest if there are several.
	for yard in yards:
		var round_ := -1
		for i in houses.size():
			if Geometry2D.is_point_in_polygon(yard[1][0], houses[i].ring) and (round_ < 0 or houses[i].box.size.x * houses[i].box.size.z < houses[round_].box.size.x * houses[round_].box.size.z): round_ = i
		if round_ < 0: continue
		houses[round_].yards.append(yard[1])
		houses[round_].walls = houses[round_].walls + yard[0]
		_line(yard[0], yard[1], round_, true)


func _house(ring: Array, corners: PackedVector2Array) -> void:
	var ground := town.footing
	var foot := INF
	for p in corners: foot = minf(foot, ground.base(p.x, p.y) + ground.kerb)
	var top: float = ground._walls[ring[0] * 5 + 4]
	if top - foot < 2.2: return
	var storeys := maxi(roundi((top - foot) / STOREY), 1)
	var middle := Vector2.ZERO
	for p in corners: middle += p / corners.size()
	var box := AABB(Vector3(corners[0].x, foot, corners[0].y), Vector3.ZERO)
	for p in corners: box = box.expand(Vector3(p.x, top, p.y))
	houses.append({"walls": ring, "storeys": storeys, "foot": foot, "top": top, "high": (top - foot) / storeys, "middle": Vector3(middle.x, foot, middle.y), "ring": corners, "yards": [], "box": box, "fallen": false})
	_line(ring, corners, houses.size() - 1, false)


# The walls of one outline. Their frames look out of the house: X along the wall, Y up, Z to the street or the yard.
func _line(ring: Array, corners: PackedVector2Array, number: int, yard: bool) -> void:
	for i in ring:
		var w := town.footing.wall(i)
		var long: float = w[0].distance_to(w[1])
		if long < 0.8: continue
		var along := Vector3(w[1].x - w[0].x, 0, w[1].y - w[0].y) / long
		var from: Vector2 = w[0]
		var out := along.cross(Vector3.UP)
		if Geometry2D.is_point_in_polygon((w[0] + w[1]) * 0.5 + Vector2(out.x, out.z) * 0.05, corners) != yard:
			along = -along
			from = w[1]
		_walls[i] = {"house": number, "at": Transform3D(Basis(along, Vector3.UP, along.cross(Vector3.UP)), Vector3(from.x, houses[number].foot, from.y)), "long": long, "many": maxi(roundi(long / BAY), 1), "turned": from != w[0], "steps": {}}


# Whether these are the walls round a yard: then no house lies inside of them.
func _yard(corners: PackedVector2Array) -> bool:
	var a := corners[0]
	var b := corners[1]
	var out := (b - a).orthogonal().normalized() * 0.4
	var middle := (a + b) * 0.5
	var inside_ := middle + out if Geometry2D.is_point_in_polygon(middle + out, corners) else middle - out
	return town.footing._drawn(inside_.x, inside_.y) != town.footing.HOUSE


# Which storey one steps into from the ground outside of a stretch, and how much higher that lies than its floor, at the left and right end. {} where nobody walks, and where the floor is too far down.
func _step(i: int, bay: int) -> Dictionary:
	var one: Dictionary = _walls[i]
	if one.steps.has(bay): return one.steps[bay]
	one.steps[bay] = {}
	var house: Dictionary = houses[one.house]
	var wide: float = one.long / one.many
	var high := Vector2.ZERO
	for side in 2:
		var p: Vector3 = one.at * Vector3((bay + (0.1 if side == 0 else 0.9)) * wide, 0, 0.7)
		high[side] = town.footing.floor_height_at(p) - house.foot
		if not is_finite(high[side]): return {}
	var storey := clampi(floori((minf(high.x, high.y) + UNDER) / house.high), 0, house.storeys - 1)
	high -= Vector2.ONE * storey * house.high
	if minf(high.x, high.y) >= -UNDER and maxf(high.x, high.y) <= OVER: one.steps[bay] = {"storey": storey, "rise": high}
	return one.steps[bay]


# Whether another house stands wall to wall there. Nothing gets at such a wall before that one is gone.
func _shut(key: Vector3i) -> bool:
	var place := _place(key)
	var on := inside(place[0] * Vector3(0, place[1].y * 0.5, 0.5))
	return on >= 0 and not houses[on].fallen


func is_framed(house: int) -> bool: return framed.call(house, houses[house].storeys)


## The stretch of wall at a place, or (-1, 0, 0). `wall` if it is known.
func bay_at(at: Vector3, within := 0.6, wall := -1) -> Vector3i:
	var best := Vector3i(-1, 0, 0)
	var least := within
	for i in [wall] if wall >= 0 else _near(at, within):
		if not _walls.has(i): continue
		var one: Dictionary = _walls[i]
		var p: Vector3 = one.at.affine_inverse() * at
		var house: Dictionary = houses[one.house]
		var away := Vector3(p.x - clampf(p.x, 0.0, one.long), p.y - clampf(p.y, 0.0, house.top - house.foot), p.z).length()
		if away > least: continue
		least = away
		best = Vector3i(i, clampi(int(p.x / one.long * one.many), 0, one.many - 1), clampi(int(p.y / house.high), 0, house.storeys - 1))
	return best


func _near(at: Vector3, within: float) -> Array:
	var ground := town.footing
	var out := {}
	for x in range(floori((at.x - within) / ground.BLOCK), floori((at.x + within) / ground.BLOCK) + 1):
		for z in range(floori((at.z - within) / ground.BLOCK), floori((at.z + within) / ground.BLOCK) + 1):
			for i in ground._near.get(Vector2i(x, z), PackedInt32Array()): out[i] = true
	return out.keys()


# The lower middle of a stretch and its size.
func _place(key: Vector3i) -> Array:
	var one: Dictionary = _walls[key.x]
	var house: Dictionary = houses[one.house]
	var wide: float = one.long / one.many
	return [one.at.translated_local(Vector3((key.y + 0.5) * wide, key.z * house.high, 0)), Vector2(wide, house.high)]


# --- a stretch of wall opens

## Puts blocks where the wall was drawn, whole for now. Returns its row, or {} if there is none or a neighbour stands against it. With `falls` nothing holds them.
func open(key: Vector3i, falls := false, stands := PackedInt32Array(), all := true) -> Dictionary:
	if bays.has(key): return bays[key]
	if not _walls.has(key.x): return {}
	var one: Dictionary = _walls[key.x]
	var house: Dictionary = houses[one.house]
	if house.fallen or key.z < 0 or key.z >= house.storeys or key.y < 0 or key.y >= one.many or _shut(key): return {}
	var place := _place(key)
	var row := {"at": place[0], "size": place[1], "wall": key.x, "bay": key.y, "storey": key.z, "house": one.house, "falls": falls}
	bays[key] = row
	_cut(row)
	var wide: float = row.size.x
	var seen: Dictionary = fronts.seen(place[0], place[1]) if fronts else {}
	row.holes = seen.get("openings", [])
	var holes: Array = row.holes.map(func(one): return one.rect)
	if fronts: fronts.open(place[0], place[1])
	var parts := Breakable.blocks(Vector3(wide, row.size.y, THICK), Vector2(0.4, 0.2), holes)
	row.parts = parts.size()
	if not all: parts = Array(stands).map(func(i): return parts[i])
	if parts:
		var thing := Breakable.new(matter, parts, hash(key))
		thing.bending = bending
		thing.fragmentation = true
		thing.skin = _painted(seen.colour) if seen.has("colour") else _look("wall")
		thing.inside = _look("inside")
		# Mortar and plaster on both sides hold its ends, and the floor its foot. What lies on top holds nothing.
		if not falls: thing.fixed = func(p: Vector3) -> bool: return p.y < 0.01 or absf(p.x) > wide * 0.5 - 0.01
		thing.broke.connect(_dust.bind(row))
		thing.transform = row.at
		add_child(thing)
		row.thing = thing
	row.panes = []
	for has in row.holes if all and not falls else []:
		if has.open: continue
		var hole: Rect2 = has.rect
		# Behind shutters and in doors there is wood. STAND-IN
		var pane: Breakable
		if has.glass:
			pane = Pane.new(hole.size, hash([key, hole.position]))
			pane.most = 24 # street budget. Several panes can break together.
			if looks.has("glass"): pane.skin = looks.glass
			pane.broke.connect(_glass.bind(row.house))
		else:
			pane = Breakable.new("wood", [{"size": Vector3(hole.size.x, hole.size.y, 0.04), "place": Transform3D(Basis(), Vector3(0, hole.size.y * 0.5, 0))}], hash([key, hole.position]))
			var half: float = hole.size.x * 0.5 - 0.02
			var up: float = hole.size.y - 0.02
			pane.fixed = func(p: Vector3) -> bool: return absf(p.x) > half or p.y < 0.02 or p.y > up
			pane.skin = _look("wood")
			pane.inside = pane.skin
		pane.transform = row.at.translated_local(Vector3(hole.get_center().x, hole.position.y, -0.1))
		add_child(pane)
		row.panes.append(pane)
	row.kept = Array(stands) if not all else range(row.parts)
	row.deep = _depth(row, house)
	# Rooms that meet become one.
	for other: Dictionary in bays.values(): if other.house == one.house and other.storey == key.z and other.at.origin.distance_to(row.at.origin) < 15.0: _furnish(other)
	_busy[one.house] = 40
	broke.emit(one.house, key.z, place[0] * Vector3(0, place[1].y * 0.5, 0))
	return row


# Floor, ceiling and three walls, bare, and none where another room is.
func _furnish(row: Dictionary) -> void:
	if is_instance_valid(row.get("room")): row.room.queue_free()
	var deep: float = row.deep
	var wide: float = row.size.x
	var high: float = row.size.y
	var room := StaticBody3D.new()
	room.collision_mask = 0
	room.set_meta("surface", "concrete")
	room.transform = row.at
	var others := bays.values().filter(func(other): return other != row and other.house == row.house and other.storey == row.storey and other.at.origin.distance_to(row.at.origin) < 15.0)
	var slabs := [["room", Vector3(wide, THICK, deep), Vector3(0, high - THICK * 0.5, -THICK - deep * 0.5)]]
	# Where the wall below is gone the floor goes too. No two lie at quite the same height, or they would flicker where they cross.
	if not _lost(row): slabs.append(["floor", Vector3(wide, THICK, deep), Vector3(0, -THICK * 0.5 - 0.003 * (row.wall % 4), -THICK - deep * 0.5)])
	var left := Vector2(0.05 - wide * 0.5, -THICK)
	var back := -THICK - deep
	for line in [[left, Vector2(left.x, back)], [Vector2(-wide * 0.5, back), Vector2(wide * 0.5, back)], [Vector2(-left.x, back), Vector2(-left.x, -THICK)]]:
		var long: float = line[0].distance_to(line[1])
		var parts := maxi(roundi(long / 0.25), 1)
		var from := -1
		for k in parts + 1:
			var stands := false
			if k < parts:
				var p: Vector2 = line[0].lerp(line[1], (k + 0.5) / parts)
				var at: Vector3 = row.at * Vector3(p.x, 0, p.y)
				stands = not others.any(func(other) -> bool:
					var q: Vector3 = other.at.affine_inverse() * at
					return absf(q.x) < other.size.x * 0.5 + 0.1 and q.z < 0.1 and q.z > -THICK - other.deep)
			if stands and from < 0: from = k
			elif not stands and from >= 0:
				var a: Vector2 = line[0].lerp(line[1], float(from) / parts)
				var b: Vector2 = line[0].lerp(line[1], float(k) / parts)
				slabs.append(["room", Vector3(maxf(absf(b.x - a.x), 0.1), high, maxf(absf(b.y - a.y), 0.1)), Vector3((a.x + b.x) * 0.5, high * 0.5, (a.y + b.y) * 0.5)])
				from = -1
	for slab in slabs:
		var shape := BoxShape3D.new()
		shape.size = slab[1]
		var mesh := BoxMesh.new()
		mesh.size = slab[1]
		_stand(room, mesh, shape, slab[0], slab[2])
	var step := _step(row.wall, row.bay)
	if step and step.storey == row.storey and maxf(step.rise.x, step.rise.y) > 0.05: _ramp(room, wide, step.rise)
	add_child(room)
	row.room = room


func _stand(on: Node3D, mesh: Mesh, shape: Shape3D, look: String, at := Vector3.ZERO) -> void:
	var seen := MeshInstance3D.new()
	seen.mesh = mesh
	seen.position = at
	seen.material_override = _look(look)
	on.add_child(seen)
	var holder := CollisionShape3D.new()
	holder.shape = shape
	holder.position = at
	on.add_child(holder)


# Rubble from the ground outside down to the floor, as footing.gd walks on it.
func _ramp(room: Node3D, wide: float, rise: Vector2) -> void:
	var half := wide * 0.5 - 0.1
	var left := maxf(rise.x, 0.0)
	var right := maxf(rise.y, 0.0)
	var foot: float = -town.footing.RAMP
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var high := [Vector3(-half, left, 0), Vector3(half, right, 0)]
	var low := [Vector3(-half, 0, foot), Vector3(half, 0, foot), Vector3(-half, 0, 0), Vector3(half, 0, 0)]
	for p in [high[0], low[0], low[1], high[0], low[1], high[1], low[2], low[0], high[0], low[3], high[1], low[1]]: tool.add_vertex(p)
	tool.generate_normals()
	var shape := ConvexPolygonShape3D.new()
	shape.points = PackedVector3Array(high + low)
	_stand(room, tool.commit(), shape, "rubble")


# To the middle of the house, or as deep as a room is. In a sharp corner no farther than its shorter side.
func _depth(row: Dictionary, house: Dictionary) -> float:
	var into: Vector3 = -row.at.basis.z
	var deep := DEEP
	for x in [-0.5, 0.0, 0.5]:
		var from: Vector3 = row.at * Vector3(x * (row.size.x - 0.3), 0, -0.05)
		var a := Vector2(from.x, from.z)
		var b := a + Vector2(into.x, into.z) * 60.0
		for i in house.walls:
			var w := town.footing.wall(i)
			var hit = Geometry2D.segment_intersects_segment(a, b, w[0], w[1])
			if hit != null: deep = minf(deep, a.distance_to(hit) * (0.5 if x == 0.0 else 1.0) - THICK * 2.0)
	return maxf(deep, 0.6)


func _painted(colour: Color) -> Material:
	if not _plain.has(colour):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = colour
		mat.roughness = 0.9
		_plain[colour] = mat
	return _plain[colour]


func _look(name: String) -> Material:
	if looks.has(name): return looks[name]
	if name == "wall" and town: return town.material("wall")
	if not _plain.has(name):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = {"inside": Color(0.47, 0.36, 0.3), "room": Color(0.62, 0.6, 0.55), "floor": Color(0.35, 0.29, 0.23), "rubble": Color(0.46, 0.4, 0.35), "glass": Color(0.55, 0.65, 0.63, 0.3), "wood": Color(0.16, 0.12, 0.09)}.get(name, Color(0.55, 0.52, 0.48))
		mat.roughness = 0.95
		if name == "glass":
			mat.roughness = 0.05
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		_plain[name] = mat
	return _plain[name]


# --- what is drawn, and what stops a bullet

func _listen(body) -> void:
	if not is_instance_valid(body): return
	if fronts and not Blow.feeler(body): Blow.feel(body, self)
	elif not fronts and Blow.feeler(body) == self: body.remove_meta(Blow.FEELS)


func _came(id: String, node: Node3D) -> void:
	if solid: _listen(solid.bodies.get(id))
	_drawn.erase(id)
	var box := town.box(id).grow(0.5)
	for key in bays: if box.has_point(bays[key].at.origin + Vector3.UP * 0.5): _cut(bays[key], id)
	for house in houses: if house.fallen and box.intersects(house.box): _raze(house, id)
	# A solid.gd that heard of it first has made its bodies out of the whole walls.


func _cut(row: Dictionary, only := "") -> void:
	for id in [only] if only else town.shown.keys():
		if not only and not town.box(id).grow(0.5).has_point(row.at.origin + Vector3.UP * 0.5): continue
		# The lowest one goes down to the foot of the wall, which may lie under the ground.
		var down := 1.5 if row.storey == 0 else 0.0
		var up := 0.05 if row.storey == houses[row.house].storeys - 1 else 0.0
		_change(id, ["wall"], func(arrays): return Carve.out(arrays, row.at.translated_local(Vector3(0, -down, 0)), row.size + Vector2(0, down + up), 0.05, true))


func _raze(house: Dictionary, id: String) -> void:
	var ring: PackedVector2Array = Geometry2D.offset_polygon(house.ring, 0.05)[0]
	var stays := _beside(house)
	var eaves := _shrunk(house.yards)
	# By a place behind it: the wall of a neighbour that leans on this house has that neighbour behind it. What stands in its yard stays, but eaves go that hang into it.
	var mine := func(p: Vector2, lies: bool) -> bool:
		if not Geometry2D.is_point_in_polygon(p, ring): return false
		return not (eaves if lies else house.yards).any(func(yard): return Geometry2D.is_point_in_polygon(p, yard)) and not (lies and stays.call(p))
	_change(id, ["wall", "roof"], func(arrays): return Carve.without(arrays, func(p: Vector3, out: Vector3): return p.y > house.foot - 1.5 and p.y < house.top + 6.0 and mine.call(Vector2(p.x - out.x * 0.1, p.z - out.z * 0.1), out.y > 0.3)))


# The finishes of a section that change are drawn by nodes of their own from then on.
func _change(id: String, finishes: Array, how: Callable) -> void:
	if not town.shown.has(id): return
	if not _drawn.has(id): _drawn[id] = {}
	for finish in finishes:
		if not _drawn[id].has(finish):
			var found := []
			for part: MeshInstance3D in town.shown[id].find_children("*", "MeshInstance3D", true, false):
				if part.has_meta("ruins"): continue
				for i in part.mesh.get_surface_count():
					if part.mesh.surface_get_material(i) == null or part.mesh.surface_get_material(i).resource_name != finish: continue
					var node := MeshInstance3D.new()
					node.set_meta("ruins", true)
					node.material_override = part.get_surface_override_material(i)
					part.set_surface_override_material(i, nothing())
					part.add_child(node)
					found.append({"node": node, "arrays": part.mesh.surface_get_arrays(i)})
			_drawn[id][finish] = found
		var all := PackedVector3Array()
		for one in _drawn[id][finish]:
			one.arrays = how.call(one.arrays)
			var mesh := ArrayMesh.new()
			if one.arrays[Mesh.ARRAY_INDEX].size(): mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, one.arrays)
			one.node.mesh = mesh
			all.append_array(one.node.get_parent().transform * Carve.faces(one.arrays) if one.node.get_parent() != town.shown[id] else Carve.faces(one.arrays))
		if solid and _drawn[id][finish]: solid.swap(id, finish, all)


static var _gone: ShaderMaterial
## For the walls and roofs of a town whose houses wear fronts: they stop bodies and are not drawn.
static func nothing() -> ShaderMaterial:
	if not _gone:
		_gone = ShaderMaterial.new()
		_gone.shader = Shader.new()
		_gone.shader.code = "shader_type spatial; render_mode unshaded, shadows_disabled; void vertex() { VERTEX = vec3(0.0); }"
	return _gone


# --- what hits it

# Until a bay opens a single town mesh stops the blow. Look up the same
# window rectangle as open() before paying for a room and physical glass.
func struck(blow: Dictionary) -> Dictionary:
	if not fronts or not town or blow.energy <= 0.0: return {}
	if blow.shape >= 0 and is_instance_valid(blow.on):
		var owner: Object = blow.on.shape_owner_get_owner(blow.on.shape_find_owner(blow.shape))
		if not owner or owner.get_meta("finish", "") != "wall": return {}
	var key := bay_at(blow.at, 0.08)
	if key.x < 0 or houses[_walls[key.x].house].fallen: return {}
	var place := _place(key)
	var local: Vector3 = place[0].affine_inverse() * blow.at
	var point := Vector2(local.x, local.y)
	var holes: Array = bays[key].holes if bays.has(key) else fronts.seen(place[0], place[1]).get("openings", [])
	for hole in holes:
		if not hole.glass or hole.open or not hole.rect.has_point(point): continue
		if not bays.has(key) and blow.energy * Breakable.GIVES.get(blow.kind, 1.0) < Pane.CRACK:
			return {"surface": "glass"}
		for pane in open(key).get("panes", []):
			if not is_instance_valid(pane) or not pane is Pane or pane.shattered: continue
			var p: Vector3 = pane.to_local(blow.at)
			if absf(p.x) > pane.parts[0].size.x * 0.5 or p.y < 0.0 or p.y > pane.parts[0].size.y: continue
			var hit := blow.duplicate()
			hit.on = pane.chunks[0]
			hit.at = pane.to_global(Vector3(p.x, p.y, 0.0))
			var result: Dictionary = pane.struck(hit)
			result.surface = "glass"
			return result
	return {}


func _glass(at: Vector3, _what: String, energy: float, count: int, house: int) -> void:
	if count == 0: return
	_busy[house] = 40 # check access again even for a window hit long after the wall
	if report: report.strike("glass", at, minf(energy, 20000.0))


# A nearby blast can break glass without bringing down the masonry. Creating
# a room is costly, so open only the nearest exposed glazed bay in this pass.
# Windows in previously opened bays already hear blasts through Blow.BLASTS.
func _rattle(at: Vector3, radius: float, energy: float, cover: int, opened: Array) -> void:
	var best := Vector3i(-1, 0, 0)
	var near := minf(radius, 6.0) # m, limit for whole fronts, estimated
	for i in _near(at, near):
		if not _walls.has(i): continue
		var one: Dictionary = _walls[i]
		if houses[one.house].fallen: continue
		var key := bay_at(at, near, i)
		if key.x < 0 or key in opened or bays.has(key) or _shut(key): continue
		var place := _place(key)
		var p: Vector3 = place[0].affine_inverse() * at
		if p.z <= 0.0: continue
		for hole in fronts.seen(place[0], place[1]).get("openings", []):
			if not hole.glass or hole.open: continue
			var edge := Vector2(p.x, p.y).clamp(hole.rect.position, hole.rect.end)
			var point: Vector3 = place[0] * Vector3(edge.x, edge.y, -0.1)
			var d := maxf(point.distance_to(at), 0.4)
			if d >= near or energy / (d * d) * (1.0 - d / radius) < Pane.RELEASE: continue
			if cover:
				var face: Vector3 = place[0] * Vector3(edge.x, edge.y, 0.01)
				var query := PhysicsRayQueryParameters3D.create(at, face, cover)
				if not get_world_3d().direct_space_state.intersect_ray(query).is_empty(): continue
			near = d
			best = key
	if best.x >= 0:
		for pane in open(best).get("panes", []):
			if pane is Pane: pane.blast(at, radius, energy, cover)


## An explosion, as blow.gd's group gets it.
func blast(at: Vector3, radius: float, energy: float, cover := 0) -> void:
	if town == null or not (energy > 0.0 and radius > 0.0 and at.is_finite()): return
	var far := minf(sqrt(energy / OPENS), radius)
	var opened := []
	for i in _near(at, far):
		if not _walls.has(i): continue
		var one: Dictionary = _walls[i]
		var house: Dictionary = houses[one.house]
		if house.fallen: continue
		var p: Vector3 = one.at.affine_inverse() * at
		var spot := Vector3(clampf(p.x, 0.0, one.long), clampf(p.y, 0.0, house.top - house.foot), 0.0)
		var away := maxf(p.distance_to(spot), 0.4)
		if away > radius or energy / (away * away) * (1.0 - away / radius) < OPENS: continue
		# All stretches that it reaches with as much.
		var wide: float = one.long / one.many
		for bay in range(int(maxf(spot.x - far, 0.0) / wide), int(minf(spot.x + far, one.long - 0.01) / wide) + 1):
			for storey in range(int(maxf(spot.y - far, 0.0) / house.high), int(minf(spot.y + far, house.top - house.foot - 0.01) / house.high) + 1):
				var q := Vector3(clampf(p.x, bay * wide, (bay + 1) * wide), clampf(p.y, storey * house.high, (storey + 1) * house.high), 0.0)
				var d := maxf(p.distance_to(q), 0.4)
				if d < radius and energy / (d * d) * (1.0 - d / radius) >= OPENS and not bays.has(Vector3i(i, bay, storey)): opened.append(Vector3i(i, bay, storey))
	if fronts: _rattle(at, radius, energy, cover, opened)
	for key in opened: for pane in open(key).get("panes", []): pane.blast(at, radius, energy)
	for key in bays:
		var row: Dictionary = bays[key]
		if not is_instance_valid(row.get("thing")) or houses[row.house].fallen: continue
		var p: Vector3 = row.at.affine_inverse() * at
		var throws := sqrt(energy / (OPENS * TEARS))
		if p.distance_to(p.clamp(Vector3(-row.size.x * 0.5, 0, 0), Vector3(row.size.x * 0.5, row.size.y, 0))) > throws: continue
		# Round, but by whole blocks and not two alike.
		if row.thing.loosen(func(box: AABB): return (box.get_center() - p).length() < throws * randf_range(0.85, 1.15)):
			row.push = [at, Vector3.ZERO, energy]
			row.wait = 0
		for pane in row.panes:
			if not is_instance_valid(pane): continue
			var q: Vector3 = pane.global_transform.affine_inverse() * at
			var goes := func(box: AABB) -> bool: return q.distance_to(q.clamp(box.position, box.end)) < throws
			if pane.loosen(goes): pane.strike(pane.global_transform * Vector3(0, 0.8, 0), -row.at.basis.z, 800.0, 0.6)
		_busy[row.house] = 40


# Whether a place belongs to another house that stands beside this one, round it or in its yard.
func _beside(house: Dictionary) -> Callable:
	var there := houses.filter(func(other): return other != house and not other.fallen and other.box.grow(1.0).intersects(house.box))
	return func(p: Vector2) -> bool: return there.any(func(other): return _in(other, p))


static func _shrunk(yards: Array) -> Array:
	var out := []
	for yard in yards: out.append_array(Geometry2D.offset_polygon(yard, -0.7))
	return out


# What driver.gd asks when its car meets a wall. The share of its speed that it keeps going through, or -1.
func _rammed(what: Dictionary) -> float:
	if what.closing < THROUGH or Matter.row(matter).get("like") == "stone" and matter == "concrete": return -1.0
	# It drives in the plane and does not know how high.
	var hit := -1
	var p := Vector3.ZERO
	var least := 1.2
	for i in _near(what.at, least):
		if not _walls.has(i): continue
		var q: Vector3 = _walls[i].at.affine_inverse() * what.at
		var away := Vector2(q.x - clampf(q.x, 0.0, _walls[i].long), q.z).length()
		if away >= least: continue
		least = away
		hit = i
		p = q
	if hit < 0 or houses[_walls[hit].house].fallen: return -1.0
	var one: Dictionary = _walls[hit]
	var half: float = what.half + 0.15
	var heavy: float = 2.0 * half * HIGH * THICK * Matter.row(matter).density * HOLLOW
	var keeps: float = what.mass / (what.mass + heavy)
	var wide: float = one.long / one.many
	var from := clampf(p.x - half, 0.0, one.long)
	var to := clampf(p.x + half, 0.0, one.long)
	if to - from < half: return -1.0
	var keys := []
	for bay in range(int(from / wide), int(minf(to, one.long - 0.01) / wide) + 1):
		var step := _step(hit, bay)
		if step.is_empty() or maxf(absf(step.rise.x), absf(step.rise.y)) > LEVEL: return -1.0
		var key := Vector3i(hit, bay, step.storey)
		if not bays.has(key) and _shut(key): return -1.0
		keys.append(key)
	for key in keys:
		var row := open(key)
		var bay: int = key.y
		if not row.has("thing"): continue
		# Those that stand in its way go at once, those beside and above by what they still hang on.
		var s: float = bay * wide + wide * 0.5
		var low := from - s
		var high := to - s
		row.thing.loosen(func(box: AABB): return box.get_center().x > low and box.get_center().x < high and box.get_center().y < HIGH)
		row.push = [what.at, what.way * what.closing * keeps]
		for pane in row.panes: if is_instance_valid(pane): pane.strike(pane.global_transform * Vector3(0, 0.5, 0), what.way, 500.0, 0.5)
		row.wait = 0
	_breach(hit, from, to)
	return keeps


# --- what falls, and where one can go

func _physics_process(_dt: float) -> void:
	_frame += 1
	for key in bays:
		var row: Dictionary = bays[key]
		if not row.has("push"): continue
		# What came off gets the car's way, a frame after it came off.
		row.wait = row.get("wait", 0) + 1
		if row.wait < 3: continue
		for chunk in row.thing.chunks:
			if not is_instance_valid(chunk) or chunk.held or chunk.linear_velocity.length() > 3.0: continue
			# It is out of its bed and does not get stuck in it.
			for other in row.thing.chunks: if is_instance_valid(other) and other != chunk: chunk.add_collision_exception_with(other)
			if row.push.size() < 3: chunk.linear_velocity += row.push[1] * randf_range(0.4, 0.9)
			else:
				# Away from where it went off, most of it into the room behind.
				var away: Vector3 = chunk.middle() - row.push[0]
				chunk.linear_velocity += (away.normalized() + Vector3.UP * 0.2) * clampf(9.0 / maxf(away.length(), 0.5), 0.0, 11.0) * randf_range(0.5, 1.0)
		row.erase("push")
	# What has come to rest costs nothing any more.
	while _falling and _falling[0][1] < _frame:
		var body = _falling.pop_front()[0]
		if is_instance_valid(body): body.freeze = true
	for house in houses if _frame % 60 == 0 else []:
		if house.has("pieces") and house.pieces.all(func(piece): return not is_instance_valid(piece) or piece.freeze): _merge(house)
	while _clouds and _clouds[0][0] <= _frame:
		var one: Array = _clouds.pop_front()
		_cloud(one[1], one[2])
	if _frame % EACH: return
	# In the crush one is pressed through the thin ground now and then. Nobody sees it any more.
	for one in _falling: if is_instance_valid(one[0]) and one[0].position.y < one[2]: one[0].queue_free()
	for house in _busy.keys():
		_busy[house] -= 1
		_look_at(house)
		if _busy[house] <= 0: _busy.erase(house)


func _look_at(number: int) -> void:
	var house: Dictionary = houses[number]
	if house.fallen: return
	var gone := [] # metres of wall that a storey has lost
	gone.resize(house.storeys)
	gone.fill(0.0)
	var long := 0.0
	for i in house.walls:
		if not _walls.has(i): continue
		var one: Dictionary = _walls[i]
		long += one.long
		var ways: Array[Vector2] = []
		var any := false
		for storey in house.storeys:
			if not range(one.many).any(func(bay): return bays.has(Vector3i(i, bay, storey))): continue
			var both := _grid(i, storey)
			var grid: Array = both[0]
			_arch(i, storey, grid)
			var rows: int = grid.size()
			# Half way up a wall counts for the wall.
			var open_ := _runs(grid[rows / 2])
			for run in open_:
				gone[storey] += run.y - run.x
				if run.y - run.x > SPAN and not is_framed(number): _drop(i, storey + 1, run)
			any = true
			ways.append_array(_ways(i, storey, both[1]))
		# A car went through there, whatever still hangs in it.
		if any: _open_ways(i, ways + one.get("rammed", []))
	if is_framed(number): return
	for storey in house.storeys:
		if gone[storey] < long * HALF: continue
		fall(number)
		return


# Where a wall of one storey stands: rows of cells from the floor up, 1 for what is there. Twice: for what it bears, where a window counts as wall as long as its lintel lies on both sides, and for whoever wants
# to get through, where it counts as long as something is in it.
func _grid(i: int, storey: int) -> Array:
	var one: Dictionary = _walls[i]
	var house: Dictionary = houses[one.house]
	var many := maxi(roundi(one.long / CELL), 1)
	var rows := maxi(roundi(house.high / CELL), 1)
	var wide: float = one.long / one.many
	var out := []
	for y in rows:
		var row := PackedByteArray()
		row.resize(many)
		row.fill(1)
		out.append(row)
	for bay in one.many:
		var key := Vector3i(i, bay, storey)
		if not bays.has(key): continue
		var from: float = bay * wide
		for y in rows: for x in range(ceili(from / CELL - 0.5), mini(ceili((from + wide) / CELL - 0.5), many)): out[y][x] = 0
		if not is_instance_valid(bays[key].get("thing")): continue
		for box: AABB in bays[key].thing.stands():
			var a: float = from + wide * 0.5 + box.position.x
			for y in range(maxi(ceili(box.position.y / CELL - 0.5), 0), mini(ceili(box.end.y / CELL - 0.5), rows)):
				for x in range(maxi(ceili(a / CELL - 0.5), 0), mini(ceili((a + box.size.x) / CELL - 0.5), many)): out[y][x] = 1
	var ways := out.map(func(row): return row.duplicate())
	for bay in one.many:
		var row: Dictionary = bays.get(Vector3i(i, bay, storey), {})
		if row.is_empty(): continue
		var from: float = (bay + 0.5) * wide
		for hole in row.holes:
			var a := clampi(roundi((from + hole.rect.position.x) / CELL), 0, many)
			var b := clampi(roundi((from + hole.rect.end.x) / CELL), 0, many)
			var low := clampi(roundi(hole.rect.position.y / CELL), 0, rows)
			var high := clampi(roundi(hole.rect.end.y / CELL), 0, rows)
			if high <= low or b <= a: continue
			# What its lintel lies on, just below it.
			var lies := high - 1
			if (a == 0 or out[lies][a - 1] == 1) and (b == many or out[lies][mini(b, many - 1)] == 1): for y in range(low, high): for x in range(a, b): out[y][x] = 1
		for pane in row.panes:
			if not is_instance_valid(pane): continue
			var at: Vector3 = row.at.affine_inverse() * pane.global_position
			for box: AABB in pane.stands():
				for y in range(clampi(roundi((at.y + box.position.y) / CELL), 0, rows), clampi(roundi((at.y + box.end.y) / CELL), 0, rows)):
					for x in range(clampi(roundi((from + at.x + box.position.x) / CELL), 0, many), clampi(roundi((from + at.x + box.end.x) / CELL), 0, many)): ways[y][x] = 1
	return [out, ways]


static func _runs(row: PackedByteArray) -> Array[Vector2]:
	var out: Array[Vector2] = []
	var from := -1
	for x in row.size() + 1:
		var open_: bool = x < row.size() and row[x] == 0
		if open_ and from < 0: from = x
		elif not open_ and from >= 0:
			out.append(Vector2(from, x) * CELL)
			from = -1
	return out


# The triangle above each opening comes down, and what stands beside one that is gone holds on to nothing there.
func _arch(i: int, storey: int, grid: Array) -> void:
	var one: Dictionary = _walls[i]
	var wide: float = one.long / one.many
	var falls := []
	for y in grid.size(): for run in _runs(grid[y]):
		if run.y - run.x > CELL * 2.5: falls.append([run.x, run.y, y * CELL])
	for bay in one.many:
		var row: Dictionary = bays.get(Vector3i(i, bay, storey), {})
		if not is_instance_valid(row.get("thing")): continue
		var middle: float = (bay + 0.5) * wide
		if falls: row.thing.loosen(func(box: AABB) -> bool:
			var p := box.get_center()
			return falls.any(func(f): return p.y > f[2] and absf(middle + p.x - (f[0] + f[1]) * 0.5) < (f[1] - f[0]) * 0.5 - (p.y - f[2]) - 0.05))
		for side in [-1, 1]:
			var other: Dictionary = bays.get(Vector3i(i, bay + side, storey), {})
			if other.is_empty(): continue
			var x := clampi(int((middle + side * (wide * 0.5 + CELL * 0.5)) / CELL), 0, grid[0].size() - 1)
			row.thing.let_go(func(box: AABB): return (box.end.x if side > 0 else -box.position.x) > wide * 0.5 - 0.02 and box.position.y > 0.02 and grid[clampi(int(box.get_center().y / CELL), 0, grid.size() - 1)][x] == 0)


# The wall above an opening that nothing bridges.
func _drop(i: int, from: int, run: Vector2) -> void:
	var one: Dictionary = _walls[i]
	var wide: float = one.long / one.many
	for storey in range(from, houses[one.house].storeys):
		for bay in one.many:
			var middle: float = (bay + 0.5) * wide
			if middle < run.x or middle > run.y: continue
			var key := Vector3i(i, bay, storey)
			if bays.has(key) and bays[key].falls: continue
			var row := open(key)
			if row.is_empty(): continue
			row.falls = true
			if is_instance_valid(row.get("thing")):
				row.thing.let_go(func(_box): return true)
				# It leans out before it falls.
				row.push = [row.at.origin, row.at.basis.z * 1.6 + Vector3.DOWN * 1.0]
				row.wait = 0
			for pane in row.panes: if is_instance_valid(pane): pane.let_go(func(_box): return true)
			if is_instance_valid(row.room):
				_furnish(row)
				if _lost(row): _slab(row.at.translated_local(Vector3(0, -THICK * 0.5, -THICK - row.deep * 0.5)), Vector3(row.size.x * 0.96, THICK, row.deep * 0.96), "inside", houses[one.house], 4)


# Whether its floor went down with what was below. Where somebody may be by then it stays, or they would be shut in.
static func _lost(row: Dictionary) -> bool: return row.falls and not row.has("walked")


# Where somebody gets through a wall, from the ground outside into the storey that it leads to.
func _ways(i: int, storey: int, grid: Array) -> Array[Vector2]:
	var one: Dictionary = _walls[i]
	var free := PackedByteArray()
	free.resize(grid[0].size())
	free.fill(1)
	for bay in one.many:
		var step := _step(i, bay)
		if step.is_empty() or step.storey != storey or _lost(bays.get(Vector3i(i, bay, storey), {"falls": true})): continue
		var low := 1 + ceili(maxf(maxf(step.rise.x, step.rise.y), 0.0) / CELL)
		for x in range(roundi(free.size() * float(bay) / one.many), roundi(free.size() * (bay + 1.0) / one.many)):
			free[x] = 0
			for y in range(low, mini(low + int(WALKS / CELL), grid.size())): free[x] |= grid[y][x]
	return _runs(free).filter(func(run): return run.y - run.x > 0.5)


func _breach(i: int, from: float, to: float) -> void:
	var one: Dictionary = _walls[i]
	if not one.has("rammed"): one.rammed = []
	one.rammed.append(Vector2(from, to))
	_busy[one.house] = 40
	_open_ways(i, one.rammed + (town.footing.breaches.get(i, []) if not one.turned else []))


func _open_ways(i: int, ways: Array) -> void:
	var one: Dictionary = _walls[i]
	var ground := town.footing
	# From the first end as footing.gd has it, in order and without overlap.
	var all := ways.map(func(run): return Vector2(one.long - run.y, one.long - run.x) if one.turned else run)
	all.sort()
	var out := []
	for run in all:
		if out and run.x <= out[-1].y + 0.01: out[-1].y = maxf(out[-1].y, run.y)
		else: out.append(run)
	if out.is_empty(): ground.breaches.erase(i)
	else: ground.breaches[i] = out
	for bay in one.many:
		var step := _step(i, bay)
		if step.is_empty() or out.is_empty(): continue
		var row: Dictionary = bays.get(Vector3i(i, bay, step.storey), {})
		if row.is_empty() or row.has("walked") or row.falls: continue
		row.walked = true
		ground.add_room({"at": row.at, "half": row.size.x * 0.5, "deep": row.deep + THICK, "rise": step.rise, "ruins": Vector3i(i, bay, step.storey)})


# --- a whole house

## It comes down: what was drawn of it goes, its walls and floors fall as slabs, and a heap is left.
func fall(number: int) -> void:
	var house: Dictionary = houses[number]
	if house.fallen: return
	var slabs := []
	# Of the colour that most of its first wall has.
	house.skin = _look("wall")
	if fronts:
		var some: Array = house.walls.filter(func(i): return _walls.has(i))
		var seen: Dictionary = fronts.seen.callv(_place(Vector3i(some[0], 0, 0))) if some else {}
		if seen.has("colour"): house.skin = _painted(seen.colour)
	for i in house.walls:
		if not _walls.has(i): continue
		var one: Dictionary = _walls[i]
		for storey in house.storeys: for bay in one.many:
			var key := Vector3i(i, bay, storey)
			if bays.has(key): continue
			var place := _place(key)
			slabs.append([place[0].translated_local(Vector3(0, place[1].y * 0.5, -THICK * 0.5)), Vector3(place[1].x, place[1].y, THICK), "wall"])
	house.fallen = true
	for key in bays.keys():
		if bays[key].house != number: continue
		var row: Dictionary = bays[key]
		if is_instance_valid(row.get("thing")): row.thing.let_go(func(_box): return true)
		if is_instance_valid(row.room): row.room.queue_free()
		for pane in row.panes: if is_instance_valid(pane): pane.let_go(func(_box): return true)
		bays.erase(key)
	town.footing.drop_rooms(func(one): return one.has("ruins") and _walls[one.ruins.x].house == number)
	for i in house.walls:
		town.footing.breaches.erase(i)
		if _walls.has(i): _walls[i].erase("rammed")
	for id in town.shown: if town.box(id).grow(0.5).intersects(house.box): _raze(house, id)
	if fronts: fronts.raze(house.ring, _beside(house), house.yards)
	slabs.append_array(_floors(house))
	# Of a very large house some are missing. The heap has their place.
	if slabs.size() > PIECES:
		slabs.shuffle()
		slabs.resize(PIECES)
	var each := clampi(PIECES / maxi(slabs.size(), 1), 1, 11)
	house.pieces = []
	for slab in slabs: _slab(slab[0], slab[1], slab[2], house, each)
	_heap(house, true)
	for wave in 5: _clouds.append([_frame + wave * 0.35 * Engine.physics_ticks_per_second, house, wave])
	_clouds.sort_custom(func(a, b): return a[0] < b[0])
	if report: report.strike("brick", house.middle, 1e5)
	fell.emit(number, house.middle)


# Dust all round, from the foot up, for as long as it falls.
func _cloud(house: Dictionary, wave: int) -> void:
	if not is_instance_valid(impact): return
	for i in house.ring.size():
		var a: Vector2 = house.ring[i]
		var b: Vector2 = house.ring[(i + 1) % house.ring.size()]
		for k in maxi(int(a.distance_to(b) / 5.0), 1):
			var p := a.lerp(b, (k + randf()) / maxi(int(a.distance_to(b) / 5.0), 1))
			var at := Vector3(p.x, house.foot + randf_range(0.3, 1.0) * (house.top - house.foot) * (1.0 - wave * 0.18), p.y)
			impact.strike(at, ((at - house.middle) * Vector3(1, 0, 1)).normalized(), Vector3.DOWN, 1.5e5, "plaster", null, "blunt")


# Squares of floor and roof that lie within its outline.
func _floors(house: Dictionary) -> Array:
	var out := []
	var box: AABB = house.box
	var wide := maxf(4.5, sqrt(box.size.x * box.size.z * house.storeys / (PIECES * 0.4)))
	var many := Vector2i(maxi(roundi(box.size.x / wide), 1), maxi(roundi(box.size.z / wide), 1))
	var size := Vector2(box.size.x / many.x, box.size.z / many.y)
	for storey in range(1, house.storeys + 1): for x in many.x: for z in many.y:
		var p := Vector2(box.position.x + (x + 0.5) * size.x, box.position.z + (z + 0.5) * size.y)
		if _in(house, p): out.append([Transform3D(Basis(), Vector3(p.x, house.foot + storey * house.high - THICK * 0.5, p.y)), Vector3(size.x * 0.96, THICK, size.y * 0.96), "inside"])
	return out


# A slab in the pieces that it breaks into. The same few ways of breaking serve all slabs of one size.
var _shards := {}
func _broken(size: Vector3, many: int, look: String, skin: Material) -> Array:
	var key := [size.snapped(Vector3.ONE * 0.01), many, look, skin.get_instance_id(), randi() % 3]
	if _shards.has(key): return _shards[key]
	var sites := PackedVector3Array()
	for i in many:
		var spot := Vector3(randf_range(-.48, .48), randf_range(-.48, .48), randf_range(-.48, .48))
		# Small chips at one crushed edge, broader pieces across the span.
		if many >= 6 and i >= many - 3:
			spot = (sites[0] / size + spot * .24).clamp(-Vector3.ONE * .49, Vector3.ONE * .49)
		sites.append(spot * size)
	var out := []
	for piece: Cells.Piece in Cells.cut(Cells.box(size), sites):
		var tools := [SurfaceTool.new(), SurfaceTool.new()]
		for tool in tools: tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		var used := [false, false]
		for f in piece.faces:
			# Plaster on the street's side only.
			var side := 0 if look == "wall" and f.normal.z > 0.9 else 1
			used[side] = true
			for i in range(1, f.points.size() - 1): for k in [0, i + 1, i]:
				tools[side].set_normal(f.normal)
				tools[side].add_vertex(f.points[k] - piece.centre)
		var mesh := ArrayMesh.new()
		for side in 2:
			if not used[side]: continue
			mesh = tools[side].commit(mesh)
			mesh.surface_set_material(mesh.get_surface_count() - 1, skin if side == 0 else _look("inside"))
		var shape := ConvexPolygonShape3D.new()
		shape.points = PackedVector3Array(Array(piece.corners).map(func(p): return (p - piece.centre) * 0.96))
		out.append({"mesh": mesh, "shape": shape, "at": piece.centre, "volume": piece.volume})
	_shards[key] = out
	return out


func _slab(at: Transform3D, size: Vector3, look: String, house: Dictionary, each: int) -> void:
	# What stands low gives way first and sideways, and what is above comes down on it.
	var low := 1.0 - clampf((at.origin.y - house.foot) / maxf(house.top - house.foot, 1.0), 0.0, 1.0)
	var into: Vector3 = ((house.middle - at.origin) * Vector3(1, 0, 1)).limit_length(1.0)
	for piece in _broken(size, each, look, house.get("skin", _look("wall"))):
		var body := RigidBody3D.new()
		body.mass = piece.volume * Matter.row(matter).density
		body.set_meta("surface", matter)
		body.set_meta("ruins", true)
		body.angular_damp = 0.8
		var shape := CollisionShape3D.new()
		shape.shape = piece.shape
		body.add_child(shape)
		var seen := MeshInstance3D.new()
		seen.mesh = piece.mesh
		body.add_child(seen)
		add_child(body)
		body.transform = at.translated_local(piece.at)
		var velocity := into * randf_range(-1.5, 3.5) * low + Vector3(randf_range(-1, 1), randf_range(-2.5, -0.5), randf_range(-1, 1))
		var spin := Vector3(randf_range(-1, 1), randf_range(-0.6, 0.6), randf_range(-1, 1)) * (0.6 + low * 1.5)
		# In a full collapse, let lower walls start before the floors above.
		# Estimate 0.09 s per storey, capped for high rises. Individual slabs
		# above isolated breaches are already unsupported and drop at once.
		var delay := clampf((body.position.y - house.foot - house.high * .8) / house.high * .09, 0., .35) if house.has("pieces") else 0.
		if delay > 0.:
			body.set_meta("awaiting_release", true)
			body.sleeping = true
			body.freeze = true
			get_tree().create_timer(delay, false, true).timeout.connect(_release_slab.bind(body, velocity, spin))
		else:
			_release_slab(body, velocity, spin)
		if house.has("pieces"): house.pieces.append(body)
		_falling.append([body, _frame + (12.0 + randf() * 2.0) * Engine.physics_ticks_per_second, house.foot - 2.5])


func _release_slab(piece, velocity: Vector3, spin: Vector3) -> void:
	if not is_instance_valid(piece) or piece.is_queued_for_deletion(): return
	if piece.has_meta("awaiting_release"): piece.remove_meta("awaiting_release")
	piece.freeze = false
	piece.sleeping = false
	piece.linear_velocity = velocity
	piece.angular_velocity = spin


# What lies still becomes one thing to draw and one to stand on.
func _merge(house: Dictionary) -> void:
	for piece in house.pieces:
		if is_instance_valid(piece) and piece.has_meta("awaiting_release"): return
	var by := {}
	var body := StaticBody3D.new()
	body.set_meta("surface", matter)
	for piece in house.pieces:
		if not is_instance_valid(piece): continue
		var seen: MeshInstance3D = piece.get_child(1)
		for i in seen.mesh.get_surface_count():
			var look: Material = seen.mesh.surface_get_material(i)
			if not by.has(look):
				by[look] = SurfaceTool.new()
				by[look].begin(Mesh.PRIMITIVE_TRIANGLES)
			by[look].append_from(seen.mesh, i, piece.transform)
		var shape: Node3D = piece.get_child(0)
		piece.remove_child(shape)
		shape.transform = piece.transform
		body.add_child(shape)
		piece.queue_free()
	var mesh := ArrayMesh.new()
	for look in by:
		mesh = by[look].commit(mesh)
		mesh.surface_set_material(mesh.get_surface_count() - 1, look)
	var all := MeshInstance3D.new()
	all.mesh = mesh
	body.add_child(all)
	add_child(body)
	house.erase("pieces")


# What is left of it: a mound as wide as the house, a quarter as high.
func _heap(house: Dictionary, rises: bool) -> void:
	var box: AABB = house.box
	var high: float = (house.top - house.foot) * 0.22
	var fine := maxf(1.2, sqrt(box.size.x * box.size.z / 900.0))
	var many := Vector2i(maxi(ceili(box.size.x / fine), 4), maxi(ceili(box.size.z / fine), 4))
	var rings: Array = [house.ring] + house.yards
	var noise := FastNoiseLite.new()
	noise.seed = hash(house.middle)
	noise.frequency = 0.35
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var at := func(x: int, z: int) -> Vector3:
		var p := Vector2(box.position.x + box.size.x * x / many.x, box.position.z + box.size.z * z / many.y)
		var edge := INF
		for ring in rings: for i in ring.size(): edge = minf(edge, Geometry2D.get_closest_point_to_segment(p, ring[i], ring[(i + 1) % ring.size()]).distance_to(p))
		if not _in(house, p): edge = 0.0
		return Vector3(p.x, maxf(high * smoothstep(0.0, 1.0, edge / maxf(high * 1.4, 1.0)) * (0.75 + 0.5 * noise.get_noise_2d(p.x, p.y)) + noise.get_noise_2d(p.x * 5.0, p.y * 5.0) * 0.35, 0.0) - (0.3 if edge <= 0.0 else 0.0), p.y) - Vector3(house.middle.x, 0, house.middle.z)
	var points := PackedVector3Array()
	for z in many.y + 1: for x in many.x + 1: points.append(at.call(x, z))
	for x in many.x: for z in many.y:
		var a := points[z * (many.x + 1) + x]
		var b := points[z * (many.x + 1) + x + 1]
		var c := points[(z + 1) * (many.x + 1) + x]
		var d := points[(z + 1) * (many.x + 1) + x + 1]
		for p in [a, b, c, b, d, c]:
			tool.set_smooth_group(-1)
			tool.add_vertex(p)
	tool.generate_normals()
	var body := StaticBody3D.new()
	body.set_meta("surface", matter)
	var seen := MeshInstance3D.new()
	seen.mesh = tool.commit()
	seen.material_override = _look("rubble")
	body.add_child(seen)
	var shape := CollisionShape3D.new()
	shape.shape = seen.mesh.create_trimesh_shape()
	shape.shape.backface_collision = true
	body.add_child(shape)
	add_child(body)
	body.position = house.middle
	house.heap = body
	# A town draws no ground below its houses.
	var cellar := StaticBody3D.new()
	cellar.set_meta("surface", "concrete")
	var slab := CollisionShape3D.new()
	slab.shape = BoxShape3D.new()
	slab.shape.size = Vector3(box.size.x, 1.0, box.size.z)
	cellar.add_child(slab)
	add_child(cellar)
	cellar.position = Vector3(box.get_center().x, house.foot - 0.53, box.get_center().z)
	if rises:
		# It grows among what comes down, and that is what one stands on and shoots at.
		shape.disabled = true
		body.position.y -= high * 1.3
		create_tween().tween_property(body, "position:y", house.middle.y, 2.2).set_delay(0.5).set_ease(Tween.EASE_OUT)


# --- the rest

func _dust(at: Vector3, _what: String, energy: float, pieces: int, row: Dictionary) -> void:
	_busy[row.house] = 40
	if pieces < 2 or _frame - row.get("dusty", -100) <= 6: return
	var out: Vector3 = row.at.basis.z
	if impact: impact.strike(at, out, -out, minf(energy, 20000.0), "plaster", null, "blunt")
	if report: report.strike(matter, at, minf(energy, 20000.0))
	row.dusty = _frame


## For a saved game, and back: which stretches are open and which of their blocks stand, and which houses fell. Pieces that lie about are not kept.
func state() -> Dictionary:
	var rows := []
	var rammed := {}
	for i in _walls: if _walls[i].has("rammed"): rammed[i] = _walls[i].rammed
	for key in bays:
		var row: Dictionary = bays[key]
		if houses[row.house].fallen: continue
		var stands := PackedInt32Array()
		if is_instance_valid(row.get("thing")):
			for chunk in row.thing.chunks: if is_instance_valid(chunk) and chunk.held: for i in chunk.bits: if not row.thing.bits[i].loose: stands.append(row.kept[row.thing.bits[i].part])
		rows.append([key, stands, row.falls])
	return {} if rows.is_empty() and not houses.any(func(h): return h.fallen) else {"bays": rows, "fell": range(houses.size()).filter(func(i): return houses[i].fallen), "rammed": rammed}


func restore(from: Dictionary) -> void:
	if bays or houses.any(func(house): return house.fallen): return push_error("Something is broken already. restore() wants a town opened anew")
	for number in from.get("fell", []):
		if number >= houses.size(): continue
		houses[number].fallen = true
		for id in town.shown: if town.box(id).grow(0.5).intersects(houses[number].box): _raze(houses[number], id)
		if fronts: fronts.raze(houses[number].ring, _beside(houses[number]), houses[number].yards)
		_heap(houses[number], false)
	for row in from.get("bays", []): open(row[0], row[2], row[1], false)
	for i in from.get("rammed", {}):
		if not _walls.has(i): continue
		for run in from.rammed[i]: _breach(i, run.x, run.y)
