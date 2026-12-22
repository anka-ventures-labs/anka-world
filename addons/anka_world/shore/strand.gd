extends Node3D
## What the sea leaves on a beach, round the eye: wrack, its broken pieces,
## pebbles, shells, driftwood.
##
## Thin tangled things (the grass and kelp of a wrack line) are pictures:
## add_plate() bakes one on the graphics card, once, and a layer lays it on
## the flat sheets flotsam.gd makes, cut out by its alpha.
##
## Each layer is one MultiMesh whose instances are slots in a grid that
## travels with the eye. strand.gdshader turns a slot into whatever the
## whole-number cell under it holds, so nothing is stored per place and
## nothing is rebuilt as the eye moves. A layer lives in a band of height
## above a datum, which is how a tide sorts what it leaves. Ground height
## comes from the environment field, which the adapter binds to each
## layer's material.
## No dependency on a game, its data or its origin.

const Bake := preload("bake.gd")
const DEFAULTS := {
	"version": 1,
	# World height of the still water every band is measured from.
	"datum": 0.0,
	# Multiplies every layer's radius. An economy profile lowers it.
	"reach": 1.0,
	# Layers may draw into the shadow map where their recipe asks to.
	"shadows": true,
}

var profile: Dictionary
## Layers and the instance slots they draw.
var slots := 0
var layers: Array[MultiMeshInstance3D] = []
## Pictures baked for flat layers, as textures. Clear until drawn.
var plates: Array[Texture2D] = []
## Milliseconds spent reading the pictures back and building mipmaps.
var bake_ms := 0.0
var _eye := Vector3(INF, INF, INF)
# Views still to be read back, and the materials that wait for each plate.
var _views := {}
var _waiting := {}
var _waited := 0


func setup(overrides: Dictionary = {}) -> void:
	profile = DEFAULTS.merged(overrides, true)
	assert(profile.version == 1)


## A picture for flat layers. recipe: size (texels across, 512) and any
## uniform of wrack_plate.gdshader: seed, strands, blades, bits, core,
## scatter, lengths, widths, colours, chips. Returns its place in `plates`.
## Without a graphics card (a headless run) the picture stays clear and
## its layers draw nothing.
func add_plate(recipe: Dictionary = {}) -> int:
	var clear := Image.create(4, 4, false, Image.FORMAT_RGBA8)
	clear.fill(Color(0.0, 0.0, 0.0, 0.0))
	plates.append(ImageTexture.create_from_image(clear))
	var at := plates.size() - 1
	_waiting[at] = []
	if DisplayServer.get_name() != "headless":
		var params := recipe.duplicate()
		var size: int = params.get("size", 512)
		params.erase("size")
		params["texel"] = 1.0 / size
		_views[at] = Bake.stage(self, preload("wrack_plate.gdshader"), size, params, false)
	return at


## One layer. layer:
##   mesh      what an instance is, about one unit across (flotsam.gd)
##   plate     a picture from add_plate() to cut the mesh out of
##   spacing   metres between cells; radius  metres from the eye
##   shadows   whether the layer draws into the shadow map
##   params    uniforms of strand.gdshader: band, wander, density, size,
##             tones and the rest
## Returns the layer's material, for the adapter to bind to the field.
func add_layer(layer: Dictionary) -> ShaderMaterial:
	assert(not profile.is_empty(), "Call setup() first")
	var spacing: float = layer.spacing
	var radius: float = float(layer.radius) * float(profile.reach)
	var material := ShaderMaterial.new()
	material.shader = preload("strand.gdshader")
	for key in layer.get("params", {}):
		material.set_shader_parameter(key, layer.params[key])
	material.set_shader_parameter("spacing", spacing)
	material.set_shader_parameter("radius", radius)
	material.set_shader_parameter("salt", layers.size() * 11 + 5)
	material.set_shader_parameter("datum", profile.datum)
	if layer.has("plate"):
		material.set_shader_parameter("map", plates[layer.plate])
		material.set_shader_parameter("cutoff", layer.get("params", {}).get("cutoff", 0.4))
		(_waiting[layer.plate] as Array).append(material)
	var reach := ceili(radius / spacing)
	var buffer := PackedFloat32Array()
	for j in range(-reach, reach + 1):
		for i in range(-reach, reach + 1):
			if i * i + j * j <= reach * reach:
				buffer.append_array(PackedFloat32Array([1.0, 0.0, 0.0, i, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, j]))
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = layer.mesh
	multi.instance_count = buffer.size() / 12
	multi.buffer = buffer
	var node := MultiMeshInstance3D.new()
	node.name = str(layer.get("id", "layer%d" % layers.size()))
	node.multimesh = multi
	node.material_override = material
	# Slots are placed by the shader, wherever the eye is.
	node.custom_aabb = AABB(Vector3(-1.0e6, -1.0e4, -1.0e6), Vector3(2.0e6, 2.0e4, 2.0e6))
	node.ignore_occlusion_culling = true
	var casts: bool = profile.shadows and layer.get("shadows", false)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	layers.append(node)
	slots += multi.instance_count
	if is_finite(_eye.x):
		material.set_shader_parameter("anka_stand_eye", _eye)
	return material


## Wind for loose ends and rain that wets everything, 0 to 1.
func weather(seconds: float, storm: float, rain: float) -> void:
	for node in layers:
		var material: ShaderMaterial = node.material_override
		material.set_shader_parameter("seconds", seconds)
		material.set_shader_parameter("storm", storm)
		material.set_shader_parameter("rain", rain)


## True while a picture is still to be drawn or read back.
func settling() -> bool:
	return not _views.is_empty()


# Reads back the pictures the graphics card has drawn.
func _collect() -> void:
	_waited += 1
	if _waited <= 2:
		return
	var began := Time.get_ticks_usec()
	for at in _views.keys():
		var picture := Bake.read(_views[at])
		if picture == null:
			_waited = 0
			continue
		plates[at] = picture
		for material: ShaderMaterial in _waiting[at]:
			material.set_shader_parameter("map", picture)
		(_views[at] as SubViewport).queue_free()
		_views.erase(at)
	bake_ms += (Time.get_ticks_usec() - began) / 1000.0


## Every frame, with the eye the player looks from.
func update(eye: Vector3) -> void:
	if not _views.is_empty():
		_collect()
	if eye == _eye:
		return
	_eye = eye
	for node in layers:
		(node.material_override as ShaderMaterial).set_shader_parameter("anka_stand_eye", eye)


## Layers, the slots they draw and the triangles those slots would hold if
## every one were filled: an upper bound, for tests and evidence.
func counts() -> Dictionary:
	var triangles := 0
	var each := {}
	for node in layers:
		var mesh := node.multimesh.mesh
		var held: int = node.multimesh.instance_count * (mesh.surface_get_array_index_len(0) / 3)
		triangles += held
		each[str(node.name)] = [node.multimesh.instance_count, held]
	var texels := 0
	for plate in plates:
		texels += plate.get_width() * plate.get_height()
	return {"layers": layers.size(), "slots": slots, "slot_triangles": triangles, "each": each,
		"plates": plates.size(), "plate_texels": texels, "plate_ms": bake_ms}
