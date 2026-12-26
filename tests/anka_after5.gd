extends SceneTree
## godot --headless --fixed-fps 60 --script tests/anka_after5.gd
const After := preload("res://tools/impact/aftermath.gd")
const Trial := preload("res://tools/impact/trial.gd")
const ReturnDrive := preload("res://tools/impact/return_drive.gd")
var failed:=false
var path:="user://after5-test-%d.save"%OS.get_process_id()

func _initialize() -> void: run.call_deferred()

func check(ok:bool,message:String) -> void:
	if ok: return
	failed=true
	push_error(message)

func build(mode:String) -> Trial:
	var game:=ReturnDrive.new() if mode=="return" else Trial.new()
	game.generation5=true
	game.mode=mode
	game.detail=false
	game.sounds.enabled=false
	root.add_child(game)
	return game

func run() -> void:
	var cam:=Camera3D.new()
	cam.position=Vector3(2.1,4.,8.)
	root.add_child(cam)
	check(After.read(path).is_empty(),"Missing file accepted")
	var game:=build("return")
	check(not After.save(game,"pillar",path),"Accepted incorrect mode for return drive")
	check(After.save(game,"return",path) and After.read(path).get("mode")=="return","Return drive became ordinary pillar scene")
	game.free()
	await process_frame
	game=build("fuel")
	check(not After.restore(game,After.read(path)) and game.driving,"Wrong layout mutated a live trial")
	for i in 345:
		await physics_frame
		game.step(1./60.,cam)
	var shell:=game.player
	# Deliberately overload the rear suspension as the scene settles.
	shell.mechanics.impact(shell,shell.wheels["wheel-rl"].at,Vector3.RIGHT,410000.)
	for i in 15:
		await physics_frame
		game.step(1./60.,cam)
	var pos:=shell.global_transform
	var depth:=shell.car.wreck.depth.duplicate()
	var panels:=shell.panels()
	var wheel:RigidBody3D=shell.mechanics.loose.get("wheel-rl")
	var wheel_at:=wheel.global_transform if wheel else Transform3D.IDENTITY
	var glass:Array=game.shop.state().glass
	var fixtures:=game.fixtures.map(func(obj): return obj.broken)
	var count:=game.residue.used
	var marks:=game.residue.tracks.duplicate(true)
	var burns:=game.heat._marks.size()
	check(game.spent and game.secondary and game.shop.collapsed and true in fixtures,"Incomplete fuel scene")
	check(depth[0]>.2 and panels and wheel and count>0 and burns>0,"Insufficient damage, tracks or scorch marks")
	check(After.save(game,"fuel",path),"Failed to replace previous save")
	var file:=FileAccess.open(path,FileAccess.READ_WRITE)
	print("Save bytes ",file.get_length()," marks ",count," burns ",burns," panels ",panels)
	var data:=After.read(path)
	file.seek_end(-1)
	var byte:=file.get_8()
	file.seek_end(-1)
	file.store_8(byte^1)
	file.close()
	check(After.read(path).is_empty(),"Corrupt file accepted")
	DirAccess.remove_absolute(path)
	game.free()
	await process_frame
	game=build("fuel")
	check(data.get("mode")=="fuel" and After.restore(game,data),"Failed to load valid save")
	shell=game.player
	check(not game.driving and shell.linear_velocity.is_zero_approx() and shell.global_transform.is_equal_approx(pos),"Replayed launch or moved wreck")
	check(shell.skin.active and shell.car.wreck.depth==depth and shell.panels()==panels,"Crush, collision skin or panels lost")
	wheel=shell.mechanics.loose.get("wheel-rl")
	check(wheel and wheel.global_transform.is_equal_approx(wheel_at) and wheel.angular_velocity.is_zero_approx(),"Wheel reattached, shifted or still spinning")
	check(game.shop.state().glass==glass and game.shop.collapsed and game.fixtures.map(func(obj): return obj.broken)==fixtures,"Glass, collapse or street furniture reset")
	check(not is_instance_valid(game.drum) and not is_instance_valid(game.second) and game.heat._fires.is_empty(),"Replayed fuel or fire")
	check(game.residue.tracks==marks,"Moved or recoloured tracks on reload")
	check(game.heat._marks.size()==burns and game.residue.marks.visible_instance_count==mini(count,game.residue.TRACKS),"Lost road marks")
	for i in 10:
		await physics_frame
		game.step(1./60.,cam)
	check(game.reactions.peak<.05 and not game.events.any(func(e): return e.id in ["blast","smoke","short"]),"Replayed launch or effects")
	game.free()
	await process_frame
	if not failed: print("ANKA AFTER5 OK")
	quit(int(failed))
