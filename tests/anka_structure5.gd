extends SceneTree

const Shop:=preload("res://tools/impact/store.gd")
var failed:=false

func _initialize() -> void:
	run.call_deferred()

func check(ok:bool, reason:String) -> void:
	if ok: return
	push_error(reason)
	failed=true

func build() -> Shop:
	var shop:=Shop.new()
	shop.rotate_y(.26)
	shop.progressive=true
	root.add_child(shop)
	return shop

func run() -> void:
	var ground:=StaticBody3D.new()
	var hit:=CollisionShape3D.new()
	hit.shape=BoxShape3D.new()
	hit.shape.size=Vector3(80,.2,80)
	hit.position.y=-.1
	ground.add_child(hit)
	root.add_child(ground)
	var shop:=build()
	for i in 5: await physics_frame
	var point:=shop.to_global(Vector3(-2.55,1.25,-.78))
	var crack:=Vector3(.21,.61,0.)
	shop.panes[3].strike(shop.panes[3].to_global(crack),-shop.global_basis.z,67.)
	shop.blast(point,1.5,5.7e4)
	for i in 60: await physics_frame
	check(not shop.collapsed and shop.stress.x>.5 and shop.stress.y==0.,"First pulse failed to weaken the left pier alone")
	check(shop.panes[0].shattered and not shop.panes[3].shattered,"Glass damage failed to follow local exposure")
	var snapshot:Dictionary=bytes_to_var(var_to_bytes(shop.state()))
	shop.free()
	shop=build()
	shop.restore(snapshot)
	check(shop.panes[3].get_meta("first_crack",Vector3.ZERO).distance_to(crack)<.01,"Crack centre moved")
	shop.panes[3].strike(shop.panes[3].to_global(crack),-shop.global_basis.z,39.)
	shop.blast(point,1.5,5.7e4)
	for i in 150: await physics_frame
	check(shop.panes[3].shattered,"Reload forgot initial glass damage")
	check(shop.collapsed and shop.stress.x==1.,"Reload lost partial damage or surviving pier carried the cantilever")
	shop.free()
	shop=build()
	var barrel:=shop.to_global(Vector3(-1.8,.575,1.25))
	shop.blast(barrel,10.,8.6e6,func(_p):return 0.)
	for i in 5: await physics_frame
	check(shop.folds==Vector2.ZERO and shop.boards.all(func(b):return b.freeze) and shop.stress==Vector2.ZERO,"Cover leaked")
	shop.blast(barrel,10.,8.6e6,func(p):return 1. if shop.to_local(p).x<0. else 0.)
	for i in 210: await physics_frame
	check(shop.folds.x>.2 and shop.folds.y==0.,"Sheet bending ignored shadow")
	check(shop.shades.size()==2 and shop.shades[0].position.y<2.5 and shop.shades[0].position.y>1.25,"Outer bracket failed to retain shade")
	check(shop.boards.size()==6 and not shop.boards[0].freeze and shop.boards[5].freeze,"Timber didn't separate locally")
	snapshot=bytes_to_var(var_to_bytes(shop.state()))
	shop.free()
	shop=build()
	shop.restore(snapshot)
	for i in 15: await physics_frame
	check(shop.folds.x>.2 and not shop._debris.is_empty(),"Lost buckled metal or debris on return")
	check(shop.shades.size()==2 and shop.shades[0].position.y<2.5 and shop.shades[0].position.y>1.25,"Bracket moved on return")
	check(shop.state().get("debris",null)==snapshot.get("debris",{}),"Second visit duplicated fragments")
	shop.free()
	shop=build()
	var initial:=shop.rear.standing()
	shop.blast(shop.to_global(Vector3(0.,2.08,-6.06)),1.1,2.5e5)
	for i in 90: await physics_frame
	check(shop.rear.standing()!=initial and not shop.collapsed,"Interior pulse failed to fracture concrete locally")
	shop.free()
	if not failed: print("ANKA STRUCTURE 5 OK")
	quit(1 if failed else 0)
