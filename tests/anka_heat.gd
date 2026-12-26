extends SceneTree
const Heat := preload("res://tools/impact/heat.gd")
const Drum := preload("res://tools/impact/drum.gd")
var failed := false
var blasts := []
var fires := []
var seconds := 0.

func _initialize() -> void:
	run.call_deferred()

func check(ok:bool,issue:String) -> void:
	if not ok:
		push_error(issue)
		failed=true

func block(at:Vector3,size:Vector3,layer:int) -> void:
	var wall:=StaticBody3D.new()
	wall.position=at
	wall.collision_layer=layer
	var shape:=CollisionShape3D.new()
	shape.shape=BoxShape3D.new()
	shape.shape.size=size
	wall.add_child(shape)
	root.add_child(wall)

func fuel(heat:Heat,at:Vector3,kind:String) -> Node3D:
	var obj:Node3D=Drum.new() if kind=="drum" else Node3D.new()
	if obj is Drum: obj.freeze=true
	obj.position=at
	root.add_child(obj)
	heat.register(obj,kind)
	return obj

func run() -> void:
	block(Vector3(0.,-.1,0.),Vector3(95.,.2,95.),1)
	block(Vector3(11.2,1.,10.),Vector3(.26,2.,3.),8)
	var env:=Heat.new()
	root.add_child(env)
	env.kindled.connect(func(at): fires.append([seconds,at]))
	env.detonation.connect(func(at):
		blasts.append([seconds,at])
		env.ignite(at,1.45))
	var primary:=Vector3(-1.8,.575,1.25)
	var bin:=fuel(env,Vector3(-3.74,0,1.05),"bin")
	env.register(bin,"bin")
	fuel(env,Vector3(-5.55,0,2.54),"fence")
	var drum:=fuel(env,Vector3(-5.7,.575,1.18),"drum")
	fuel(env,Vector3(3.74,0,1.05),"bin")
	var behind:=fuel(env,Vector3(12.,.575,10.),"drum")
	var test_site:=Vector3(10.,.5,10.)
	fuel(env,Vector3(10.,0.,10.),"bin")
	await physics_frame
	await physics_frame
	check(env.exposure(test_site,test_site+Vector3.LEFT,Vector3.LEFT)>.99,"Weak forward pressure")
	check(env.exposure(test_site,test_site+Vector3.LEFT,Vector3.RIGHT)<.4,"No rear attenuation")
	check(env.exposure(test_site,behind.position,Vector3.RIGHT)==0.,"Solid wall transmitted blast")
	env.ignite(primary,3.5,Vector3(-.2,0.,-1.))
	check(fires.size()==1,"Wrong initial ignition count")
	env.ignite(test_site,3.)
	var started:=Time.get_ticks_usec()
	for i in 1320:
		seconds=(i+1)/60.
		env.tick(1./60.)
		if i==60: check(blasts.is_empty(),"Premature secondary burst")
		if i==182:
			check(fires.size()==3,"No fire spread or fire crossed shield")
			check(blasts.size()==1 and drum.is_queued_for_deletion(),"Secondary drum did not rupture exactly once")
			check(not behind.is_queued_for_deletion(),"Heat passed through wall")
	print("Heat 22s update us ",Time.get_ticks_usec()-started," fires ",fires," bursts ",blasts)
	check(env._fires.is_empty() and env._marks.size()>=3,"Fire never cooled or marks vanished")
	check(blasts.size()==1,"Duplicate drum rupture")
	await physics_frame
	check(not is_instance_valid(drum),"Spent drum survived")
	var carried:=fuel(env,Vector3(9.,0.,11.56),"vehicle")
	env.ignite(test_site,.8)
	# Ignite a fresh source. Move the vehicle away before a sustained dose.
	fuel(env,Vector3(9.3,0.,9.),"bin")
	env.ignite(Vector3(9.3,.36,9.),.7)
	for i in 20: env.tick(1./60.)
	carried.position=Vector3(24.,0.,13.)
	for i in 180: env.tick(1./60.)
	check(fires.size()==4,"Moving vehicle acquired heat out of range")
	for i in 24:
		var p:=Vector3(-21.+1.6*i,.12,20.)
		fuel(env,p,"bin")
		env.ignite(p,.8)
	var active:=0
	for site in env._fires:
		if site.plume: active+=1
	check(active<=Heat.MAX_FIRES and env._marks.size()==Heat.MAX_MARKS,"Visual budget exceeded")
	if not failed: print("ANKA HEAT OK")
	quit(1 if failed else 0)
