extends "film.gd"
## Reproducible Jolt shots. --fixed-fps 30, project physics at 60 Hz.
const FreeChassis := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const Wall := preload("res://addons/anka_world/breaking/breakable.gd")
const Lands := preload("res://addons/anka_world/weapons/lands.gd")
var body:=FreeChassis.new()
var lands:=Lands.new()
var wall:Wall
var f:=0
var samples:=0
var burst_at:=Vector3(.2,.42,-.46)
var testing:=args.has("test")
var last:=Vector3.ZERO
var low:=1.
var height:=0.
var hit_at:=-1
var released:RigidBody3D
var intact := 0
var contacts := 0

func build():
	root.add_child(yard)
	root.add_child(camera)
	root.add_child(fx)
	root.add_child(lands)
	root.msaa_3d=Viewport.MSAA_2X
	var view=vehicle("187091" if mode=="blast" else "d85016",Vector3.ZERO)
	var v:=Vector3.ZERO
	if mode=="roll":
		v=Vector3(20.5,0.,-1.5)
		view.position=Vector3(-15.65,0,1.5)
		for i in 12:
			yard.block(Vector3(1.3,.13,i*1.5-8.),Vector3(.54,.26,1.49),"d8ccab" if i%2 else "ce4c22",true)
		var curb:=StaticBody3D.new()
		var edge:=CollisionShape3D.new()
		edge.shape=BoxShape3D.new()
		edge.shape.size=Vector3(.54,.26,18.)
		curb.position=Vector3(1.3,.13,.25)
		curb.add_child(edge)
		curb.collision_layer=8
		root.add_child(curb)
	elif mode=="wall":
		v=Vector3(0.,0.,-19.9)
		view.position=Vector3(.48,0,22.44)
		barrier(Vector3.ZERO)
	else:
		view.position=Vector3(-1.9,0,0)
		barrier(Vector3(.56,0,2.8))
	root.add_child(body)
	body.breakable_mask=4
	body.collision_mask=1|4|8
	body.collision_layer=2
	body.take(view,v,1980.,.69 if mode=="roll" else .56)
	body.collision.connect(struck_ground)
	lands.walls=4
	if not testing: RenderingServer.frame_post_draw.connect(draw)
	physics_frame.connect(step)

func barrier(p:Vector3):
	wall=Wall.new("brick",Wall.bricks(Vector3(6.48,2.4,.17),Vector3(.395,.19,.16)),123)
	wall.gap=.01
	wall.fixed=func(at): return at.y<.01
	wall.bending=true
	wall.skin=yard.finish("a45334")
	wall.inside=yard.finish("ad6846")
	wall.mortar=yard.finish("736355")
	wall.position=p
	wall.layer=4
	wall.mask=7
	wall.threaded=false
	root.add_child(wall)
	intact=wall.standing()

func struck_ground(at:Vector3,speed:float,energy:float):
	print("hit ",f," ",at," ",speed," ",energy)
	if hit_at<0: hit_at=f
	if mode!="blast" and (fx.finished or speed>9.):
		fx.crash(at,body.linear_velocity,.84)

func step():
	if mode=="wall" and hit_at>=0 and f>hit_at+10: body.brake=1.
	if mode=="blast" and f==60:
		hit_at=f
		fx.go(burst_at)
		lands.bang({"blast":{"core":2.0,"radius":8.,"vehicle_impulse":12400.},"breaks":{"radius":9.,"energy":1470000.}},burst_at)
		released=preload("res://addons/anka_world/vehicles/released.gd").door(cars[0],"door-fr",body.linear_velocity,Vector3(3.2,4.,-3.1))
	if f==40: contacts=body.grounded
	if f%20==0: print("t ",f," ",body.position," vel ",body.linear_velocity," up ",body.basis.y," feet ",body.grounded," wall ",wall.standing() if wall else 0)
	low=minf(low,body.basis.y.y)
	height=maxf(height,body.position.y)
	if not testing:
		fx.tick(dt)
		for fn in shadows: fn.call()
		cars[0].show_at(dt,camera)
		compose()
	f+=1
	if f>240:
		print("DONE ",mode," first ",hit_at," low ",low," high ",height," wreck ",cars[0].wreck.depth," gaps ",cars[0].wreck.gone.size()," blocks ",wall.standing() if wall else 0)
		var ok := hit_at>=57 and hit_at<=62 and contacts==4 and body.global_position.is_finite()
		match mode:
			"blast": ok = ok and low<-.6 and height>1. and body.position.x < -4. and released!=null and wall.standing()<intact
			"wall": ok = ok and wall.standing()<intact*.8 and cars[0].wreck.depth[0]>.08 and body.linear_velocity.length()<2.
			"roll": ok = ok and low<.3 and height>.6 and body.grounded<4
		if not ok: push_error("Unexpected contact or damage in "+mode)
		elif testing: print("ANKA STUNT OK ",mode)
		quit(int(not ok))

func compose():
	var centre:=body.global_transform*Vector3(0,.7,0)
	var t:=f/60.
	if mode=="blast":
		camera.fov=35.
		camera.position=Vector3(-3.25,3.75,-13.6)
		camera.look_at(Vector3(centre.x*.47,1.05,0.))
	elif mode=="wall":
		camera.fov=36.
		var follow:=clampf(centre.z,-INF,1.)*.79
		camera.position=Vector3(10.2,3.8,-3.+follow)
		camera.look_at(Vector3(.0,1.,follow))
	else:
		camera.fov=33.
		camera.position=Vector3(4.0,.0,-11.8)+Vector3(centre.x*.9,3.15,centre.z)
		camera.look_at(Vector3(centre.x,.97+maxf(0.,centre.y-.7)*.4,centre.z))

func draw():
	if samples>=(180 if mode=="house" else 120) or f==0: return
	var i:=samples
	samples+=1
	if preview and i not in [2,25,29,32,38,45,52,62,76,91,118]: return
	var image:=root.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	if image.save_jpg(folder+"/"+version+"/"+mode+"%03d.jpg"%i,.976)!=OK: quit(1)
