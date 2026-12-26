extends SceneTree
## A rolling Model Y, two people near its path, one behind it and a stop.
## godot --headless --fixed-fps 60 --script tests/anka_response5.gd
const Response := preload("res://tools/impact/response5.gd")
const Trial := preload("res://tools/impact/trial.gd")
const Chassis := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const DRIVER := "res://assets/people/rocketbox/m08"
const DT := 1./60.
var failed:=false

class Course extends Trial:
	func _ready() -> void:
		drum.free()
		add_child(sounds)
		add_child(heat)
		add_child(residue)
		var road:=StaticBody3D.new()
		add_child(road)
		var ground:=CollisionShape3D.new()
		ground.shape=WorldBoundaryShape3D.new()
		road.add_child(ground)
		var stop:=CollisionShape3D.new()
		stop.shape=BoxShape3D.new()
		stop.shape.size=Vector3(7.,2.,.5)
		stop.position=Vector3(0.,1.,-18.)
		road.add_child(stop)
		person("m01",Vector3(1.20,.01,0.))
		person("f01",Vector3(-2.5,.01,-8.))
		person("f01",Vector3(-1.2,.01,15.))
		var view:=Chassis.Car.new()
		add_child(view)
		view.open(MODEL, {"driver":DRIVER, "throws":false})
		view.position=Vector3(0.,0.,11.)
		player=Chassis.new()
		add_child(player)
		player.take(view,Vector3.FORWARD*20.,1980.)
		cars.append(player)

func _initialize() -> void: run.call_deferred()

func check(ok:bool,message:String) -> void:
	if ok: return
	failed=true
	push_error(message)

func check_driver(driver:MeshInstance3D) -> void:
	# Headless mode has no GPU skinning. Verify the actual mesh weights
	# and SkinReference in addition to checking the motion of the bones.
	check(driver.get_skin_reference()!=null,"Driver skin not registered")
	var mesh:=driver.mesh.surface_get_arrays(0)
	var head:=0
	var hands:=0
	var wheel:=0
	var fixed:=true
	for i in mesh[Mesh.ARRAY_VERTEX].size():
		if mesh[Mesh.ARRAY_TEX_UV][i].y>.97:
			wheel+=1
			fixed=fixed and mesh[Mesh.ARRAY_WEIGHTS][i*4]>.99
		elif mesh[Mesh.ARRAY_VERTEX][i].z<-.42:
			hands+=1
			fixed=fixed and mesh[Mesh.ARRAY_WEIGHTS][i*4]>.99
		elif mesh[Mesh.ARRAY_COLOR][i].g>.99:
			head+=1
			fixed=fixed and mesh[Mesh.ARRAY_WEIGHTS][i*4+2]>.98
	check(head and hands and wheel and fixed,"Missing head weights or unanchored wrists or wheel")
	var strap:=false
	for child in driver.get_children():
		if child is MeshInstance3D and child.skin==driver.skin and child.get_skin_reference(): strap=true
	check(strap,"Belt missing or detached from rig")

func run() -> void:
	var game:=Course.new()
	game.sounds.enabled=false
	root.add_child(game)
	var driver:=game.player.car.driver
	var original:=driver.mesh
	var response:=Response.new()
	var started:=Time.get_ticks_usec()
	response.attach(game.player)
	print("Driver preparation us ",Time.get_ticks_usec()-started)
	var other:=Chassis.Car.Seated.new()
	other.open(DRIVER)
	check(driver.mesh!=original and original==other.mesh,"Changed shared driver mesh")
	check(driver.material_override!=other.material_override,"Changed shared driver material")
	other.free()
	check(driver.skin and driver.skin.get_bind_count()==3 and driver.get_node(driver.skeleton)==response._pose,"Missing restraint bones")
	check_driver(driver)
	var onset:=-1.
	var excursion:=0.
	var peak_arm:=0.
	var ticks:=0
	for i in 720:
		await physics_frame
		game.clock+=DT
		started=Time.get_ticks_usec()
		response.tick(game,DT)
		ticks+=Time.get_ticks_usec()-started
		for walker in game.crowd:
			walker.go(game.escape_velocity(walker),DT)
		if i<12: check(not response.avoided,"Jumped before reaction delay")
		if i==22:
			check(response.avoided==2 and game.alerted.size()==2 and not game.alerted.has(game.crowd[2]),"Missed hazard or ran from a receding vehicle")
			check(game.crowd[0].state==Trial.Body.LIES,"Near miss did not trigger dive")
		if i==56:
			check(game.crowd[1].who.position.x< -3.0,"Second pedestrian did not evade")
			check(response.peak<.04,"Driver reacted before stop")
		if response.head.x>.09 and onset<0.: onset=game.clock
		var pose:=response._pose.get_bone_pose(2)
		excursion=maxf(excursion,-pose.origin.z)
		peak_arm=maxf(peak_arm,response._pose.get_bone_pose(0).origin.length())
	check(onset>1.16 and onset<1.7 and excursion>.1 and excursion<.27,"Seat did not catch the driver under braking")
	check(peak_arm<.001 and response.torso.length()<.01 and response.head.length()<.01,"Wheel shifted, or restraint did not settle")
	check(game.crowd[0].state==Trial.Body.STANDS and game.events.any(func(e): return e.id=="recovered"),"No get-up after dive")
	# Rotate the entire car. A local rightward velocity change must throw the
	# driver left even when the street axes differ. Negative pitch is limited.
	game.player.rotation.y=PI*.5
	game.player.linear_velocity=game.player.global_basis*Vector3(7.,0.,-8.)
	response.tick(game,DT)
	for i in 6: response.tick(game,DT)
	check(response.head.y>.1 and response.torso.x>=-.0551 and response.torso.x<0.,"Side response or seat back failed")
	print("Onset ",onset," excursion ",excursion," peak angle ",response.peak, " tick us ",float(ticks)/720.)
	game.free()
	await process_frame
	if not failed: print("ANKA RESPONSE5 OK")
	quit(int(failed))
