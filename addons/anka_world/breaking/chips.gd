extends MultiMeshInstance3D
## Short-lived visual chips from a broken face. Real collision fragments
## remain in Chunk. Each burst is one draw with no new bodies or contacts.
## Sizes, speeds and drag below are estimates, independent of the bond RNG.
const LIMIT := 10
static var active := 0
var _time := 0.
var _floor := -INF
var _motion := []
var _mask := 1
var _ignore: Array[RID] = []


func _enter_tree() -> void:
	active += 1


func _exit_tree() -> void:
	active -= 1


func burst(source: Node3D, at: Vector3, way: Vector3, energy: float) -> void:
	top_level = true
	global_position = at
	_mask = source.mask
	for chunk in source.chunks:
		if is_instance_valid(chunk): _ignore.append(chunk.get_rid())
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([source.material, at, int(energy)])
	var timber: bool = source.material == "wood"
	var chips := MultiMesh.new()
	chips.transform_format = MultiMesh.TRANSFORM_3D
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var points := [Vector3(-.63,-.4,-.24), Vector3(.49,-.34,-.21), Vector3(.32,.28,-.41), Vector3(-.25,.24,.47)]
	for i in [0,1,2,0,3,1,0,2,3,1,3,2]: tool.add_vertex(points[i])
	tool.generate_normals()
	chips.mesh = tool.commit()
	chips.instance_count = clampi(int(energy ** .33 * 2.), 12, 48)
	material_override = source.inside if source.inside else source.skin
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var speed := clampf(energy ** .17, 2., 8.)
	for i in chips.instance_count:
		var fan := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized()
		var carry := way * (-.6 if i % 3 == 0 else .65)
		var velocity := (fan + carry + Vector3.UP * .28) * rng.randf_range(.35, 1.) * speed
		var length_ := rng.randf_range(.03, .105)
		var size := Vector3(2.1,.32,.24) * length_ if timber else Vector3(1.,.9,.78) * length_
		var shape := Basis(fan, rng.randf() * TAU).scaled_local(size)
		var pose := Transform3D(shape, fan * .045)
		chips.set_instance_transform(i, pose)
		_motion.append([velocity, fan, rng.randf_range(.48, .9), pose, rng.randf_range(6., 25.)])
	multimesh = chips


func _physics_process(dt: float) -> void:
	if _time == 0.:
		# One vertical sample beneath the strike. No individual collision
		# queries. Skip our own fragments so the floor stays under them.
		var ray := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * .02,
			global_position + Vector3.DOWN * 8., _mask, _ignore)
		var floor_hit := get_world_3d().direct_space_state.intersect_ray(ray)
		if floor_hit and floor_hit.normal.y > .5: _floor = floor_hit.position.y - global_position.y
	_time += dt
	if _time > .9:
		queue_free()
		return
	for i in _motion.size():
		var row: Array = _motion[i]
		var pose: Transform3D = row[3]
		row[0] *= exp(-dt * 1.6)
		row[0].y -= 9.81 * dt
		pose.origin += row[0] * dt
		if pose.origin.y < _floor:
			pose.origin.y = _floor
			row[0] *= Vector3(.55, -.22, .55)
		pose.basis = Basis(row[1], dt * row[4]) * pose.basis
		row[3] = pose
		pose.basis = pose.basis.scaled(Vector3.ONE * clampf((row[2] - _time) / .17, .0001, 1.))
		multimesh.set_instance_transform(i, pose)
