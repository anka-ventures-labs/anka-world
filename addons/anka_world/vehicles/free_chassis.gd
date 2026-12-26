extends RigidBody3D
## A nearby car that has left the lane simulation. Jolt owns its six degrees
## of freedom. Put this and its Car in the same world, remove the road hull,
## call take() once. Do not also drive the Car through ride.step().
## Wheel attachment points and radii come from the pack. Rates, friction,
## hull proportions and centre height are estimates for passenger vehicles.
const Car := preload("car.gd")
const Released := preload("released.gd")
const Pane := preload("../breaking/pane.gd")
const Blow := preload("../blow.gd")
signal collision(at: Vector3, speed: float, energy: float)
signal panel_lost(key: String, panel: RigidBody3D)
var car: Car
var road_mask := 1
var breakable_mask := 0 # opt in to bumper sweeps against Breakable layers
var brake := 0.0
var steering := 0.0 # radians left
var drive_force := 0.0 # N, shared over the four wheels
var friction := .94
var wheels := {}
var grounded := 0
var latch_failure := false
var _stresses := []
var _before := Vector3.ZERO
var _spin := Vector3.ZERO
# One hard contact per object per rebound. The chips of a shattered object
# still transfer momentum, but cannot each spend the same impact again.
var _recent := {}
var _cutting := []
const REBOUND := .18
const CARS := &"anka_free_chassis"
const DROOP := .135
const TRAVEL := .125

func take(view: Car, velocity: Vector3, kilograms: float, centre_height := .56) -> void:
	assert(not car and kilograms > 0.)
	car = view
	mass = kilograms
	continuous_cd = true
	max_contacts_reported = 12
	linear_damp_mode = DAMP_MODE_REPLACE
	angular_damp_mode = DAMP_MODE_REPLACE
	linear_damp = .018
	angular_damp = .12
	center_of_mass_mode = CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3.UP * centre_height
	var size: Array = car.sheet.size
	var ends := Car.ends(car.sheet)
	var mid := (ends.y - ends.x)*.5
	_box(Vector3(size[1]*.965, size[2]*.41, size[0]*.98),Vector3(0,.16+size[2]*.205,mid))
	_box(Vector3(size[1]*.83,size[2]*.45,size[0]*.57),Vector3(0,size[2]*.737,mid+.22))
	physics_material_override = PhysicsMaterial.new()
	physics_material_override.friction = .65
	physics_material_override.bounce = .085
	for key in car.sheet.parts:
		var part:Dictionary = car.sheet.parts[key]
		if part.role != "wheel": continue
		wheels[key] = {"at":Car.Cabin.vector(part.pivot), "travel":0.0}
		# Compressed tyre stop contacts edges even when the suspension ray misses.
		var stop := CollisionShape3D.new()
		stop.shape = SphereShape3D.new()
		stop.shape.radius = part.radius - TRAVEL
		stop.position = wheels[key].at
		# The spherical stop is much wider than the tyre. Keep its outer
		# edge inside the measured body width on narrow passes.
		stop.position.x = signf(stop.position.x) * minf(absf(stop.position.x), size[1] * .5 - stop.shape.radius)
		add_child(stop)
	car.put(-car.global_basis.z.dot(velocity))
	global_transform = car.global_transform
	linear_velocity = velocity
	_before = velocity
	set_meta("surface","metal")
	set_meta("car",get_instance_id())
	Blow.feel(self,self)
	add_to_group(CARS)
	if latch_failure: Released.prepare_mirrors(car)


## Missing panels are separate from the crush grid. Save these names
## alongside Wreck.state(), and apply them after Wreck.restore().
func panels() -> Array:
	var missing := []
	for key in car._lost_mirrors: missing.append(key.replace("door", "mirror"))
	missing.append_array(car._repairs.keys())
	return missing


func restore_panels(missing: Array) -> void:
	car._repair_doors()
	for key in ["door-fl", "door-fr"]:
		if key.replace("door", "mirror") in missing:
			var loose := Released.mirror(car, key, Vector3.ZERO, Vector3.UP)
			if loose: loose.free()
		if key in missing and car.body.parts.has(key):
			var pieces: Array = car.body.parts[key]
			for mesh in pieces: mesh.visible = false
			car.body.parts.erase(key)
			car.doors.erase(key)
			car._repairs[key] = {"panel":null, "pieces":pieces}

func _box(size: Vector3, at: Vector3) -> void:
	var piece := CollisionShape3D.new()
	piece.shape = BoxShape3D.new()
	piece.shape.size = size
	piece.position = at
	add_child(piece)

func load_panels(point: Vector3, impulse: Vector3) -> void:
	if latch_failure:
		_stresses.append([to_local(point), global_basis.inverse() * impulse / mass])


func struck(blow: Dictionary) -> Dictionary:
	if blow.kind=="blast":
		load_panels(blow.at, blow.way * blow.get("vehicle_push", blow.push))
		apply_impulse(blow.way * blow.get("vehicle_push", blow.push), blow.at - global_position)
	else:
		apply_impulse(blow.way * blow.push, blow.at - global_position)
	return car.wreck.hit(blow,global_transform) if car.wreck else {}

func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	if not is_instance_valid(car): return
	var t := state.transform
	var up := t.basis.y
	var query := PhysicsRayQueryParameters3D.new()
	query.exclude = [get_rid()]
	query.collision_mask = road_mask
	grounded = 0
	for key in wheels:
		var wheel: Dictionary = wheels[key]
		var mount: Vector3 = wheel.at
		var shift := car.wreck.wheel(key) if car.wreck else Vector3.ZERO
		mount += shift
		var flat: bool = car.wreck != null and car.wreck.flat.has(key)
		var rest := mount.y - (.075 if flat else 0.)
		query.from = t * mount
		query.to = query.from - up * (rest+DROOP)
		var hit := state.get_space_state().intersect_ray(query)
		wheel.travel = -DROOP
		if not hit or up.dot(hit.normal)<.4: continue
		var x := clampf(rest-query.from.distance_to(hit.position),-DROOP,TRAVEL)
		wheel.travel = x
		var arm: Vector3 = hit.position - t.origin
		var v := state.linear_velocity + state.angular_velocity.cross(arm-t.basis*center_of_mass)
		var n:Vector3 = hit.normal
		var load := mass * .25 * clampf(9.81 + 100.*x - 12.5*v.dot(n),0.,48.)
		if load<=0.: continue
		grounded += 1
		var angle := Car.Wreck.alignment(shift, mount.x)
		var jam := absf(angle.y) / .25
		var steer := steering * (1. - .75 * jam) if mount.z < 0. else 0.
		var fwd := (-t.basis.z).rotated(up, steer + angle.x).slide(n).normalized()
		var side := fwd.cross(n)
		var grip := load * friction * (.54 if flat else 1.) * (1. - .45 * jam)
		var along := v.dot(fwd)
		var braking := clampf(along*mass*.25/state.step,-load,load)
		var drag := (.16 if flat else .017) + brake + .24 * jam
		var tyre := side*(-v.dot(side)*mass*3.5) + fwd*(drive_force*.25 - braking*drag)
		state.apply_force(n * load + tyre.limit_length(grip),arm)
	for id in _recent.keys():
		_recent[id] -= state.step
		if _recent[id] <= 0.: _recent.erase(id)
	var target := 0
	var best := 0.
	var work := 0.
	var point := Vector3.ZERO
	var direction := Vector3.ZERO
	var surface := RID()
	var width := .65
	for i in state.get_contact_count():
		var p := state.get_contact_local_position(i)
		var normal := state.get_contact_local_normal(i)
		var collider := state.get_contact_collider_object(i)
		if not is_instance_valid(collider): continue
		var id := _target(collider)
		if _recent.has(id): continue
		var other := collider as RigidBody3D
		var velocity := state.get_contact_collider_velocity_at_position(i)
		if other and other.get_script() == get_script():
			# Both cars need the incoming velocities, including a parked
			# target whose callback runs after the striking car's.
			velocity = other._before + other._spin.cross(p - other.to_global(other.center_of_mass))
		var approach := _before + _spin.cross(p-t*center_of_mass) - velocity
		var speed := -normal.dot(approach)
		if speed <= 3.: continue
		# Use both bodies' effective masses at this point. A brick should
		# not crush the shell like an anchored wall with the same approach.
		var lever := (p - t * center_of_mass).cross(normal)
		var inverse := 1. / mass + lever.dot(state.inverse_inertia_tensor * lever)
		if other and not other.freeze:
			var arm := (p - other.to_global(other.center_of_mass)).cross(normal)
			inverse += 1. / other.mass + arm.dot(other.get_inverse_inertia_tensor() * arm)
		var energy := .5 * speed * speed / inverse
		if other and other.get_script() == get_script(): energy *= .5
		if energy > work:
			target = id
			work = energy
			best = speed
			point = p
			direction = normal
			surface = state.get_contact_collider(i) if state.get_contact_collider_object(i) is StaticBody3D else RID()
	if direction!=Vector3.ZERO:
		_recent[target] = REBOUND
		var local_push := t.basis.inverse() * direction
		# A full-width barrier gives Jolt contact points on both edges.
		# Use their footprint once, instead of spending the entire work
		# on the corner chosen by the contact enumeration order.
		if surface.is_valid() and absf(local_push.z) > .8:
			var patch := AABB(t.affine_inverse() * point, Vector3.ZERO)
			for j in state.get_contact_count():
				if state.get_contact_collider(j) != surface: continue
				if state.get_contact_local_normal(j).dot(direction) < .96: continue
				patch = patch.expand(t.affine_inverse() * state.get_contact_local_position(j))
			if patch.size.x > .45:
				point = t * patch.get_center()
				width = patch.size.x * .5 + .04
				var arm := (point - t * center_of_mass).cross(direction)
				work = .5 * best * best / (1. / mass + arm.dot(state.inverse_inertia_tensor * arm))
		# The crush grid has a roof but no underside. Landing on the
		# suspension still sounds a hit without folding the roof inward.
		if car.wreck and work > 480. and local_push.y <= maxf(absf(local_push.x), absf(local_push.z)):
			car.wreck.press(t.affine_inverse()*point,local_push,work,{"wide":width})
		load_panels(point,direction*(2.*work / best))
		collision.emit(point,best,work)

func _target(collider: Object) -> int:
	if collider.has_meta("breakable"):
		return collider.get_meta("breakable").get_instance_id()
	return collider.get_instance_id()

func _physics_process(dt:float) -> void:
	if not is_instance_valid(car): return
	_before = linear_velocity
	_spin = angular_velocity
	car.global_transform = global_transform
	for hit in _stresses:
		var point: Vector3 = hit[0]
		var carried := linear_velocity + angular_velocity.cross(global_basis * (point - center_of_mass))
		var part := Released.shear(car, point, hit[1], carried)
		if part:
			part.collision_mask = road_mask | breakable_mask
			panel_lost.emit("door-fr" if point.x > 0. else "door-fl", part)
	_stresses.clear()
	if latch_failure and car.wreck: _mirrors(dt)
	for pane in _cutting.duplicate():
		if is_instance_valid(pane):
			if pane.freeze and pane.thing._is_busy(pane): continue
			remove_collision_exception_with(pane)
		_cutting.erase(pane)
	if breakable_mask: _bumper(dt)
	car.speed = -global_basis.z.dot(linear_velocity)
	car.wheel_angle = steering
	# Jolt already supplies pitch and roll. Only add the wheel compression.
	car._place(dt)
	for key in wheels:
		for part in [key, key.replace("wheel","hub")]:
			for mesh in car.body.parts.get(part,[]):
				mesh.position.y += wheels[key].travel


# The head protrudes beyond both hulls. Sweep its outer edge even on a
# glancing pass where the chassis never hits anything.
func _mirrors(dt: float) -> void:
	for key in ["door-fl", "door-fr"]:
		if car._lost_mirrors.has(key): continue
		var glass := car.body.node(key, "mirror")
		if not glass: continue
		var box := glass.mesh.get_aabb()
		var edge := box.get_center()
		edge.x += signf(edge.x) * box.size.x * .5
		var start := glass.to_global(edge)
		var velocity := linear_velocity + angular_velocity.cross(start - to_global(center_of_mass))
		if velocity.length_squared() < 16.: continue
		if _brush(key, start, velocity, dt): continue
		var to := start + velocity * dt + velocity.normalized() * .11
		var ray := PhysicsRayQueryParameters3D.create(start, to, collision_mask, [get_rid()])
		var hit := get_world_3d().direct_space_state.intersect_ray(ray)
		if not hit: continue
		var other := hit.collider as RigidBody3D
		var relative := velocity
		if other and not other.freeze:
			if other.mass < 5.: continue
			relative -= other.linear_velocity
		if -relative.dot(hit.normal) < 4.: continue
		_shed(key, velocity, hit.normal)


func _shed(key: String, velocity: Vector3, normal: Vector3) -> void:
	var panel := Released.mirror(car, key, velocity, normal)
	if panel:
		panel.collision_mask = road_mask | breakable_mask
		panel_lost.emit(key.replace("door", "mirror"), panel)


# Two mirrors can clip without the cars' hulls touching. Sweep one tip
# through the other cap in relative motion. Only nearby free cars qualify.
func _brush(key: String, start: Vector3, velocity: Vector3, dt: float) -> bool:
	for body in get_tree().get_nodes_in_group(CARS):
		if body == self or not body.latch_failure or not is_instance_valid(body.car): continue
		if not (body.collision_layer & collision_mask) or body.get_world_3d() != get_world_3d(): continue
		if start.distance_squared_to(body.global_position) > 12.: continue
		var relative: Vector3 = velocity - body.linear_velocity
		if relative.length_squared() < 16.: continue
		for side in ["door-fl", "door-fr"]:
			var face: MeshInstance3D = body.car.body.node(side, "mirror")
			if not face or not face.visible: continue
			var box := face.mesh.get_aabb().grow(.042)
			var end := start + relative * dt + relative.normalized() * .12
			if box.intersects_segment(face.to_local(start), face.to_local(end)) == null: continue
			_shed(key, velocity, -relative.normalized())
			body._shed(side, body.linear_velocity + relative * .26, relative.normalized())
			return true
	return false


# Ask masonry to split before Jolt meets the frozen wall. Its pieces still
# collide with this shell and transfer momentum through the rigid-body solver.
func _bumper(dt: float) -> void:
	var speed := -linear_velocity.dot(global_basis.z)
	if absf(speed) < 2.: return
	var span: float = car.sheet.size[1] * .5
	var ends := Car.ends(car.sheet)
	var z := -ends.x + .1 if speed > 0. else ends.y - .1
	var space := get_world_3d().direct_space_state
	for offset in [0., -.45, .45, -.9, .9]:
		var front := global_transform * Vector3(span * offset, .58, z)
		var velocity := linear_velocity + angular_velocity.cross(front - to_global(center_of_mass))
		var query := PhysicsRayQueryParameters3D.create(front, front + velocity * (dt * 2.1) - global_basis.z * signf(speed) * .1, breakable_mask, [get_rid()])
		# Skip flying chips and look through an already-broken sheet
		# for another obstacle behind it. Bound work in thick debris.
		for pass_index in 4:
			var hit := space.intersect_ray(query)
			if not hit or not hit.collider.has_meta("breakable"): break
			var chunk := hit.collider as RigidBody3D
			if not chunk: break
			var id := _target(chunk)
			if not _recent.has(id) and (chunk.freeze or (chunk.thing.lies and not chunk._counts and chunk.thing.chunks.size() == 1)):
				if not _strike(chunk, hit, velocity, span): break
				_recent[id] = REBOUND
			if is_instance_valid(chunk) and chunk.freeze and chunk not in _cutting: break
			var skip := query.exclude
			skip.append(hit.rid)
			query.exclude = skip


func _strike(chunk: RigidBody3D, hit: Dictionary, relative: Vector3, span: float) -> bool:
	var thing = chunk.get_meta("breakable")
	var light := not chunk.freeze or thing is Pane
	if not chunk.freeze:
		relative -= chunk.linear_velocity + chunk.angular_velocity.cross(hit.position - chunk.to_global(chunk.center_of_mass))
	var closing: float = -hit.normal.dot(relative)
	if closing <= 2.: return false
	var amount := mass * chunk.mass / (mass + chunk.mass) if light else mass
	var energy := .5 * amount * closing * closing
	var blow := Blow.of(hit.position, relative, energy, amount * closing, "car", {"wide":span, "on":chunk, "normal":hit.normal})
	var response := Blow.land(blow)
	if not response.get("broke", false): return false
	# A worker may still be cutting the shattered glass. Let only the
	# striking vehicle pass the temporary blocker until the cut finishes.
	if thing is Pane and energy >= thing.release_energy and is_instance_valid(chunk) and chunk.freeze and thing._is_busy(chunk):
		add_collision_exception_with(chunk)
		_cutting.append(chunk)
	var moving: float = response.get("mass", 0.)
	var work := energy * .5 if light else energy * .5 * moving / (mass + moving)
	if car.wreck and work > 480. and not thing is Pane:
		car.wreck.press(to_local(hit.position), global_basis.inverse() * hit.normal, work, {"wide":span})
	collision.emit(hit.position, closing, work)
	return true
