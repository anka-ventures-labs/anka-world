extends SceneTree
## Run at 60 Hz. Use real fractured sheets, including two protected groups
## on opposite sides of the street, and unrelated scenery outside the lab.
const Budget := preload("res://tools/impact/debris_budget.gd")
const Pane := preload("res://addons/anka_world/breaking/pane.gd")
const Chunk := preload("res://addons/anka_world/breaking/chunk.gd")
const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
var failed := false

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, reason: String) -> void:
	if ok: return
	push_error(reason)
	failed=true

func sheet(i: int, energy: float) -> Pane:
	var pane := Pane.new(Vector2(.63,.49),i+911)
	pane.threaded=false
	pane.most=16
	pane.position=Vector3(2.*i,1.5,-2.)
	pane.rotation.y=.31*i
	root.add_child(pane)
	if energy>0.: pane.strike(pane.to_global(Vector3.UP*.24),-pane.global_basis.z,energy)
	return pane

func run() -> void:
	var original_limit := Chunk.most
	var budget := Budget.new()
	var player := Vector3(40.,0.,40.)
	var eye := Vector3(40.,0.,-40.)
	var panes := []
	for i in 5: panes.append(sheet(i,140.))
	var other := sheet(6,140.)
	var held := sheet(7,20.)
	var unbroken := sheet(8,0.)
	var wall := Breakable.new("brick",Breakable.blocks(Vector3(2.,1.2,.2)),170)
	wall.fixed=func(p): return p.y<.005
	root.add_child(wall)
	for i in 3: await physics_frame
	var shards := []
	for pane in panes:
		check(pane.shattered and not pane.standing(),"Expected loose glass")
		shards.append_array(pane.chunks)
	panes.append_array([held,unbroken,wall])
	var outside := other.chunks.duplicate()
	var initial := shards.size()
	print("Broken glass bodies ",initial)
	if initial <= Budget.FULL + Budget.BATCH:
		push_error("Fixture doesn't exceed full budget")
		quit(1)
		return
	check(budget.tick(.25,panes,player,eye,false)==0,"Moving airborne glass retired")
	# Separate resting bodies so one retirement cannot wake its neighbour.
	for i in initial:
		var piece: Chunk = shards[i]
		var p := Vector3(100.+i,0.,0.)
		if i==0: p=player
		if i==1: p=eye
		if i==2: p=eye+Vector3.RIGHT*12.
		piece.global_position+=p-piece.middle()
		piece.linear_velocity=Vector3.ZERO
		piece.angular_velocity=Vector3.ZERO
		piece.gravity_scale=0.
		piece.sleeping=true
	var heavy: Chunk = shards[-1]
	heavy.mass=Budget.MAX_MASS+1.
	var moving: Chunk = shards[-2]
	moving.sleeping=false
	moving.linear_velocity=Vector3.RIGHT*2.
	var spinning: Chunk = shards[-3]
	spinning.sleeping=false
	spinning.angular_velocity=Vector3.UP*6.
	for piece in outside: piece.sleeping=true
	var anchored := wall.standing()
	var start := Chunk.loose.size()
	check(budget.tick(.1,panes,player,eye,true)==0,"Cleanup bypassed time budget")
	check(budget.tick(.15,panes,player,eye,true)==Budget.BATCH,"Wrong first batch size")
	check(shards[-4].is_queued_for_deletion(),"Did not start with most distant splinter")
	for i in 32: budget.tick(.25,panes,player,eye,true)
	check(initial-budget.retired==Budget.FULL,"Full quality did not respect the soft cap")
	check(not shards[2].is_queued_for_deletion(),"Full quality removed a replay shard")
	var full := budget.retired
	for i in 32: budget.tick(.25,panes,player,eye,false)
	check(initial-budget.retired==Budget.REDUCED and budget.retired>full,"Reduced cap failed")
	check(start-Chunk.loose.size()==budget.retired and Chunk.most==original_limit,"Changed global debris accounting")
	for piece in [shards[0],shards[1],heavy,moving,spinning]:
		check(not piece.is_queued_for_deletion(),"Removed a protected shard")
	check(other.chunks==outside,"Unrelated pane affected")
	check(held.cracked and not held.shattered and held.standing()>1,"Cracked glass dislodged")
	check(unbroken.standing()==1 and anchored>0 and wall.standing()==anchored,"Intact body or anchor removed")
	await physics_frame
	var left := 0
	for i in 5:
		for piece in panes[i].chunks:
			check(is_instance_valid(piece) and Chunk.loose.has(piece),"Dangling chunk")
			left+=1
	check(left==Budget.REDUCED,"Pane registry has wrong size")
	print("Retired ",full," full, ",budget.retired-full," additional reduced, ",left," left")
	for node in panes: node.free()
	other.free()
	await physics_frame
	check(Chunk.loose.is_empty(),"Leaked body references on scene exit")
	await settlement()
	if not failed: print("ANKA DEBRIS BUDGET OK")
	quit(int(failed))


# Let Jolt decide which of three real windows have stopped moving.
# Exact counts vary with contact order. Either observer can protect a pane.
func settlement() -> void:
	var ground:=StaticBody3D.new()
	var shape:=CollisionShape3D.new()
	shape.shape=WorldBoundaryShape3D.new()
	ground.add_child(shape)
	root.add_child(ground)
	var budget:=Budget.new()
	var panes:=[sheet(0,110.),sheet(1,110.),sheet(2,110.)]
	var far:=Vector3(0.,2.,45.)
	var start:=0
	var cost:=0
	for i in 600:
		await physics_frame
		var before:=Time.get_ticks_usec()
		var count:=budget.tick(1./60.,panes,far,Vector3.ZERO if i<210 else far,i<210)
		cost+=Time.get_ticks_usec()-before
		if i==209:
			check(not budget.retired,"Camera failed to protect nearby glass")
			start=Chunk.loose.size()
		check(count<=Budget.BATCH,"Too many retirements on one physics tick")
	check(budget.retired>0 and start-budget.retired>=Budget.REDUCED,"No natural cleanup or exceeded cap")
	print("Jolt settled ",start," loose, ",budget.retired," retired over 10 seconds, budget took ",cost," us total")
