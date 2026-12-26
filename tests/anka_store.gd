extends SceneTree

const Shop := preload("res://tools/impact/store.gd")
const Chassis := preload("res://addons/anka_world/vehicles/free_chassis.gd")
const Burn := preload("res://tools/impact/burn.gd")
const MODEL := "res://assets/cars/model_y"
var failed:=false
func _initialize() -> void:
	test.call_deferred()

func check(ok:bool, why:String) -> void:
	if not ok:
		push_error(why)
		failed=true

func test() -> void:
	var ground:=StaticBody3D.new()
	var hit:=CollisionShape3D.new()
	hit.shape=BoxShape3D.new()
	hit.shape.size=Vector3(80,.2,80)
	hit.position.y=-.1
	ground.add_child(hit)
	root.add_child(ground)
	var shop:=Shop.new()
	shop.rotate_y(.17)
	root.add_child(shop)
	for i in 8: await physics_frame
	check(not shop.collapsed and shop.wall.stands().size()>15, "Upper storey unsupported at rest")
	var fuel:=shop.to_global(Vector3(0,.6,-3))
	shop.blast(fuel,10.,30.)
	for i in 5: await physics_frame
	check(not shop.panes[0].shattered and not shop.collapsed, "Distant low-energy hit collapsed the shop")
	var car:=Chassis.Car.new()
	root.add_child(car)
	car.open(MODEL,{"throws":false})
	car.wear(Chassis.Car.Wreck.new(MODEL))
	car.transform=shop.transform.translated_local(Vector3(-.5,0.,6.))
	var bumper:=Chassis.new()
	bumper.collision_layer=2
	bumper.collision_mask=31
	bumper.breakable_mask=4
	root.add_child(bumper)
	bumper.take(car,-shop.global_basis.z*20.,1980.)
	for i in 18: await physics_frame
	check(shop.panes[0].shattered and shop.to_local(bumper.global_position).z<1., "Front pane stopped the car")
	check(not shop.collapsed, "Breaking glass removed the piers")
	var before:=Time.get_ticks_msec()
	shop.blast(fuel,10.,12e6)
	print("burst took ",Time.get_ticks_msec()-before,"ms")
	for i in 180: await physics_frame
	check(shop.panes.all(func(g): return g.shattered), "Intact peripheral pane after full blast")
	check(shop.collapsed and shop.wall.stands().size()<20, "Full blast failed to sever piers")
	check(shop._sign.position.y<2.5, "Sign stuck")
	var saved: Dictionary=bytes_to_var(var_to_bytes(shop.state()))
	var site:=shop.transform
	shop.free()
	bumper.free()
	car.free()
	shop=Shop.new()
	shop.transform=site
	root.add_child(shop)
	shop.restore(saved)
	for i in 5: await physics_frame
	check(shop.collapsed and shop.panes[0].shattered and shop.panes[0].chunks.is_empty(), "Glass restored after breaking")
	check(shop.wall.stands().size()<20, "Facade regenerated after collapse")
	shop.free()
	# Local burst at one pier. Only the supported bay can fall.
	shop=Shop.new()
	root.add_child(shop)
	shop.blast(Vector3(-2.55,1.25,-.78),1.5,1.5e5)
	for i in 120: await physics_frame
	check(shop.panes[0].shattered and not shop.panes[3].shattered, "Blast ignored window edges or reached across the shop")
	check(shop.collapsed and shop.wall.stands().size()>1, "Off-centre burst bypassed structural failure")
	var burn:=Burn.new()
	root.add_child(burn)
	var most:=0
	for i in 1200:
		burn.tick(1./60.)
		most=maxi(most,burn._batch.visible_instance_count)
		if burn.finished: break
	check(most>0 and most<=Burn.COUNT and burn.finished and burn.clock>=10., "Sustained fire budget or lifetime failed")
	if not failed: print("ANKA STORE OK")
	quit(1 if failed else 0)
