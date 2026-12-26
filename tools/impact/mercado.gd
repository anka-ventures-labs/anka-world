extends Node
## godot --script tools/impact/block.gd
## Keys are physical. The test and recorder use the same physics as the player.
const Run := preload("block_run.gd")
const SAVE := "user://mercado-2.save"
const SCRATCH := "user://mercado-test.save"
const DT := 1./60.
var block: Run
var camera := Camera3D.new()
var side: Camera3D
var street_view: SubViewport
var args := OS.get_cmdline_user_args()
var capture := args.has("capture")
var test := args.has("test")
var manual := not (test or capture)
var frames := []
var times := []
var last := 0
var tick := 0
var shot := 0
var out := ""
var failed := false
var checking := {}
var button := {}
var hud: Label
var note := ""
var notice_until := 0
var target := Vector3.ZERO
var duration := 12.
var since_blast := 0.
var fps := 30

func _ready() -> void:
	build.call_deferred()

func build() -> void:
	add_child(camera)
	if capture:
		if args.size()<args.find("capture")+3 or int(args[args.find("capture")+2])<1:
			push_error("Recorder needs a destination folder and a positive frame rate")
			get_tree().quit(1)
			return
		out=args[args.find("capture")+1]
		fps=int(args[args.find("capture")+2])
		for dir in ["main","street"]:
			DirAccess.make_dir_recursive_absolute(out.path_join(dir))
		street_view=SubViewport.new()
		side=Camera3D.new()
		street_view.size=get_viewport().size
		street_view.world_3d=get_viewport().world_3d
		street_view.render_target_update_mode=SubViewport.UPDATE_ALWAYS
		add_child(street_view)
		street_view.add_child(side)
		RenderingServer.frame_post_draw.connect(record_frame)
		if args.has("short"): duration=5.5
	if manual:
		hud=Label.new()
		hud.position=Vector2(22,18)
		hud.add_theme_font_size_override("font_size",17)
		hud.add_theme_constant_override("outline_size",6)
		add_child(hud)
	restart(not manual and not args.has("driver"))
	if test and args.has("driver"):
		var accelerator:=InputEventKey.new()
		accelerator.physical_keycode=KEY_W
		accelerator.pressed=true
		Input.parse_input_event(accelerator)
	if test and args.has("contact"):
		block.crowd[0].who.position=Vector3(0,.02,46.)
	get_tree().physics_frame.connect(step)

func restart(automated:bool,snapshot:={}) -> void:
	if block: block.free()
	notice_until=0
	tick=0
	last=0
	since_blast=0.
	block=Run.new()
	block.sounds.enabled=manual
	block.driving=automated
	block.saved=snapshot
	if not automated: block.launch=0.
	if args.has("brake"): block.stop_early=true
	if args.has("slow"):
		block.start=Vector3(0,0,17.)
		block.launch=7.5
	add_child(block)
	compose(true)

func key(k:Key) -> bool:
	var was:bool=button.get(k,false)
	button[k]=Input.is_physical_key_pressed(k)
	return button[k] and not was

func notice(text:String) -> void:
	note=text
	notice_until=tick+120

func write(path:String) -> bool:
	var file:=FileAccess.open(path,FileAccess.WRITE)
	if not file: return false
	file.store_var(block.snapshot())
	file.close()
	return true

func read_save(path:String) -> Dictionary:
	if not FileAccess.file_exists(path): return {}
	var file:=FileAccess.open(path,FileAccess.READ)
	if not file: return {}
	var data=file.get_var(false)
	return data if data is Dictionary and data.has("cars") and data.has("shop") else {}

func controls() -> void:
	if key(KEY_ESCAPE): get_tree().quit()
	if key(KEY_R): restart(false)
	if key(KEY_D) and Input.is_physical_key_pressed(KEY_SHIFT): restart(true)
	if key(KEY_C):
		shot=(shot+1)%3
		compose(true)
	if key(KEY_F5): notice("Damage saved" if write(SAVE) else "Save failed")
	if key(KEY_F9):
		var data:=read_save(SAVE)
		if data:
			restart(false,data)
			notice("Damage restored")
		else: notice("No saved block")
	hud.text="MERCADO     %03d km/h     %s\nWASD   Drive      Space   Brake      C   Camera      R   Reset      Shift+D   Demo      F5 / F9   Save / Load"%[
		roundi(block.player.linear_velocity.length()*3.6),note if tick<notice_until else ""]
	if block.driving and (Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_SPACE)):
		block.driving=false

func step() -> void:
	if manual: controls()
	if test:
		var now:=Time.get_ticks_usec()
		if last: times.append((now-last)*.001)
		last=now
	tick+=1
	block.step(DT,camera)
	if block.spent: since_blast+=DT
	compose(false)
	if test: verify()

func compose(snap:bool) -> void:
	var driver:=block.player
	var p:=driver.position
	var turn:=Basis(Vector3.UP,driver.rotation.y if not block.driving else 0.)
	var near_shop:=(1.-smoothstep(3.,18.,p.z))*(1.-smoothstep(3.,7.,absf(p.x)))
	if not block.driving and not block.spent:
		near_shop*=smoothstep(.42,.92,turn.z.z)
	var distance:=Vector3(.68,2.52,7.15)
	var follow:=p+turn*distance
	var aim:=p+turn*Vector3(0.,1.0,-4.85)
	follow=follow.lerp(Vector3(-1.38,3.04,10.75),near_shop)
	aim=aim.lerp(Vector3(0.,2.68,-.8),near_shop)
	# Ease the chase camera above the wreck once the vehicle has stopped.
	if near_shop>.98 and block.spent:
		var rise:=smoothstep(.34,6.,since_blast)
		follow+=Vector3(4.25,1.06,-.88)*rise
		aim+=Vector3(0.,-.66,0.)*rise
	var curb:=Vector3(4.60,1.60,9.16)
	var gaze:=Vector3(p.x*.53,1.02,clampf(p.z,0.,34.))
	gaze=gaze.lerp(Vector3(0.,2.43,-.2),near_shop)
	if capture:
		side.position=curb
		side.fov=58.
		side.look_at(gaze)
	if shot==1:
		follow=curb
		aim=gaze
	elif shot==2:
		follow=Vector3(-5.7,6.,9.5)
		aim=Vector3(0.,1.,0.)
	camera.fov=53.
	camera.position=camera.position.lerp(follow,1. if snap else .15)
	target=target.lerp(aim,1. if snap else .19)
	camera.look_at(target)

func record_frame() -> void:
	if tick<=0 or frames.size()>=roundi(duration*fps): return
	var index:=frames.size()
	var info:={"t":block.clock,"speed":block.player.linear_velocity.length(),"traffic":block.traffic.linear_velocity.length(),
		"broken":block.shop.panes.filter(func(p): return p.shattered).size(),"fallen":block.shop.collapsed}
	frames.append(info)
	for pair in [[get_viewport(),"main"],[street_view,"street"]]:
		var img:Image=pair[0].get_texture().get_image()
		img.convert(Image.FORMAT_RGB8)
		if img.save_jpg(out+"/%s/%04d.jpg"%[pair[1],index],.979)!=OK:
			get_tree().quit(1)
			return
	if frames.size()%fps==0: print("frames ",frames.size())
	if frames.size()>=roundi(duration*fps):
		var file:=FileAccess.open(out+"/data.json",FileAccess.WRITE)
		file.store_string(JSON.stringify({"events":block.events,"frames":frames,"fps":fps}))
		file.close()
		get_tree().quit()

func check(ok:bool,why:String) -> void:
	if not ok:
		failed=true
		push_error(why)

func verify() -> void:
	if checking:
		if tick==30:
			check(block.shop.collapsed and block.spent and block.fixtures[0].broken,"Lost structural damage")
			check(block.shop.state().glass==checking.shop.glass,"Repaired glass")
			check(block.player.panels()==checking.cars[0].missing,"Repaired panel")
			check(not block.player.car.wreck.whole(),"Lost crumple")
			check(block.player.position.distance_to(checking.cars[0].pose.origin)<.45,"Moved wreck")
			check(block.fixtures[0].body.transform.origin.distance_to(checking.fixtures[0].poses[0].origin)<.45,"Moved lamp")
			finish()
		return
	if args.has("contact"):
		if tick==90:
			check(block.events.any(func(e): return e.id=="contact"),"Passed through pedestrian")
			check(block.crowd[0].state!=Run.Body.STANDS,"No contact response")
		if tick==720: finish()
		return
	if tick!= (18420 if args.has("soak") else 780): return
	var hits:=block.events.map(func(e): return e.id)
	times.sort()
	print("Headless ms/tick: median %.2f  p95 %.2f  max %.2f"%[times[times.size()/2],times[int(times.size()*.95)],times[-1]])
	print("Stop ",block.player.position," speed ",block.player.linear_velocity.length())
	if args.has("driver"):
		check("lamp" in hits and "glass" in hits and block.spent,"Throttle failed to reach the shop")
		finish()
		return
	if args.has("brake") or args.has("slow"):
		check(not block.spent and not block.shop.collapsed,"False detonation")
		check(block.shop.panes[0].shattered==args.has("slow") and block.shop.state().glass.count(2)==int(args.has("slow")),"Unexpected glass outcome")
		finish()
		return
	check("mirror-fr" in hits and "mirror-fl" in hits,"Missed mirror contact")
	check("lamp" in hits and "glass" in hits and hits.find("glass")<hits.find("blast"),"Wrong contact order")
	check("fire" in hits and "bin" in hits and "fence" in hits,"Missing secondary damage")
	check("brake" in hits and block.traffic.linear_velocity.length()<.1,"Traffic did not stop")
	# A late drum rupture can leave one runner beyond the pressure radius.
	var exposed:=block.blast_ranges.filter(func(d): return d<7.4).size()
	check(block.blast_ranges.size()==2 and exposed>0 and hits.count("fall")==exposed,"Blast range response")
	check(hits.count("recovered")==exposed and block.crowd.all(func(body): return body.state==Run.Body.STANDS),"Pedestrians failed to recover")
	check(block.spent and block.shop.collapsed and block.shop.state().glass.count(2)==6,"Incomplete facade failure")
	check(write(SCRATCH),"Cannot write test save")
	checking=read_save(SCRATCH)
	if checking.is_empty():
		check(false,"Cannot read test save")
		finish()
		return
	restart(false,checking)

func finish() -> void:
	if not failed: print("ANKA BLOCK OK")
	get_tree().quit(1 if failed else 0)
