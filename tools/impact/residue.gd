extends "res://addons/anka_world/weapons/eruption.gd"
## One world-space bank for tyre scrub, broken cooling loops and scraping trim.
## FreeChassis provides velocity, actual contact damage and panel position.
const TRACKS:=440
var marks:=MultiMesh.new()
# Small CPU copy of the ring. Saves must not depend on GPU readback.
var tracks:=[]
var used:=0
var due:=0.
var old:={}
var leaks:={}
var noises:={}
var step_number:=0

func _ready() -> void:
	_reset(Vector3.ZERO,false,949)
	marks.transform_format=MultiMesh.TRANSFORM_3D
	marks.use_colors=true
	marks.mesh=PlaneMesh.new()
	marks.mesh.size=Vector2.ONE
	marks.instance_count=TRACKS
	marks.visible_instance_count=0
	var mat:=ShaderMaterial.new()
	mat.shader=preload("stain.gdshader")
	var obj:=MultiMeshInstance3D.new()
	obj.multimesh=marks
	obj.material_override=mat
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(obj)

func mark(p:Vector3,span:Vector3,width:float,wet:bool) -> void:
	var slot:=used%TRACKS
	used+=1
	p.y=.013+.0002*(slot%19)
	var scale:=Vector3(width,1.,maxf(.03,span.length()+.035))
	var basis:=Basis(Vector3.UP,atan2(span.x,span.z)).scaled_local(scale)
	set_mark(slot,[Transform3D(basis,p),Color(float(wet),_rng.randf(),0.,1.)])
	marks.visible_instance_count=mini(TRACKS,used)

func set_mark(slot:int,row:Array) -> void:
	if slot==tracks.size(): tracks.append(row)
	else: tracks[slot]=row
	marks.set_instance_transform(slot,row[0])
	marks.set_instance_color(slot,row[1])

func report(run,id:String,p:Vector3,level:float) -> void:
	if noises.get(id,-10.)>clock: return
	noises[id]=clock+(.65 if id in ["skid","scrape"] else 1.3)
	run.record(id,p,level)
	var cue:String={"skid":"slide","scrape":"scrape","short":"contact","tyre":"buckle","leak":"slide","smoke":"slide"}[id]
	run.sounds.sound(cue,p,level*(.095 if id in ["smoke","leak"] else .62),1.72 if id=="short" else .88)

func arc(p:Vector3,drift:Vector3,amount:int) -> void:
	for i in mini(amount,90-_chips.size()):
		var fling:=_radial()*_rng.randf_range(1.,5.)+Vector3.UP*_rng.randf_range(.3,4.)
		_emit(SPARK,p,drift+fling,_rng.randf_range(.018,.036))

func advance(run,dt:float,camera:Camera3D) -> void:
	step_number+=1
	clock+=dt
	var budget:=52 if run.detail else 23
	for car in run.cars:
		var p:Vector3=car.position
		var v:Vector3=car.linear_velocity
		var speed:=v.length()
		var near:=p.distance_squared_to(camera.position)<(1120. if run.detail else 435.)
		var wreck=car.car.wreck
		if not leaks.has(car) and wreck.depth[0]>.255:
			leaks[car]=clock
			report(run,"smoke",p,.51)
			report(run,"leak",p,.38)
		if near and leaks.has(car):
			var age:float=clock-leaks[car]
			var offset:=Vector3(.34 if wreck.flat.has("wheel-fr") else -.33,.83,-1.89+minf(.76,wreck.depth[0]))
			var source:Vector3=car.to_global(offset)
			if age<8. and step_number%5==0 and _puffs.size()<budget:
				_cloud(DUST,source,Vector3(.15,_rng.randf_range(2.4,4.2),.38)+v*.14,
					_rng.randf_range(.68,1.33),clock,_rng.randf_range(1.1,2.4),.013,.48*(1.-smoothstep(5.,8.,age)))
			if age<2.5 and step_number%11==0 and _rng.randf()<.46:
				arc(source+Vector3.UP*.09,v*.16,9)
				report(run,"short",source,.34)
			if age<5.5 and step_number%4==0:
				var size:=.08 if speed>1. else minf(.79,.19+age*.17)
				if speed>1. or step_number%20==0:
					mark(source+_radial()*.036,Vector3(.01,0,size),size*1.29,true)
		if not near or speed<1.05: continue
		if car.dragging and step_number%3==0:
			arc(car.scrape_at,v*.26,6)
			report(run,"scrape",car.scrape_at,clampf(speed*.09,.16,.95))
		if not car.grounded: continue
		var slip:float=absf(v.dot(car.global_basis.x))
		for key in car.wheels:
			if car.mechanics and car.mechanics.loose.has(key): continue
			var wheel:Dictionary=car.wheels[key]
			if wheel.travel<-.11: continue
			var q:Vector3=car.to_global(wheel.at+wreck.wheel(key))
			q.y=.01
			var tag:String=str(car.get_instance_id())+key
			var prev:Vector3=old.get(tag,q)
			old[tag]=q
			var delta:=q-prev
			if delta.length_squared()>1. or delta.length_squared()<.0006: continue
			var flat:bool=wreck.flat.has(key)
			if flat and step_number%6==0:
				report(run,"tyre",q,.68)
				if wheel.failed: arc(q,v*.21,5)
			if slip<1.7 and not flat and (car.brake<.82 or speed<4.): continue
			mark((prev+q)*.5,delta,.218,false)
			report(run,"skid",q,clampf(speed*.085,.1,.74))
			if step_number%6==0 and _puffs.size()<budget:
				_cloud(DUST,q,v*.29+Vector3.UP*2.,.69,clock,.92,0.,.32)
	if _puffs or _batch.visible_instance_count: _draw_smoke(camera.global_position)
	if _chips or _fragments.get_surface_count(): _draw_chips(dt,camera.global_position,camera.global_basis.x)
