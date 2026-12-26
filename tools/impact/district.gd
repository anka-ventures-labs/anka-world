extends "stunts.gd"
## Add the same window and structure components used by the game to the yard.
const Pane := preload("res://addons/anka_world/breaking/pane.gd")
var panes := []
var boxes := []
var impactor: RigidBody3D
var workers := false
var first_break := -1
var marks := 0
var peak := 0
var last_us := 0
var time_samples := []
var stage := 0

func build():
	workers = args.has("workers") and mode=="house"
	root.add_child(yard)
	root.add_child(camera)
	root.add_child(fx)
	lands.free()
	if mode!="freight": body.free()
	root.msaa_3d=Viewport.MSAA_2X
	match mode:
		"house": house()
		"freight": freight()
		"window": shop()
		"timber": timber_test()
		_: quit(2); return
	compose()
	if not testing: RenderingServer.frame_post_draw.connect(draw)
	physics_frame.connect(step)

func pane(p: Vector3, size: Vector2):
	var glass = Pane.new(size, 42 + panes.size())
	glass.position = p
	glass.threaded = workers
	root.add_child(glass)
	panes.append(glass)
	return glass

func shop():
	for x in [-3.24, 3.24]:
		yard.block(Vector3(x,1.6,-.17),Vector3(3.66,3.2,.28),"bca181",true)
	yard.block(Vector3(0,.264,-.17), Vector3(3,.52,.28),"927251",true)
	yard.block(Vector3(0,2.88,-.17), Vector3(3,.66,.28),"b68e68",true)
	for s in [-1,1]:
		yard.block(Vector3(s*1.351,1.55,0),Vector3(.102,2.05,.18),"37464b",true)
		yard.block(Vector3(0,1.55+s*1.0,0),Vector3(2.8,.1,.18),"334246",true)
		yard.block(Vector3(s*1.313,1.55,.089),Vector3(.023,1.96,.02),"afbec3",true)
		yard.block(Vector3(0,1.55+s*.961,.089),Vector3(2.65,.022,.02),"b6c6c7",true)
	yard.block(Vector3(0,.44,.05),Vector3(3.05,.12,.44),"d7c3a3",true)
	yard.block(Vector3(0,1.52,-4),Vector3(10,3.3,.2),"263c48")
	yard.block(Vector3(0,2.95,-2),Vector3(9,.2,4),"152331",true)
	yard.block(Vector3(0,.56,-2.6),Vector3(5,1.12,.9),"6e4532",true)
	yard.block(Vector3(0,1.13,-2.6),Vector3(5,.07,.99),"ca995f",true)
	for i in 8:
		var x := i*.47-1.9
		yard.block(Vector3(x,1.36,-2.64),Vector3(.3,.38,.3),["e4a739","c75b2c","657d77"][i%3],true)
		yard.block(Vector3(x,1.38,-2.48),Vector3(.23,.12,.01),"d1bd97")
	for i in 3:
		yard.block(Vector3(i*1.8-1.6,2.7,-2.5),Vector3(1.25,.045,.14),"ffe5bc")
	pane(Vector3(0,.6,0),Vector2(2.6,1.9))

func wall_finish() -> Material:
	var mat := ShaderMaterial.new()
	var sh := Shader.new()
	sh.code = """shader_type spatial;
	varying vec3 rest;
	void vertex(){rest=VERTEX;}
	void fragment(){
		vec2 uv=rest.xy/vec2(.53,.265);
		uv.x+=.5*mod(floor(uv.y),2.);
		vec2 edge=abs(fract(uv)-.5);
		float g=1.-smoothstep(.46,.5,max(edge.y,edge.x*.97));
		float r=fract(sin(dot(floor(uv), vec2(25.33,7.94)))*4283.1);
		ALBEDO=mix(vec3(.414,.31,.249),mix(vec3(.33,.091,.044),vec3(.62,.24,.12),r),g);
		ROUGHNESS=.88;
	}"""
	mat.shader=sh
	return mat

func house():
	var holes := []
	for x in [-2.12,0.,2.12]:
		for y in [.53,3.71]:
			var opening := Rect2(x-.795,y,1.59,1.855)
			holes.append(opening)
			pane(Vector3(x,y,-.08),opening.size)
	var parts := Wall.blocks(Vector3(7.42,6.36,.265),Vector2(.53,.265),holes)
	# The lintels, window ledges, cornice and floor beams share the masonry graph.
	for opening in holes:
		for y in [opening.position.y-.066,opening.end.y+.066]:
			parts.append({"place":Transform3D(Basis(),Vector3(opening.get_center().x,y,.082)),"size":Vector3(1.79,.132,.164)})
	for level in [3.18,6.36]:
		for i in 7:
			parts.append({"place":Transform3D(Basis(),Vector3((i-3)*1.06,level-.112,.104)),"size":Vector3(1.06,.224,.208)})
			parts.append({"place":Transform3D(Basis(),Vector3((i-3)*1.06,level-.112,-1.925)),"size":Vector3(1.06,.224,3.32)})
	for s in [-1,1]:
		var side := Wall.blocks(Vector3(3.18,6.36,.265),Vector2(.795,.53))
		for part in side:
			part.place=Transform3D(Basis(Vector3.UP,s*PI*.5),Vector3(s*3.71,0,-1.855))*part.place
			parts.append(part)
	var rear := Wall.blocks(Vector3(7.42,6.36,.265),Vector2(1.06,.53))
	for part in rear:
		part.place.origin.z-=3.585
		parts.append(part)
	wall=Wall.new("brick",parts,194)
	wall.fixed=func(at): return at.y<.01
	wall.bending=true
	wall.skin=wall_finish()
	wall.inside=yard.finish("c69a6f")
	wall.mortar=yard.finish("726958")
	configure(wall,8)
	intact=wall.standing()
	burst_at=Vector3(-1.04,1.08,-1.24)

func configure(thing:Wall, cap:int):
	thing.layer=4
	thing.mask=7
	thing.threaded=workers
	thing.most=cap
	thing.fragmentation=true
	thing.broke.connect(broke)
	root.add_child(thing)

func broke(_p:Vector3,_material:String,_energy:float,_pieces:int):
	if first_break<0: first_break=f
	marks+=1

func timber_test():
	# An unrestrained impactor. Its contacts are the only source of damage.
	var crate := Wall.new("wood", Wall.crate(Vector3(1.16,.91,.86),.023,5),11)
	crate.lies=true
	crate.position=Vector3(0,.46,0)
	var timber:=ShaderMaterial.new()
	timber.shader=preload("crate.gdshader")
	timber.set_shader_parameter("dye",Color("bd9058"))
	crate.skin=timber
	crate.inside=yard.finish("ebc584")
	configure(crate,12)
	boxes.append(crate)
	var ram := RigidBody3D.new()
	ram.mass=840.
	ram.collision_layer=2
	ram.collision_mask=5
	ram.continuous_cd=true
	ram.position=Vector3(.21,.424,5.2)
	var edge:=CollisionShape3D.new()
	edge.shape=SphereShape3D.new()
	edge.shape.radius=.295
	ram.add_child(edge)
	var steel:=MeshInstance3D.new()
	steel.mesh=SphereMesh.new()
	steel.mesh.radius=.295
	steel.mesh.height=.59
	steel.material_override=yard.finish("263647")
	steel.material_override.roughness=.22
	steel.material_override.metallic=.8
	ram.add_child(steel)
	var stripe:=MeshInstance3D.new()
	stripe.mesh=TorusMesh.new()
	stripe.mesh.inner_radius=.265
	stripe.mesh.outer_radius=.298
	stripe.material_override=yard.finish("e88b28")
	stripe.rotation.z=PI*.5
	ram.add_child(stripe)
	root.add_child(ram)
	ram.freeze=true
	impactor=ram
	var barrier := StaticBody3D.new()
	var back := CollisionShape3D.new()
	back.shape=BoxShape3D.new()
	back.shape.size=Vector3(2.92,1.08,.42)
	barrier.add_child(back)
	barrier.position=Vector3(0,.54,-1.46)
	root.add_child(barrier)
	yard.block(barrier.position,back.shape.size,"8b8e90",true)
	for i in 10:
		yard.block(Vector3(.292*(i-4.5),1.083,-1.46),Vector3(.292,.03,.418),"302826" if i%2 else "d1952a")


func freight():
	var view=vehicle("a03924",Vector3(-.2,0,20.37))
	root.add_child(body)
	body.breakable_mask=4
	body.collision_mask=7
	body.collision_layer=2
	body.take(view,Vector3(0,0,-17.6),1980.)
	body.collision.connect(struck_ground)
	for i in 5:
		var w=Wall.new("wood",Wall.crate(Vector3(1.16,.91,.86),.023,5),11+i)
		w.lies=true
		w.position=Vector3((i%3-1)*1.21 + (.53 if i>=3 else 0.),.46+(.925 if i>=3 else 0.),0.)
		var timber:=ShaderMaterial.new()
		timber.shader=preload("crate.gdshader")
		timber.set_shader_parameter("dye",Color(["bd7b41","bd915c","af713b"][i%3]))
		w.skin=timber
		w.inside=yard.finish("edd2a2")
		configure(w,6)
		boxes.append(w)
	for x in [-3.6,3.6]:
		yard.block(Vector3(x,.06,0),Vector3(.24,.12,6.4),"e1ae53",true)

func step():
	var now:=Time.get_ticks_usec()
	if last_us>0: time_samples.append((now-last_us)*.001)
	last_us=now
	match mode:
		"house":
			if f==60:
				fx.go(burst_at)
				wall.blast(burst_at,30.,65000000.)
				for g in panes:
					var ray:Vector3=g.position+Vector3.UP*.8-burst_at
					g.strike(g.position+Vector3.UP*.8,ray.normalized(),17000./ray.length_squared())
			peak=maxi(peak,wall.chunks.size())
			if f%30==0: print("standing ",f," ",wall.standing(),"/",intact," chunks ",wall.chunks.size())
		"window":
			var at:Vector3=panes[0].position+Vector3(-.27,1.1,0.)
			if f==24:
				panes[0].strike(at,Vector3.FORWARD,25.)
				if panes[0].cracked and not panes[0].shattered: stage=1
			if f==60:
				panes[0].strike(at,Vector3.FORWARD,500.)
				if stage==1 and panes[0].shattered: stage=2
		"timber":
			if f==51:
				impactor.freeze=false
				impactor.linear_velocity=Vector3(0,0,-31.)
			peak=maxi(peak,boxes[0].chunks.size())
			if f%15==0: print("pieces ",f," ",peak," ball ",impactor.position," timber ",boxes[0].chunks[0].middle())
		"freight":
			if f>=73: body.brake=1.
			if f%30==0: print("body ",f," ",body.position," ",body.linear_velocity)
			var pieces:=0
			for w in boxes: pieces+=w.chunks.size()
			peak=maxi(peak,pieces)
	if not testing:
		fx.tick(dt)
		for fn in shadows: fn.call()
		for car in cars: car.show_at(dt,camera)
		compose()
	f+=1
	if f>(360 if mode=="house" else 240): finish()

func finish():
	var ok:=false
	match mode:
		"house": ok=first_break>=60 and wall.standing()<intact*.8 and peak>10
		"freight": ok=first_break>=55 and first_break<=73 and peak>10 and body.position.z<0.
		"window": ok=stage==2
		"timber": ok=first_break>=58 and first_break<65 and peak>8
	time_samples.sort()
	print("END ",mode," step ",first_break," events ",marks," peak ",peak," stages ",stage," median/p95/max ms ",time_samples[time_samples.size()/2]," ",time_samples[int(.95*time_samples.size())]," ",time_samples[-1])
	if not ok: push_error("Unexpected district result "+mode)
	elif testing: print("ANKA DISTRICT OK ",mode)
	quit(int(not ok))

func compose():
	var t := minf(f/60.,4.8)
	match mode:
		"house":
			camera.fov=33.
			camera.position=Vector3(7.15-t*.58,4.6+t*.46,13.6)
			camera.look_at(Vector3(0,2.89-.8*smoothstep(1.,3.,t),-.72))
		"window":
			camera.fov=34.
			camera.position=Vector3(-1.2+.42*t,1.71,3.83)
			camera.look_at(Vector3(0,1.55,0))
		"timber":
			camera.fov=32.+12.*smoothstep(.89,1.35,t)
			var middle: Vector3 = boxes[0].chunks[0].middle()
			var z:float=middle.z*.76
			camera.position=Vector3(3.13+.42*t,1.2+.42*t,1.62+z)
			camera.look_at(Vector3(.18,clampf(.19+middle.y*.75,.50,2.25),z))
		"freight":
			camera.fov=34.
			var z:=minf(1.2,body.position.z)*.76
			camera.position=Vector3(7.4,2.03,-4.9+z)
			camera.look_at(Vector3(-.28,1.,z-.36))
