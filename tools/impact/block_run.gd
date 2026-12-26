extends Node3D
## The whole experiment, shared by free drive, recording and headless tests.
const Chassis := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const Body := preload("res://addons/anka_world/reacting/body.gd")
const Prop := preload("res://addons/anka_world/roadside/furniture.gd")
const FX := preload("res://addons/anka_world/weapons/eruption.gd")
const MODEL := "res://assets/cars/model_y"
const PEOPLE := "res://assets/walkers/rocketbox/"
const Street := preload("block_set.gd")
const Shop := preload("store.gd")
var generation5 := false
var street: Street
var shop: Shop
var drum := preload("drum.gd").new()
var sounds := preload("res://addons/anka_world/audio/impact_kit/impacts.gd").new()
var player: Chassis
var traffic: Chassis
var cars: Array[Chassis] = []
var fixtures: Array[Prop] = []
var crowd: Array[Body] = []
var shadows := []
var events := []
var effects := []
var emergency := false
var alarm := false
var spent := false
var ignition := Vector3.ZERO
var blast_time := -1.
var blast_ranges := []
var clock := 0.
var last_crash := -1.
var start := Vector3(0,0,54.)
var launch := 25.
var driving := true
var stop_early := false
var saved := {}

func _ready() -> void:
	street=Street.new()
	shop=Shop.new()
	shop.progressive=generation5
	add_child(street)
	add_child(shop)
	add_child(sounds)
	FX.prepare()
	prop("lamp", Vector3(-.85,0.,9.55))
	for side in [-1.,1.]:
		prop("bin",Vector3(side*3.74,0.,1.05))
		prop("fence",Vector3(side*5.55,0.,2.54))
		prop("sign",Vector3(side*5.48,.1,10.54))
		prop("lamp",Vector3(side*5.7,.1,24.),PI if side<0. else 0.)
		prop("bin",Vector3(side*5.87,.1,36.))
		prop("lamp",Vector3(side*5.7,.1,50.),PI if side<0. else 0.)
	drum.position=Vector3(0,.575,-2.86)
	if saved:
		spent=saved.spent
		emergency=saved.emergency
		alarm=saved.alarm
		shop.restore(saved.shop)
		for i in fixtures.size(): fixtures[i].restore(saved.fixtures[i])
		if not spent: drum.transform=saved.drum
	if spent: drum.free()
	else:
		add_child(drum)
		drum.ruptured.connect(detonate)
	shop.fracture.connect(fracture)
	shop.fell.connect(func(at): record("collapse",at))
	player=vehicle("c9270f",start,0.,launch)
	vehicle("607e93",Vector3(1.99,0,30.),0.,0.).brake=1.
	traffic=vehicle("e6e1cb",Vector3(-21,0,5.98),-PI*.5,8.)
	person("f01",Vector3(-4.85,.02,1.65))
	person("m01",Vector3(4.41,.02,1.68))

func prop(kind:String,at:Vector3,yaw:=0.) -> void:
	var obj:=Prop.new(kind)
	obj.position=at
	obj.rotation.y=yaw
	add_child(obj)
	fixtures.append(obj)
	obj.fracture.connect(fracture.bind(kind))

func vehicle(tint:String,p:Vector3,yaw:float,speed:float,model:=MODEL,kg:=1980.) -> Chassis:
	var car:=Chassis.Car.new()
	add_child(car)
	var options:={"pigment":tint,"throws":false}
	if generation5 and cars.is_empty() and model==MODEL: options.driver="res://assets/people/rocketbox/m08"
	car.open(model,options)
	car.wear(Chassis.Car.Wreck.new(model))
	car.position=p
	car.rotation.y=yaw
	var shell:=Chassis.new()
	shell.adaptive=generation5
	shell.breakable_mask=4
	shell.collision_layer=2
	shell.collision_mask=31
	shell.latch_failure=model==MODEL
	add_child(shell)
	if saved:
		var row:Dictionary=saved.cars[cars.size()]
		car.transform=row.pose
		car.wreck.restore(row.wreck)
		shell.take(car,row.velocity,kg)
		shell.angular_velocity=row.spin
		shell.restore_panels(row.missing)
	else:
		shell.take(car,-car.global_basis.z*speed,kg)
	shell.collision.connect(crash.bind(shell))
	shell.panel_lost.connect(detach)
	cars.append(shell)
	shadows.append(street.shadow(car))
	return shell

func person(model:String,at:Vector3) -> void:
	var who:=CharacterBody3D.new()
	var shape:=CollisionShape3D.new()
	shape.shape=CapsuleShape3D.new()
	shape.shape.height=1.75
	shape.shape.radius=.24
	shape.position.y=.88
	who.collision_layer=32
	who.collision_mask=1|8|16
	who.add_child(shape)
	var state:=GLTFState.new()
	var file:=GLTFDocument.new()
	file.append_from_buffer(FileAccess.get_file_as_bytes(PEOPLE+model+".glb.bin"),"",state)
	who.add_child(file.generate_scene(state))
	who.position=saved.people[crowd.size()] if saved else at
	add_child(who)
	var sk:Skeleton3D=who.find_children("*","Skeleton3D",true,false)[0]
	var body:=Body.new(who,sk,load(PEOPLE+"clips.res"))
	who.add_child(body)
	body.bears=null
	crowd.append(body)
	body.stood_up.connect(func(): record("recovered",who.position))

func record(event:String,at:Vector3,level:=1.) -> void:
	events.append({"t":clock,"id":event,"x":at.x,"z":at.z,"level":level})
	print("%.3f  %s  "%[clock,event],at,"  %.2f"%level)

func fracture(at:Vector3,kind:String,energy:float,count:int,id:="") -> void:
	if count<1: return
	sounds.fracture(at,kind,energy,count)
	record(kind if id.is_empty() else id,at,clampf(sqrt(energy/8000.),.12,1.))
	if id=="lamp" or energy>12000.: alert(at)
	if kind=="brick" and energy>1650.:
		impact_fx.call_deferred(at,Vector3.BACK*3.,.68)
	# Light spilled material only when a nearby blast has also split the bin.
	if id=="bin" and clock-blast_time<.1 and at.distance_to(ignition)<6. and energy>450.:
		var burn:=preload("burn.gd").new()
		burn.position=Vector3(at.x,.08,at.z)
		add_child(burn)
		effects.append(burn)
		record("fire",burn.position)

func detach(key:String,panel:RigidBody3D) -> void:
	record(key,panel.global_position)
	sounds.sound("panel",panel.global_position,.57,1.24)

func crash(at:Vector3,speed:float,energy:float,shell:Chassis) -> void:
	if energy<600. or clock-last_crash<.075: return
	last_crash=clock
	record("impact",at,clampf(sqrt(energy/80000.),.12,1.))
	sounds.crash({"at":at,"closing":speed,"energy":energy,"normal":Vector3.UP,"way":Vector3.UP})
	if energy>2500.:
		alert(at)
		impact_fx.call_deferred(at,shell.linear_velocity,clampf(energy/85000.,.18,1.))

func impact_fx(at:Vector3,v:Vector3,strength:float) -> void:
	var fx:=FX.new()
	add_child(fx)
	fx.crash(at,v,strength)
	effects.append(fx)

func alert(at:Vector3) -> void:
	if not emergency and traffic and traffic.position.distance_to(at)<22.:
		emergency=true
		record("brake",traffic.position,traffic.linear_velocity.length())
	if alarm: return
	for body in crowd:
		if body.who.position.distance_to(at)<13.:
			alarm=true
			body.pain("Hips",.45)
			record("flinch",body.who.position)

func detonate(at:Vector3) -> void:
	if spent: return
	spent=true
	ignition=at
	blast_time=clock
	drum.queue_free()
	record("blast",at)
	var fx:=FX.new()
	add_child(fx)
	fx.go(at)
	effects.append(fx)
	# A pressure vent through an existing opening, with no second impulse.
	if shop.panes[0].shattered and absf(at.x)<2.35 and at.z<0.:
		var vent:=FX.new()
		vent.fireball={"size":3.9,"time":.64}
		add_child(vent)
		vent.go(Vector3(at.x,1.32,.25),Vector3(.04,.19,1.),3672)
		effects.append(vent)
	alert(at)
	sounds.blast(at)
	shop.blast(at,10.,12e6)
	for obj in fixtures: obj.blast(at,10.,12e6)
	for shell in cars:
		var gap:=shell.to_global(shell.center_of_mass)-at
		if gap.length()>10.: continue
		var strength:=clampf(5./maxf(1.,gap.length_squared()),0.,1.)
		var normal:=(gap.normalized()+Vector3.UP*.33).normalized()
		var point:=shell.to_global(shell.center_of_mass)-gap.normalized()*1.84
		shell.struck(Chassis.Blow.of(point,normal,2000.*strength,165.*strength,"blast",
			{"vehicle_push":21500.*strength,"share":strength}))
	blast_ranges=crowd.map(func(body): return at.distance_to(body.who.position+Vector3.UP))
	for body in crowd:
		var gap:=body.who.position+Vector3.UP-at
		if gap.length()<7.4:
			body.fall(gap.normalized()*105.)
			record("fall",body.who.position)

# Pedestrians have animated capsules rather than solid vehicle-sized
# colliders. Use the same bumper box as the Jolt shell. A walking-speed
# nudge carries the capsule, a hard contact hands off to the ragdoll.
func meet(shell:Chassis,person_body:Body) -> void:
	if shell.linear_velocity.length_squared()<.04: return
	if shell.position.distance_squared_to(person_body.who.position)>25.: return
	var hull:=shell.get_child(0) as CollisionShape3D
	var size:Vector3=hull.shape.size
	var point:=person_body.who.position+Vector3.UP*.78
	var local:=hull.to_local(point)
	var room:=AABB(-size*.5,size).grow(.22)
	if not room.has_point(local): return
	if shell.skin and shell.skin.active and not shell.skin.includes(shell.to_local(point),.22): return
	var forward:=shell.linear_velocity.slide(Vector3.UP)
	var way:=forward.normalized()
	if (point-hull.global_position).dot(way)<0.: return
	var speed:=forward.length()
	if person_body.state==Body.STANDS and speed>3.:
		var impulse:=way*person_body.mass()*minf(5.,speed*.76)
		person_body.fall(impulse)
		shell.apply_impulse(-impulse,point-shell.position)
		record("contact",point)
		alert(point)
	person_body.carried(way,speed,size,hull.global_transform)

func step(dt:float,camera:Camera3D) -> void:
	clock+=dt
	traffic.brake=1. if emergency or traffic.position.x>19. else 0.
	if driving:
		player.drive_force=0.
		player.brake=1. if spent or stop_early else 0.
	else:
		drive(dt)
	update_world(dt,camera)

func drive(dt:float) -> void:
	var power:=float(Input.is_physical_key_pressed(KEY_W))-float(Input.is_physical_key_pressed(KEY_S))*.56
	var turn:=float(Input.is_physical_key_pressed(KEY_A))-float(Input.is_physical_key_pressed(KEY_D))
	var speed:=player.linear_velocity.length()
	player.drive_force=power*13200. if speed<35. and not player.car.wreck.limits().dead else 0.
	player.steering=move_toward(player.steering,turn*clampf(4.7/(speed+2.),.13,.55),dt*1.6)
	player.brake=1. if Input.is_physical_key_pressed(KEY_SPACE) else 0.

func update_world(dt:float,camera:Camera3D) -> void:
	for body in crowd:
		for shell in cars: meet(shell,body)
		body.go(escape_velocity(body),dt)
	for car in cars:
		car.car.show_at(dt,camera,{"awake":car==player or car==traffic or car.linear_velocity.length()>1.,"slowing":car.brake>.1})
	for follow in shadows: follow.call()
	for i in range(effects.size()-1,-1,-1):
		var fx=effects[i]
		fx.tick(dt)
		if fx.finished:
			fx.queue_free()
			effects.remove_at(i)

func snapshot() -> Dictionary:
	var items:=[]
	for shell in cars:
		items.append({"pose":shell.global_transform,"velocity":shell.linear_velocity,"spin":shell.angular_velocity,
			"wreck":shell.car.wreck.state(),"missing":shell.panels()})
	return {"cars":items,"fixtures":fixtures.map(func(obj): return obj.state()),"shop":shop.state(),
		"drum":Transform3D.IDENTITY if spent else drum.transform,"spent":spent,"alarm":alarm,"emergency":emergency,
		"people":crowd.map(func(body): return body.who.position)}


func escape_velocity(body: Body) -> Vector3:
	var side:=signf(body.who.position.x)
	var run:=alarm and absf(body.who.position.x)<12.
	return Vector3(side*1.74,0,.08) if run else Vector3.ZERO
