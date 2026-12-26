extends SceneTree
## Fixed-step evidence harness, shared with the archived 4.0 project.
const Drive := preload("return_drive.gd")
const Trial := preload("trial.gd")
const Rig := preload("trial_camera.gd")
const LENGTH := {"return":7.5,"pillar":4.6,"inside":3.2,"belt":2.6,"shop":5.2,"fuel":8.,"crossing":5.,"queue":5.1}
var cam:=Rig.new()
var run
var frames:=[]
var mode:String
var folder:=""
var steps:=0
var modern:=false
var fps:=30
var args:=OS.get_cmdline_user_args()
var elapsed:=[]
var before:=0

func _initialize() -> void:
	go.call_deferred()

func go() -> void:
	mode=args[0]
	modern=args.has("five")
	root.add_child(cam)
	run=Drive.new() if mode in ["return","belt"] else Trial.new()
	run.mode="shop" if mode=="inside" else mode
	if mode=="inside": cam.view=3
	if mode=="belt": cam.view=4
	if modern: run.generation5=true
	run.detail=not args.has("low")
	run.sounds.enabled=false
	root.add_child(run)
	compose()
	if args.has("record"):
		folder=args[args.find("record")+1].path_join(mode)
		DirAccess.make_dir_recursive_absolute(folder)
		RenderingServer.frame_post_draw.connect(capture)
	physics_frame.connect(step)

func compose() -> void:
	if mode=="return": run.frame(cam)
	else: cam.compose(run,false,0.)

func step() -> void:
	if before: elapsed.append(Time.get_ticks_usec()-before)
	before=Time.get_ticks_usec()
	steps+=1
	run.step(1./60.,cam)
	compose()
	if folder.is_empty() and steps>=roundi(LENGTH[mode]*60.): finish()

func capture() -> void:
	if steps<1 or frames.size()>=roundi(LENGTH[mode]*fps): return
	var shot:=root.get_texture().get_image()
	shot.convert(Image.FORMAT_RGB8)
	if shot.save_jpg(folder+"/%04d.jpg"%frames.size(),.968)!=OK:
		quit(1)
		return
	var car=run.player
	var row:={"t":run.clock,"speed":car.linear_velocity.length(),"position":var_to_str(car.position),
		"crush":car.car.wreck.depth[0],"glass":run.shop.panes.filter(func(g): return g.shattered).size() if run.shop else 0,
		"panels":car.panels(),"hits":run.impacted.size()}
	if mode=="return":
		row.gauge=run.gauge
		row.pedal=run.pedal
		row.strikes=run.pulses.size()
		row.travel=run.retreat
	if modern:
		row.head=run.reactions.head.length()
		row.missing=car.mechanics.loose.size()
		row.power=car.mechanics.power
	frames.append(row)
	if frames.size()>=roundi(LENGTH[mode]*fps):
		var file:=FileAccess.open(folder+"/data.json",FileAccess.WRITE)
		file.store_string(JSON.stringify({"events":run.events,"frames":frames,"fps":fps,"mode":mode,"v5":modern}))
		file.close()
		finish()

func finish() -> void:
	elapsed.sort()
	print("END ",mode," modern ",modern," at ",run.player.position," crush ",run.player.car.wreck.depth,
		" contacts ",run.impacted.size()," pieces ",run.player.panels()," timings us ",elapsed[elapsed.size()/2]," ",elapsed[int(.95*elapsed.size())]," ",elapsed.back())
	var ok:bool=run.peak>1000. and run.player.position.is_finite()
	if mode=="return":
		print("RETURN ",run.pulses," actual loss ",run.gauge," backed up ",run.retreat)
		ok=ok and run.repeat_ok(modern)
	if not ok: push_error("Incomplete run "+mode)
	else: print("PROOF OK ",mode)
	quit(int(not ok))
