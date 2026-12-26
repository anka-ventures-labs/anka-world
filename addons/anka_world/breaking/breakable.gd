extends Node3D
# A thing that breaks: a pane, a crate, a wall. It stands whole until it is hit hard enough, then it is cut into the pieces its material
# breaks into. Pieces hold together over their common faces, blows break those bonds, and what no longer hangs on anything falls, in
# one lump that may break again where it lands. Knows no weapons, sounds or keys.
#
#   var wall := Breakable.new("brick", Breakable.bricks(Vector3(3, 2, 0.2))); add_child(wall)
#   wall.fixed = func(at): return at.y < 0.02             what is held, in the thing's own space
#   wall.strike(place, way, joules)                       from `flight.struck` or a blade. true: it breaks there, so leave no mark
#   wall.blast(place, radius, joules)                     from a grenade
#   wall.broke.connect(func(at, material, energy, pieces): ...)       for dust and sound
#
# `parts` are boxes: {"size": Vector3, "place": Transform3D}. What touches is joined, as by mortar, nails or glue. A part may carry a
# "collar", an AABB of mortar about it in its own space, which is drawn and solid until the part breaks, and a "face": the only side,
# as a direction in its own space, that wears the skin, as plaster does on a house. The others wear `inside`.
const Chips := preload("chips.gd")
const Cells := preload("res://addons/anka_world/breaking/cells.gd")
const Patterns := preload("res://addons/anka_world/breaking/patterns.gd")
const Chunk := preload("res://addons/anka_world/breaking/chunk.gd")
const Matter := preload("../matter.gd")
const Blow := preload("../blow.gd")
const GIVES := {"cut": 6.0, "thrust": 6.0, "blunt": 6.0, "car": 2.0} # `takes` is for what goes on through. What gives all it has gives so many times more. ESTIMATE
const BLADE := 0.08 # metres over which a blade or a club is felt
const TIRES := 0.3 # a blow that is less than this share of what a joint takes leaves no harm: a knife never wears down a wall. ESTIMATE
const AT_ONCE := 5 # parts that one blow cuts at the most, the nearest: the rest may break by the next
const TOUCH := 0.004 # metres between two parts that count as joined, with the mortar's width added by `gap`

signal broke(at: Vector3, material: String, energy: float, pieces: int) # in the world

class Bit:
	var part := 0
	var centre: Vector3
	var volume := 0.0
	var shape: ConvexPolygonShape3D
	var corners := PackedVector3Array()
	var box: AABB
	var arrays := [] # skin, inside and mortar: [corners, normals, tangents, places]
	var fixed := false
	var harm := 0.0 # J that pulled at its hold
	var loose := false # was cut from its part, and not a whole one

class Bond:
	var a := 0
	var b := 0
	var area := 0.0
	var at: Vector3
	var tough := 0.0
	var harm := 0.0 # J it has taken


var material := "wood"
var is_: Dictionary
var parts: Array = []
var gap := 0.0 # metres between parts that are still joined: mortar
var fixed := Callable()
var skin: Material
var inside: Material
var mortar: Material # of the collars. Without it `inside`
var lies := false # lies about from the start, as a crate does, and is held by nothing
## Allow an overhang to wrench its supports loose, one overloaded joint group per physics tick.
var bending := false
## Finer local fracture, damaged supports and impact splinters on masonry and wood.
var fragmentation := false
var layer := 1
var mask := 1
var most := 60 # pieces of one part
var threaded := true # large parts are cut beside the game, and break a frame or two after the blow
var bits: Array[Bit] = []
var bonds: Array[Bond] = []
var chunks: Array = []
var _cut := {} # part -> true once it is in pieces
var _wholes := {} # size -> its one piece, only read
var _links := {} # bit -> bonds
var _rng := RandomNumberGenerator.new()
var _late: Array = [] # cuts on their way: [task, what `_shake` needs]
var _waiting: Array = [] # blows on a lump that is being cut: [chunk, place in it, what `_harm` needs]
var _blows := {} # chunk -> what hit it since it was last taken apart: [at, push, reach, from]
var _chip_wait := 0.
var _seams := {} # released masonry -> seconds until the next overstressed joint can fail
var _weigh := {} # chunks to be looked at for what is too heavy


func _init(of := "wood", from: Array = [], seed := 0) -> void:
	material = of
	is_ = Matter.row(of).get("breaks", {})
	if is_.is_empty(): push_error("Nobody knows how %s breaks. See matter.json" % of)
	parts = from
	_rng.seed = seed if seed else randi()


func _ready() -> void:
	add_to_group(Blow.BLASTS)
	# Measured: with Godot's older engine shards sink through the ground and heaps never come to rest.
	if ProjectSettings.get_setting("physics/3d/physics_engine") != "Jolt Physics": push_warning("Breaking things needs Jolt: set physics/3d/physics_engine to \"Jolt Physics\".")
	if chunks.is_empty(): build()


# A wall of whole bricks, each course moved by half of one. Metres of a common brick and its mortar.
static func bricks(size: Vector3, brick := Vector3(0.215, 0.065, 0.1025), mortar := 0.01) -> Array:
	var out := []
	var rows := roundi(size.y / (brick.y + mortar))
	var deep := maxi(roundi(size.z / (brick.z + mortar)), 1)
	for z in deep:
		for y in rows:
			var x := -size.x / 2.0
			var first := brick.x if (y + z) % 2 == 0 else (brick.x - mortar) / 2.0
			while x < size.x / 2.0 - 0.02:
				var long := minf(first, size.x / 2.0 - x)
				out.append({"size": Vector3(long, brick.y, brick.z), "place": Transform3D(Basis.IDENTITY,
						Vector3(x + long / 2.0, (y + 0.5) * (brick.y + mortar), (z - (deep - 1) / 2.0) * (brick.z + mortar))),
						"collar": _collar(x, long, size.x / 2.0, brick, mortar)})
				x += long + mortar
				first = brick.x
	return out


# Mortar half way to each neighbour, none beyond the wall's ends, raked out 4 mm deep. ESTIMATE
static func _collar(x: float, long: float, end: float, brick: Vector3, mortar: float) -> AABB:
	var from := maxf(x - mortar / 2.0, -end) - x - long / 2.0
	var to := minf(x + long + mortar / 2.0, end) - x - long / 2.0
	return AABB(Vector3(from, -(brick.y + mortar) / 2.0, 0.004 - brick.z / 2.0), Vector3(to - from, brick.y + mortar, brick.z - 0.008))


# A plain wall of blocks without mortar, each course moved by half of one, whose +Z side alone wears the skin: a stretch of a house from the street. From y = 0 up, so wide about x = 0, its face at z = 0.
# `without` are openings in it, rectangles from its lower middle on.
static func blocks(size: Vector3, block := Vector2(0.4, 0.2), without := []) -> Array:
	var out := []
	var rows := maxi(roundi(size.y / block.y), 1)
	var high := size.y / rows
	var many := maxi(roundi(size.x / block.x), 1)
	var long := size.x / many
	for y in rows:
		var x := -size.x * 0.5
		var first := long if y % 2 == 0 else long * 0.5
		while x < size.x * 0.5 - 0.02:
			var wide := minf(first, size.x * 0.5 - x)
			for one: Rect2 in _less([Rect2(x, y * high, wide, high)], without):
				out.append({"size": Vector3(one.size.x, one.size.y, size.z), "place": Transform3D(Basis.IDENTITY, Vector3(one.get_center().x, one.get_center().y, -size.z * 0.5)), "face": Vector3.BACK})
			x += wide
			first = long
	return out


# What is left of rectangles without others. Slivers go too.
static func _less(some: Array, without: Array) -> Array:
	for hole: Rect2 in without:
		var next := []
		for one: Rect2 in some:
			if not one.intersects(hole):
				next.append(one)
				continue
			var cut := one.intersection(hole)
			for part in [Rect2(one.position, Vector2(one.size.x, cut.position.y - one.position.y)), Rect2(one.position.x, cut.end.y, one.size.x, one.end.y - cut.end.y),
					Rect2(one.position.x, cut.position.y, cut.position.x - one.position.x, cut.size.y), Rect2(cut.end.x, cut.position.y, one.end.x - cut.end.x, cut.size.y)]:
				if part.size.x > 0.03 and part.size.y > 0.03: next.append(part)
		some = next
	return some


# A crate of boards about the origin: posts in the corners and boards all round.
static func crate(size: Vector3, board := 0.018, boards := 4) -> Array:
	var out := []
	var post := 0.04
	var inner := size - Vector3.ONE * board * 2.0
	for x in [-1.0, 1.0]: for z in [-1.0, 1.0]:
		out.append({"size": Vector3(post, inner.y, post), "place": Transform3D(Basis.IDENTITY, Vector3(x * (inner.x - post) / 2.0, 0, z * (inner.z - post) / 2.0))})
	var high := inner.y / boards
	for i in boards:
		var y := (i + 0.5) * high - inner.y / 2.0
		for s in [-1.0, 1.0]:
			out.append({"size": Vector3(size.x, high - 0.004, board), "place": Transform3D(Basis.IDENTITY, Vector3(0, y, s * (size.z - board) / 2.0))})
			out.append({"size": Vector3(board, high - 0.004, inner.z), "place": Transform3D(Basis.IDENTITY, Vector3(s * (size.x - board) / 2.0, y, 0))})
	var wide := size.x / boards
	for i in boards:
		for s in [-1.0, 1.0]:
			out.append({"size": Vector3(wide - 0.004, board, size.z), "place": Transform3D(Basis.IDENTITY, Vector3((i + 0.5) * wide - size.x / 2.0, s * (size.y - board) / 2.0, 0))})
	return out


func build() -> void:
	for i in parts.size(): _add(i, [_whole(parts[i])])
	_join(range(bits.size()))
	var chunk := Chunk.new(self, range(bits.size()))
	add_child(chunk)
	chunks.append(chunk)
	chunk.settle(not lies)


# --- what happens to it

# As blow.gd says.
func struck(blow: Dictionary) -> Dictionary:
	var wide: float = maxf(blow.wide, BLADE if blow.kind in ["cut", "thrust", "blunt"] else 0.0)
	var busy := blow.on != null and _is_busy(blow.on)
	var came := {"broke": strike(blow.at, blow.way, blow.energy * GIVES.get(blow.kind, 1.0), wide, blow.on)}
	# Still being cut from the blow before: what this one does is not known yet.
	if busy: came.busy = true
	# What a car sets in motion with it.
	if blow.kind == "car" and came.broke and blow.on in chunks and not busy:
		var spot: Vector3 = blow.on.global_transform.affine_inverse() * blow.at
		came.mass = 0.0
		var dense: float = Matter.row(material).density
		for i in blow.on.bits:
			var box: AABB = bits[i].box
			if spot.distance_to(spot.clamp(box.position, box.end)) > wide: continue
			# Of a large piece only what is struck.
			var face := box.size[box.size.max_axis_index()] * box.size[3 - box.size.max_axis_index() - box.size.min_axis_index()]
			came.mass += bits[i].volume * dense * minf(1.0, PI * wide * wide / maxf(face, 1e-4))
	return came


# A blow at a place, going `way`, with so many joules. `wide`: metres it is spread over at once, for a club or a fist.
func strike(at: Vector3, way: Vector3, energy: float, wide := 0.0, on: Node = null) -> bool:
	if not (energy > 0.0 and is_finite(energy) and at.is_finite() and way.is_finite()): return false
	_tidy()
	var here := on if on else _nearest(at)
	if not here: return false
	var into: float = energy * is_.takes
	var reach: float = is_.reach * pow(energy / 1000.0, 1.0 / 3.0) + wide
	return _harm(here, at, into, reach, way.normalized() * sqrt(energy) * 0.05, energy)


# An explosion. `energy` in joules at one metre. `cover`: layers whose bodies stand in its way. A lump is looked at in its nearest
# place and in its middle: hidden there twice it feels nothing, once it feels half. The thing itself never covers itself.
func blast(at: Vector3, radius: float, energy: float, cover := 0) -> void:
	if not (energy > 0.0 and is_finite(energy) and at.is_finite() and radius > 0.0): return
	_tidy()
	var own: Array[RID] = []
	for chunk in chunks: own.append(chunk.get_rid())
	for chunk in chunks.duplicate():
		var near: Vector3 = chunk.nearest(at)
		var far := maxf(at.distance_to(near), 0.4)
		if far > radius: continue
		var hit := energy / (far * far) * (1.0 - far / radius)
		if cover: hit *= _open(at, near, chunk.middle(), cover, own)
		if hit <= 0.0: continue
		_harm(chunk, near, hit * is_.takes, 0.35 + radius * 0.12, (near - at).normalized() * sqrt(hit) * 0.12, hit, at)


func _open(at: Vector3, near: Vector3, middle: Vector3, cover: int, own: Array[RID]) -> float:
	var space := get_world_3d().direct_space_state
	var out := 0.0
	for to in [near, middle]:
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(at, to - (to - at).limit_length(0.01), cover, own)).is_empty(): out += 0.5
	return out


# The game may have freed a lump.
func _tidy() -> void:
	chunks = chunks.filter(func(c): return is_instance_valid(c) and not c.is_queued_for_deletion())


# Pieces that hang on something, of all.
func standing() -> int:
	_tidy()
	var out := 0
	for chunk in chunks: if chunk.held: out += chunk.bits.size()
	return out


# What `which` says of a standing piece (its box, in the thing's own space) has nothing to hold on to any more. True if something came off.
func loosen(which: Callable) -> bool:
	_tidy()
	var any := false
	for chunk in chunks.duplicate():
		if not chunk.held or _is_busy(chunk): continue
		var here := false
		for i in chunk.bits:
			if not which.call(bits[i].box): continue
			here = true
			bits[i].fixed = false
			for k in _links.get(i, []): bonds[k].harm = INF
		if not here: continue
		any = true
		if not _blows.has(chunk): _blows[chunk] = []
	return any


# The same for what holds it from outside: pieces stay together, and fall in one lump if nothing else holds them.
func let_go(which: Callable) -> void:
	_tidy()
	for chunk in chunks:
		if not chunk.held: continue
		var here := false
		for i in chunk.bits:
			if not bits[i].fixed or not which.call(bits[i].box): continue
			bits[i].fixed = false
			here = true
		if here and not _blows.has(chunk): _blows[chunk] = []


# The boxes of all pieces that stand, in the thing's own space.
func stands() -> Array[AABB]:
	_tidy()
	var out: Array[AABB] = []
	for chunk in chunks: if chunk.held: for i in chunk.bits: out.append(bits[i].box)
	return out


func _nearest(at: Vector3) -> Node:
	var best: Node = null
	var far := INF
	for chunk in chunks:
		var d := at.distance_to(chunk.nearest(at))
		if d < far:
			far = d
			best = chunk
	return best


func _harm(chunk: Node, at: Vector3, into: float, reach: float, push: Vector3, energy: float, from = null) -> bool:
	var spot: Vector3 = chunk.global_transform.affine_inverse() * at
	# What is being cut cannot take a blow. It gets this one as soon as it is in pieces.
	if _is_busy(chunk):
		_waiting.append([chunk, spot, into, reach, push, energy, from])
		return true
	# Parts that are hit hard enough to break are cut first, where they were hit.
	var hit := []
	for i in chunk.bits:
		var part := bits[i].part
		if _cut.has(part) or not bits[i].box.grow(reach * 0.7).has_point(spot): continue
		var place: Transform3D = parts[part].place
		var size: Vector3 = parts[part].size
		var inside_ := place.affine_inverse() * spot
		var off := (inside_ - inside_.clamp(-size / 2.0, size / 2.0)).length()
		if off > reach * 0.7: continue
		var share := into * exp(-off / maxf(reach, 1e-3) * 2.0)
		# To go across it anywhere takes this much.
		var across: float = size[size.min_axis_index()] * size[3 - size.min_axis_index() - size.max_axis_index()]
		if share < is_.tough * across * 0.6: continue
		hit.append([off, part, inside_])
	hit.sort()
	hit = hit.slice(0, AT_ONCE)
	var plans := []
	var long := 0
	for row in hit:
		var size: Vector3 = parts[row[1]].size
		var spacing: float = is_.size
		var ceiling := most
		if fragmentation and is_.pattern != "star" and energy >= 250.:
			# Struck face and splinters. Limit the extra cut work on large objects.
			spacing *= .55
			ceiling = mini(most, 12)
		var plan := [row[1], size, Patterns.sites(is_.pattern, size, row[2], spacing, _rng, ceiling), []]
		long += plan[2].size()
		plans.append(plan)
	if threaded and long > 16:
		_late.append([WorkerThreadPool.add_task(_cut_all.bind(plans, is_.pattern, is_.get("long", 1.0))), plans, chunk, spot, into, reach, push, energy, from])
		return true
	_cut_all(plans, is_.pattern, is_.get("long", 1.0))
	return _shake(plans, chunk, spot, into, reach, push, energy, from)


# Beside the game: touches nothing but `plans`. Static, or the thing could not be freed while a thread is in one of its functions.
static func _cut_all(plans: Array, pattern: String, long: float) -> void:
	for plan in plans: plan[3] = Cells.cut(Cells.box(plan[1]), plan[2], Patterns.grain(pattern, plan[1], long))


func _is_busy(chunk: Node) -> bool:
	return _late.any(func(late): return is_same(late[2], chunk))


func _physics_process(dt: float) -> void:
	_tidy()
	if _seams: _yield_seam(dt)
	if _chip_wait > 0.: _chip_wait -= dt
	for late in _late.duplicate():
		if not WorkerThreadPool.is_task_completed(late[0]): continue
		WorkerThreadPool.wait_for_task_completion(late[0])
		_late.erase(late)
		if chunks.has(late[2]): _shake(late[1], late[2], late[3], late[4], late[5], late[6], late[7], late[8])
	# However many blows, a lump is taken apart and made anew once a frame.
	for chunk in _blows.keys():
		if chunks.has(chunk) and _is_busy(chunk): continue
		var blows: Array = _blows[chunk]
		_blows.erase(chunk)
		if not chunks.has(chunk): continue
		var stood: bool = chunk.held
		_part(chunk, blows)
		if stood: _weigh_all()
	# Only now those that waited, or a thing of many panes would hang there for as long as it is shot at.
	var waited := _waiting
	_waiting = []
	for w in waited:
		if not chunks.has(w[0]): continue
		var at: Vector3 = w[0].global_transform * w[1]
		_harm(w[0] if w[6] != null else _nearest(at), at, w[2], w[3], w[4], w[5], w[6])
	# What bears too much gives way, one look a frame, so that a wall comes down and does not jump down.
	for chunk in _weigh.keys():
		if chunks.has(chunk) and _is_busy(chunk): continue
		_weigh.erase(chunk)
		var failure := {}
		if not chunks.has(chunk) or not chunk.held or not _too_heavy(chunk.bits, failure): continue
		_part(chunk, [], failure)
		_weigh_all() # what gave way leaves its load to others
		break


func _weigh_all() -> void:
	for chunk in chunks: if chunk.held: _weigh[chunk] = true


func _exit_tree() -> void:
	for late in _late: WorkerThreadPool.wait_for_task_completion(late[0])
	_late.clear()
	_waiting.clear()


# The blow itself, once the parts it breaks are in pieces.
func _shake(plans: Array, chunk: Node, spot: Vector3, into: float, reach: float, push: Vector3, energy: float, from) -> bool:
	var at: Vector3 = chunk.global_transform * spot
	var fresh := false
	for plan in plans: if plan[3].size() > 1:
		_split(chunk, plan[0], plan[3])
		fresh = true
	var broken := 0
	var sum := 0.0
	var parted := []
	var wide := reach * 1.1
	var round_ := AABB(spot - Vector3.ONE * wide, Vector3.ONE * wide * 2.0)
	for i in chunk.bits:
		if not bits[i].box.intersects(round_): continue
		for k in _links.get(i, []):
			var bond := bonds[k]
			if bond.a != i and bits[bond.a].box.intersects(round_) or bond.harm >= INF: continue # once only
			var share := exp(-pow(2.0 * bond.at.distance_to(spot) / maxf(reach, 1e-3), 2.0))
			if share < 0.01: continue
			sum += share
			parted.append([k, share])
	# The blow is shared out: what stands nearer takes more, and nothing is taken twice.
	for row in parted:
		var bond := bonds[row[0]]
		var got: float = into * row[1] / maxf(sum, 1.0)
		if got < bond.tough * bond.area * TIRES: continue
		bond.harm += got
		if bond.harm >= bond.tough * bond.area:
			bond.harm = INF
			broken += 1
	# What sits in a frame is pulled out of it.
	if is_.has("held"):
		for i in chunk.bits:
			var bit := bits[i]
			if not bit.fixed: continue
			var off := spot.distance_to(spot.clamp(bit.box.position, bit.box.end))
			bit.harm += into * exp(-pow(2.0 * off / maxf(reach, 1e-3), 2.0)) * 0.5
			if bit.harm < is_.held * bit.box.get_longest_axis_size(): continue
			bit.fixed = false
			broken += 1
	if broken or fresh:
		if fragmentation and energy >= 250. and _chip_wait <= 0. and Chips.active < Chips.LIMIT and is_.pattern != "star":
			var cloud := Chips.new()
			add_child(cloud)
			cloud.burst(self, at, push.normalized(), energy)
			_chip_wait = .1
		broke.emit(at, material, energy, broken)
		if not _blows.has(chunk): _blows[chunk] = []
		_blows[chunk].append([at, push, reach, from])
		return true
	elif not chunk.held: _push(chunk, [[at, push, reach, from]])
	return false


# Which pieces of a chunk still hang together, and what falls.
func _part(chunk: Node, blows: Array, failure := {}) -> void:
	var groups := _groups(chunk.bits)
	# A failing support can leave another path. The shape, mass and mesh
	# are unchanged when the graph remains one held group.
	if failure and groups.size() == 1 and chunk.held and _is_held(groups[0]): return
	var moving: bool = fragmentation and not chunk.held
	var centre: Vector3 = chunk.middle() if moving else Vector3.ZERO
	var velocity: Vector3 = chunk.linear_velocity
	var spin: Vector3 = chunk.angular_velocity
	# The one that stays, or the largest, keeps the body.
	groups.sort_custom(func(a, b): return a.size() > b.size())
	var keeps := 0
	for i in groups.size():
		if chunk.held and _is_held(groups[i]):
			keeps = i
			break
	var out := [chunk]
	for i in groups.size():
		if i == keeps: continue
		# More than may lie about would be made only to be cleared away. The groups are sorted, so these are the smallest.
		if out.size() > Chunk.most and not (chunk.held and _is_held(groups[i])): continue
		var other := Chunk.new(self, groups[i])
		add_child(other)
		other.global_transform = chunk.global_transform
		other.linear_velocity = chunk.linear_velocity
		other.angular_velocity = chunk.angular_velocity
		chunks.append(other)
		out.append(other)
	chunk.bits.assign(groups[keeps])
	var stood: bool = chunk.held
	for one in out: one.settle(stood and _is_held(one.bits))
	for one in out:
		if moving:
			# Detached pieces inherit the local velocity of the rotating parent.
			one.linear_velocity = velocity + spin.cross(one.middle() - centre)
		if fragmentation and not one.held and one.bits.size() >= 12 and material in ["brick", "concrete", "plaster"]:
			_seams[one] = .045
		_push(one, blows)
	if failure:
		for one in out:
			if not one.held and failure.bit in one.bits: _tip(one, failure.at)
	# A blast that waits is meant for all that came off, a shot for what is there now.
	for w in _waiting.duplicate(): if w[6] != null and is_same(w[0], chunk):
		for one in out.slice(1): _waiting.append([one] + w.slice(1))


# A large unsupported section can unzip along existing joints. Use the
# displaced mass and span at release to estimate the stored strain energy.
# One seam per physics step keeps the failure moving through the wall.
func _yield_seam(dt: float) -> void:
	var next: Chunk
	for chunk in _seams.keys():
		if not is_instance_valid(chunk) or not chunk in chunks or chunk.sleeping:
			_seams.erase(chunk)
			continue
		_seams[chunk] -= dt
		if next == null and _seams[chunk] <= 0. and not (_is_busy(chunk) or _blows.has(chunk)):
			next = chunk
	if not next: return
	_seams.erase(next)
	var box := bits[next.bits[0]].box
	for i in next.bits: box = box.merge(bits[i].box)
	var axis := box.size.max_axis_index()
	var span := box.size[axis]
	if span < .85: return
	# A sloping crack across the long axis, following actual mortar faces.
	var normal := Vector3.ZERO
	normal[axis] = 1.
	normal[(axis + 1) % 3] = _rng.randf_range(-.3, .3)
	normal[(axis + 2) % 3] = _rng.randf_range(-.3, .3)
	var plane := normal.dot(box.get_center()) + span * _rng.randf_range(-.13, .13)
	var cut := []
	var work := 0.
	for i in next.bits:
		if normal.dot(bits[i].centre) <= plane: continue
		for k in _links.get(i, []):
			var bond := bonds[k]
			if bond.harm >= INF: continue
			var other := bond.b if bond.a == i else bond.a
			if normal.dot(bits[other].centre) > plane: continue
			cut.append(bond)
			work += maxf(0., bond.tough * bond.area - bond.harm)
	# Effective yield distance 8% of the span, capped at 20 cm. ESTIMATE.
	if cut.is_empty() or work > next.mass * 9.81 * minf(.2, .08 * span): return
	for bond in cut: bond.harm = INF
	_blows[next] = []


# Approximate the short interval while the last joint yields. The lump rotates
# about that joint before it goes into free fall. Estimate its inertia from
# the box enclosing the lump, then let Jolt take over. Units m, s and radians.
func _tip(chunk: Chunk, pivot: Vector3) -> void:
	var arm: Vector3 = chunk.middle() - chunk.global_transform * pivot
	var axis := arm.cross(Vector3.DOWN)
	if axis.length_squared() < 1e-6: return
	var box := bits[chunk.bits[0]].box
	for i in chunk.bits: box = box.merge(bits[i].box)
	var local := chunk.global_basis.inverse() * axis.normalized()
	var radius_sq := (box.size.length_squared() - (box.size * local).length_squared()) / 12.
	# 0.12 s of rotation while the joint tears, capped for tiny shards. ESTIMATE
	var omega := (axis * (9.81 * .12 / maxf(.001, radius_sq + arm.length_squared()))).limit_length(2.5)
	chunk.angular_velocity += omega
	chunk.linear_velocity += omega.cross(arm)


func _push(chunk: Node, blows: Array) -> void:
	if chunk.held: return
	var middle: Vector3 = chunk.middle()
	var by := Vector3.ZERO
	for b in blows: # [at, push, reach, from]
		var far := middle.distance_to(b[0])
		if b[3] == null: by += b[1] * exp(-far / maxf(b[2] * 1.5, 0.05))
		else: by += (middle - b[3]).normalized() * b[1].length() * exp(-far / maxf(b[2] * 3.0, 0.05))
	# Nothing small is thrown faster than a hard ball.
	var fast := by.length() / maxf(chunk.mass, 0.01)
	if fast > 14.0: by *= 14.0 / fast
	# Through its middle, and a turn of its own: a splinter that is hit beside its middle would spin itself across the street.
	chunk.linear_velocity += by / maxf(chunk.mass, 0.01)
	chunk.angular_velocity += Vector3(_rng.randfn(), _rng.randfn(), _rng.randfn()) * minf(by.length() / maxf(chunk.mass, 0.01), 9.0) * 0.8


func _is_held(group: Array) -> bool:
	return group.any(func(i): return bits[i].fixed)


func _groups(some: Array) -> Array:
	var left := {}
	for i in some: left[i] = true
	var out := []
	for i in some:
		if not left.has(i): continue
		var group := []
		var next := [i]
		left.erase(i)
		while next:
			var one: int = next.pop_back()
			group.append(one)
			for k in _links.get(one, []):
				var bond := bonds[k]
				if bond.harm >= INF: continue
				var other: int = bond.b if bond.a == one else bond.a
				if left.has(other):
					left.erase(other)
					next.append(other)
		out.append(group)
	return out


# Every piece hands its weight on to all neighbours that are nearer to what holds it, by the area they share. Breaks the bonds that
# bear more than they can. With bending, transfer each load's first moment as well.
func _too_heavy(some: Array, failure := {}) -> bool:
	var order := some.filter(func(i): return bits[i].fixed)
	if order.is_empty(): return false
	var steps := {} # bit -> how many pieces it is away from what holds it
	for i in order: steps[i] = 0
	var n := 0
	while n < order.size():
		var one: int = order[n]
		n += 1
		for k in _links.get(one, []):
			var bond := bonds[k]
			if bond.harm >= INF: continue
			var other: int = bond.b if bond.a == one else bond.a
			if steps.has(other): continue
			steps[other] = steps[one] + 1
			order.append(other)
	var load := {}
	var density: float = Matter.row(material).density
	for i in order: load[i] = bits[i].volume * density * 9.81
	var moment := {}
	var down := Vector3.DOWN
	var worst := 1.0
	var joints := []
	if bending:
		down = global_basis.orthonormalized().inverse() * Vector3.DOWN
		for i in order: moment[i] = bits[i].centre * load[i]
	var gave := false
	for m in range(order.size() - 1, -1, -1):
		var i: int = order[m]
		if steps[i] == 0: break
		var by := []
		var area := 0.0
		for k in _links[i]:
			var bond := bonds[k]
			if bond.harm >= INF: continue
			var other: int = bond.b if bond.a == i else bond.a
			if steps[other] >= steps[i]: continue
			by.append([bond, other])
			area += bond.area
		if area <= 0.: continue
		for row in by: load[row[1]] += load[i] * row[0].area / area
		# Surviving mortar can be cracked. A partially spent joint has less
		# capacity even before it separates on the next impact.
		var capacity := area
		if fragmentation:
			for row in by: capacity -= row[0].harm / maxf(row[0].tough, 1e-6)
			capacity = maxf(capacity, area * .01)
		if bending:
			var pivot := Vector3.ZERO
			for row in by:
				var share: float = row[0].area / area
				pivot += row[0].at * share
				moment[row[1]] += moment[i] * share
			# Section modulus A*d/6 for a rectangular section. Estimate contact
			# depth d as that of a square patch plus the spread of the supports.
			var arm: Vector3 = moment[i] / maxf(load[i], 1e-7) - pivot
			var eccentric := arm.slide(down)
			var direction := eccentric.normalized()
			var depth := sqrt(area)
			var spread := 0.
			for row in by:
				var offset: Vector3 = row[0].at - pivot
				spread = maxf(spread, absf(offset.dot(direction)))
			depth += 2. * spread
			var stress: float = load[i] / capacity * (1. + 6. * eccentric.length() / depth)
			var ratio: float = stress / maxf(1., is_.bears)
			if ratio > worst:
				worst = ratio
				joints = by
				failure.bit = i
				failure.at = pivot
			continue
		if load[i] <= capacity * is_.bears: continue
		for row in by: row[0].harm = INF
		gave = true
	for row in joints: row[0].harm = INF
	return gave or not joints.is_empty()


# --- pieces

func _whole(part: Dictionary) -> Cells.Piece:
	# A wall has hundreds of the same brick.
	if not _wholes.has(part.size): _wholes[part.size] = Cells.cut(Cells.box(part.size), PackedVector3Array([Vector3.ZERO]))[0]
	return _wholes[part.size]


func _split(chunk: Node, part: int, pieces: Array) -> void:
	var old := -1
	for i in chunk.bits: if bits[i].part == part: old = i
	if old == -1 or _cut.has(part): return
	_cut[part] = true
	var beside := {}
	for k in _links.get(old, []):
		if bonds[k].harm < INF: beside[bonds[k].b if bonds[k].a == old else bonds[k].a] = true
		bonds[k].harm = INF
	chunk.bits.erase(old)
	var from := bits.size()
	_add(part, pieces)
	for i in range(from, bits.size()):
		bits[i].loose = true
		chunk.bits.append(i)
	for i in pieces.size():
		for f in pieces[i].faces:
			if f.to > i: _bond(from + i, from + f.to, f.area, parts[part].place * _middle(f.points), is_.tough)
	_join(range(from, bits.size()), beside.keys())


func _add(part: int, pieces: Array) -> void:
	var place: Transform3D = parts[part].place
	for piece: Cells.Piece in pieces:
		var bit := Bit.new()
		bit.part = part
		bit.centre = place * piece.centre
		bit.volume = piece.volume
		var points := PackedVector3Array()
		var seen := {}
		for p in piece.corners:
			var q := (place * p)
			var key := q.snapped(Vector3.ONE * 1e-4)
			if seen.has(key): continue
			seen[key] = true
			# A little smaller than drawn, or neighbours would push each other away.
			points.append(q.lerp(bit.centre, 0.02))
			bit.corners.append(q)
			if fixed.is_valid() and fixed.call(q): bit.fixed = true
		bit.box = AABB(bit.corners[0], Vector3.ZERO)
		for p in bit.corners: bit.box = bit.box.expand(p)
		for s in 3: bit.arrays.append([PackedVector3Array(), PackedVector3Array(), PackedFloat32Array(), PackedVector2Array()])
		if pieces.size() == 1 and parts[part].has("collar"):
			var collar: AABB = parts[part].collar
			var solid := collar.merge(AABB(-parts[part].size / 2.0, parts[part].size))
			points.clear()
			for k in 8: points.append(place * solid.get_endpoint(k))
			if not _wholes.has(collar.size): _wholes[collar.size] = Cells.cut(Cells.box(collar.size), PackedVector3Array([Vector3.ZERO]))[0]
			for f in _wholes[collar.size].faces: _draw_face(bit.arrays[2], f, place.translated_local(collar.get_center()), part)
		bit.shape = ConvexPolygonShape3D.new()
		bit.shape.points = points
		bit.shape.margin = 0.001
		var face = parts[part].get("face")
		for f in piece.faces: _draw_face(bit.arrays[0 if f.to == -1 and (face == null or f.normal.dot(face) > 0.9) else 1], f, place, part)
		if is_.has("crack") and pieces.size() > 1: _cracks(bit, piece, place, parts[part].size, is_.crack)
		bits.append(bit)


func _draw_face(into: Array, f: Cells.Face, place: Transform3D, part: int) -> void:
	var u := f.normal.cross(Vector3.UP if absf(f.normal.y) < 0.8 else Vector3.RIGHT).normalized()
	var v := u.cross(f.normal)
	var n := place.basis * f.normal
	var t := place.basis * u
	for i in range(1, f.points.size() - 1):
		for k in [0, i + 1, i]:
			into[0].append(place * f.points[k])
			into[1].append(n)
			into[2].append_array([t.x, t.y, t.z, 1.0])
			into[3].append(Vector2(f.points[k].dot(u), -f.points[k].dot(v)) + Vector2(part * 0.37, part * 0.61))


# A crack is seen as a bright line on the face of a pane, where two pieces meet.
func _cracks(bit: Bit, piece: Cells.Piece, place: Transform3D, size: Vector3, wide: float) -> void:
	var thin := size.min_axis_index()
	var into: Array = bit.arrays[1]
	for f in piece.faces:
		if f.to != -1 or absf(f.normal[thin]) < 0.9: continue
		var n := place.basis * f.normal
		for i in f.points.size():
			var a := f.points[i]
			var b := f.points[(i + 1) % f.points.size()]
			var rim := false
			for axis in 3:
				if axis != thin and absf(absf(a[axis]) - size[axis] / 2.0) < 1e-4 and absf(a[axis] - b[axis]) < 1e-4: rim = true
			if rim or a.distance_to(b) < 1e-5: continue
			var side := f.normal.cross(b - a).normalized() * wide
			var out := f.normal * 0.0003
			for p in [a, b, b + side, a, b + side, a + side]:
				into[0].append(place * (p + out))
				into[1].append(n)
				into[2].append_array([1.0, 0.0, 0.0, 1.0])
				into[3].append(Vector2.ZERO)


# Bonds between parts that touch. `some` are looked at against `others`, all of them if there are none.
func _join(some: Array, others: Array = []) -> void:
	var all := {}
	for i in some + others: all[i] = true
	var near := TOUCH + gap
	# Sorted along one side, so that only neighbours are looked at.
	var row: Array = all.keys()
	row.sort_custom(func(a, b): return bits[a].box.position.y < bits[b].box.position.y)
	var is_new := {}
	for i in some: is_new[i] = true
	for n in row.size():
		var i: int = row[n]
		var a := bits[i].box.grow(near)
		for m in range(n + 1, row.size()):
			var j: int = row[m]
			if bits[j].box.position.y > a.end.y: break
			if bits[i].part == bits[j].part or not (is_new.has(i) or is_new.has(j)) or not a.intersects(bits[j].box): continue
			_touch(i, j, near)


# A bond where two pieces meet. Each is looked at along its own part's axes, or two boards that stand askew would join by their boxes.
func _touch(i: int, j: int, near: float) -> void:
	var area := INF
	var at := Vector3.ZERO
	var seen := []
	for one in [i, j]:
		var axes: Basis = parts[bits[one].part].place.basis.orthonormalized()
		if seen.has(axes): continue
		seen.append(axes)
		var a: AABB = bits[i].box
		var b: AABB = bits[j].box
		if axes != Basis.IDENTITY:
			a = _box_along(bits[i].corners, axes)
			b = _box_along(bits[j].corners, axes)
		a = a.grow(near)
		b = b.grow(near)
		if not a.intersects(b): return
		var both := a.intersection(b)
		var thin := both.size.min_axis_index()
		var here := both.size[(thin + 1) % 3] * both.size[(thin + 2) % 3]
		if here < area:
			area = here
			at = axes * both.get_center()
	# Sticks that cross askew pass each other where no side of either tells: along what is square to an edge of both.
	if seen.size() == 2:
		for u in 3: for v in 3:
			var way: Vector3 = seen[0][u].cross(seen[1][v])
			if way.length() < 0.01: continue
			way = way.normalized()
			var a := _along(bits[i].corners, way)
			var b := _along(bits[j].corners, way)
			if maxf(a.x - b.y, b.x - a.y) > near: return
	if area > 1e-5: _bond(i, j, area, at, is_.joint)


static func _along(points: PackedVector3Array, way: Vector3) -> Vector2:
	var out := Vector2(INF, -INF)
	for p in points: out = Vector2(minf(out.x, p.dot(way)), maxf(out.y, p.dot(way)))
	return out


static func _box_along(points: PackedVector3Array, axes: Basis) -> AABB:
	var back := axes.inverse()
	var out := AABB(back * points[0], Vector3.ZERO)
	for p in points: out = out.expand(back * p)
	return out


func _bond(a: int, b: int, area: float, at: Vector3, tough: float) -> void:
	var bond := Bond.new()
	bond.a = a
	bond.b = b
	bond.area = area
	bond.at = at
	bond.tough = tough
	for i in [a, b]:
		if not _links.has(i): _links[i] = []
		_links[i].append(bonds.size())
	bonds.append(bond)


static func _middle(points: PackedVector3Array) -> Vector3:
	var out := Vector3.ZERO
	for p in points: out += p / points.size()
	return out
