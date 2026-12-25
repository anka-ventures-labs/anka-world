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
const EACH := 6 # physics frames between two looks at what still stands

signal broke(house: int, storey: int, at: Vector3)
## It has begun to fall. Whoever is inside(), the game has to hurt or to put outside, with town.footing.standing(), for nobody walks out of rubble. A car gets out by ride.rescue()
signal fell(house: int, at: Vector3)

## wall, inside (of a wall, where it broke), room, floor, rubble.
var looks := {}
## What its walls are, a name of matter.json with `breaks`.
var matter := "brick"
## Whether a house stands on columns: is given its number and how many storeys it has.
var framed := func(_house: int, storeys: int) -> bool: return storeys >= FRAMED
var impact
var report
var fronts
var town: Town
var solid
## {walls: [wall], storeys, foot, top, high: of a storey, middle, ring, fallen}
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


func take(from: Town, bodies = null) -> void:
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
		if at.y > houses[i].foot - 1.0 and at.y < houses[i].top and Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), houses[i].ring): return i
	return -1


# --- what stands where

# Houses out of the outlines that stop feet: rows that go on from one to the next, back to the first.
func _read() -> void:
	houses.clear()
	_walls.clear()
	var ground := town.footing
	var many := ground._walls.size() / 5
	var ring := []
	for i in many:
		# What was added later, such as railings, has a foot.
		if is_finite(ground._feet[i]): break
		ring.append(i)
		var first: Vector2 = ground.wall(ring[0])[1]
		if ground.wall(i)[0].distance_to(first) > 0.02 and i < many - 1 and ground.wall(i + 1)[1].distance_to(ground.wall(i)[0]) < 0.02: continue
		if ring.size() >= 3: _house(ring)
		ring = []


func _house(ring: Array) -> void:
	var ground := town.footing
	var corners := PackedVector2Array()
	var foot := INF
	for i in ring: corners.append(ground.wall(i)[0])
	for p in corners: foot = minf(foot, ground.base(p.x, p.y) + ground.kerb)
	var top: float = ground._walls[ring[0] * 5 + 4]
	if top - foot < 2.2: return
	var storeys := maxi(roundi((top - foot) / STOREY), 1)
	var middle := Vector2.ZERO
	for p in corners: middle += p / corners.size()
	var house := {"walls": ring, "storeys": storeys, "foot": foot, "top": top, "high": (top - foot) / storeys, "middle": Vector3(middle.x, foot, middle.y), "ring": corners, "fallen": false}
	houses.append(house)
	for i in ring:
		var w := ground.wall(i)
		var long: float = w[0].distance_to(w[1])
		if long < 0.8: continue
		# The frame looks out of the house: X along the wall, Y up, Z to the street.
		var along := Vector3(w[1].x - w[0].x, 0, w[1].y - w[0].y) / long
		var from: Vector2 = w[0]
		if Geometry2D.is_point_in_polygon((w[0] + w[1]) * 0.5 + Vector2(along.cross(Vector3.UP).x, along.cross(Vector3.UP).z) * 0.05, corners) != (_yard(corners, ring)):
			along = -along
			from = w[1]
		_walls[i] = {"house": houses.size() - 1, "at": Transform3D(Basis(along, Vector3.UP, along.cross(Vector3.UP)), Vector3(from.x, foot, from.y)), "long": long, "many": maxi(roundi(long / BAY), 1), "turned": from != w[0]}


# Whether these are the walls round a yard, which look inwards: then the house lies outside of them.
func _yard(corners: PackedVector2Array, _ring: Array) -> bool:
	var a := corners[0]
	var b := corners[1]
	var out := (b - a).orthogonal().normalized() * 0.4
	var middle := (a + b) * 0.5
	var inside := middle + out if Geometry2D.is_point_in_polygon(middle + out, corners) else middle - out
	return town.footing._drawn(inside.x, inside.y) != town.footing.HOUSE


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

## Puts blocks where the wall was drawn, whole for now. Returns its row, or {} if there is none. With `falls` nothing holds them.
func open(key: Vector3i, falls := false, stands := PackedInt32Array(), all := true) -> Dictionary:
	if bays.has(key): return bays[key]
	if not _walls.has(key.x): return {}
	var one: Dictionary = _walls[key.x]
	var house: Dictionary = houses[one.house]
	if house.fallen or key.z < 0 or key.z >= house.storeys or key.y < 0 or key.y >= one.many: return {}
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
		var of := "glass" if has.glass else "wood"
		var pane := Breakable.new(of, [{"size": Vector3(hole.size.x, hole.size.y, 0.006 if has.glass else 0.04), "place": Transform3D(Basis(), Vector3(0, hole.size.y * 0.5, 0))}], hash([key, hole.position]))
		var half: float = hole.size.x * 0.5 - 0.02
		var up: float = hole.size.y - 0.02
		pane.fixed = func(p: Vector3) -> bool: return absf(p.x) > half or p.y < 0.02 or p.y > up
		pane.skin = _look(of)
		pane.inside = _look(of)
		pane.transform = row.at.translated_local(Vector3(hole.get_center().x, hole.position.y, -0.1))
		add_child(pane)
		row.panes.append(pane)
	row.kept = Array(stands) if not all else range(row.parts)
	row.room = _furnish(row, house)
	_busy[one.house] = 40
	broke.emit(one.house, key.z, place[0] * Vector3(0, place[1].y * 0.5, 0))
	return row


# Floor, ceiling and three walls, bare.
func _furnish(row: Dictionary, house: Dictionary) -> Node3D:
	var deep := _depth(row, house)
	var wide: float = row.size.x
	var high: float = row.size.y
	var room := StaticBody3D.new()
	room.collision_mask = 0
	room.set_meta("surface", "concrete")
	room.transform = row.at
	row.deep = deep
	# Where the wall below is gone the floor goes too.
	for slab in ([] if row.falls else [["floor", Vector3(wide, THICK, deep), Vector3(0, -THICK * 0.5, -THICK - deep * 0.5)]]) + [ ["room", Vector3(wide, THICK, deep), Vector3(0, high - THICK * 0.5, -THICK - deep * 0.5)],
			["room", Vector3(0.1, high, deep), Vector3(wide * 0.5 - 0.05, high * 0.5, -THICK - deep * 0.5)], ["room", Vector3(0.1, high, deep), Vector3(0.05 - wide * 0.5, high * 0.5, -THICK - deep * 0.5)],
			["room", Vector3(wide, high, 0.1), Vector3(0, high * 0.5, -THICK - deep)]]:
		var seen := MeshInstance3D.new()
		seen.mesh = BoxMesh.new()
		seen.mesh.size = slab[1]
		seen.position = slab[2]
		seen.material_override = _look(slab[0])
		room.add_child(seen)
		var holder := CollisionShape3D.new()
		holder.shape = BoxShape3D.new()
		holder.shape.size = slab[1]
		holder.position = slab[2]
		room.add_child(holder)
	add_child(room)
	return room


# To the middle of the house, or as deep as a room is.
func _depth(row: Dictionary, house: Dictionary) -> float:
	var from: Vector3 = row.at.origin
	var into: Vector3 = -row.at.basis.z
	var a := Vector2(from.x, from.z) + Vector2(into.x, into.z) * 0.1
	var b := a + Vector2(into.x, into.z) * 60.0
	var far := 60.0
	for i in house.walls:
		var w := town.footing.wall(i)
		var hit = Geometry2D.segment_intersects_segment(a, b, w[0], w[1])
		if hit != null: far = minf(far, a.distance_to(hit))
	return clampf(far * 0.5 - THICK, 0.6, DEEP)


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

func _came(id: String, node: Node3D) -> void:
	_drawn.erase(id)
	var box := town.box(id).grow(0.5)
	for key in bays: if box.has_point(bays[key].at.origin + Vector3.UP * 0.5): _cut(bays[key], id)
	for house in houses: if house.fallen and box.intersects(_bounds(house)): _raze(house, id)
	# A solid.gd that heard of it first has made its bodies out of the whole walls.


func _bounds(house: Dictionary) -> AABB:
	var out := AABB(Vector3(house.ring[0].x, house.foot, house.ring[0].y), Vector3.ZERO)
	for p in house.ring: out = out.expand(Vector3(p.x, house.top, p.y))
	return out


func _cut(row: Dictionary, only := "") -> void:
	for id in [only] if only else town.shown.keys():
		if not only and not town.box(id).grow(0.5).has_point(row.at.origin + Vector3.UP * 0.5): continue
		# The lowest one goes down to the foot of the wall, which may lie under the ground.
		var down := 1.5 if row.storey == 0 else 0.0
		var up := 0.05 if row.storey == houses[row.house].storeys - 1 else 0.0
		_change(id, ["wall"], func(arrays): return Carve.out(arrays, row.at.translated_local(Vector3(0, -down, 0)), row.size + Vector2(0, down + up)))


func _raze(house: Dictionary, id: String) -> void:
	var ring := Geometry2D.offset_polygon(house.ring, 0.05)
	_change(id, ["wall", "roof"], func(arrays): return Carve.without(arrays, func(p: Vector3): return p.y > house.foot - 1.5 and p.y < house.top + 6.0 and Geometry2D.is_point_in_polygon(Vector2(p.x, p.z), ring[0])))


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


# What driver.gd asks when its car meets a wall. The share of its speed that it keeps going through, or -1.
func _rammed(what: Dictionary) -> float:
	if what.closing < THROUGH or Matter.row(matter).get("like") == "stone" and matter == "concrete": return -1.0
	var key := bay_at(what.at + Vector3.UP * 0.2, 1.2)
	if key.x < 0: return -1.0
	var one: Dictionary = _walls[key.x]
	var p: Vector3 = one.at.affine_inverse() * what.at
	var half: float = what.half + 0.15
	var heavy: float = 2.0 * half * HIGH * THICK * Matter.row(matter).density * HOLLOW
	var keeps: float = what.mass / (what.mass + heavy)
	var wide: float = one.long / one.many
	var from := clampf(p.x - half, 0.0, one.long)
	var to := clampf(p.x + half, 0.0, one.long)
	if to - from < half: return -1.0
	for bay in range(int(from / wide), int(minf(to, one.long - 0.01) / wide) + 1):
		var row := open(Vector3i(key.x, bay, 0))
		if not row.has("thing"): continue
		# Those that stand in its way go at once, those beside and above by what they still hang on.
		var s: float = bay * wide + wide * 0.5
		var low := from - s
		var high := to - s
		row.thing.loosen(func(box: AABB): return box.get_center().x > low and box.get_center().x < high and box.get_center().y < HIGH)
		row.push = [what.at, what.way * what.closing * keeps]
		for pane in row.panes: if is_instance_valid(pane): pane.strike(pane.global_transform * Vector3(0, 0.5, 0), what.way, 500.0, 0.5)
		row.wait = 0
	_breach(key.x, from, to)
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
			if storey == 0: _ways(i, both[1])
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
			row.falls = true
			if is_instance_valid(row.get("thing")):
				row.thing.let_go(func(_box): return true)
				# It leans out before it falls.
				row.push = [row.at.origin, row.at.basis.z * 1.6 + Vector3.DOWN * 1.0]
				row.wait = 0
			for pane in row.panes: if is_instance_valid(pane): pane.let_go(func(_box): return true)
			if is_instance_valid(row.room):
				row.room.queue_free()
				row.room = _furnish(row, houses[one.house])
				_slab(row.at.translated_local(Vector3(0, -THICK * 0.5, -THICK - row.deep * 0.5)), Vector3(row.size.x * 0.96, THICK, row.deep * 0.96), "inside", houses[one.house], 4)


# Where somebody gets through at the foot of a wall.
func _ways(i: int, grid: Array) -> void:
	var one: Dictionary = _walls[i]
	var free := PackedByteArray()
	free.resize(grid[0].size())
	for y in range(1, mini(int(WALKS / CELL), grid.size())): for x in free.size(): free[x] |= grid[y][x]
	var ways: Array[Vector2] = []
	for run in _runs(free): if run.y - run.x > 0.5: ways.append(run)
	# A car went through there, whatever still hangs in it.
	for run in one.get("rammed", []): ways.append(run)
	_open_ways(i, ways)


func _breach(i: int, from: float, to: float) -> void:
	var one: Dictionary = _walls[i]
	if not one.has("rammed"): one.rammed = []
	one.rammed.append(Vector2(from, to))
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
		var row: Dictionary = bays.get(Vector3i(i, bay, 0), {})
		if row.is_empty() or row.has("walked") or out.is_empty(): continue
		row.walked = true
		var at: Transform3D = row.at
		var half := Vector2(row.size.x * 0.5, row.deep * 0.5 + 0.35)
		ground.rooms.append({"at": at.translated_local(Vector3(0, 0, -THICK - row.deep * 0.5 + 0.35)), "half": half, "ruins": Vector3i(i, bay, 0)})
		var w: float = row.size.x * 0.5
		var d: float = -THICK - row.deep
		var rows := []
		for side in [[Vector3(-w, 0, -THICK), Vector3(-w, 0, d)], [Vector3(-w, 0, d), Vector3(w, 0, d)], [Vector3(w, 0, d), Vector3(w, 0, -THICK)]]:
			var a: Vector3 = at * side[0]
			var b: Vector3 = at * side[1]
			rows.append([a.x, a.z, b.x, b.z, houses[one.house].top, -1e6])
		ground.add_walls(rows)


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
	town.footing.rooms = town.footing.rooms.filter(func(one): return not one.has("ruins") or _walls[one.ruins.x].house != number)
	for i in house.walls: town.footing.breaches.erase(i)
	for id in town.shown: if town.box(id).grow(0.5).intersects(_bounds(house)): _raze(house, id)
	if fronts: fronts.raze(house.ring)
	slabs.append_array(_floors(house))
	var each := clampi(PIECES / maxi(slabs.size(), 1), 1, 7)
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
	var box := _bounds(house)
	var many := Vector2i(maxi(roundi(box.size.x / 4.5), 1), maxi(roundi(box.size.z / 4.5), 1))
	var size := Vector2(box.size.x / many.x, box.size.z / many.y)
	for storey in range(1, house.storeys + 1): for x in many.x: for z in many.y:
		var p := Vector2(box.position.x + (x + 0.5) * size.x, box.position.z + (z + 0.5) * size.y)
		if Geometry2D.is_point_in_polygon(p, house.ring): out.append([Transform3D(Basis(), Vector3(p.x, house.foot + storey * house.high - THICK * 0.5, p.y)), Vector3(size.x * 0.96, THICK, size.y * 0.96), "inside"])
	return out


# A slab in the pieces that it breaks into. The same few ways of breaking serve all slabs of one size.
var _shards := {}
func _broken(size: Vector3, many: int, look: String, skin: Material) -> Array:
	var key := [size.snapped(Vector3.ONE * 0.01), many, look, skin.get_instance_id(), randi() % 3]
	if _shards.has(key): return _shards[key]
	var sites := PackedVector3Array()
	for i in many: sites.append(Vector3(randf_range(-0.48, 0.48), randf_range(-0.48, 0.48), randf_range(-0.48, 0.48)) * size)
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
		body.linear_velocity = into * randf_range(-1.5, 3.5) * low + Vector3(randf_range(-1, 1), randf_range(-2.5, -0.5), randf_range(-1, 1))
		body.angular_velocity = Vector3(randf_range(-1, 1), randf_range(-0.6, 0.6), randf_range(-1, 1)) * (0.6 + low * 1.5)
		_falling.append([body, _frame + (12.0 + randf() * 2.0) * Engine.physics_ticks_per_second, house.foot - 2.5])


# What is left of it: a mound as wide as the house, a quarter as high.
func _heap(house: Dictionary, rises: bool) -> void:
	var box := _bounds(house)
	var high: float = (house.top - house.foot) * 0.22
	var many := Vector2i(maxi(ceili(box.size.x / 1.2), 4), maxi(ceili(box.size.z / 1.2), 4))
	var noise := FastNoiseLite.new()
	noise.seed = hash(house.middle)
	noise.frequency = 0.35
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var at := func(x: int, z: int) -> Vector3:
		var p := Vector2(box.position.x + box.size.x * x / many.x, box.position.z + box.size.z * z / many.y)
		var edge := INF
		for i in house.ring.size(): edge = minf(edge, Geometry2D.get_closest_point_to_segment(p, house.ring[i], house.ring[(i + 1) % house.ring.size()]).distance_to(p))
		if not Geometry2D.is_point_in_polygon(p, house.ring): edge = 0.0
		return Vector3(p.x, maxf(high * smoothstep(0.0, 1.0, edge / maxf(high * 1.4, 1.0)) * (0.75 + 0.5 * noise.get_noise_2d(p.x, p.y)) + noise.get_noise_2d(p.x * 5.0, p.y * 5.0) * 0.35, 0.0) - (0.3 if edge <= 0.0 else 0.0), p.y) - Vector3(house.middle.x, 0, house.middle.z)
	for x in many.x: for z in many.y:
		var a: Vector3 = at.call(x, z)
		var b: Vector3 = at.call(x + 1, z)
		var c: Vector3 = at.call(x, z + 1)
		var d: Vector3 = at.call(x + 1, z + 1)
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
	for key in bays:
		var row: Dictionary = bays[key]
		if houses[row.house].fallen: continue
		var stands := PackedInt32Array()
		if is_instance_valid(row.get("thing")):
			for chunk in row.thing.chunks: if is_instance_valid(chunk) and chunk.held: for i in chunk.bits: if not row.thing.bits[i].loose: stands.append(row.kept[row.thing.bits[i].part])
		rows.append([key, stands])
	return {} if rows.is_empty() and not houses.any(func(h): return h.fallen) else {"bays": rows, "fell": range(houses.size()).filter(func(i): return houses[i].fallen)}


func restore(from: Dictionary) -> void:
	for number in from.get("fell", []):
		if number >= houses.size(): continue
		houses[number].fallen = true
		for id in town.shown: if town.box(id).grow(0.5).intersects(_bounds(houses[number])): _raze(houses[number], id)
		if fronts: fronts.raze(houses[number].ring)
		_heap(houses[number], false)
	for row in from.get("bays", []): open(row[0], false, row[1], false)
