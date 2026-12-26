extends SceneTree
## Run twice, against the reference and the candidate, with the same 60 Hz inputs.
const Driver := preload("res://addons/anka_world/streets/driver.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Network := preload("res://addons/anka_world/streets/network.gd")
const DT := 1.0 / 60.0

class Track:
	func body_clear(_pose, _half): return true

func _initialize():
	for mode in ["rear","offset","side"]:
		record(mode)
	quit()

func record(mode:String):
	var traffic := Traffic.new()
	traffic.setup(Network.new())
	var d := Driver.new()
	d.setup(Track.new(),traffic,{},{"length":4.81,"width":1.95,"axles":2.89})
	d.hard = true
	var aimed := (50.0 if mode=="rear" else 70.0)/3.6
	var pace := aimed
	var ahead := 0.0
	for k in 3:
		d.place(Vector3.ZERO,0.0)
		d.drive.speed = pace
		for i in 60: d.step(DT)
		pace += aimed - d.speed()
		ahead = -d.pose.origin.z
	d.place(Vector3(0,0,ahead+2.405-.04),0.0)
	d.drive.speed=pace
	var cross := mode=="side"
	var offset := 0.0 if mode=="rear" else (1.03 if cross else 1.38)
	var other := Transform3D(Basis(Vector3.UP,PI*.5 if cross else 0.),Vector3(offset,0,-.975 if cross else -2.405))
	var car := traffic.add_loose(d.kind,other)
	car.loose.wait = 600.0
	var hits := []
	d.crashed.connect(func(hit):
		hits.append([hit.at,hit.energy,hit.wide,hit.normal,hit.from,hit.other,hit.closing]))
	var rows := []
	for i in 240:
		d.step(DT)
		traffic.step(DT,d.seen())
		rows.append([d.pose,traffic.pose(car),d.velocity(),car.loose.velocity,hits.duplicate()])
		if hits or i%60==59: print(mode," ",i," ",d.pose.origin," ",traffic.pose(car).origin," ",hits)
		hits.clear()
		car.loose.wait=600.0
	var file := FileAccess.open(OS.get_cmdline_user_args()[0]+"/"+mode+".bin",FileAccess.WRITE)
	file.store_var(rows)
