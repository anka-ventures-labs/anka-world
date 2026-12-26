extends "block_set.gd"
## Invented addition to the Mercado district. All layout and structure dimensions
## are stand-ins. Striping follows nominal 3.6 m motorway lanes and 2.6 m bays.
var layout: String
var pillar:=Vector3(.46,0.,0.)

func _ready() -> void:
	if layout in ["shop","fuel","crossing"]:
		super._ready()
	else:
		seedling.seed=309
		bold.font_names=PackedStringArray(["Liberation Sans","DejaVu Sans"])
		bold.font_weight=800
		light()
		ground()
		blockers.collision_layer=8
		add_child(blockers)
		batch.begin(Mesh.PRIMITIVE_TRIANGLES)
		palms.begin(Mesh.PRIMITIVE_TRIANGLES)
		# A long road needs a different marking layout without the intersection.
		for obj in get_children():
			if obj is MeshInstance3D and obj.material_override is ShaderMaterial:
				var road:=ShaderMaterial.new()
				road.shader=preload("freeway.gdshader")
				road.set_shader_parameter("tar",obj.material_override.get_shader_parameter("tar"))
				road.set_shader_parameter("freeway",layout=="queue")
				obj.material_override=road
		if layout=="queue": highway()
		else: parking()
		for s in [-1.,1.]:
			for i in 14:
				var h:=seedling.randf_range(6.,39.)
				var p:=Vector3(s*seedling.randf_range(38.,56.),h*.5,i*15.-100.)
				var c:String=["a49f94","b5b8b8","ccaf99","d8d2b8","939b9e"][i%5]
				box(p,Vector3(10.,h,12.),c)
				for j in int(h/3.25):
					box(Vector3(p.x,2.+j*3.25,p.z),Vector3(10.14,1.52,12.13),"52616a")
					box(Vector3(p.x,1.25+j*3.25,p.z),Vector3(10.38,.14,12.38),"ddd1b9")
		for trio in [[batch,false],[palms,true]]:
			var obj:=MeshInstance3D.new()
			var mat:=StandardMaterial3D.new()
			mat.vertex_color_use_as_albedo=true
			mat.vertex_color_is_srgb=true
			mat.roughness=.85
			if trio[1]: mat.cull_mode=BaseMaterial3D.CULL_DISABLED
			obj.material_override=mat
			obj.mesh=trio[0].commit()
			add_child(obj)
	for node in get_children():
		if node is WorldEnvironment:
			node.environment.ambient_light_color=Color("b6d2fa")
			node.environment.ambient_light_energy=.61
			node.environment.sky.sky_material.sky_top_color=Color("2171a5")
			node.environment.sky.sky_material.sky_horizon_color=Color("e7d7bf")
			node.environment.fog_density=.0039
		if node is DirectionalLight3D:
			node.light_energy=1.06
			node.rotation_degrees=Vector3(-38.,-27. if layout in ["queue","pillar"] else 23.,0.)
			node.directional_shadow_max_distance=49.

func parking() -> void:
	for side in [-1.,1.]:
		for i in 7:
			var at:=Transform3D(Basis(Vector3.UP,-side*PI*.5),Vector3(24.*side,0.,(i-2)*11.2))
			building(at,11.,(i+2)%3+2,i%6)
			palm(Vector3(18.5*side,0.,(i-2)*11.2),seedling.randf_range(6.7,9.3))
		for i in 6:
			var at:=Transform3D(Basis(Vector3.UP,0. if side<0. else PI),Vector3((i-2.5)*10.5,0.,-22. if side<0. else 56.))
			building(at,10.45,(i+1)%3+1,(i+2)%6)
		for row in 3:
			var x:float=side*(4.85+5.20*row)
			for j in 17:
				box(Vector3(x,.007,(j-4)*2.6),Vector3(5.17,.009,.082),"dccfab")
			for j in 16:
				var p:=Vector3(x+(2.08 if row!=1 else -2.08)*side,.072,(j-3.5)*2.6)
				box(p,Vector3(.15,.144,1.62),"b5ab98")
				for offset in [-.55,.55]: box(p+Vector3(0,.072,offset),Vector3(.16,.01,.16),"ebaf2c")
	if layout=="parking": return
	for i in range(-2,3):
		var base:=pillar+Vector3(i*8.4,0,0)
		var p:=base+Vector3.UP*3.15
		var size:=Vector3(.86,6.30,1.04)
		box(p,size,"a5a298")
		solid(p,size)
		for k in 6:
			box(base+Vector3.UP*(.15+.27*k),Vector3(.866,.27,1.046),"e5a428" if k%2==0 else "262c2f")
		for k in 4:
			box(base+Vector3.UP*(2.6+.84*k),Vector3(.864,.018,1.044),"898376")
		box(base+Vector3.UP*5.92,Vector3(2.52,.94,1.78),"918c81")
		box(base+Vector3(0.,2.13,.536),Vector3(.75,.68,.03),"172a39")
		sign_at(Transform3D.IDENTITY,base+Vector3(0.,2.13,.565),"P %02d"%(i+4),.28,"fff3d2")
	box(Vector3(0.,6.86,0.),Vector3(57.,1.,7.9),"b8b2a3")
	solid(Vector3(0.,6.86,0.),Vector3(57.,1.,7.9))
	for s in [-1.,1.]:
		box(Vector3(0.,7.62,s*3.91),Vector3(57.,.52,.25),"e4d9bc")
		box(Vector3(0.,6.71,s*3.94),Vector3(57.,.13,.09),"62584b")

func highway() -> void:
	for side in [-1.,1.]:
		var x:float=side*6.78
		var p:=Vector3(x,.39,0.)
		solid(p,Vector3(.43,.78,220.))
		box(p,Vector3(.43,.78,220.),"817e74")
		box(p+Vector3(0.,.38,0.),Vector3(.46,.06,220.),"ded8c3")
		for k in 72:
			var at:=Vector3(x,.68,-107.+k*3.)
			box(at,Vector3(.44,.126,.114),"f8b740")
			box(at+Vector3(0.,-.28,1.),Vector3(.434,.80,.035),"645d51")
			if k%4==0:
				palm(Vector3(side*seedling.randf_range(12.,18.),0.,at.z),seedling.randf_range(6.,9.))
			# Leave the foreground open between the overhead signs.
			if k%7==0 and (side<0. or absf(at.z)>47.):
				var b:=Vector3(x+side*.75,0.,at.z)
				beam(b,b+Vector3.UP*8.9,.122,"39444c")
				beam(b+Vector3.UP*8.9,b+Vector3(-side*2.8,9.66,0.),.11,"414c50")
				box(b+Vector3(-side*2.8,9.66,0.),Vector3(.82,.17,.36),"464a4d")
		for i in 11:
			var at:=Transform3D(Basis(Vector3.UP,-side*PI*.5),Vector3(23.5*side,0.,(i-5)*12.))
			building(at,11.80,(i+1)%3+1,(i+4)%6)
	for z in [-48.,47.]:
		for s in [-1.,1.]:
			box(Vector3(s*7.12,4.,z),Vector3(.28,8.,.28),"6d7370")
		box(Vector3(0.,7.6,z),Vector3(14.46,.32,.32),"7d8688")
		for i in 2:
			var p:=Vector3(-2.82+5.64*i,7.38,z)
			box(p,Vector3(5.40,2.31,.21),"fdf3d6")
			box(p,Vector3(5.29,2.20,.24),"12574e")
			sign_at(Transform3D.IDENTITY,p+Vector3(0.,.31,.13),["CENTRO","PUERTO"][i],.54,"fff4df")
			sign_at(Transform3D.IDENTITY,p+Vector3(0.,-.53,.13),["↓      ↓","↗"][i],.43,"fff4df")
