extends "yard.gd"
## Fictional low-rise district. Street dimensions and architecture are stand-ins.
## Bake the non-interactive buildings and the backdrop into one vertex-colour mesh.
var batch := SurfaceTool.new()
var cube := BoxMesh.new().get_mesh_arrays()
var facade := StandardMaterial3D.new()
var bold := SystemFont.new()
var avenue := ["HOTEL   SOL","TALLER    77","LA   LUNA","MIRADOR","PAN   Y   CAFÉ","CINE    ROXY"]
var plaster := ["d9ac89","c6d5c4","f3dbb7","ce8972","f1c984","c3c5b8"]
var trim := ["3b665d","8f3f2f","24505c","413c3b","27524f","804b33"]
var palms := SurfaceTool.new()
var blockers := StaticBody3D.new()

func _ready():
	seedling.seed=72
	bold.font_names=PackedStringArray(["Liberation Sans","DejaVu Sans"])
	bold.font_weight=850
	light()
	ground()
	blockers.collision_layer=8
	add_child(blockers)
	batch.begin(Mesh.PRIMITIVE_TRIANGLES)
	palms.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Low pedestrian refuge at the mouth of the side street.
	box(Vector3(-.85,.023,10.8),Vector3(.56,.046,2.96),"c5bfac")
	for i in 6:
		box(Vector3(-.85,.048,9.57+.486*i),Vector3(.56,.005,.46),"cf8c34" if i%2==0 else "373537")
	for side in [-1.,1.]:
		var p:=Vector3(6.9*side,.047,36.)
		box(p,Vector3(3.4,.10,53.),"baafa0")
		solid(p,Vector3(3.4,.10,53.))
		for i in 26:
			var z:=10.5+i*2.
			box(Vector3(5.28*side,.08,z),Vector3(.2,.093,1.984),"b14d36" if i<3 or i>22 else "dad4c9")
			box(Vector3(6.91*side,.098,z+1.),Vector3(3.12,.004,.029),"8c8277")
		for j in 5:
			var at:=Transform3D(Basis(Vector3.UP,-side*PI*.5),Vector3(side*8.44,0,14.9+j*10.8))
			building(at,10.73,2+(j+int(side)+3)%3,(j+int(side)+3)%6)
		for j in 2:
			var x:float=side*(11.17+j*10.35)
			building(Transform3D(Basis(),Vector3(x,0,-.65)),10.31,3+j,(j+int(side)+2)%6)
		for j in 2:
			building(Transform3D(Basis(Vector3.UP,PI),Vector3(side*(13.53+j*10.18),0,9.66)),10.15,2+j,(j+int(side)+1)%6)
		for j in 3:
			palm(Vector3(5.89*side,.1,12.15+j*16.+(1.5 if side>0 else 0.)),7.7+seedling.randf()*2.3)
		palm(Vector3(7.32*side,.0,.49),8.2)
		for i in 2:
			var z:=19.+i*21.
			box(Vector3(side*6.35,4.1,z),Vector3(.17,8.2,.17),"4e403a")
			box(Vector3(side*6.35,7.75,z),Vector3(1.25,.12,.15),"54443c")
			if i==0:
				for x in [-.45,0.,.45]:
					wire(Vector3(side*6.35+x,7.82,z),Vector3(side*6.35+x,7.82,z+21.),.76)
			if side==1.:
				wire(Vector3(-6.35,7.73,z),Vector3(6.35,7.73,z),.78)
	for i in 60:
		var a:=i*TAU/60.
		var h:=seedling.randf_range(6.,38.)
		var loc:=Vector3(sin(a)*87.,h*.5,cos(a)*89.)
		box(loc,Vector3(10.,h,10.),"a2a59e")
		box(loc+Vector3.UP*h*.48,Vector3(10.8,.29,10.8),"746961")
		for j in int(h/3.4):
			if absf(loc.x)>52.:
				box(Vector3(loc.x-signf(loc.x)*5.05,1.99+j*3.4,loc.z),Vector3(.12,1.62,9.5),"63727b")
			else:
				box(Vector3(loc.x,1.99+j*3.4,loc.z-signf(loc.z)*5.05),Vector3(9.5,1.62,.12),"63727b")
	for pair in [[batch,false],[palms,true]]:
		var mat:=StandardMaterial3D.new()
		mat.vertex_color_use_as_albedo=true
		mat.vertex_color_is_srgb=true
		mat.roughness=.82
		if pair[1]: mat.cull_mode=BaseMaterial3D.CULL_DISABLED
		var obj:=MeshInstance3D.new()
		obj.mesh=pair[0].commit()
		obj.material_override=mat
		add_child(obj)

func box(p: Vector3, dimensions: Vector3, tint: String, frame:=Transform3D.IDENTITY):
	var m:=frame.translated_local(p)
	var col:=Color(tint)
	batch.set_color(col)
	for i in cube[Mesh.ARRAY_INDEX]:
		batch.set_normal(m.basis*cube[Mesh.ARRAY_NORMAL][i])
		batch.add_vertex(m*(cube[Mesh.ARRAY_VERTEX][i]*dimensions))

func solid(p: Vector3, size: Vector3, frame:=Transform3D.IDENTITY):
	var shape:=CollisionShape3D.new()
	shape.shape=BoxShape3D.new()
	shape.shape.size=size
	shape.transform=frame.translated_local(p)
	blockers.add_child(shape)

func building(frame: Transform3D, w:float, levels:int, style:int):
	var h:=3.7+levels*3.
	var base: String=plaster[style]
	var mark: String=trim[style]
	box(Vector3(0,h*.5,-3.82),Vector3(w,h,7.54),base,frame)
	solid(Vector3(0,h*.5,-3.82),Vector3(w,h,7.54),frame)
	box(Vector3(0,.24,.014),Vector3(w,.52,.16),mark,frame)
	for x in [-.47,.47]:
		box(Vector3(x*w,h*.5,.02),Vector3(.41,h,.37),"ebdabe",frame)
	for i in levels:
		var y:=5.1+i*3.
		box(Vector3(0,y-1.24,.0),Vector3(w,.2,.33),"eee0c9",frame)
		for j in 4:
			var x:=w*.212*(j-1.5)
			box(Vector3(x,y,.07),Vector3(1.64,2.06,.21),"e0ceb0",frame)
			box(Vector3(x,y,.185),Vector3(1.41,1.81,.03),["364850","243740","54727a"][seedling.randi()%3],frame)
			box(Vector3(x,y-.91,.19),Vector3(1.75,.114,.49),"d0b69a",frame)
			box(Vector3(x,y,.217),Vector3(.045,1.81,.07),"bfb7a4",frame)
			box(Vector3(x,y+.37,.217),Vector3(1.38,.065,.04),"d7c4aa",frame)
			if (style+j+i)%3==0:
				box(Vector3(x,y+.56,.225),Vector3(1.35,.67,.031),"797d74",frame)
			if (style+j)%2==1:
				box(Vector3(x,y-1.,.43),Vector3(1.99,.15,.99),"dec4a4",frame)
				for k in 8:
					box(Vector3(x+(k-3.5)*.25,y-.55,.9),Vector3(.037,.92,.036),mark,frame)
				box(Vector3(x,y-.11,.9),Vector3(1.98,.051,.046),mark,frame)
	box(Vector3(0,h,-3.73),Vector3(w+.08,.31,8.33),"e2d2b3",frame)
	box(Vector3(0,h+.38,-4.),Vector3(w*.48,.84,2.4),"867e68",frame)
	for j in 6:
		var x:=w*.144*(j-2.5)
		box(Vector3(x,1.54,.05),Vector3(w*.14,2.54,.22),["324448","5d695e","3e575d"][j%3],frame)
		box(Vector3(x,1.18,.17),Vector3(w*.14,.124,.04),"9e9884",frame)
		box(Vector3(x,1.63,.175),Vector3(w*.134,.42,.044),mark,frame)
		if j%3==1: box(Vector3(x,1.91,.18),Vector3(.65,.94,.05),"dad1af",frame)
	box(Vector3(0,3.24,.18),Vector3(w*.91,.81,.48),mark,frame)
	sign_at(frame,Vector3(0,3.245,.43),avenue[style],.47,"ffe8c2")
	for j in 18:
		box(Vector3((j-8.5)*w*.05,2.73,.49),Vector3(w*.05,.095,1.09),mark if j%2==0 else "ead6af",frame)
		box(Vector3((j-8.5)*w*.05,2.58,1.),Vector3(w*.05,.25,.08),mark if j%2==0 else "ead6af",frame)

func sign_at(at:Transform3D,p:Vector3,words:String,height:float,ink:String):
	var label:=Label3D.new()
	label.text=words
	label.font=bold
	label.font_size=72
	label.pixel_size=height/54.
	label.outline_size=0
	label.modulate=Color(ink)
	label.transform=at.translated_local(p)
	label.double_sided=false
	label.alpha_cut=Label3D.ALPHA_CUT_DISCARD
	label.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(label)

func beam(a:Vector3,b:Vector3,w:float,tint:String):
	var dir:=(b-a).normalized()
	var ax:=Vector3.RIGHT if absf(dir.y)>.95 else Vector3.UP
	box(Vector3.ZERO,Vector3(w,w,a.distance_to(b)),tint,Transform3D(Basis.looking_at(dir,ax),(a+b)*.5))

func wire(a:Vector3,b:Vector3,sag:float):
	var last:=a
	for i in range(1,13):
		var t:=i/12.
		var p:=a.lerp(b,t)-Vector3.UP*(4.*t*(1.-t)*sag)
		beam(last,p,.019,"312e2b")
		last=p

func palm(at:Vector3,h:float):
	var crown:=at+Vector3(.48,h,.16)
	for i in 12:
		var t:=i/12.
		beam(at.lerp(crown,t),at.lerp(crown,t+.084),.34-.18*t,"694637" if i%2==0 else "806146")
	for i in 20:
		var dir:=Vector3.FORWARD.rotated(Vector3.UP,2.4*i)
		var right:=dir.cross(Vector3.UP)
		var spread:=seedling.randf_range(1.7,3.08)
		var drop:=(i%5)*.59
		var previous:=crown
		for j in range(1,12):
			var t:=j/11.
			var tip:=crown+dir*(spread*t)+Vector3.UP*(3.5*t-(2.27+drop)*t*t)
			var width:=(.13+sin(t*PI)*.37)*seedling.randf_range(.67,1.)
			for s in [-1.,1.]:
				var end:Vector3=tip+right*s*width-Vector3.UP*.26
				palms.set_normal((Vector3.UP+.43*s*right).normalized())
				palms.set_color(Color(["567042","405733","879041","354a35","4b6530"][i%5]))
				for p in [previous,tip,end,end,previous+right*s*width*.9-Vector3.UP*.23,previous]: palms.add_vertex(p)
			previous=tip

func ground():
	var tar:=ShaderMaterial.new()
	tar.shader=preload("pavement.gdshader")
	var im:=Image.new()
	im.load_jpg_from_buffer(FileAccess.get_file_as_bytes("res://assets/walls/coast/bitumen/bitumen_diff.bin"))
	im.generate_mipmaps()
	tar.set_shader_parameter("tar",ImageTexture.create_from_image(im))
	var surface:=block(Vector3(0,-.1,0),Vector3(270,.2,270),"353230")
	surface.material_override=tar
	var floor_body:=StaticBody3D.new()
	var shape:=CollisionShape3D.new()
	shape.shape=BoxShape3D.new()
	shape.shape.size=surface.mesh.size
	floor_body.add_child(shape)
	floor_body.position=surface.position
	add_child(floor_body)

func light():
	var sky:=ProceduralSkyMaterial.new()
	sky.sky_top_color=Color("377ca5")
	sky.sky_horizon_color=Color("f6dfbd")
	sky.ground_horizon_color=Color("b2a78b")
	sky.ground_bottom_color=Color("30323b")
	sky.sky_curve=.26
	var env:=Environment.new()
	env.background_mode=Environment.BG_SKY
	env.sky=Sky.new()
	env.sky.sky_material=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("c8dcf6")
	env.ambient_light_energy=.58
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure=.89
	env.tonemap_white=3.5
	env.fog_enabled=true
	env.fog_density=.0034
	env.fog_light_color=Color("edd5b5")
	env.fog_sky_affect=.03
	var we:=WorldEnvironment.new()
	we.environment=env
	add_child(we)
	var sun:=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-48,17,0)
	sun.light_energy=1.32
	sun.light_color=Color("ffe6c6")
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=53.
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.shadow_bias=.045
	sun.shadow_normal_bias=.65
	add_child(sun)
