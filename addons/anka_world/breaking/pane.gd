extends "breakable.gd"
## Single annealed window in an upright frame. Origin at sill centre, XY pane.
## The measured radial pattern from patterns.gd cuts both the held sheet and
## the loose chips. All dimensions in metres, hit locations in world space.
## Strengths and energy partition are estimates for play, not safety ratings.
const THICKNESS := 0.006
const LIMIT := 44 # also subject to the shared Chunk.most limit
const CRACK := 8.0
const RELEASE := 95.0
var crack_energy := CRACK
var release_energy := RELEASE
var cracked := false
var shattered := false
var _damage := 0.0
var _release := {}
var _cover := -1
const FRAME_KEY := &"_anka_pane_frame"

# Worker jobs can finish in a burst. Admit one new sheet per physics tick,
# leaving the intact blocker in place while other cuts wait. Already broken
# sheets keep simulating. Explicit synchronous captures keep their timing.
func _physics_process(dt: float) -> void:
	if threaded and _late and WorkerThreadPool.is_task_completed(_late[0][0]):
		var frame := Engine.get_physics_frames()
		if get_tree().get_meta(FRAME_KEY, -1) == frame: return
		get_tree().set_meta(FRAME_KEY, frame)
	super._physics_process(dt)



func _init(size := Vector2(1.5, 1.0), seed := 0) -> void:
	assert(size.x > 0.02 and size.y > 0.02)
	super("glass", [{"size": Vector3(size.x, size.y, THICKNESS),
		"place": Transform3D(Basis.IDENTITY, Vector3.UP * size.y * 0.5)}], seed)
	# Even after a first crack the sheet still spans the frame. Keep the
	# existing cells for the second hit, so the fractures match the debris.
	fixed = func(_p): return true
	most = LIMIT
	var face := StandardMaterial3D.new()
	face.albedo_color = Color(0.53, 0.75, 0.83, 0.32)
	face.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	face.roughness = 0.075
	face.metallic_specular = 0.9
	skin = face
	var edge := StandardMaterial3D.new()
	edge.albedo_color = Color(0.69, 0.92, 0.96)
	edge.roughness = 0.16
	edge.emission_enabled = true
	edge.emission = Color(0.49, 0.73, 0.85)
	edge.emission_energy_multiplier = 0.65
	edge.cull_mode = BaseMaterial3D.CULL_DISABLED
	inside = edge


func _harm(chunk: Node, at: Vector3, into: float, reach: float, push: Vector3, energy: float, from = null) -> bool:
	if not chunk.held: return super._harm(chunk, at, into, reach, push, energy, from)
	if shattered or energy < crack_energy: return false
	var spot: Vector3 = chunk.global_transform.affine_inverse() * at
	var half: Vector3 = parts[0].size * 0.5
	var p: Vector3 = spot - parts[0].place.origin
	if p.distance_to(p.clamp(-half, half)) > maxf(reach * 0.7, 0.01): return false
	if _is_busy(chunk):
		_waiting.append([chunk, spot, into, reach, push, energy, from])
		return true
	var plans := []
	if not cracked:
		# Keep the actual strike inside the frame even for an edge-on blow.
		p = p.clamp(-half * 0.99, half * 0.99)
		p.z = 0.0
		var limit := clampi(most, 12, LIMIT)
		var sites := Patterns.sites("star", parts[0].size, p, is_.size, _rng, limit)
		# Wide sheets have a few more cross fractures beyond the star. The
		# count, spacing and limit are visual estimates.
		var extra := mini(roundi(half.x * half.y * 12.0), limit - sites.size())
		for i in extra:
			var q := Vector3(_rng.randf_range(-0.96, 0.96) * half.x, _rng.randf_range(-0.96, 0.96) * half.y, 0.0)
			if q.distance_to(p) > 0.36: sites.append(q)
		plans.append([0, parts[0].size, sites, []])
		if threaded:
			_late.append([WorkerThreadPool.add_task(_cut_all.bind(plans, "star", 1.0)), plans, chunk, spot, into, reach, push, energy, from])
			return true
		_cut_all(plans, "star", 1.0)
	return _shake(plans, chunk, spot, into, reach, push, energy, from)


func _shake(plans: Array, chunk: Node, spot: Vector3, into: float, reach: float, push: Vector3, energy: float, from) -> bool:
	if not chunk.held: return super._shake(plans, chunk, spot, into, reach, push, energy, from)
	if shattered: return false
	if plans:
		if plans[0][3].size() < 2: return false
		_split(chunk, 0, plans[0][3])
		cracked = true
		_blows[chunk] = []
	_damage += energy
	var at: Vector3 = chunk.global_transform * spot
	if _damage >= release_energy:
		shattered = true
		_release = {"at": at, "way": push.normalized(), "energy": energy, "source": from}
		super.loosen(func(_box): return true)
	broke.emit(at, "glass", energy, chunk.bits.size() if shattered else 0)
	return true


func _part(chunk: Node, blows: Array, failure := {}) -> void:
	if _cover >= 0:
		chunk.remove_shape_owner(_cover)
		_cover = -1
	super._part(chunk, blows, failure)
	# The convex bodies leave narrow seams so they can separate. While the
	# frame still holds the sheet, keep its whole collider across those seams.
	if cracked and not shattered and chunk.held:
		_cover = chunk.create_shape_owner(self)
		chunk.shape_owner_add_shape(_cover, bits[0].shape)
	if not _release: return
	# Allocate a fraction of this impact to translation, by distance and mass.
	# Large shards near the frame drop while small ones at the impact fly.
	var rays := []
	var kinetic := 0.0
	for chip in chunks:
		if chip.held: continue
		var delta: Vector3 = chip.middle() - _release.at
		var way: Vector3 = _release.way if _release.source == null else (chip.middle() - _release.source).normalized()
		var ray := (way + delta.normalized() * 0.52) * _rng.randf_range(0.65, 1.25) / (0.22 + delta.length())
		rays.append([chip, ray])
		kinetic += 0.5 * chip.mass * ray.length_squared()
	var speed := sqrt(0.32 * _release.energy / maxf(kinetic, 0.01))
	for row in rays:
		var chip: RigidBody3D = row[0]
		chip.linear_velocity = (row[1] * speed).limit_length(15.0)
		chip.angular_velocity = Vector3(_rng.randfn(), _rng.randfn(), _rng.randfn()).normalized() * minf(chip.linear_velocity.length() * 3.0, 18.0)
	_release.clear()


# When masonry lets go around a pane it no longer has a frame.
func let_go(which: Callable) -> void:
	loosen(which)


func loosen(which: Callable) -> bool:
	if shattered: return false
	for box in stands():
		if which.call(box):
			return strike(to_global(parts[0].place.origin), -global_basis.z, release_energy)
	return false
