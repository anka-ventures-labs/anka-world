extends SceneTree
const Shelter = preload("res://addons/anka_world/weather/shelter.gd")

func _initialize():
	var mat:=ShaderMaterial.new()
	mat.shader=Shader.new()
	mat.shader.code="""shader_type spatial;
#include "res://addons/anka_world/weather/shelter.gdshaderinc"
void fragment(){if(anka_sheltered(VERTEX)) discard;}"""
	for yaw in [0.,1.47,-2.2]:
		var site:=Transform3D(Basis(Vector3.UP,yaw),Vector3(-1204,3.5,83))
		var room:=Shelter.new()
		room.add(site,Vector2(12,8),3.,.25)
		room.add(site,Vector2(6,4),2.5,1.)
		room.bind(mat)
		assert(mat.get_shader_parameter("shelter_count")==2)
		assert(room.amount(site*Vector3.UP)==1.)
		assert(room.amount(site*Vector3(4,1,0))==.25)
		assert(absf(room.amount(site*Vector3(5.5,1,0))-.125)<.001)
		for out in [Vector3(0,1,4.1),Vector3(6.1,1,0),Vector3(0,3.2,0),Vector3.DOWN]:
			assert(room.amount(site*out)==0.)
	print("PASS rotated roof, overlap, edges and elevation")
	quit()
