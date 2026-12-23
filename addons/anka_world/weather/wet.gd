extends RefCounted
## Surfaces that get wet and dry again, all together.
##
##   var wet := Wet.new()
##   town.materials = {"road": wet.over(scans.surface("asphalt_02"), {"level": true}), "wall": wet.over(plaster, {"puddles": 0.0})}
##   wet.step(dt, rain)               # every frame, rain from 0 to 1
##
## A shader of a place's own can include wet.gdshaderinc and join with adopt(). Whatever keeps the rain off is a shelter.gd.

const Look := preload("wettable.gdshader")
const Shelter := preload("shelter.gd")

## Seconds until most of a street is wet, and until most of it is dry again. A street takes an hour or more to dry. Few players wait for it.
var soaks := 25.0
var dries := 180.0
var amount := 0.0
var materials: Array[ShaderMaterial] = []
var _time := 0.0
var _roofs: Shelter


## Dry, it looks as the standard material did. `how`: `level` for ground that is only seen from above, which is cheaper to draw, `puddles`
## from 0 to 1, `porous` 0 for what does not darken.
func over(from: StandardMaterial3D, how := {}) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = Look
	mat.resource_name = from.resource_name
	mat.set_shader_parameter("albedo", from.albedo_color)
	mat.set_shader_parameter("texture_albedo", from.albedo_texture)
	mat.set_shader_parameter("texture_normal", from.normal_texture if from.normal_enabled else null)
	# Occlusion, roughness and metal of a scan lie in one picture.
	mat.set_shader_parameter("texture_arm", from.roughness_texture)
	mat.set_shader_parameter("roughness", from.roughness)
	mat.set_shader_parameter("metallic", from.metallic if from.metallic_texture or not from.roughness_texture else 0.0)
	mat.set_shader_parameter("specular", from.metallic_specular)
	mat.set_shader_parameter("repeats", from.uv1_scale)
	mat.set_shader_parameter("lies", 0 if not from.uv1_triplanar else 2 if how.get("level", false) else 1)
	mat.set_shader_parameter("puddles", how.get("puddles", 1.0))
	mat.set_shader_parameter("porous", how.get("porous", 1.0))
	adopt(mat)
	return mat


func adopt(mat: ShaderMaterial) -> void:
	materials.append(mat)
	if _roofs: _roofs.bind(mat)
	mat.set_shader_parameter("wet", amount)


## The roofs under which it stays dry.
func shelter(roofs: Shelter) -> void:
	_roofs = roofs
	for mat in materials: roofs.bind(mat)


func step(dt: float, rain: float, cut := false) -> void:
	_time = fmod(_time + dt, 625.0)      # a whole number of rings
	var was := amount
	amount = rain if cut else lerpf(amount, rain, 1.0 - exp(-dt * 2.3 / (soaks if rain > amount else dries)))
	if absf(amount - rain) < 0.002: amount = rain
	for mat in materials:
		if was != amount: mat.set_shader_parameter("wet", amount)
		if rain > 0.0 or was != amount:
			mat.set_shader_parameter("falling", rain)
			mat.set_shader_parameter("seconds", _time)
