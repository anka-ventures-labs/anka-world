extends Node
## Outdoor sky visibility and canopy shade around a moving focus.
##
## A region adapter registers what stands on its ground: ground meshes,
## structures and the crowns of foliage that has no volume of its own.
## The field draws their heights from above and below into square clip
## levels that follow the focus, and resolves each into the share of sky a
## patch of ground sees, the sunlight a canopy leaves, the height standing
## there and the ground height. Surface shaders read it through
## field.gdshaderinc. Levels are redrawn only when the focus crosses a snap
## step, the registered set changes or the sun has moved, one small pass a
## frame. No dependency on a game, its data or its coordinate origin.

const DEFAULTS := {
	"version": 1,
	# Clip levels, innermost first. One or two. Side in metres, texels
	# across, and the distance the focus travels before a level re-centres.
	"levels": [
		{"extent": 192.0, "size": 1024, "snap": 24.0},
		{"extent": 1024.0, "size": 512, "snap": 96.0},
	],
	# Lowest world height captured. The range is 256 m above it.
	"floor": -64.0,
	# Heights are stored relative to the focus height rounded to this.
	"height_snap": 8.0,
	# Structures lower than this that reach the ground count as ground.
	"ground_step": 0.3,
	# Share of light a foliage crown lets through, and how far its rim
	# drops below its top as a share of its depth.
	"canopy_porosity": 0.3,
	"canopy_dome": 0.45,
	# Extinction per metre of crown for direct sun, the least sun a canopy
	# leaves and the horizontal distance searched toward the sun.
	"canopy_density": 1.1,
	"sun_floor": 0.16,
	"sun_reach": 14.0,
	# Least sky share. Light bounced under cover keeps it above zero.
	"visibility_floor": 0.1,
	# Share of sky occlusion that also dims direct light on bound surfaces.
	"contact": 0.0,
	# Radians the sun moves before the canopy shade is resolved again.
	"sun_step": 0.008,
	# Texels resolved per frame. A level larger than this is resolved in
	# strips over several frames so no single frame pays for all of it.
	"resolve_budget": 180000,
}

enum { OPEN, SOLID }
const GROUND_LAYER := 1
const OPEN_LAYER := 2
const SOLID_LAYER := 4
const CANOPY_LAYER := 8
const RANGE := 256.0
# Canopy entries: x, underside, z, top, radius.
const CANOPY_STRIDE := 5

class Level:
	var extent: float
	var size: int
	var snap: float
	var ground: SubViewport
	var top: SubViewport
	var under: SubViewport
	var joined: SubViewport
	var join_material: ShaderMaterial
	var resolved: Array[SubViewport] = []
	var resolve_materials: Array[ShaderMaterial] = []
	var cameras: Array[Camera3D] = []
	# Drawn and published.
	var live := 0
	var centre := Vector2(INF, INF)
	var reference := 0.0
	# Being drawn.
	var next_centre := Vector2.ZERO
	var next_reference := 0.0
	var stage := 0
	var strip := 0
	var strips := 1
	var dirty := true
	var sun := Vector3.ZERO
	var next_sun := Vector3.ZERO

var profile: Dictionary
var levels: Array[Level] = []
## Completed redraws of any level, and of the sun term alone.
var captures := 0
var _drawn := preload("drawn.gd").new()
var resolves := 0

var _world := World3D.new()
var _mesh_materials: Array[ShaderMaterial] = []
var _canopy_material := ShaderMaterial.new()
var _followers: Array[ShaderMaterial] = []
var _entries := {}
var _next_id := 1
var _busy := -1
var _sun_weight := 1.0
var _ready_done := false


func setup(overrides: Dictionary = {}) -> void:
	profile = DEFAULTS.merged(overrides, true)
	assert(profile.version == 1)
	assert(profile.levels.size() >= 1 and profile.levels.size() <= 2)
	var sky := Environment.new()
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color.BLACK
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.ambient_light_energy = 0.0
	sky.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	sky.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	_world.environment = sky
	for solid in [0.0, 1.0]:
		var material := ShaderMaterial.new()
		material.shader = preload("field_height.gdshader")
		material.set_shader_parameter("floor_height", profile.floor)
		material.set_shader_parameter("solid", solid)
		_mesh_materials.append(material)
	_canopy_material.shader = preload("field_canopy.gdshader")
	_canopy_material.set_shader_parameter("floor_height", profile.floor)
	_canopy_material.set_shader_parameter("dome", profile.canopy_dome)
	for row in profile.levels:
		var level := Level.new()
		level.extent = row.extent
		level.size = row.size
		level.snap = row.snap
		level.ground = _capture(level, GROUND_LAYER, true)
		level.top = _capture(level, OPEN_LAYER | SOLID_LAYER | CANOPY_LAYER, true)
		level.under = _capture(level, OPEN_LAYER, false)
		level.join_material = ShaderMaterial.new()
		level.join_material.shader = preload("field_merge.gdshader")
		level.join_material.set_shader_parameter("ground_map", level.ground.get_texture())
		level.join_material.set_shader_parameter("top_map", level.top.get_texture())
		level.join_material.set_shader_parameter("under_map", level.under.get_texture())
		level.join_material.set_shader_parameter("porosity", profile.canopy_porosity)
		level.join_material.set_shader_parameter("ground_step", profile.ground_step)
		level.joined = _pass(level.size, level.join_material)
		# Two targets: surfaces keep reading one while the other is drawn.
		for i in 2:
			var material := ShaderMaterial.new()
			material.shader = preload("field_resolve.gdshader")
			material.set_shader_parameter("merged", level.joined.get_texture())
			material.set_shader_parameter("texel", level.extent / level.size)
			material.set_shader_parameter("size", float(level.size))
			material.set_shader_parameter("canopy_density", profile.canopy_density)
			material.set_shader_parameter("sun_floor", profile.sun_floor)
			material.set_shader_parameter("visibility_floor", profile.visibility_floor)
			# Canopy shade needs texels smaller than a crown.
			var fine: bool = level.extent / level.size < 0.6
			material.set_shader_parameter("sun_reach", profile.sun_reach if fine else 0.0)
			level.resolve_materials.append(material)
			var target := _pass(level.size, material)
			# Strips add up over frames in a target nothing reads meanwhile.
			target.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
			level.resolved.append(target)
		level.strips = ceili(float(level.size * level.size) / float(profile.resolve_budget))
		levels.append(level)
	_ready_done = true


func _capture(level: Level, mask: int, down: bool) -> SubViewport:
	var view := SubViewport.new()
	view.size = Vector2i(level.size, level.size)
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
	camera.size = level.extent
	camera.near = 0.5
	camera.far = RANGE + 2.0
	camera.cull_mask = mask
	# Looking down, the picture's right is +X and its top is -Z. Looking up,
	# its top is +Z, which field_merge.gdshader undoes.
	camera.rotation = Vector3(-PI / 2 if down else PI / 2, 0.0, 0.0)
	camera.set_meta("down", down)
	view.add_child(camera)
	camera.current = true
	level.cameras.append(camera)
	return view


func _pass(size: int, material: ShaderMaterial) -> SubViewport:
	var view := SubViewport.new()
	view.size = Vector2i(size, size)
	view.disable_3d = true
	view.use_hdr_2d = true
	# An opaque target would store one in alpha, which carries data here.
	view.transparent_bg = true
	view.gui_disable_input = true
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(view)
	var canvas := ColorRect.new()
	canvas.size = view.size
	canvas.material = material
	view.add_child(canvas)
	return view


## Ground a level patch of which the field describes: terrain, road,
## pavement. Returns a handle for remove().
func add_ground(mesh: Mesh, transform: Transform3D) -> int:
	return _add_mesh(mesh, transform, GROUND_LAYER, 0)


## Anything standing on or hanging over the ground. SOLID for a shell with
## no underside of its own, such as a building drawn as walls and a roof:
## it is taken to reach the ground. OPEN measures the underside, so a wire,
## a canopy roof or a deck shades only what it really covers.
func add_occluder(mesh: Mesh, transform: Transform3D, mode := OPEN) -> int:
	return _add_mesh(mesh, transform, SOLID_LAYER if mode == SOLID else OPEN_LAYER, 1 if mode == SOLID else 0)


func _add_mesh(mesh: Mesh, transform: Transform3D, layer: int, material: int) -> int:
	var instance := RenderingServer.instance_create2(mesh.get_rid(), _world.scenario)
	RenderingServer.instance_set_transform(instance, transform)
	RenderingServer.instance_set_layer_mask(instance, layer)
	RenderingServer.instance_geometry_set_material_override(instance, _mesh_materials[material].get_rid())
	RenderingServer.instance_geometry_set_cast_shadows_setting(instance, RenderingServer.SHADOW_CASTING_SETTING_OFF)
	return _keep(instance, mesh, transform * mesh.get_aabb())


## Foliage crowns as x, underside, z, top, radius in world metres, five
## floats each. For plants drawn as cards, which have no footprint.
func add_canopy(crowns: PackedFloat32Array) -> int:
	var count := crowns.size() / CANOPY_STRIDE
	if count == 0:
		return 0
	var points := PackedVector3Array()
	var shapes := PackedVector2Array()
	points.resize(count)
	shapes.resize(count)
	var box := AABB(Vector3(crowns[0], crowns[3], crowns[2]), Vector3.ZERO)
	var widest := 0.0
	for i in count:
		var at := i * CANOPY_STRIDE
		var p := Vector3(crowns[at], crowns[at + 3], crowns[at + 2])
		points[i] = p
		shapes[i] = Vector2(crowns[at + 4], maxf(crowns[at + 3] - crowns[at + 1], 0.05))
		box = box.expand(p)
		widest = maxf(widest, crowns[at + 4])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = shapes
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_POINTS, arrays)
	box = box.grow(widest)
	mesh.custom_aabb = box
	var instance := RenderingServer.instance_create2(mesh.get_rid(), _world.scenario)
	RenderingServer.instance_set_layer_mask(instance, CANOPY_LAYER)
	RenderingServer.instance_geometry_set_material_override(instance, _canopy_material.get_rid())
	RenderingServer.instance_geometry_set_cast_shadows_setting(instance, RenderingServer.SHADOW_CASTING_SETTING_OFF)
	return _keep(instance, mesh, box)


func _keep(instance: RID, mesh: Mesh, box: AABB) -> int:
	var id := _next_id
	_next_id += 1
	_entries[id] = {"instance": instance, "mesh": mesh, "box": box}
	_touch(box)
	return id


func remove(id: int) -> void:
	if not _entries.has(id):
		return
	_touch(_entries[id].box)
	RenderingServer.free_rid(_entries[id].instance)
	_entries.erase(id)


func count() -> int:
	return _entries.size()


func _touch(box: AABB) -> void:
	for level in levels:
		var half := level.extent * 0.5
		var c := level.centre if level.stage == 0 else level.next_centre
		if not is_finite(c.x) or (box.position.x < c.x + half and box.end.x > c.x - half
				and box.position.z < c.y + half and box.end.z > c.y - half):
			level.dirty = true


## Keep a material that includes field.gdshaderinc in step.
func bind(material: ShaderMaterial) -> void:
	_followers.append(material)
	material.set_shader_parameter("anka_field_contact", profile.contact)
	material.set_shader_parameter("anka_field_sun", _sun_weight)
	for i in levels.size():
		_publish(levels[i], i, material)


func _publish(level: Level, index: int, material: ShaderMaterial) -> void:
	var which := "near" if index == 0 else "far"
	if not is_finite(level.centre.x):
		return
	material.set_shader_parameter("anka_field_" + which, level.resolved[level.live].get_texture())
	material.set_shader_parameter("anka_field_" + which + "_frame",
			Vector4(level.centre.x, level.centre.y, 1.0 / level.extent, level.reference))


## Call every frame. Cheap unless a level has work, and then it draws one
## pass per call: three captures, the join, then the resolve in strips.
## sun_direction points at the sun, world space, Y up. sun_weight is the
## share of direct sun the weather lets through, for the canopy shade.
func update(focus: Vector3, sun_direction: Vector3, sun_weight := 1.0) -> void:
	if not _ready_done:
		return
	sun_weight = snappedf(clampf(sun_weight, 0.0, 1.0), 0.02)
	if sun_weight != _sun_weight:
		_sun_weight = sun_weight
		for material in _followers:
			material.set_shader_parameter("anka_field_sun", sun_weight)
	if _busy < 0:
		for i in levels.size():
			var level := levels[i]
			var target := Vector2(snappedf(focus.x, level.snap), snappedf(focus.z, level.snap))
			var reference := snappedf(focus.y, profile.height_snap)
			if level.dirty or target != level.centre or reference != level.reference:
				level.next_centre = target
				level.next_reference = reference
				level.dirty = false
				level.stage = 1
				_busy = i
				break
			if level.sun.angle_to(sun_direction) > profile.sun_step:
				level.next_centre = level.centre
				level.next_reference = level.reference
				level.stage = 5
				_busy = i
				break
	if _busy >= 0 and _drawn.next():
		_step(levels[_busy], _busy, sun_direction)


func _step(level: Level, index: int, sun_direction: Vector3) -> void:
	match level.stage:
		1:
			var top: float = profile.floor + RANGE + 1.0
			for camera in level.cameras:
				var y: float = top if camera.get_meta("down") else profile.floor - 1.0
				camera.position = Vector3(level.next_centre.x, y, level.next_centre.y)
			level.ground.render_target_update_mode = SubViewport.UPDATE_ONCE
			level.stage = 2
		2:
			level.top.render_target_update_mode = SubViewport.UPDATE_ONCE
			level.stage = 3
		3:
			level.under.render_target_update_mode = SubViewport.UPDATE_ONCE
			level.stage = 4
		4:
			level.join_material.set_shader_parameter("base", level.next_reference - float(profile.floor))
			level.joined.render_target_update_mode = SubViewport.UPDATE_ONCE
			level.stage = 5
			captures += 1
		5:
			var spare := 1 - level.live
			if level.strip == 0:
				level.next_sun = sun_direction
				level.resolve_materials[spare].set_shader_parameter("sun", sun_direction)
			var canvas: ColorRect = level.resolved[spare].get_child(0)
			var from := level.size * level.strip / level.strips
			var to := level.size * (level.strip + 1) / level.strips
			canvas.position = Vector2(0, from)
			canvas.size = Vector2(level.size, to - from)
			level.resolved[spare].render_target_update_mode = SubViewport.UPDATE_ONCE
			level.strip += 1
			if level.strip >= level.strips:
				level.strip = 0
				level.sun = level.next_sun
				level.stage = 6
				resolves += 1
		6:
			# The spare target was drawn last frame. Swap picture and frame
			# together so no surface reads one with the other.
			level.live = 1 - level.live
			level.centre = level.next_centre
			level.reference = level.next_reference
			for material in _followers:
				_publish(level, index, material)
			level.stage = 0
			_busy = -1


## True while a level is being redrawn or still needs it.
func settling(focus: Vector3) -> bool:
	if _busy >= 0:
		return true
	for level in levels:
		if level.dirty or level.centre != Vector2(snappedf(focus.x, level.snap), snappedf(focus.z, level.snap)):
			return true
	return false


## The live picture of a level, for tests and debugging. Blocks on the GPU.
func read(index: int) -> Image:
	return levels[index].resolved[levels[index].live].get_texture().get_image()


## The joined heights of a level before resolving, for tests.
func read_heights(index: int) -> Image:
	return levels[index].joined.get_texture().get_image()


## Sample a picture from read() at a world position. Nearest texel.
func sample(image: Image, index: int, world: Vector3) -> Color:
	var level := levels[index]
	var uv := (Vector2(world.x, world.z) - level.centre) / level.extent + Vector2(0.5, 0.5)
	var x := clampi(floori(uv.x * level.size), 0, level.size - 1)
	var y := clampi(floori(uv.y * level.size), 0, level.size - 1)
	return image.get_pixel(x, y)


func _exit_tree() -> void:
	for id in _entries:
		RenderingServer.free_rid(_entries[id].instance)
	_entries.clear()
