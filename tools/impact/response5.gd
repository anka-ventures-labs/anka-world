extends RefCounted
## One per run. Use the existing Seated driver, "assets/people/rocketbox/m08".
## Call attach after take(), tick before update_world(). A restraint pose,
## no forces on the vehicle and no prediction of injury.
const Body := preload("res://addons/anka_world/reacting/body.gd")
const HIP := Vector3(0.,-.535,-.045)
const NECK := Vector3(0.,-.17,.09) # people/seated.gd
const DELAY := .22 # seconds, estimate after reacting/README.md
var torso := Vector2.ZERO
var head := Vector2.ZERO
var peak := 0.
var avoided := 0
var _body_speed := Vector2.ZERO
var _head_speed := Vector2.ZERO
var _previous := Vector3.ZERO
var _pending := {}
var _pose: Skeleton3D
var _shirt: ShaderMaterial
var _eyes := Vector3.ZERO

# Skin the baked driving pose once. The image atlas's last 16 rows
# carry the steering wheel. The baked green channel is the neck mask.
# Blend the elbows out toward the wrists so both hands hold the rim.
static func _weight(source: Mesh) -> ArrayMesh:
	if source.has_meta(&"_belted"): return source.get_meta(&"_belted")
	var arrays := source.surface_get_arrays(0)
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for i in arrays[Mesh.ARRAY_VERTEX].size():
		var v:Vector3=arrays[Mesh.ARRAY_VERTEX][i]
		var neck:float=arrays[Mesh.ARRAY_COLOR][i].g
		var back:=smoothstep(-.57,-.31,v.y)*smoothstep(-.39,-.13,v.z)
		if arrays[Mesh.ARRAY_TEX_UV][i].y>.97: back=0.
		bones.append_array(PackedInt32Array([0,1,2,0]))
		weights.append_array(PackedFloat32Array([(1.-back)*(1.-neck),back*(1.-neck),neck,0.]))
	arrays[Mesh.ARRAY_BONES]=bones
	arrays[Mesh.ARRAY_WEIGHTS]=weights
	var rigged:=ArrayMesh.new()
	rigged.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	source.set_meta(&"_belted",rigged)
	return rigged

# Estimated centre line fitted to the m08 seated mesh in eye coordinates,
# sampled from the left shoulder across to the right hip. 47 mm webbing.
static func _sash() -> MeshInstance3D:
	var points:=[Vector3(-.26,-.065,.14),Vector3(-.161,-.14,.084),
		Vector3(-.118,-.18,-.01),Vector3(-.066,-.236,-.078),
		Vector3(-.018,-.295,-.126),Vector3(.053,-.373,-.157),
		Vector3(.095,-.426,-.16),Vector3(.177,-.527,-.124),Vector3(.205,-.56,-.045)]
	var surface:=SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in points.size():
		var back:=smoothstep(-.57,-.31,points[i].y) if i>0 else 0.
		for k in [-1.,1.]:
			surface.set_bones(PackedInt32Array([0,1,0,0]))
			surface.set_weights(PackedFloat32Array([1.-back,back,0.,0.]))
			surface.add_vertex(points[i]+Vector3(.018,.015,0.)*k)
		if i==0: continue
		for j in [-2,-1,0,0,-1,1]: surface.add_index(i*2+j)
	surface.generate_normals()
	var mesh:=MeshInstance3D.new()
	mesh.mesh=surface.commit()
	var material:=StandardMaterial3D.new()
	material.albedo_color=Color("292d32")
	material.cull_mode=BaseMaterial3D.CULL_DISABLED
	material.roughness=.85
	mesh.material_override=material
	mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mesh

func attach(shell) -> void:
	var driver:MeshInstance3D=shell.car.driver
	if not driver or is_instance_valid(_pose): return
	_eyes=driver.position
	_previous=_velocity(shell)
	_pose=Skeleton3D.new()
	driver.add_child(_pose)
	var skin:=Skin.new()
	for bone in ["Seat","Chest","Neck"]:
		skin.add_bind(_pose.add_bone(bone),Transform3D.IDENTITY)
	driver.mesh=_weight(driver.mesh)
	# The original look() turns the head about this shader's neck pivot.
	# Give this driver its own pivot as the torso moves.
	_shirt=driver.material_override.duplicate()
	driver.material_override=_shirt
	var belt:=_sash()
	driver.add_child(belt)
	for part in [driver,belt]:
		part.skin=skin
		part.skeleton=part.get_path_to(_pose)

func _velocity(shell) -> Vector3:
	var lever:Vector3=shell.global_basis*(_eyes+HIP-shell.center_of_mass)
	return shell.linear_velocity+shell.angular_velocity.cross(lever)

static func _tilt(angle:Vector2,at:Vector3) -> Transform3D:
	var turn:=Basis(Vector3.BACK,angle.y)*Basis(Vector3.RIGHT,-angle.x)
	return Transform3D(turn,at-turn*at)

func _occupant(shell,dt:float) -> void:
	var velocity:=_velocity(shell)
	var delta:Vector3=shell.global_basis.inverse()*(velocity-_previous)
	_previous=velocity
	# Delta-v drives two damped hinges in series. Gains, limits and
	# spring rates are estimates. The seat back limits negative pitch.
	var kick:=Vector2(delta.z,delta.x).limit_length(20.)
	_body_speed+=kick*.72
	_head_speed+=kick*.89
	_body_speed-=dt*(torso*298.+_body_speed*18.)
	_head_speed-=dt*(head*181.+_head_speed*13.)
	var free:=torso+_body_speed*dt
	var next:=head+_head_speed*dt
	torso=free.clamp(Vector2(-.055,-.19),Vector2(.265,.19))
	head=next.clamp(Vector2(-.14,-.24),Vector2(.34,.24))
	for axis in 2:
		if torso[axis]!=free[axis]: _body_speed[axis]*=-.1
		if head[axis]!=next[axis]: _head_speed[axis]*=-.18
	peak=maxf(peak,head.length())
	var chest:=_tilt(torso,HIP)
	_pose.set_bone_pose(1,chest)
	_pose.set_bone_pose(2,chest*_tilt(head,NECK))
	_shirt.set_shader_parameter("neck",chest*NECK)

func tick(run,dt:float) -> void:
	if dt<=0.: return
	if is_instance_valid(_pose): _occupant(run.player,dt)
	for walker in run.crowd:
		if walker.state!=Body.STANDS or run.alerted.has(walker):
			_pending.erase(walker)
			continue
		var origin:Vector3=walker.who.position
		var minimum:=1.2
		var flee:=Vector3.ZERO
		var clearance:=0.
		for car in run.cars:
			var velocity:Vector3=car.linear_velocity.slide(Vector3.UP)
			var speed:=velocity.length()
			if speed<5. or absf(car.position.y-origin.y)>2.: continue
			var offset:Vector3=(origin-car.position).slide(Vector3.UP)
			var heading:=velocity/speed
			var ahead:=heading.dot(offset)
			var time:=(ahead-2.2)/speed
			if ahead<0. or time>minimum: continue
			var side:=heading.cross(Vector3.UP)
			var gap:=side.dot(offset)
			if absf(gap)>1.45+minf(2.55,speed*.1): continue
			minimum=time
			clearance=absf(gap)
			flee=side*(-1. if gap<0. else 1.)
		if flee.is_zero_approx():
			_pending.erase(walker)
			continue
		if not _pending.has(walker):
			_pending[walker]=0.
			walker.pain("Hips",.30)
			run.record("startle",origin)
		_pending[walker]+=dt
		if _pending[walker]<DELAY: continue
		_pending.erase(walker)
		avoided+=1
		run.alerted[walker]=origin+flee*4.5
		if minimum<.35 and clearance<1.45:
			walker.fall((flee+Vector3.UP*.11)*99.,"Hips")
			run.record("dive",origin)
		else:
			run.record("evade",origin)
