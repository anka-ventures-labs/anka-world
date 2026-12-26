extends RigidBody3D
# Pieces of a breakable that hang together: what still stands, or a lump that falls. One mesh for all of them.
const Blow := preload("../blow.gd")
const Matter := preload("../matter.gd")
const HARD := 1.2 # m/s below which a landing breaks nothing

static var loose: Array = [] # lumps lying about in all of the world, the oldest first
static var most := 160 # so many of them. Of the older half the lightest goes when there are more. Things still whole do not count

var thing: Node3D
var bits: Array = []
var held := false # stands or hangs, and does not move
var _view := MeshInstance3D.new()
var _owners := {} # bit -> its shape
var _counts := false # came off something
var _landed := 0.0
var _sampled := false
var _before := [Vector3.ZERO, Vector3.ZERO] # how it went one and two steps ago: one engine tells of a landing late
static var _rough: PhysicsMaterial


func _init(of: Node3D = null, some: Array = []) -> void:
	thing = of
	bits.assign(some)
	freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
	angular_damp = 1.2 # small things do not roll on for ever
	linear_damp = 0.15
	continuous_cd = true # a shard is thinner than its way in one step
	if not _rough:
		_rough = PhysicsMaterial.new()
		_rough.friction = 0.85
		_rough.bounce = 0.05
	physics_material_override = _rough
	add_child(_view)


func _enter_tree() -> void:
	if _counts and not loose.has(self): loose.append(self)


func _exit_tree() -> void:
	loose.erase(self)


# Makes body and picture anew from the pieces that are left.
func settle(stands: bool) -> void:
	held = stands
	freeze = stands
	collision_layer = thing.layer
	collision_mask = thing.mask
	set_meta("surface", thing.material)
	set_meta("breakable", thing)
	Blow.feel(self, thing)
	var here := {}
	for i in bits: here[i] = true
	# The engine makes the whole body anew for every shape that comes or goes, unless the body is out of the world meanwhile.
	var out := is_inside_tree() and absi(_owners.size() - bits.size()) > 8
	if out: PhysicsServer3D.body_set_space(get_rid(), RID())
	for i in _owners.keys():
		if here.has(i): continue
		remove_shape_owner(_owners[i])
		_owners.erase(i)
	var all := []
	for s in 3: all.append([PackedVector3Array(), PackedVector3Array(), PackedFloat32Array(), PackedVector2Array()])
	var heavy := 0.0
	var dense: float = Matter.row(thing.material).density
	for i in bits:
		var bit: Object = thing.bits[i]
		if not _owners.has(i):
			_owners[i] = create_shape_owner(self)
			shape_owner_add_shape(_owners[i], bit.shape)
		heavy += bit.volume * dense
		for s in 3: for k in 4: all[s][k].append_array(bit.arrays[s][k])
	if out: PhysicsServer3D.body_set_space(get_rid(), get_world_3d().space)
	mass = maxf(heavy, 0.005)
	var mesh := ArrayMesh.new()
	var looks := [thing.skin, thing.inside, thing.mortar if thing.mortar else thing.inside]
	for s in 3:
		if all[s][0].is_empty(): continue
		var rows := []
		rows.resize(Mesh.ARRAY_MAX)
		rows[Mesh.ARRAY_VERTEX] = all[s][0]
		rows[Mesh.ARRAY_NORMAL] = all[s][1]
		rows[Mesh.ARRAY_TANGENT] = all[s][2]
		rows[Mesh.ARRAY_TEX_UV] = all[s][3]
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, rows)
		mesh.surface_set_material(mesh.get_surface_count() - 1, looks[s])
	_view.mesh = mesh
	contact_monitor = not stands and _may_break()
	max_contacts_reported = 4 if contact_monitor else 0
	if stands or loose.has(self) or thing._cut.is_empty() and bits.size() == thing.parts.size(): return
	_counts = true
	loose.append(self)
	while loose.size() > most:
		var goes: RigidBody3D = loose[0]
		for i in range(1, maxi(loose.size() / 2, 1)): if loose[i].mass < goes.mass: goes = loose[i]
		goes.leave()


# More than one piece, or a part that was never broken.
func _may_break() -> bool:
	return bits.size() > 1 or not thing._cut.has(thing.bits[bits[0]].part)


# The nearest place of it to a point of the world, by its pieces' corners and middles.
func nearest(at: Vector3) -> Vector3:
	var here := global_transform.affine_inverse() * at
	var best := Vector3.ZERO
	var far := INF
	for i in bits:
		var box: AABB = thing.bits[i].box
		var p := here.clamp(box.position, box.end)
		var d := p.distance_squared_to(here)
		if d < far:
			far = d
			best = p
	return global_transform * best


# The box round those pieces that lie in another box, in its own space.
func within(place: Transform3D, size: Vector3) -> AABB:
	var room := (global_transform.affine_inverse() * place) * AABB(-size * 0.5, size)
	var out := AABB()
	for i in bits:
		var box: AABB = thing.bits[i].box
		if room.intersects(box): out = box if out.size == Vector3.ZERO else out.merge(box)
	return out


func middle() -> Vector3:
	var out := Vector3.ZERO
	var all := 0.0
	for i in bits:
		out += thing.bits[i].centre * thing.bits[i].volume
		all += thing.bits[i].volume
	return global_transform * (out / maxf(all, 1e-9))


# Too many lie about: this one goes, and what lay on it is woken.
func leave() -> void:
	loose.erase(self)
	_counts = false
	var box: AABB = thing.bits[bits[0]].box
	for i in bits: box = box.merge(thing.bits[i].box)
	var near := PhysicsShapeQueryParameters3D.new()
	near.shape = BoxShape3D.new()
	near.shape.size = box.size + Vector3.ONE * 0.1
	near.transform = global_transform.translated_local(box.get_center())
	for hit in get_world_3d().direct_space_state.intersect_shape(near, 64):
		if hit.collider is RigidBody3D and hit.collider.sleeping: hit.collider.sleeping = false
	thing.chunks.erase(self)
	queue_free()


# A lump that lands hard breaks on.
func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	_landed -= state.step
	var fast := maxf(_before[0].length(), _before[1].length())
	var sampled := _sampled
	_sampled = true
	var previous: Vector3 = _before[0]
	_before = [state.linear_velocity, previous]
	if held or not contact_monitor or _landed > 0.0 or state.get_contact_count() == 0: return
	# A stationary crate hit by a moving object gains speed. A drop-only
	# test misses it. Estimate crush work from the change in momentum,
	# with the same safe drop allowance. Exclude already released pieces.
	if sampled and not _counts and thing.fragmentation and thing.lies and thing.material == "wood":
		var dv := state.linear_velocity - previous
		var work: float = mass * (.5 * dv.length_squared() - 9.81 * thing.is_.drop)
		if work > 0. and state.linear_velocity.length_squared() > previous.length_squared():
			_landed = .12
			_struck.call_deferred(state.get_contact_local_position(0), work, dv)
			return
	if fast < HARD: return
	var lost := 0.5 * mass * maxf(fast * fast - state.linear_velocity.length_squared(), 0.0)
	# A small drop does nothing at all.
	lost -= mass * 9.81 * thing.is_.drop
	if lost < 0.5: return
	_landed = 0.12
	_land.call_deferred(state.get_contact_local_position(0), lost, fast)


func _land(at: Vector3, lost: float, fast: float) -> void:
	if not is_inside_tree() or held: return
	thing._harm(self, at, lost, 0.15 + fast * 0.03, Vector3.ZERO, lost)


func _struck(at: Vector3, work: float, delta: Vector3) -> void:
	if not is_inside_tree() or held or _counts or thing._blows.has(self) or thing._is_busy(self): return
	# Jolt supplied the impulse already. Give only its estimated crushing
	# work and spread to the fracture graph.
	thing._harm(self, at, work, .15 + delta.length() * .03, Vector3.ZERO, work)
