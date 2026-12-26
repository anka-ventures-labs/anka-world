extends SceneTree
const Yard = preload("yard.gd")
const Car = preload("res://addons/anka_world/vehicles/car.gd")
const Wreck = preload("res://addons/anka_world/vehicles/wreck.gd")
const MODEL = "res://assets/cars/model_y"
var yard := Yard.new()
var camera := Camera3D.new()
var shadows := []
var cars := []
func _initialize(): build.call_deferred()
func vehicle(color:String, at:Vector3):
	var car := Car.new()
	root.add_child(car)
	car.open(MODEL,{"pigment":color,"throws":false})
	car.wear(Wreck.new(MODEL))
	car.position = at
	shadows.append(yard.shadow(car))
	cars.append(car)
	return car
const Eruption = preload("res://addons/anka_world/weapons/eruption.gd")
var fx := Eruption.new()
var args := OS.get_cmdline_user_args()
var mode := args[0]
var version := args[1]
var folder := args[2]
var recent := {}
var rows := []
var other := []
var dt := 1.0/60.0
var aim := Vector3.ZERO
var preview := args.has("quick")
func build():
	root.add_child(yard)
	root.add_child(camera)
	root.add_child(fx)
	root.msaa_3d = Viewport.MSAA_2X
	vehicle("c82c17",Vector3.ZERO)
	vehicle("c2d1da",Vector3.ZERO)
	rows = FileAccess.open(folder+"/"+version+"/"+mode+".bin",FileAccess.READ).get_var()
	other = FileAccess.open(folder+"/"+("old" if version=="new" else "new")+"/"+mode+".bin",FileAccess.READ).get_var()
	for i in rows.size():
		var row:Array = rows[i]
		for j in 2: cars[j].transform=row[j]
		for hit in row[4]: damage(hit,row)
		for j in 2:
			var forward:Vector3=-row[j].basis.z
			cars[j].move(dt,row[j+2].dot(forward),0.0)
			cars[j].show_at(dt,camera)
			if i>60 and version=="new": skid(j,row)
		for fn in shadows: fn.call()
		fx.tick(dt)
		frame(i)
		if i%2==0 or preview and i not in [29,59,65,79,99,149,199,239]: continue
		await save(i/2)
	quit()

func damage(hit,row):
	var pos:Vector3=hit[0]
	for j in 2:
		var local:Transform3D=hit[4+j].affine_inverse()
		var n:Vector3=local.basis*hit[3]*(1.0 if j==0 else -1.0)
		cars[j].wreck.press(local*pos,n,hit[1],{"wide":hit[2],"normal":n,"low":.25,"high":.75})
		if version=="new":
			cars[j].springs.shock(local.basis*(row[j+2]-(Vector3.FORWARD*hit[6] if j==0 else Vector3.ZERO)))
	if version=="new": fx.crash(pos, (row[2]+row[3])*.45,clampf(hit[1]/91000.0,.3,1.0))

func skid(j:int,row:Array):
	var tr:Transform3D=row[j]
	var drift:float=absf(row[2+j].dot(tr.basis.x))
	for s in [-1,1]:
		var id:float=j*2+s/2.0
		var p:=tr*Vector3(.8*s,.008,1.43)
		if recent.has(id) and drift>.9:
			var delta:Vector3=p-recent[id]
			if delta.length()>.01:
				var mark:=yard.block((p+recent[id])*.5,Vector3(.19,.002,delta.length()+.018),"111010")
				mark.rotation.y=atan2(delta.x,delta.z)
		recent[id]=p

func frame(i:int):
	var t:=i/60.0-1.
	var point:=Vector3.ZERO
	for take in [rows,other]:
		for j in 2: point+=take[i][j].origin*.25
	if t<0: point.z=lerpf(.715 if mode=="side" else 0.,point.z,smoothstep(0.,.76,-t)*.9)
	point.y=.64
	var dist:=0.
	for take in [rows,other]:
		for j in 2: dist=maxf(dist,point.distance_to(take[i][j].origin))
	var s:=maxf(1.,(dist+2.7)/5.4)
	if t<0: s=1.+(1.43 if mode!="rear" else .8)*smoothstep(0.,1.1,-t)
	var v:=Vector3(10.2,5.8,-5.4)
	if mode=="rear": v=Vector3(7.3,10.4,-3.4)
	if mode=="side": v=Vector3(7.9,8.6,6.0)
	camera.position=point+v*s
	camera.fov=33
	camera.look_at(point)

func save(f:int):
	await RenderingServer.frame_post_draw
	var img:=root.get_texture().get_image()
	img.convert(Image.FORMAT_RGB8)
	var error:=img.save_jpg(folder+"/"+version+"/"+mode+"%03d.jpg"%f,.974)
	assert(error==OK)
