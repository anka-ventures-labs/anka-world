extends "block_run.gd"
## Shared trial layout. Set generation5 before entering the scene tree.
const Heat := preload("heat.gd")
const Site := preload("trial_set.gd")
const VOLVO := "res://assets/cars/volvo_s90"
const ROVER := "res://assets/cars/defender_110"
const TYPES := ["parking","pillar","crossing","shop","fuel","queue"]
const SECONDS := [4.4,4.8,5.6,5.5,8.6,6.3]
const RED := "b6311b"
var mode: String
var reactions:=preload("response5.gd").new()
var heat := Heat.new()
var residue := preload("residue.gd").new()
var debris := preload("debris_budget.gd").new()
var impacted := {}
var shake := 0.
var alerted := {}
var evasive := {}
var detail := true
var secondary := false
var second
var peak := 0.
var swerving := false

func _ready() -> void:
	var set_piece:=Site.new()
	set_piece.layout=mode
	street=set_piece
	add_child(street)
	add_child(sounds)
	add_child(heat)
	add_child(residue)
	heat.kindled.connect(func(p): record("fire",p))
	heat.detonation.connect(ignite_secondary)
	FX.prepare()
	if mode in ["shop","fuel","crossing"]:
		shop=Shop.new()
		shop.progressive=generation5
		add_child(shop)
		shop.fracture.connect(fracture)
		shop.fell.connect(func(p): record("collapse",p))
		for s in [-1.,1.]:
			prop("bin",Vector3(s*3.74,0.,1.05))
			prop("fence",Vector3(s*5.55,0.,2.54))
			prop("sign",Vector3(s*5.48,.1,10.54))
			prop("lamp",Vector3(s*5.7,.1,24.),PI if s<0. else 0.)
		for obj in fixtures: heat.register(obj,obj.kind)
	if mode!="fuel": drum.free()
	match mode:
		"parking":
			player=vehicle(RED,Vector3(.0,0,15.2),0.,30./3.6)
			vehicle("59839e",Vector3(1.68,0,0),-.14,0.).brake=1.
			vehicle("c2b698",Vector3(-5.48,0,-2.6),-PI/2.,0.).brake=1.
			vehicle("2d4b56",Vector3(-5.48,0,2.6),-PI/2.,0.).brake=1.
		"pillar":
			player=vehicle(RED,Vector3(0,0,35.6),0.,100./3.6)
		"crossing":
			player=vehicle(RED,Vector3(0.,0,34.5),0.,80./3.6)
			traffic=vehicle("286185",Vector3(-16.48,0.,5.54),-PI*.5,13.)
			vehicle("ded9c8",Vector3(4.06,0.,17.),0.,0.).brake=1.
			person("f01",Vector3(5.8,.13,11.8))
			person("m01",Vector3(-4.36,.02,1.78))
		"shop":
			player=vehicle(RED,Vector3(-1.22,0.,34.),0.,25.)
			person("m01",Vector3(-4.88,.02,1.6))
			person("f01",Vector3(4.1,.02,1.88))
			traffic=vehicle("33526b",Vector3(-22,0.,6.),-PI*.5,10.)
		"fuel":
			player=vehicle("41596d",Vector3(-1.8,0.,28.),0.,18.5)
			drum.position=Vector3(-1.8,.575,1.25)
			add_child(drum)
			drum.ruptured.connect(detonate)
			second=preload("drum.gd").new()
			second.position=Vector3(-5.7,.575,1.18)
			second.freeze=true
			add_child(second)
			heat.register(second,"drum")
			person("f01",Vector3(4.53,.02,1.73))
			person("m01",Vector3(-8.65,.02,2.2))
		"queue":
			player=vehicle(RED,Vector3(.41,0.,43.0),0.,32.)
			vehicle("33546a",Vector3(.05,0,27.3),0.,21.,VOLVO,2040.)
			vehicle("e4cf96",Vector3(-.19,0,17.),0.,12.)
			vehicle("465755",Vector3(.16,0,8.),0.,6.,ROVER,2350.)
			vehicle("dae5eb",Vector3(-.36,0.,0.),0.,0.).brake=1.
	for shell in cars:
		heat.register(shell,"vehicle")
	if generation5: reactions.attach(player)

func detonate(at:Vector3) -> void:
	if spent: return
	spent=true
	drum.queue_free()
	burst(at,Vector3(-.20,0.,-1.),8.6e6)
	heat.ignite(at,3.5,Vector3(-.2,0.,-1.))

func ignite_secondary(at:Vector3) -> void:
	secondary=true
	record("secondary",at)
	burst(at,Vector3(.8,.1,-.56),3.4e6)
	heat.ignite(at,2.9)

func burst(at:Vector3,way:Vector3,energy:float) -> void:
	record("blast",at)
	shake=.26
	sounds.blast(at)
	alert(at)
	var fx:=FX.new()
	add_child(fx)
	fx.go(at,(Vector3.UP+.5*way).normalized(),316+events.size())
	effects.append(fx)
	var strength:=energy/8.6e6
	shop.blast(at,10.,energy,func(point): return heat.exposure(at,point,way))
	for obj in fixtures: obj.blast(at,10.,energy*heat.exposure(at,obj.global_position+Vector3.UP*.7,way))
	for shell in cars:
		var gap:=shell.to_global(shell.center_of_mass)-at
		if gap.length()>10.: continue
		var factor:=strength*clampf(6./maxf(1.,gap.length_squared()),0.,1.)*heat.exposure(at,at+gap,way)
		if factor<.01: continue
		var point:=at+gap-gap.normalized()*1.86
		shell.struck(Chassis.Blow.of(point,gap.normalized()+Vector3.UP*.35,2200.*factor,
			225.*factor,"blast",{"vehicle_push":30500.*factor,"share":factor}))
	for body in crowd:
		var point:=body.who.position+Vector3.UP
		var reach:=heat.exposure(at,point,way)*strength*40./maxf(2.,point.distance_squared_to(at))
		if reach>.65:
			body.fall(at.direction_to(point)*minf(156.,125.*reach))
			record("fall",point)
		elif reach>.16: body.hit(point,at.direction_to(point),reach*86.)

func alert(at:Vector3) -> void:
	if traffic and traffic.position.distance_to(at)<22.: emergency=true
	if not alarm:
		for walker in crowd:
			if walker.who.position.distance_to(at)<13.:
				alarm=true
				walker.pain("Hips",.45)
				record("flinch",walker.who.position)
	for walker in crowd:
		if alerted.has(walker) or walker.who.position.distance_to(at)>15.: continue
		var side:=signf(walker.who.position.x-at.x)
		var cover:=Vector3(side*9.5,0.,1.25) if walker.who.position.z<5. else Vector3(side*7.,0.,18.)
		alerted[walker]=cover
		var gap:=walker.who.position.distance_to(at)
		if walker.state==Body.STANDS and gap<5.4:
			walker.fall((Vector3.RIGHT*side+Vector3.UP*.12)*98.,"Hips")
			record("dive",walker.who.position)

func escape_velocity(walker:Body) -> Vector3:
	if not alerted.has(walker): return Vector3.ZERO
	var away:Vector3=alerted[walker]-walker.who.position
	away.y=0.
	return away.normalized()*3.85 if away.length()>.35 else Vector3.ZERO

func crash(at:Vector3,speed:float,energy:float,shell:Chassis) -> void:
	if energy<500.: return
	impacted[shell]=clock
	peak=maxf(peak,energy)
	shake=maxf(shake,clampf(sqrt(energy/150000.)*.154,.018,.182))
	super.crash(at,speed,energy,shell)

func impact_fx(at:Vector3,v:Vector3,strength:float) -> void:
	if effects.size()>=(5 if detail else 2): return
	var camera:=get_viewport().get_camera_3d()
	if camera and camera.position.distance_to(at)>44.: return
	super.impact_fx(at,v,strength if detail else strength*.48)

func respond(dt:float) -> void:
	for i in range(1,cars.size()):
		var car:=cars[i]
		if car.linear_velocity.length()<1. or (mode!="queue" and car!=traffic): continue
		var hazard:=false
		var side:=1.
		if mode=="queue" and i<cars.size()-1:
			var gap:Vector3=car.to_local(cars[i+1].position)
			var closing:=car.linear_velocity.dot(-car.global_basis.z)-cars[i+1].linear_velocity.dot(-car.global_basis.z)
			if gap.z<0. and absf(gap.x)<2.55 and closing>2. and (-gap.z-4.7)/closing<.7:
				hazard=true
				side=-1. if gap.x<0. else 1.
		elif car==traffic and emergency: hazard=true
		if hazard and not evasive.has(car):
			evasive[car]=[clock,side]
		if not evasive.has(car): continue
		var since:=clock-float(evasive[car][0])
		if since<.41: continue
		if not car.has_meta("saw_hazard"):
			car.set_meta("saw_hazard",true)
			swerving=true
			record("brake",car.position,.67)
			record("swerve",car.position)
		car.brake=.96
		var steer:=float(evasive[car][1])*(.14 if since<.78 else -.065 if since<1.06 else 0.)
		car.steering=move_toward(car.steering,steer,.85*dt)

func step(dt:float,camera:Camera3D) -> void:
	clock+=dt
	if driving:
		if impacted.has(player) or clock>3.2: player.brake=.91
	else: drive(dt)
	if traffic and traffic.position.x>18.: traffic.brake=1.
	respond(dt)
	if generation5: reactions.tick(self,dt)
	update_world(dt,camera)
	heat.tick(dt)
	residue.advance(self,dt,camera)
	if shop: debris.tick(dt,shop.panes,player.global_position,camera.global_position,detail)
	shake*=exp(-7.5*dt)
