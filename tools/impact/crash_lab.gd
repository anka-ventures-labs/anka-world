extends Node
const Trial:=preload("trial.gd")
const Drive:=preload("return_drive.gd")
const Aftermath:=preload("aftermath.gd")
const MODES:=Trial.TYPES+["return"]
const SECONDS:=Trial.SECONDS+[7.5]
const Rig:=preload("trial_camera.gd")
const DT:=1./60.
const CLOSE:=1.7
const TITLES:=["Parking contact","Concrete pillar","Cross traffic","Through the storefront","Fuel and fire","Motorway queue","Two impacts"]
var argv:=OS.get_cmdline_user_args()
var capture:=argv.has("record")
var test:=argv.has("check")
var controlled:=not capture and not test
var inside:=false
var modern:=argv.has("five") or (controlled and not argv.has("four"))
var which:=6 if controlled else 0
var message:=""
var show_until:=0
var run:Trial
var cam:=Rig.new()
var frames:=[]
var tick:=0
var times:=[]
var last:=0
var hud:Label
var controls:Label
var folder:=""
var fps:=30
var inspect:=false
var close_start:=0.
var reduced:=false
var failed:=false
var credits:Label
var worst:=0.
var worst_at:=0

func _ready() -> void:
	build.call_deferred()

func build() -> void:
	for i in MODES.size():
		if argv.has(MODES[i]): which=i
	add_child(cam)
	reduced=argv.has("low")
	if capture:
		var k:=argv.find("record")
		if argv.size()<=k+2 or int(argv[k+2])<=0:
			push_error("record needs output directory and frame rate")
			get_tree().quit(1)
			return
		inside=argv.has("inside") and MODES[which]=="shop"
		folder=argv[k+1].path_join("inside" if inside else MODES[which])
		fps=int(argv[k+2])
		DirAccess.make_dir_recursive_absolute(folder)
		RenderingServer.frame_post_draw.connect(draw)
	if controlled:
		hud=badge(18)
		controls=badge(15)
		credits=badge(15)
		credits.text="VEHICLE MODELS     /     F1 to close"
		for source in [Trial.VOLVO,Trial.ROVER]:
			var text:=FileAccess.get_file_as_string(source+"/CREDITS.md")
			credits.text+="\n\n"+text.trim_prefix("# Credits\n\n").get_slice("\nTaken from",0)
		credits.text+="\n\nScaled, simplified, repainted and rigged for Atum World."
		credits.visible=false
		layout()
		get_viewport().size_changed.connect(layout)
	begin()
	get_tree().physics_frame.connect(step)

func badge(size_px:int) -> Label:
	var label:=Label.new()
	var style:=StyleBoxFlat.new()
	style.bg_color=Color("10161be8")
	style.border_color=Color("ff9b56")
	style.border_width_left=4
	style.set_content_margin_all(10.)
	style.content_margin_left=16.
	label.add_theme_stylebox_override("normal",style)
	label.add_theme_font_size_override("font_size",size_px)
	label.add_theme_color_override("font_color",Color("f1f3ee"))
	label.mouse_filter=Control.MOUSE_FILTER_IGNORE
	add_child(label)
	return label

func layout() -> void:
	var size:=get_viewport().get_visible_rect().size
	hud.position=Vector2(16,16)
	var narrow:=size.x<1010.
	controls.text="1–7  Trial     R  Restart     V  Compare     WASD  Drive     Space  Brake"
	controls.text+="\n" if narrow else "     "
	controls.text+="C  View     I  Inspect     B  Driver     L  Effects"
	controls.text+="\n" if size.x<1180. and not narrow else "     "
	controls.text+="F5  Save     F9  Load     F1  Credits"
	controls.reset_size()
	controls.position=Vector2(16,size.y-controls.size.y-16)
	credits.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	credits.position=Vector2(16,78)
	credits.size=Vector2(minf(size.x-32.,1080.),0.)

func begin() -> void:
	if run: run.free()
	cam.fresh=true
	cam.view=3 if inside else 0
	inspect=false
	tick=0
	last=0
	run=Drive.new() if MODES[which]=="return" else Trial.new()
	show_until=0
	run.generation5=modern
	run.sounds.enabled=controlled
	run.mode=MODES[which]
	run.detail=not reduced
	add_child(run)
	compose()

func compose() -> void:
	if run is Drive and cam.view==0: run.frame(cam,inspect)
	else: cam.compose(run,inspect,(run.clock-close_start)/CLOSE)

func notice(text:String) -> void:
	message=text
	show_until=tick+140

func load_damage() -> void:
	var saved:=Aftermath.read()
	if saved.is_empty():
		notice("No saved scene")
		return
	which=MODES.find(saved.mode)
	modern=true
	begin()
	if Aftermath.restore(run,saved):
		cam.view=1
		cam.fresh=true
		compose()
		notice("Damage restored")
	else:
		begin()
		notice("Incompatible save")

func _input(event:InputEvent) -> void:
	if not controlled or not run or not event is InputEventKey or not event.pressed or event.echo: return
	var key:int=event.physical_keycode
	if key>=KEY_1 and key<=KEY_7:
		which=key-KEY_1
		begin()
	elif key==KEY_R: begin()
	elif key==KEY_V:
		modern=not modern
		begin()
	elif key==KEY_F5:
		if not modern: notice("Save is available in 5.0")
		else: notice("Damage saved" if Aftermath.save(run,MODES[which]) else "Save failed")
	elif key==KEY_F9: load_damage()
	elif key==KEY_B:
		if not modern:
			notice("Driver view is available in 5.0")
			return
		cam.view=4 if cam.view!=4 else 0
		cam.fresh=true
		inspect=false
	elif key==KEY_ESCAPE: get_tree().quit()
	elif key==KEY_C:
		cam.view=0 if cam.view==4 else (cam.view+1)%(4 if run.mode=="shop" else 3)
		cam.fresh=true
		inspect=false
	elif key==KEY_I:
		cam.view=0
		inspect=not inspect
		close_start=run.clock
	elif key==KEY_F1:
		credits.visible=not credits.visible
		controls.visible=not credits.visible
	elif key==KEY_L:
		reduced=not reduced
		run.detail=not reduced
	elif key in [KEY_W,KEY_A,KEY_S,KEY_D,KEY_SPACE]:
		run.driving=false
		inspect=false
		if cam.view==0:
			cam.view=1
			cam.fresh=true

func step() -> void:
	if test:
		var now:=Time.get_ticks_usec()
		if last:
			var elapsed:=(now-last)*.001
			times.append(elapsed)
			if elapsed>worst:
				worst=elapsed
				worst_at=tick
		last=now
	tick+=1
	run.step(DT,cam)
	if controlled:
		var state:="Demo" if run.driving else "Manual"
		if run is Drive and run.driving: state=run.pedal
		hud.text="ATUM %s    /    %02d    %s      %03d km/h      %s"%[
			"5.0" if modern else "4.0",which+1,TITLES[which],roundi(run.player.linear_velocity.length()*3.6),state]
		if reduced: hud.text+="     Low FX"
		var status:=""
		if modern:
			var motor:=run.player.mechanics
			if run.player.car.wreck.limits().dead: status="Drive cut"
			elif motor.power<.995: status="Power %d%%"%roundi(motor.power*100.)
			if motor.loose: status+="     Wheel lost"
		if run is Drive and run.gauge>=-.001:
			status+="     Front shortened %d cm"%roundi(run.gauge*100.)
		if tick<show_until: status=message
		if status: hud.text+="\n"+status.strip_edges()
		hud.reset_size()
	else:
		close_start=SECONDS[which]
		inspect=tick>roundi(close_start*60.)
	compose()
	if test and tick>=roundi((SECONDS[which]+CLOSE)*60.): verify()

func draw() -> void:
	var n:=frames.size()
	var count:=roundi((3.2 if inside else SECONDS[which]+CLOSE)*fps)
	if tick<=0 or n>=count: return
	var image:=get_viewport().get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	if image.save_jpg(folder+"/%04d.jpg"%n,.973)!=OK:
		get_tree().quit(1)
		return
	var crush:=0.
	var tyres:=0
	for shell in run.cars:
		tyres+=shell.car.wreck.flat.size()
		for d in shell.car.wreck.depth: crush=maxf(crush,d)
	frames.append({"t":run.clock,"speed":run.player.linear_velocity.length(),"crush":crush,"tyres":tyres,
		"inspect":inspect,"cars":run.impacted.size(),"glass":run.shop.panes.filter(func(g):return g.shattered).size() if run.shop else 0})
	if frames.size()==count:
		var file:=FileAccess.open(folder+"/data.json",FileAccess.WRITE)
		file.store_string(JSON.stringify({"events":run.events,"frames":frames,"fps":fps,"title":TITLES[which]}))
		file.close()
		get_tree().quit()

func check(ok:bool,issue:String) -> void:
	if not ok:
		failed=true
		push_error(issue)

func verify() -> void:
	var hits:=run.events.map(func(e): return e.id)
	var depth:float=run.player.car.wreck.depth[0]
	times.sort()
	print("TIMING ",MODES[which]," ms/tick  median %.2f  p95 %.2f  max %.2f  at %.2fs"%[times[times.size()/2],times[int(.95*times.size())],worst,worst_at*DT])
	print("Player crush %.3f m, damaged %d, panels "%[depth,run.impacted.size()],run.player.panels())
	check("impact" in hits and run.peak>1000.,"Missing collision")
	check(run.residue.used>0 or run.mode=="parking","Missing road traces")
	for car in run.cars: check(car.position.is_finite() and car.linear_velocity.is_finite(),"Divergent chassis")
	match MODES[which]:
		"return":
			check(run.repeat_ok(modern),"Second impact or deformation missing")
		"parking":
			check(depth>.005 and depth<.26 and run.player.car.wreck.flat.is_empty() and not "blast" in hits,"Parking response")
		"pillar":
			check(depth>.6 and "wheel-fr" in run.player.car.wreck.flat,"Pillar corner not crushed")
			check("scrape" in hits and "leak" in hits and run.player.dangling.size()>0,"Latch, bumper or cooling damage missing")
			if modern: check(run.player.mechanics.loose.has("wheel-fr"),"Hub did not release")
		"crossing":
			check(run.impacted.size()>=2 and absf(run.player.rotation.y)>1. and maxf(run.traffic.car.wreck.depth[2],run.traffic.car.wreck.depth[3])>.2,"Side response")
		"shop":
			check(run.shop.panes[0].shattered and not run.shop.collapsed and not "blast" in hits and run.player.position.z<0.,"Storefront penetration")
			check(depth>.22 and "concrete" in hits,"Rear impact obscured by fragments")
			check("swerve" in hits and ("evade" if modern else "dive") in hits and run.shop.fixtures.any(func(f): return not f.freeze),"Interior or reaction missing")
		"fuel":
			check(run.secondary and hits.count("blast")==2 and "fire" in hits and hits.find("fire")<hits.find("secondary"),"No secondary fire")
			check(run.shop.collapsed and run.shop.state().glass.count(2)>2,"Building damage")
		"queue":
			check(run.impacted.size()==5 and run.swerving,"Chain or steering failed")
	if not failed: print("ANKA TRIAL OK ",MODES[which]," v5 ",modern)
	get_tree().quit(1 if failed else 0)
