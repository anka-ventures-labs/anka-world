extends "stunts.gd"
## Play through the same Street/Ride/Wrecks entry points as a game.
const Ride := preload("res://addons/anka_world/streets/ride.gd")
const Wrecks := preload("res://addons/anka_world/streets/wrecks.gd")
const Hulls := preload("res://addons/anka_world/streets/hulls.gd")
const Blow := preload("res://addons/anka_world/blow.gd")
var ride := Ride.new()
var wrecks := Wrecks.new()
var hulls := Hulls.new()
var first := -1
var active := 0
var panel := false
var travel := 0.
var in_between := false
var peak_bodies := 0
var crush := 0.

class Flat extends "res://addons/anka_world/streets/footing.gd":
	func kind(_x: float, _z: float) -> int: return FLUSH

class Street extends "res://addons/anka_world/streets/town.gd":
	func network() -> Network:
		var n := Network.new()
		n.setup({"side": "right", "lanes": [{"points": [0,0,100,0,0,-100], "speed": 20.0, "width": 4.0, "clear":4.0, "leave":true, "next": []}]})
		return n

func build():
	root.add_child(yard)
	root.add_child(camera)
	root.add_child(fx)
	root.msaa_3d=Viewport.MSAA_2X
	lands.free()
	if mode=="stop":
		ride.free()
		wrecks.free()
		hulls.free()
		barrier_run()
	else:
		body.free()
		var town := Street.new()
		town.footing=Flat.new()
		root.add_child(town)
		root.add_child(ride)
		root.add_child(wrecks)
		hulls.layer=2
		root.add_child(hulls)
		ride.setup(town, {"own":MODEL,"with":{"probe":false,"inside":false,"throws":false,"pigment":"156681" if mode=="flight" else "c74326"},"models":[{"folder":MODEL,"paints":["c9ccd2"]}],"drivers":[]})
		ride.set_down(Transform3D())
		wrecks.join(ride)
		wrecks.feel(hulls)
		wrecks.flight_mask=1
		wrecks.breakable_mask=4
		cars.append(ride.car)
		shadows.append(yard.shadow(ride.car))
		if mode=="convoy":
			ride.seated=true
			ride.set_down(Transform3D(Basis(),Vector3(0,0,27.54)))
			ride.driver.drive.speed=25.55
			var v:=ride.traffic.add_loose(ride.driver.kind.merged({"model":0}),Transform3D(Basis(),Vector3(.51,0,-2.405)))
			v.loose.wait=60.
			ride.fleet.setup(ride.traffic,ride.models)
			cars.append(ride.fleet.cars[v.id])
			shadows.append(yard.shadow(cars[1]))
			ride.driver.crashed.connect(func(hit):
				if first<0:
					fx.crash(hit.at,ride.driver.velocity(),1.)
					print("car contact ",f," speed ",hit.closing," ",hit.at))
	compose()
	if not testing: RenderingServer.frame_post_draw.connect(draw)
	physics_frame.connect(step)

func barrier_run():
	var view=vehicle("377b87",Vector3(0,0,18.39))
	root.add_child(body)
	body.collision_mask=9
	body.collision_layer=2
	body.take(view,Vector3(0,0,-16.),1980.)
	body.collision.connect(struck_ground)
	var stop:=StaticBody3D.new()
	var solid:=CollisionShape3D.new()
	solid.shape=BoxShape3D.new()
	solid.shape.size=Vector3(3.5,1.2,.68)
	solid.position=Vector3(0,.6,-.34)
	stop.add_child(solid)
	stop.collision_layer=8
	root.add_child(stop)
	yard.block(solid.position,solid.shape.size,"a09a8a",true)
	for i in 10:
		yard.block(Vector3(.35*i-1.575,1.21,-.34),Vector3(.35,.03,.68),"342f2e" if i%2 else "e5942b")
	yard.block(Vector3(1.752,.92,-.34),Vector3(.025,.21,.64),"c65226")

func step():
	if mode=="stop":
		if f>=70: body.brake=1.
		for wheel in body.wheels.values(): travel=maxf(travel,absf(wheel.travel))
	else:
		if f==60 and mode=="flight":
			var t:=ride.car.global_transform
			wrecks.place("own",t)
			var at:=t*Vector3(.94,.34,.10)
			fx.go(at+Vector3(.75,-.13,0))
			wrecks.hit("own",MODEL,Blow.of(at,Vector3(-.68,.73,0),2000.,120.,"blast",{"vehicle_push":15500.,"share":.59}))
		ride.step(dt)
		wrecks.sync(ride)
		hulls.sync([{"id":"own","at":ride.car.transform,"folder":MODEL}]+Hulls.driving(ride.traffic,ride.models),Vector3.ZERO)
		if not wrecks.flying.is_empty():
			if first<0: first=f
			active+=1
			peak_bodies=maxi(peak_bodies,wrecks.flying.size())
		if ride.car._repairs.has("door-fr"): panel=true
	var car:Car=cars[0]
	low=minf(low,car.basis.y.y)
	height=maxf(height,car.position.y)
	if car.wreck:
		crush=maxf(crush,car.wreck.depth[0])
		if car._crumple>0. and car._crumple<1.: in_between=true
	if f%30==0: print("t ",f," ",car.position," up ",car.basis.y.y," door ",panel," nose ",crush," physics ",peak_bodies)
	if not testing:
		fx.tick(dt)
		for fn in shadows: fn.call()
		car.show_at(dt,camera)
		if mode=="convoy": ride.fleet.show_at(dt,camera)
		compose()
	f+=1
	if f>240:
		var ok := car.global_position.is_finite()
		match mode:
			"flight": ok=ok and first==60 and low<-.7 and panel
			"convoy": ok=ok and first>=56 and first<=63 and peak_bodies==2 and crush>.08 and in_between
			"stop": ok=ok and hit_at>=57 and hit_at<=63 and crush>.34 and crush<.50 and in_between and travel>.01
			_: ok=false
		print("END ",mode," first ",first," barrier ",hit_at," up ",low," height ",height," door ",panel," nose ",crush," spring ",travel," progressive ",in_between)
		if not ok: push_error("Unexpected road result "+mode)
		elif testing: print("ANKA ROAD OK ",mode)
		quit(int(not ok))

func compose():
	var p:Vector3=cars[0].global_position
	match mode:
		"flight":
			camera.fov=37.
			camera.position=Vector3(-2.7+.51*p.x,3.3,-10.4)
			camera.look_at(Vector3(p.x*.78,1.14+p.y*.48,p.z*.55))
		"convoy":
			camera.fov=37.
			var centre:Vector3=(p+cars[1].global_position)*.5
			var aim:=Vector3(centre.x, .88, minf(2.,centre.z))
			var spread := maxf(0.,p.distance_to(cars[1].global_position)-5.) if first>=0 else 0.
			camera.position=aim+Vector3(11.4,4.4,3.1)*(1.+.084*spread)
			camera.look_at(aim)
		"stop":
			camera.fov=31.
			var z:=minf(2.8,p.z)
			camera.position=Vector3(5.18,1.94,-.82+z)
			camera.look_at(Vector3(0,.71,z-1.06))
