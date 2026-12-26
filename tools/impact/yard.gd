extends Node3D
# A measured metre grid on an invented proving ground. No imported scenery.
var materials := {}
var seedling := RandomNumberGenerator.new()

func finish(hex:String):
	if not materials.has(hex):
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(hex)
		m.roughness = 0.75
		materials[hex] = m
	return materials[hex]

func block(p:Vector3, size:Vector3, hex:String, casts:=false) -> MeshInstance3D:
	var obj := MeshInstance3D.new()
	obj.mesh = BoxMesh.new()
	obj.mesh.size = size
	obj.position = p
	obj.material_override = finish(hex)
	if not casts: obj.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(obj)
	return obj

func _ready():
	seedling.seed = 84
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color("3e6d98")
	sky.sky_horizon_color = Color("ffead0")
	sky.ground_horizon_color = Color("cbad91")
	sky.ground_bottom_color = Color("333643")
	sky.sky_curve = 0.27
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("d2dff9")
	env.ambient_light_energy = 0.52
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.06
	env.tonemap_white = 4.0
	env.fog_enabled = true
	env.fog_light_color = Color("edd7bd")
	env.fog_density = 0.0007
	env.fog_sky_affect = 0.05
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-34, -52, 0)
	sun.light_energy = 2.05
	sun.light_color = Color("ffebcf")
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.shadow_bias = 0.045
	sun.shadow_normal_bias = 0.7
	add_child(sun)
	var road := block(Vector3(0,-0.1,0), Vector3(300,0.2,300),"494850")
	var tar := ShaderMaterial.new()
	tar.shader = preload("apron.gdshader")
	var tex := Image.create(512,512,false, Image.FORMAT_L8)
	var raw := PackedByteArray()
	raw.resize(512*512)
	for i in raw.size(): raw[i] = seedling.randi()%256
	tex.set_data(512,512,false,Image.FORMAT_L8,raw)
	tex.generate_mipmaps()
	tar.set_shader_parameter("stone",ImageTexture.create_from_image(tex))
	road.material_override = tar
	var floor_body := StaticBody3D.new()
	var plate := CollisionShape3D.new()
	plate.shape = BoxShape3D.new()
	plate.shape.size = Vector3(300,0.2,300)
	floor_body.add_child(plate)
	floor_body.position.y = -0.1
	add_child(floor_body)
	for s in [-1,1]:
		for i in range(-16,17):
			var col := "dbd5c7" if i%5 else "cc501f"
			block(Vector3(s*21,0.46,i*3.0),Vector3(.48,.92,2.97),col)
			block(Vector3(s*21,.13,i*3.0),Vector3(.76,.26,2.98),col)
			block(Vector3(i*3.0,.46,s*46),Vector3(2.97,.92,.48),col)
			if i%5==0:
				block(Vector3(s*22,4,i*3),Vector3(.12,8,.12),"43474c")
				block(Vector3(s*21.75,8,i*3),Vector3(.7,.25,1.0),"393c42")
		for i in range(-5,6):
			var h := seedling.randf_range(3.5,8.0)
			var center := Vector3(s*34,h*.5,i*10)
			block(center,Vector3(13,h,9.98),"a3a4a2")
			block(center+Vector3(0,h*.5,0), Vector3(14,.3,10),"51575b")
			block(center+Vector3(-s*6.55,h*.22,0), Vector3(.3,.85,9.6),"344051")
			block(center+Vector3(-s*6.6,-h*.28,0),Vector3(.3,h*.44,6.8),"43464b")
			block(center+Vector3(-s*6.62,h*.08,0),Vector3(.3,.25,9.96),"df6924")
	for i in 110:
		var a := i * TAU/110.0
		var h := seedling.randf_range(4,24)
		var p := Vector3(sin(a)*118,h/2,cos(a)*118)
		block(p,Vector3(12,h,12),"717f90")
		if i%3==0: block(p+Vector3(0,h*.5,0),Vector3(6,2,6),"566372")

func shadow(subject:Node3D):
	var mark := MeshInstance3D.new()
	mark.mesh = PlaneMesh.new()
	mark.mesh.size = Vector2(3.45,6.3)
	var shader := Shader.new()
	shader.code = """shader_type spatial;
render_mode unshaded, depth_draw_never;
uniform float strength = 1.;
void fragment(){
	vec2 a=abs(2.*UV-1.);
	ALBEDO=vec3(.006,.009,.016);
	ALPHA=strength*.87*(1.-smoothstep(.34, .93, length(pow(a,vec2(2.5)))));
}"""
	var mat := ShaderMaterial.new()
	mat.shader = shader
	mark.material_override = mat
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mark)
	return func():
		mark.position = subject.position
		mark.position.y = .012
		mark.rotation.y = subject.rotation.y
		mat.set_shader_parameter("strength",clampf(1.0-absf(subject.position.y)*.6,0.,1.))
