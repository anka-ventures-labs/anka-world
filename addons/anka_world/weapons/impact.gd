extends Node3D
# What one sees where a bullet, a pellet or a blade lands: dust, bits that fly, sparks, a column of water, and a mark that
# stays. One node for a whole scene, everything in pools, one draw each for dust, bits, marks and rings on water.
# What each surface does is in `surfaces.json`. A game says which surface it was, plays the sound and hurts whom it hits.
#
# The dust is drawn as `burst.gd` draws its own, with its shader and its noise. It is not a Burst: that is a node, a mesh and
# a draw for each, and a shell of nine pellets would be nine. Bits are given where they start, how fast and when they meet the
# ground, once. The graphics card does the rest, so they cost nothing afterwards and are the same in any frame rate.
#
# Marks are quads and not Decal nodes. A Decal is not drawn by the Compatibility renderer, is a node each, counts against the
# lights a cluster may hold and needs pictures. A quad's faults are flicker and hanging over an edge. It is drawn a little
# nearer than it lies, along the line of sight, so it never flickers at any angle, and what has nothing behind it is cut off.

const Burst := preload("res://addons/anka_world/weapons/burst.gd")
const Matter := preload("../matter.gd")
const SURFACES := "res://addons/anka_world/weapons/surfaces.json"
const GRAVITY := 9.81 # as in impact.gdshader
const USUAL := 1000.0 # joules the numbers of surfaces.json are for
const BITS := {"chip": 0, "splinter": 1, "shard": 2, "clod": 3, "spark": 4, "drop": 5, "blade": 6}
const MARKS := {"crater": 0, "metal": 1, "wood": 2, "glass": 3, "earth": 4, "cut": 5, "ring": 6}
const NEVER := 1e6 # seconds, for bits that meet no ground
const FADE := 0.8 # s an old mark takes to go, while there is room for new ones
const DOWN := 8.0 # metres below a wall in which the ground is looked for
const MOST_PUFFS := 192
const MOST_BITS := 1024
const MOST_RINGS := 24
const MOST_THROWN := 56 # bits of one sort from one strike

# One mesh drawn many times. What is written is kept here and goes to the graphics card once a frame, if it changed.
class Pool:
	var mesh := MultiMesh.new()
	var rows := PackedFloat32Array() # 20 for each: three rows of its transform, its colour, its own four numbers
	var shown := 0
	var changed := false

	func put(i: int, place: Transform3D, colour: Color, own: Color) -> void:
		turn(i, place)
		var k := i * 20 + 12
		rows[k] = colour.r
		rows[k + 1] = colour.g
		rows[k + 2] = colour.b
		rows[k + 3] = colour.a
		rows[k + 4] = own.r
		rows[k + 5] = own.g
		rows[k + 6] = own.b
		rows[k + 7] = own.a

	func turn(i: int, place: Transform3D) -> void:
		var k := i * 20
		var b := place.basis
		rows[k] = b.x.x
		rows[k + 1] = b.y.x
		rows[k + 2] = b.z.x
		rows[k + 3] = place.origin.x
		rows[k + 4] = b.x.y
		rows[k + 5] = b.y.y
		rows[k + 6] = b.z.y
		rows[k + 7] = place.origin.y
		rows[k + 8] = b.x.z
		rows[k + 9] = b.y.z
		rows[k + 10] = b.z.z
		rows[k + 11] = place.origin.z
		changed = true

	func send() -> void:
		if changed and shown > 0:
			mesh.buffer = rows
			changed = false
		if mesh.visible_instance_count != shown: mesh.visible_instance_count = shown


class Puff:
	var at := Vector3.ZERO
	var way := Vector3.ZERO # where it is thrown to, from `at`
	var wind := Vector3.ZERO
	var colour := Color.WHITE
	var born := 0.0
	var last := 0.0
	var quick := 0.1
	var size := 0.0
	var alpha := 0.0
	var fall := 0.0
	var grow := 0.0
	var some := 0.0
	var flash := false

class Mark:
	var i := 0 # its place in the mesh
	var on := 0 # the body it is on, 0 for none
	var place := Transform3D.IDENTITY # on that body, or in the world
	var colour := Color.WHITE
	var left := INF # seconds, once it goes

var surfaces: Dictionary # a game may add its own, or change these
var wind := Vector3.ZERO # m/s, where it blows to, for the dust of the next strikes
var ground := 0xFFFFFFFF # collision mask of what bits fall on, one ray for each strike on a wall. 0: they fall through
var most := 160 # marks at once
var strange := {} # names of surfaces nobody knew
var _clock := 0.0
var _rng := RandomNumberGenerator.new()
var _dust: Pool
var _puffs: Array[Puff] = []
var _new_puffs: Array[Puff] = [] # these wait for the next frame, which is their first
var _bits: Pool
var _bit_look := ShaderMaterial.new()
var _new_bits: Array[int] = []
var _next_bit := 0
var _bits_end := 0.0
var _marks: Pool
var _order: Array[Mark] = [] # the oldest first
var _going := 0 # so many of them fade
var _free: Array[int] = []
var _bodies := {} # instance id: {"node", "was", "marks"}
var _rings: Pool
var _waves: Array[Dictionary] = []


# Call it once while loading: the picture of noise that dust and marks share, about 10 ms.
static func prepare() -> void:
	Burst.prepare()


func _init(most_marks := 160, seed := 0) -> void:
	most = maxi(most_marks, 1)
	if seed: _rng.seed = seed
	surfaces = JSON.parse_string(FileAccess.get_file_as_string(SURFACES))
	surfaces.erase("about")
	process_priority = 1000 # after whoever strikes in his own _process
	top_level = true
	prepare()
	var puff := ShaderMaterial.new()
	puff.shader = Burst.LOOK
	puff.set_shader_parameter("noise", Burst._noise)
	_dust = _mesh(QuadMesh.new(), puff, MOST_PUFFS)
	_bit_look.shader = preload("res://addons/anka_world/weapons/impact.gdshader")
	_bits = _mesh(_stone(), _bit_look, MOST_BITS)
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	for over in [false, true]:
		var look := ShaderMaterial.new()
		look.shader = preload("res://addons/anka_world/weapons/impact_mark.gdshader")
		look.set_shader_parameter("noise", Burst._noise)
		# Marks go before all that is seen through, so smoke hides them. Rings go after, or the water would hide them.
		look.render_priority = 1 if over else -1
		if over: _rings = _mesh(quad, look, MOST_RINGS)
		else: _marks = _mesh(quad, look, most)
	for i in most: _free.append(most - 1 - i)


# Something of `energy` joules lands at `at`, going `way`, on a surface that looks to `normal`. `on` is the body, which carries the
# mark along; without it the mark stays in the world. `how` is "shot", or what a blade's hit calls `kind`: "cut" and "thrust"
# leave a slit, "blunt" no mark. Call it from `struck` in the physics frame. Returns what a game needs for the sound:
# {"surface": the name whose look it had, "level": dB(A) at a metre for voices.gd}.
func strike(at: Vector3, normal: Vector3, way: Vector3, energy: float, surface := "stone", on: Node3D = null, how := "shot") -> Dictionary:
	surface = Matter.among(surface, surfaces)
	if not surfaces.has(surface):
		if not strange.has(surface): push_warning("No surface called %s in surfaces.json, it looks like stone." % surface)
		strange[surface] = true
		surface = "stone"
	var look := look_of(surface)
	var share := maxf(energy, 0.1) / USUAL
	var big := pow(share, 1.0 / 3.0)
	way = way.normalized()
	# A shot that began inside a body has no normal: it comes back the way it went.
	normal = normal.normalized() if normal.length_squared() > 1e-6 else (-way if way != Vector3.ZERO else Vector3.UP)
	if look.has("dust"): _throw_dust(look.dust, at, normal, way, big)
	if look.get("flash", 0.0) > 0.0 and how == "shot":
		var flash := Puff.new()
		flash.flash = true
		flash.size = look.flash * big * 0.5
		flash.at = at + normal * flash.size * 0.5
		flash.some = _rng.randf()
		_add_puff(flash)
	if look.has("bits"): _throw_bits(look.bits, at, normal, way, big)
	if look.has("mark") and how != "blunt":
		if look.mark.kind == "ring": _ring(look.mark, at, normal, big)
		else: _mark(look.mark, at, normal, way, share, on, how)
	return {"surface": surface, "level": clampf(look.get("loud", 70.0) + 10.0 * log(share) / log(10.0), 30.0, 100.0)}


# What is written for a surface, with all it takes from the one it is `like`.
func look_of(surface: String) -> Dictionary:
	var look: Dictionary = surfaces[surface]
	if not look.has("like"): return look
	look = look.duplicate()
	var from: String = look.like
	look.erase("like")
	look.merge(look_of(from))
	surfaces[surface] = look
	return look


func _process(dt: float) -> void:
	tick(dt)


# Runs by itself. A game with a clock of its own calls `set_process(false)`, after `add_child`, and then this. What was struck since the last call is
# drawn from its very beginning, however long the frame was.
func tick(dt: float) -> void:
	_clock += dt
	if _new_bits.is_empty() and _clock >= _bits_end: # all have gone, and the mesh is written from its beginning again
		_next_bit = 0
		_bits.shown = 0
		if _puffs.is_empty() and _waves.is_empty(): # nothing counts by the clock now, so it stays small and precise
			_clock = 0.0
			_bits_end = 0.0
	for i in _new_bits:
		_bits.rows[i * 20 + 9] = _clock
		_bits_end = maxf(_bits_end, _clock + _bits.rows[i * 20 + 5])
	if not _new_bits.is_empty(): _bits.shown = mini(_next_bit, MOST_BITS)
	_new_bits.clear()
	_bit_look.set_shader_parameter("clock", _clock)
	_place_dust()
	_place_rings()
	_carry()
	_fade(dt)
	for pool in [_dust, _bits, _marks, _rings]: pool.send()


# Nothing is left, for a new level.
func clear() -> void:
	_puffs.clear()
	_new_puffs.clear()
	_new_bits.clear()
	_waves.clear()
	_bits_end = 0.0
	while not _order.is_empty(): _drop(_order[0])
	tick(0.0)


# How many marks there are, those that fade included. Never more than `most`.
func marks() -> int:
	return _order.size()


# So many puffs of dust and bits are in the air or lie there.
func busy() -> Vector2i:
	return Vector2i(_puffs.size() + _new_puffs.size(), mini(_next_bit, MOST_BITS))


func _mesh(mesh: Mesh, look: Material, many: int) -> Pool:
	var pool := Pool.new()
	pool.rows.resize(many * 20)
	pool.mesh.transform_format = MultiMesh.TRANSFORM_3D
	pool.mesh.use_colors = true
	pool.mesh.use_custom_data = true
	pool.mesh.mesh = mesh
	pool.mesh.instance_count = many
	pool.mesh.visible_instance_count = 0
	var view := MultiMeshInstance3D.new()
	view.multimesh = pool.mesh
	view.material_override = look
	view.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	# Culled as one box, and strikes may be anywhere.
	view.custom_aabb = AABB(Vector3.ONE * -1e4, Vector3.ONE * 2e4)
	add_child(view)
	return pool


# Two directions along a surface.
static func _sides(normal: Vector3) -> Array[Vector3]:
	var side := normal.cross(Vector3.UP if absf(normal.y) < 0.9 else Vector3.RIGHT).normalized()
	return [side, side.cross(normal)]


# --- dust

# Fingers of three puffs each, thrown out in a tenth of a second and thinnest where they got farthest. Then they grow into one
# cloud and hang.
func _throw_dust(dust: Dictionary, at: Vector3, normal: Vector3, way: Vector3, big: float) -> void:
	var sides := _sides(normal)
	var back := (-way).slide(normal)
	var fingers := clampi(roundi(dust.puffs * lerpf(1.0, big, 0.5) / 3.0), 1, 6)
	var size: float = dust.size * big
	var turn := _rng.randf() * TAU
	for i in fingers:
		# The first goes straight up, the others lean out all round it, and no two get as far. In a column all stand up.
		var out: Vector3 = sides[0].rotated(normal, turn + i * 2.399963) * dust.wide * (0.15 if i == 0 else _rng.randf_range(0.6, 1.3))
		var finger: Vector3 = (normal * (1.0 if i == 0 or dust.wide < 0.2 else _rng.randf_range(0.35, 0.8)) + out + back * 0.3) * size
		for k in 3:
			var p := Puff.new()
			var up := (k + (i + _rng.randf_range(0.5, 1.0)) / fingers) / 3.0
			p.way = finger * up + out * size * _rng.randf_range(-0.2, 0.2)
			p.size = size * maxf(dust.wide, 0.09) * lerpf(0.4, 0.62, up) * _rng.randf_range(0.7, 1.25)
			p.at = at + normal * p.size * 0.15
			p.last = dust.last * pow(big, 0.5) * _rng.randf_range(0.5, 1.0) * lerpf(1.0, 0.8, up)
			p.quick = dust.quick * _rng.randf_range(0.8, 1.2)
			p.alpha = dust.dense * lerpf(1.0, 0.45, up) * _rng.randf_range(0.75, 1.0)
			p.fall = dust.heavy * GRAVITY
			p.grow = dust.get("grow", 0.9)
			p.some = _rng.randf()
			p.colour = Color(dust.colour[0], dust.colour[1], dust.colour[2]) * _rng.randf_range(0.88, 1.12)
			p.wind = wind
			_add_puff(p)


func _add_puff(p: Puff) -> void:
	_new_puffs.append(p)
	if _new_puffs.size() > MOST_PUFFS: _new_puffs.pop_front()


func _place_dust() -> void:
	if _puffs.is_empty() and _new_puffs.is_empty(): return
	for p in _new_puffs: p.born = _clock
	_puffs = _puffs.filter(func(p): return not p.flash and _clock - p.born < p.last)
	_puffs.append_array(_new_puffs)
	_new_puffs.clear()
	if _puffs.size() > MOST_PUFFS: _puffs = _puffs.slice(_puffs.size() - MOST_PUFFS)
	var i := 0
	for p in _puffs:
		var age := _clock - p.born
		var there := 1.0 - exp(-age / p.quick)
		var share := age / maxf(p.last, 1e-3)
		# It takes up the wind as it loses its own speed.
		var at := p.at + p.way * there + p.wind * (age - p.quick * there) + Vector3.DOWN * 0.5 * p.fall * age * age
		var r := p.size if p.flash else p.size * (0.25 + 0.75 * there + p.grow * sqrt(share))
		var alpha := 1.0 if p.flash else p.alpha * pow(maxf(1.0 - share, 0.0), 1.5)
		# The last is its kind, as burst.gdshader counts them.
		_dust.put(i, Transform3D(Basis.from_scale(Vector3.ONE * r), at), Color(p.colour, alpha), Color(p.some, 0.0, age, 3.0 if p.flash else 1.0))
		i += 1
	_dust.shown = i


# --- bits

func _throw_bits(all: Array, at: Vector3, normal: Vector3, way: Vector3, big: float) -> void:
	var sides := _sides(normal)
	var back := (-way).slide(normal)
	var slow := pow(big, 0.5)
	# The plane they fall on: the surface itself, or what lies below a wall.
	var floor_ := at
	var up := normal
	if normal.y < 0.5:
		up = Vector3.ZERO
		if ground != 0 and is_inside_tree():
			var from := at + normal * 0.4
			var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * DOWN, ground))
			if hit and hit.normal.y > 0.5:
				floor_ = hit.position
				up = hit.normal
	for bits: Dictionary in all:
		var kind: int = BITS[bits.kind]
		var colour := Color(bits.colour[0], bits.colour[1], bits.colour[2])
		for n in clampi(roundi(bits.many * big), 2, MOST_THROWN):
			var lean := deg_to_rad(bits.cone) * sqrt(_rng.randf())
			var out := sides[0].rotated(normal, _rng.randf() * TAU)
			var speed: Vector3 = ((normal * cos(lean) + out * sin(lean) + back * bits.lean) * bits.speed * slow * _rng.randf_range(0.35, 1.3))
			var size: float = bits.size * slow * _rng.randf_range(0.45, 1.25)
			var drag: float = bits.drag * _rng.randf_range(0.7, 1.4)
			var from := at + (out * 0.3 + normal) * size
			var lands := NEVER if up == Vector3.ZERO else meets(from, speed, drag, floor_ + up * size * 0.3, up)
			var last: float = bits.last * _rng.randf_range(0.6, 1.0) * (slow if bits.last < 2.0 else 1.0)
			var i := _next_bit % MOST_BITS
			_next_bit += 1
			# Not a place and a turn, but what impact.gdshader moves it by.
			_bits.put(i, Transform3D(speed, Vector3(lands, last, 0.0), Vector3(up.x, up.z, size), from), colour * _rng.randf_range(0.7, 1.25),
				Color(_rng.randf(), drag, kind, 0.0))
			_new_bits.append(i)


# Where something slowed by the air is after `t` seconds. The shader has the same line.
static func flown(from: Vector3, speed: Vector3, drag: float, t: float) -> Vector3:
	var s := (1.0 - exp(-drag * t)) / drag
	return from + speed * s + Vector3.DOWN * GRAVITY * (t - s) / drag


# When it comes down on a plane that looks to `up`.
static func meets(from: Vector3, speed: Vector3, drag: float, plane: Vector3, up: Vector3) -> float:
	var high := maxf((from - plane).dot(up), 0.0)
	var rise := speed.dot(up)
	var fall := GRAVITY * up.y
	# Without air first, which is a little early, then Newton's way: from there on it closes in from one side.
	var t := (rise + sqrt(rise * rise + 2.0 * fall * high)) / fall
	for i in 4:
		var e := exp(-drag * t)
		var s := (1.0 - e) / drag
		var pace := rise * e - fall * s
		if pace > -1e-4: break
		t = maxf(t - (high + rise * s - fall * (t - s) / drag) / pace, 0.0)
	return t


# One lump for all bits, eight flat faces. The shader makes chips, splinters and drops of it.
static func _stone() -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var x := [Vector3(0.5, 0.06, -0.05), Vector3(-0.47, -0.08, 0.04)]
	var y := [Vector3(-0.07, 0.5, 0.06), Vector3(0.08, -0.46, -0.05)]
	var z := [Vector3(0.05, -0.07, 0.5), Vector3(-0.06, 0.05, -0.48)]
	for i in 8:
		var a: Vector3 = x[i & 1]
		var b: Vector3 = y[i >> 1 & 1]
		var c: Vector3 = z[i >> 2 & 1]
		var n := (b - a).cross(c - a).normalized()
		var out := n.dot(a) > 0.0
		for v in ([a, c, b] if out else [a, b, c]):
			tool.set_normal(n if out else -n)
			tool.add_vertex(v)
	return tool.commit()


# --- marks

func _mark(look: Dictionary, at: Vector3, normal: Vector3, way: Vector3, share: float, on: Node3D, how: String) -> void:
	var size: float = look.size * pow(share, 1.0 / 3.0)
	var kind: String = look.kind
	# The hole is the bullet's and hardly grows with the energy: 9 mm across at 1000 J, 13 at 17000. ESTIMATE
	var hole := clampf(0.0045 * pow(share, 0.13) / size, 0.03, 0.4)
	var sides := _sides(normal)
	var up := sides[1].rotated(normal, _rng.randf() * TAU)
	var wide := size
	if how != "shot":
		kind = "cut"
		var along := way.slide(normal)
		if how == "cut" and along.length() > 0.05: up = along.normalized()
		size = clampf((0.09 if how == "cut" else 0.022) * pow(share * 10.0, 1.0 / 3.0), 0.01, 0.2) # 100 J for a good cut. ESTIMATE
		wide = size * (0.07 if how == "cut" else 0.3)
	elif kind == "wood":
		up = sides[1] # torn along the grain, taken to run up or along the wall's height
		wide = size * 0.62
		size *= 1.25
	var mark := Mark.new()
	mark.place = Transform3D(up.cross(normal) * wide, up * size, normal * wide, at)
	mark.colour = Color(look.colour[0], look.colour[1], look.colour[2])
	if on != null and is_instance_valid(on) and on.is_inside_tree():
		mark.on = on.get_instance_id()
		var body: Transform3D = on.global_transform
		mark.place = body.affine_inverse() * mark.place
		if not _bodies.has(mark.on): _bodies[mark.on] = {"node": on, "was": body, "marks": []}
		_bodies[mark.on].marks.append(mark)
	if _free.is_empty(): _drop(_order[0])
	mark.i = _free.pop_back()
	_order.append(mark)
	# Some room is kept, so that the oldest can fade before their place is needed.
	if _order.size() - _going > most - _spare(): _let_go(_order[_going])
	_marks.shown = most
	_marks.put(mark.i, (on.global_transform * mark.place) if mark.on else mark.place, mark.colour,
		Color(_rng.randf(), MARKS[kind], hole, 1.0 if look.kind == "glass" else 0.0))


func _spare() -> int:
	return clampi(most / 5, mini(most - 1, 1), most)


func _let_go(mark: Mark) -> void:
	mark.left = FADE
	_going += 1


func _drop(mark: Mark) -> void:
	_order.erase(mark)
	if mark.left < INF: _going -= 1
	_free.append(mark.i)
	_marks.turn(mark.i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))
	if mark.on and _bodies.has(mark.on):
		_bodies[mark.on].marks.erase(mark)
		if _bodies[mark.on].marks.is_empty(): _bodies.erase(mark.on)
	if _order.is_empty(): _marks.shown = 0


# Only bodies that have moved cost anything but the look at them.
func _carry() -> void:
	for id in _bodies.keys():
		var body: Dictionary = _bodies[id]
		if not is_instance_valid(body.node) or not body.node.is_inside_tree():
			for mark in body.marks.duplicate(): _drop(mark)
			continue
		var now: Transform3D = body.node.get_global_transform_interpolated()
		if now == body.was: continue
		body.was = now
		for mark in body.marks: _marks.turn(mark.i, now * mark.place)


func _fade(dt: float) -> void:
	if _going == 0: return
	# The less room there is left, the quicker, so that even fast fire finds a free place.
	dt /= clampf(float(_free.size()) / maxi(_spare(), 1), 0.25, 1.0)
	for mark in _order.slice(0, _going):
		mark.left -= dt
		if mark.left <= 0.0: _drop(mark)
		else:
			_marks.rows[mark.i * 20 + 15] = mark.left / FADE
			_marks.changed = true


# --- rings on water

func _ring(look: Dictionary, at: Vector3, normal: Vector3, big: float) -> void:
	var sides := _sides(normal)
	var size: float = look.size * big
	_waves.append({"born": -1.0, "last": look.last * pow(big, 0.5), "colour": Color(look.colour[0], look.colour[1], look.colour[2]),
		"place": Transform3D(sides[0] * size, -sides[1] * size, normal * size, at), "some": _rng.randf()})
	if _waves.size() > MOST_RINGS: _waves.pop_front()


func _place_rings() -> void:
	if _waves.is_empty() and _rings.shown == 0: return
	for wave in _waves:
		if wave.born < 0.0: wave.born = _clock
	_waves = _waves.filter(func(w): return _clock - w.born < w.last)
	for i in _waves.size():
		var share: float = (_clock - _waves[i].born) / _waves[i].last
		_rings.put(i, _waves[i].place, Color(_waves[i].colour, 1.0 - share), Color(_waves[i].some, MARKS.ring, share, 1.0))
	_rings.shown = _waves.size()
