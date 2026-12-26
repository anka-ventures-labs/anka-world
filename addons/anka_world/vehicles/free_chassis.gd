extends RigidBody3D
## A nearby car that has left the lane simulation. Jolt owns its six degrees
## of freedom. Put this and its Car in the same world, remove the road hull,
## call take() once. Do not also drive the Car through ride.step().
## Wheel attachment points and radii come from the pack. Rates, friction,
## hull proportions and centre height are estimates for passenger vehicles.
const Car := preload("car.gd")
const Blow := preload("../blow.gd")
signal collision(at: Vector3, speed: float, energy: float)
var car: Car
var road_mask := 1
var breakable_mask := 0 # opt in to bumper sweeps against Breakable layers
var brake := 0.0
var steering := 0.0 # radians left
var drive_force := 0.0 # N, shared over the four wheels
var friction := .94
var wheels := {}
var grounded := 0
var _before := Vector3.ZERO
var _spin := Vector3.ZERO
var _cool := 0.0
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
		add_child(stop)
	car.put(-car.global_basis.z.dot(velocity))
	global_transform = car.global_transform
	linear_velocity = velocity
	_before = velocity
	set_meta("surface","metal")
	set_meta("car",get_instance_id())
	Blow.feel(self,self)

func _box(size: Vector3, at: Vector3) -> void:
	var piece := CollisionShape3D.new()
	piece.shape = BoxShape3D.new()
	piece.shape.size = size
	piece.position = at
	add_child(piece)

func struck(blow: Dictionary) -> Dictionary:
	if blow.kind=="blast":
		apply_impulse(blow.way * blow.get("vehicle_push", blow.push), blow.at - global_position)
	else:
		apply_impulse(blow.way * blow.push, blow.at - global_position)
	return car.wreck.hit(blow,global_transform) if car.wreck else {}

func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	if not car: return
	var t := state.transform
	var up := t.basis.y
	var query := PhysicsRayQueryParameters3D.new()
	query.exclude = [get_rid()]
	query.collision_mask = road_mask
	grounded = 0
	for key in wheels:
		var wheel: Dictionary = wheels[key]
		var mount: Vector3 = wheel.at
		if car.wreck: mount += car.wreck.wheel(key)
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
		var fwd := (-t.basis.z).rotated(up,steering if mount.z<0. else 0.).slide(n).normalized()
		var side := fwd.cross(n)
		var grip := load * friction * (.54 if flat else 1.)
		var along := v.dot(fwd)
		var braking := clampf(along*mass*.25/state.step,-load,load)
		var drag := (.16 if flat else .017) + brake
		var tyre := side*(-v.dot(side)*mass*3.5) + fwd*(drive_force*.25 - braking*drag)
		state.apply_force(n * load + tyre.limit_length(grip),arm)
	_cool -= state.step
	var best := 0.
	var work := 0.
	var point := Vector3.ZERO
	var direction := Vector3.ZERO
	for i in state.get_contact_count():
		var p := state.get_contact_local_position(i)
		var normal := state.get_contact_local_normal(i)
		var approach := _before + _spin.cross(p-t*center_of_mass) - state.get_contact_collider_velocity_at_position(i)
		var speed := -normal.dot(approach)
		if speed <= 3.: continue
		# Use both bodies' effective masses at this point. A brick should
		# not crush the shell like an anchored wall with the same approach.
		var lever := (p - t * center_of_mass).cross(normal)
		var inverse := 1. / mass + lever.dot(state.inverse_inertia_tensor * lever)
		var other := state.get_contact_collider_object(i) as RigidBody3D
		if other and not other.freeze:
			var arm := (p - other.to_global(other.center_of_mass)).cross(normal)
			inverse += 1. / other.mass + arm.dot(other.get_inverse_inertia_tensor() * arm)
		var energy := .5 * speed * speed / inverse
		if energy > work:
			work = energy
			best = speed
			point = p
			direction = normal
	if direction!=Vector3.ZERO and _cool<=0.:
		_cool = .18
		var local_push := t.basis.inverse() * direction
		# The crush grid has a roof but no underside. Landing on the
		# suspension still sounds a hit without folding the roof inward.
		if car.wreck and local_push.y <= maxf(absf(local_push.x), absf(local_push.z)):
			car.wreck.press(t.affine_inverse()*point,local_push,work,{"wide":.65})
		collision.emit(point,best,work)
	_before = state.linear_velocity
	_spin = state.angular_velocity

func _physics_process(dt:float) -> void:
	if not car: return
	car.global_transform = global_transform
	if breakable_mask and _cool<=0.: _bumper(dt)
	car.speed = -global_basis.z.dot(linear_velocity)
	car.wheel_angle = steering
	# Jolt already supplies pitch and roll. Only add the wheel compression.
	car._place(dt)
	for key in wheels:
		for part in [key, key.replace("wheel","hub")]:
			for mesh in car.body.parts.get(part,[]):
				mesh.position.y += wheels[key].travel


# Ask masonry to split before Jolt meets the frozen wall. Its pieces still
# collide with this shell and transfer momentum through the rigid-body solver.
func _bumper(dt: float) -> void:
	var speed := -linear_velocity.dot(global_basis.z)
	if speed<2.: return
	var span: float = car.sheet.size[1]*.5
	for offset in [0., -.8, .8]:
		var front := global_transform*Vector3(span*offset,.6,-Car.ends(car.sheet).x+.1)
		var query := PhysicsRayQueryParameters3D.create(front,front+linear_velocity*(dt*2.1)-global_basis.z*.1,breakable_mask,[get_rid()])
		var hit := get_world_3d().direct_space_state.intersect_ray(query)
		if not hit or not hit.collider.has_meta("breakable") or not hit.collider.freeze: continue
		var closing: float = -hit.normal.dot(linear_velocity)
		if closing<=2.: continue
		var energy := .5*mass*closing*closing
		var blow := Blow.of(hit.position,linear_velocity,energy,mass*closing,"car",{"wide":span,"on":hit.collider,"normal":hit.normal})
		var response := Blow.land(blow)
		if not response.get("broke",false): return
		_cool = .18
		var moving: float = response.get("mass",0.)
		var work := energy*.5*moving/(mass+moving)
		if car.wreck: car.wreck.press(to_local(hit.position),global_basis.inverse()*hit.normal,work,{"wide":span})
		collision.emit(hit.position,closing,work)
		return
