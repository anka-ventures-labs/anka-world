extends Node3D
## Heat transfer for a single street. Call register(node,kind) on props or
## chassis, ignite(world_at,radius) on a flash, tick(dt) from the physics loop.
## Heat, timings and distances are gameplay estimates. Static props leave
## a spill at the mount when they break.
## The drum and vehicle source move with their bodies.
const Burn := preload("burn.gd")
const EMBERS := preload("loft.gdshader")
const SOOT := preload("scorch.gdshader")
const PERIOD := .1
const MAX_FIRES := 5
const MAX_MARKS := 20
const MAX_SITES := 36
const REACH := 3.4
const SHIELD := 8
const IGNITION := {"bin":.43,"fence":.52,"vehicle":1.20,"drum":.92}
const POINT := {"bin":Vector3(0,.37,0),"fence":Vector3(0,.29,0),
	"vehicle":Vector3(0,.78,-1.56),"drum":Vector3.ZERO}
signal kindled(at:Vector3)
signal detonation(at:Vector3)

class Site:
	var node: Node3D
	var kind: String
	var heat := 0.
	var used := false
	var age := 0.
	var plume: Burn
	var sparks: ShaderMaterial
	func point() -> Vector3:
		return node.to_global(POINT[kind])

var _sites: Array[Site] = []
var _fires: Array[Site] = []
var _marks: Array[MeshInstance3D] = []
var _left := 0.
var _warm := false
var _breeze := Vector3(.61,0.,-.17)
var _specks := MultiMesh.new()

func _ready() -> void:
	Burn.prepare()
	_specks.transform_format=MultiMesh.TRANSFORM_3D
	_specks.mesh=QuadMesh.new()
	_specks.instance_count=32
	for i in _specks.instance_count:
		_specks.set_instance_transform(i,Transform3D.IDENTITY)
	_specks.custom_aabb=AABB(Vector3(-2.,0.,-2.),Vector3(7.,7.,5.))

func register(node:Node3D,kind:String) -> void:
	if not is_instance_valid(node) or not IGNITION.has(kind): return
	for site in _sites:
		if site.node==node: return
	if _sites.size()>=MAX_SITES:
		push_warning("Heat site budget reached")
		return
	var site:=Site.new()
	site.node=node
	site.kind=kind
	_sites.append(site)

## A point on the forward axis takes full pressure. A rear point takes a
## quarter before shielding. Three short rays let narrow posts cast partial
## shadows. Relative reach and distance falloff remain with the caller.
func exposure(from:Vector3,to:Vector3,way:Vector3=Vector3.ZERO) -> float:
	var normal:=from.direction_to(to)
	if normal.is_zero_approx(): return 1.
	var side:=normal.cross(Vector3.RIGHT if absf(normal.y)>.96 else Vector3.UP).normalized()
	var space:=get_world_3d().direct_space_state
	var ray:=PhysicsRayQueryParameters3D.create(from,to,SHIELD)
	ray.hit_from_inside=true
	var open:=0.
	for dx in [-.24,0.,.24]:
		ray.to=to+side*dx
		if space.intersect_ray(ray).is_empty(): open+=1./3.
	if way.is_zero_approx(): return open
	return open*(.25+.75*pow(clampf(.5+.5*normal.dot(way.normalized()),0.,1.),1.5))

func ignite(at:Vector3,radius:float,way:Vector3=Vector3.ZERO) -> void:
	if radius<=0.: return
	_scorch(at,minf(radius,3.1))
	for site in _sites:
		if site.used or not is_instance_valid(site.node) or site.node.is_queued_for_deletion(): continue
		var p:=site.point()
		var d:=p.distance_to(at)
		if d>=radius: continue
		var received:=(1.-smoothstep(.4,1.,d/radius))*exposure(at,p,way)
		# A drum needs sustained heat. The pressure impulse itself is
		# handled independently by the caller and the drum's contact code.
		if site.kind=="drum": received*=.36
		site.heat+=received
		if site.heat>0.: _warm=true
		if site.kind!="drum" and site.heat>=IGNITION[site.kind]: _start(site)

func _start(site:Site) -> void:
	site.used=true
	var p:=site.point()
	if site.kind=="drum":
		if site.node.is_queued_for_deletion(): return
		site.node.hide()
		site.node.queue_free()
		_scorch(p,2.65)
		detonation.emit(p)
		return
	if site.kind!="vehicle": p.y=site.node.global_position.y+.012
	_scorch(p,1.9)
	_fires.append(site)
	if _fires.size()<=MAX_FIRES:
		var plume:=Burn.new()
		site.plume=plume
		add_child(plume)
		plume.global_position=p
		plume.wind=_breeze
		plume._rng.seed=hash(p)
		var view:=MultiMeshInstance3D.new()
		view.multimesh=_specks
		view.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		site.sparks=ShaderMaterial.new()
		site.sparks.shader=EMBERS
		site.sparks.set_shader_parameter("phase",fposmod(p.x+p.z,7.))
		view.material_override=site.sparks
		plume.add_child(view)
	kindled.emit(p)

func _scorch(p:Vector3,diameter:float) -> void:
	var space:=get_world_3d().direct_space_state
	var hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(
		p+Vector3.UP*.35,p-Vector3.UP*3.,1|8))
	if hit.is_empty() or hit.normal.y<.92: return
	var pos:Vector3=hit.position+Vector3.UP*.008
	for mark in _marks:
		if mark.global_position.distance_squared_to(pos)<.1: return
	if _marks.size()>=MAX_MARKS: _marks.pop_front().queue_free()
	var scorch:=MeshInstance3D.new()
	scorch.mesh=PlaneMesh.new()
	scorch.mesh.size=Vector2(diameter,diameter*.87)
	var mat:=ShaderMaterial.new()
	mat.shader=SOOT
	scorch.material_override=mat
	scorch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(scorch)
	scorch.global_position=pos
	scorch.rotation.y=p.x+p.z
	_marks.append(scorch)

func _spread() -> void:
	_warm=false
	var lit: Array[Site] = []
	for site in _sites:
		if site.used or not is_instance_valid(site.node) or site.node.is_queued_for_deletion(): continue
		var p:=site.point()
		var gain:=0.
		for other in _fires:
			if not is_instance_valid(other.node): continue
			var source:=other.point()
			var d2:=p.distance_squared_to(source)
			if d2>REACH*REACH: continue
			# Scale radiant heating with the same warm-up and cool-down
			# as Burn. Heat dissipates once the vehicle leaves the fire.
			var power:=(.15+.85*smoothstep(0.,1.7,other.age))*(1.-smoothstep(8.5,Burn.LAST_FLAME,other.age))
			gain+=power*exposure(source,p)*minf(1.3,2.55/(.35+d2))
		site.heat=maxf(0.,site.heat+(gain-.052)*PERIOD)
		if site.heat>0.: _warm=true
		if gain>0. and site.heat>=IGNITION[site.kind]: lit.append(site)
	# Keep one pass independent of registration order. A secondary
	# detonation may call ignite() on this manager from its signal.
	for site in lit:
		if not site.used and is_instance_valid(site.node): _start(site)

func tick(dt:float) -> void:
	if dt<=0.: return
	for i in range(_fires.size()-1,-1,-1):
		var site:=_fires[i]
		site.age+=dt
		var plume:=site.plume
		if plume:
			if site.kind=="vehicle" and is_instance_valid(site.node):
				# Released smoke keeps drifting when the wreck moves.
				var origin:=site.point()
				var by:=plume.global_position-origin
				if by.length_squared()>.00000001:
					for cloud in plume._puffs: cloud.start+=by
				plume.global_position=origin
			site.sparks.set_shader_parameter("seconds",site.age)
			plume.tick(dt)
			if not plume.finished: continue
			plume.queue_free()
			site.plume=null
		elif site.age<Burn.LAST_FLAME: continue
		_fires.remove_at(i)
	if _fires.is_empty() and not _warm: return
	_left+=dt
	while _left>=PERIOD:
		_left-=PERIOD
		_spread()
