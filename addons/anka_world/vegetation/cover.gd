extends Node3D
## Ground cover round the eye: stones, litter, tufts, seedlings, stalks.
##
## Each layer is one MultiMesh whose instances are slots in a grid that
## travels with the eye. cover.gdshader turns a slot into whatever the
## whole-number cell under it holds, so nothing is stored per place and
## nothing is rebuilt as the eye moves. Heights, slope and shade come from
## the environment field, which the adapter binds to each layer's material.
##
## This node owns the cover mask: a top-down picture, centred on the eye, of
## where cover may stand. The adapter registers plantable ground and
## everything else that lies on it. Ground writes how plantable, worn and
## steep it is. Anything else within `clearance` of the ground blocks it,
## and a solid structure marks itself as one, so a material bound here can
## also keep a plant out of a wall (cover.gdshaderinc).
## No dependency on a game, its data or its origin.

const DEFAULTS := {
	"version": 1,
	# The mask: side in metres, texels across, and how far the eye travels
	# before it is redrawn. The step is a whole number of texels, so a place
	# reads the same mask value from every picture that holds it.
	"extent": 160.0,
	"size": 1024,
	"snap": 20.0,
	# Lowest world height captured. The range is 256 m above it.
	"floor": -64.0,
	# Parts of a blocker higher than this over the ground leave it plantable.
	"clearance": 1.2,
	# Multiplies every layer's radius. An economy profile lowers it.
	"reach": 1.0,
	# Layers may draw into the shadow map where their recipe asks to.
	"shadows": true,
}

enum { OPEN, SOLID }
const HEIGHT_LAYER := 1
const GROUND_LAYER := 2
const BLOCK_LAYER := 4
const RANGE := 256.0

var profile: Dictionary
## Completed mask pictures, layers and the instance slots they draw.
var captures := 0
var slots := 0
var layers: Array[MultiMeshInstance3D] = []

var _world := World3D.new()
var _height_view: SubViewport
var _mask_views: Array[SubViewport] = []
var _cameras: Array[Camera3D] = []
var _height_material := ShaderMaterial.new()
var _ground_material := ShaderMaterial.new()
var _block_materials: Array[ShaderMaterial] = []
var _followers: Array[ShaderMaterial] = []
var _entries := {}
var _next_id := 1
var _live := 0
var _centre := Vector2(INF, INF)
var _next_centre := Vector2.ZERO
var _stage := 0
var _drawn := preload("../environment/drawn.gd").new()
var _dirty := true
var _eye := Vector3(INF, INF, INF)


func setup(overrides: Dictionary = {}) -> void:
	profile = DEFAULTS.merged(overrides, true)
	assert(profile.version == 1)
	var texel: float = profile.extent / profile.size
	assert(is_equal_approx(fmod(profile.snap / texel + 0.5, 1.0), 0.5), "The mask step must be whole texels")
	var sky := Environment.new()
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color.BLACK
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.ambient_light_energy = 0.0
	sky.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	sky.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	_world.environment = sky
	# Ground heights are written the way the environment field writes them.
	_height_material.shader = preload("res://addons/anka_world/environment/field_height.gdshader")
	_height_material.set_shader_parameter("floor_height", profile.floor)
	_ground_material.shader = preload("cover_ground.gdshader")
	_height_view = _view(HEIGHT_LAYER)
	for solid in [0.0, 1.0]:
		var material := ShaderMaterial.new()
		material.shader = preload("cover_block.gdshader")
		material.set_shader_parameter("ground_map", _height_view.get_texture())
		material.set_shader_parameter("floor_height", profile.floor)
		material.set_shader_parameter("clearance", profile.clearance)
		material.set_shader_parameter("solid", solid)
		_block_materials.append(material)
	# Two targets: layers keep reading one while the other is drawn.
	for i in 2:
		_mask_views.append(_view(GROUND_LAYER | BLOCK_LAYER))


func _view(mask: int) -> SubViewport:
	var view := SubViewport.new()
	view.size = Vector2i(profile.size, profile.size)
	view.world_3d = _world
	view.use_hdr_2d = true
	view.msaa_3d = Viewport.MSAA_DISABLED
	view.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	view.positional_shadow_atlas_size = 0
	view.gui_disable_input = true
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(view)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = profile.extent
	camera.near = 0.5
	camera.far = RANGE + 2.0
	camera.cull_mask = mask
	# Looking down: the picture's right is +X and its top is -Z.
	camera.rotation = Vector3(-PI / 2, 0.0, 0.0)
	view.add_child(camera)
	camera.current = true
	_cameras.append(camera)
	return view


## Ground cover may stand on. material writes red plantable, green worn and
## blue steep, each 0 to 1 (see cover_ground.gdshader); null uses that
## shader's defaults. Returns a handle for remove().
func add_ground(mesh: Mesh, transform: Transform3D, material: Material = null) -> int:
	var height := _instance(mesh, transform, HEIGHT_LAYER, _height_material)
	var zone := _instance(mesh, transform, GROUND_LAYER, material if material else _ground_material)
	return _keep([height, zone], mesh, material, transform * mesh.get_aabb())


## Anything else lying on the ground or standing in it. SOLID for a shell
## whose roof stands for its floor, such as a building drawn as walls and a
## roof. OPEN blocks only where the mesh comes within the clearance.
func add_blocker(mesh: Mesh, transform: Transform3D, mode := OPEN) -> int:
	var block := _instance(mesh, transform, BLOCK_LAYER, _block_materials[1 if mode == SOLID else 0])
	return _keep([block], mesh, null, transform * mesh.get_aabb())


func _instance(mesh: Mesh, transform: Transform3D, layer: int, material: Material) -> RID:
	var instance := RenderingServer.instance_create2(mesh.get_rid(), _world.scenario)
	RenderingServer.instance_set_transform(instance, transform)
	RenderingServer.instance_set_layer_mask(instance, layer)
	RenderingServer.instance_geometry_set_material_override(instance, material.get_rid())
	RenderingServer.instance_geometry_set_cast_shadows_setting(instance, RenderingServer.SHADOW_CASTING_SETTING_OFF)
	return instance


func _keep(instances: Array, mesh: Mesh, material: Material, box: AABB) -> int:
	var id := _next_id
	_next_id += 1
	_entries[id] = {"instances": instances, "mesh": mesh, "material": material, "box": box}
	_touch(box)
	return id


func remove(id: int) -> void:
	if not _entries.has(id):
		return
	_touch(_entries[id].box)
	for instance in _entries[id].instances:
		RenderingServer.free_rid(instance)
	_entries.erase(id)


func count() -> int:
	return _entries.size()


func _touch(box: AABB) -> void:
	var half: float = profile.extent * 0.5
	var c := _centre if _stage == 0 else _next_centre
	if not is_finite(c.x) or (box.position.x < c.x + half and box.end.x > c.x - half
			and box.position.z < c.y + half and box.end.z > c.y - half):
		_dirty = true


## One layer of cover. layer:
##   mesh      what an instance is, about one unit across (kit.gd, debris.gd)
##   spacing   metres between cells; radius  metres from the eye
##   shadows   whether the layer draws into the shadow map
##   params    uniforms of cover.gdshader: map, cutoff, density, habitat,
##             size, tones and the rest
## Returns the layer's material, for the adapter to bind to the field.
func add_layer(layer: Dictionary) -> ShaderMaterial:
	var spacing: float = layer.spacing
	var radius: float = float(layer.radius) * float(profile.reach)
	var material := ShaderMaterial.new()
	material.shader = preload("cover.gdshader")
	for key in layer.get("params", {}):
		material.set_shader_parameter(key, layer.params[key])
	material.set_shader_parameter("spacing", spacing)
	material.set_shader_parameter("radius", radius)
	material.set_shader_parameter("salt", layers.size() * 7 + 3)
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
	bind(material)
	return material


## Keep a material that reads the mask in step.
func bind(material: ShaderMaterial) -> void:
	if not _followers.has(material):
		_followers.append(material)
	_publish(material)
	if is_finite(_eye.x):
		material.set_shader_parameter("anka_stand_eye", _eye)


func _publish(material: ShaderMaterial) -> void:
	if not is_finite(_centre.x):
		return
	material.set_shader_parameter("anka_cover_mask", _mask_views[_live].get_texture())
	material.set_shader_parameter("anka_cover_frame", Vector4(_centre.x, _centre.y, 1.0 / profile.extent, 0.0))


func wind(seconds: float, storm: float) -> void:
	for node in layers:
		var material: ShaderMaterial = node.material_override
		material.set_shader_parameter("seconds", seconds)
		material.set_shader_parameter("storm", storm)


## Every frame, with the eye the player looks from. Cheap unless the eye
## has crossed a mask step or something was registered, and then it draws
## one small picture per call for three calls.
func update(eye: Vector3) -> void:
	if profile.is_empty():
		return
	if eye != _eye:
		_eye = eye
		for material in _followers:
			material.set_shader_parameter("anka_stand_eye", eye)
	if not _drawn.next():
		return
	match _stage:
		0:
			var target := Vector2(snappedf(eye.x, profile.snap), snappedf(eye.z, profile.snap))
			if _dirty or target != _centre:
				_next_centre = target
				_dirty = false
				var top: float = profile.floor + RANGE + 1.0
				for camera in _cameras:
					camera.position = Vector3(target.x, top, target.y)
				_height_view.render_target_update_mode = SubViewport.UPDATE_ONCE
				_stage = 1
		1:
			_mask_views[1 - _live].render_target_update_mode = SubViewport.UPDATE_ONCE
			_stage = 2
		2:
			# The spare picture was drawn last frame. Swap it and its frame
			# together so no layer reads one with the other.
			_live = 1 - _live
			_centre = _next_centre
			for material in _followers:
				_publish(material)
			captures += 1
			_stage = 0


## True while the mask is being redrawn or still needs it.
func settling(eye: Vector3) -> bool:
	if profile.is_empty():
		return false
	return _stage != 0 or _dirty or _centre != Vector2(snappedf(eye.x, profile.snap), snappedf(eye.z, profile.snap))


## The live mask, for tests and debugging. Blocks on the GPU.
func read() -> Image:
	return _mask_views[_live].get_texture().get_image()


## Sample a picture from read() at a world position. Nearest texel.
func sample(image: Image, world: Vector3) -> Color:
	var uv: Vector2 = (Vector2(world.x, world.z) - _centre) / profile.extent + Vector2(0.5, 0.5)
	var x := clampi(floori(uv.x * profile.size), 0, profile.size - 1)
	var y := clampi(floori(uv.y * profile.size), 0, profile.size - 1)
	return image.get_pixel(x, y)


func _exit_tree() -> void:
	for id in _entries:
		for instance in _entries[id].instances:
			RenderingServer.free_rid(instance)
	_entries.clear()
