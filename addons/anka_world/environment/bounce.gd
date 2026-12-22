extends Node3D
## Bounced light in and under buildings: rooms, canopies, porches.
##
## A place names one to four boxes of air, each lying inside its walls. A
## grid of probes fills each box. Once, on the GPU, every probe traces rays
## against the meshes the place already has and remembers where they land.
## When the sun, sky or lamps change it works out the light at those points
## and passes it from probe to probe for as many bounces as asked. Surface
## shaders read the result through bounce.gdshaderinc.
##
## Boxes stop at the walls, so no light leaks through them. No lightmap
## UVs, baked files or second scene. Forward+ or Mobile with a rendering
## device; anywhere else active() stays false and surfaces keep the sky
## field. No dependency on a game, its data or its coordinate origin.

const Kernel := preload("bounce_kernel.gd")
const BOXES := 4
const LAMPS := 24
const TRI := 48

const DEFAULTS := {
	"version": 1,
	# low, high corners of the air in metres; spacing between probes; fade:
	# metres at the low and high sides over which an open side hands over.
	"boxes": [],
	"rays": 256,
	"bounces": 4,
	# How far past the boxes meshes still count, metres.
	"margin": [8.0, 3.0, 8.0],
	# Triangles with no edge this long are left out: cups, bolts, leaves.
	"least": 0.06,
	"cell": 0.3,
	# Linear albedo of the ground past the captured meshes.
	"ground": [0.2, 0.18, 0.15],
	# Changes smaller than this pass without a new solution: radians of sun
	# and a share of the light.
	"sun_step": 0.012,
	"light_step": 0.03,
	# Rays worked on per frame while the player watches, and on a load or a
	# cut, when a longer frame goes unseen.
	"budget": 6000,
	"rush": 60000,
}

var profile: Dictionary
var triangles := 0
var probes := 0
var gather_ms := 0.0
var build_ms := 0.0
## Finished solutions.
var solved := 0

var _tris := PackedFloat32Array()
var _region := AABB()
var _boxes: Array[Dictionary] = []
var _atlas := Vector3i.ONE
var _followers: Array[ShaderMaterial] = []
var _shown := false
var _published := false
var _drawn := preload("drawn.gd").new()
var _texture := Texture3DRD.new()

var _rd: RenderingDevice
var _rids: Array[RID] = []
var _shader: RID
var _pipeline: RID
var _setup: RID
var _maps: Array[RID] = []
var _live: RID
var _sets: Array[RID] = []

# Work in hand: what stage, how far along, and the light it is for.
enum { IDLE, TRACE, DIRECT, BOUNCE }
var _stage := IDLE
var _done := 0
var _pass := 0
var _traced := false
var _hurry := true
var _light := {}
var _solving := {}


static func available() -> bool:
	return DisplayServer.get_name() != "headless" and RenderingServer.get_rendering_device() != null


## The node's own transform places the boxes. Set it, rigid, before this.
func setup(overrides: Dictionary) -> void:
	profile = DEFAULTS.merged(overrides, true)
	assert(profile.version == 1 and transform.basis.is_conformal())
	assert(profile.boxes.size() >= 1 and profile.boxes.size() <= BOXES)
	var layer := 0
	var wide := 1
	var tall := 1
	for row in profile.boxes:
		var low := _vector(row.low)
		var size := _vector(row.high) - low
		assert(size.x > 0.0 and size.y > 0.0 and size.z > 0.0)
		var n := Vector3i((size / float(row.spacing)).ceil()).max(Vector3i.ONE * 2)
		_boxes.append({"low": low, "size": size, "n": n, "step": size / Vector3(n), "layer": layer, "first": probes,
			"fade_low": _vector(row.get("fade_low", [0, 0, 0])), "fade_high": _vector(row.get("fade_high", [0, 0, 0]))})
		_region = AABB(low, size) if layer == 0 else _region.merge(AABB(low, size))
		probes += n.x * n.y * n.z
		layer += n.z
		wide = maxi(wide, n.x)
		tall = maxi(tall, n.y)
	_atlas = Vector3i(wide * 6, tall, layer)
	var margin := _vector(profile.margin)
	_region = AABB(_region.position - margin, _region.size + margin * 2.0)


## An opaque mesh and its linear diffuse colour. With tinted, the colour
## multiplies the mesh's linear vertex colour. Leave out glass, foliage
## cards, decals and anything that glows by itself. frame is relative to
## this node's parent, like its transform.
func add_mesh(mesh: Mesh, frame: Transform3D, albedo: Color, tinted := false) -> void:
	assert(_rd == null, "Add meshes before build()")
	var began := Time.get_ticks_usec()
	var local := transform.affine_inverse() * frame
	if _region.intersects(local * mesh.get_aabb()):
		for s in mesh.get_surface_count():
			if not mesh is ArrayMesh or mesh.surface_get_primitive_type(s) == Mesh.PRIMITIVE_TRIANGLES:
				_gather(mesh.surface_get_arrays(s), local, albedo, tinted)
	gather_ms += (Time.get_ticks_usec() - began) / 1000.0


func _gather(arrays: Array, local: Transform3D, albedo: Color, tinted: bool) -> void:
	var points: PackedVector3Array = local * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
	var index := PackedInt32Array()
	if arrays[Mesh.ARRAY_INDEX] != null:
		index = arrays[Mesh.ARRAY_INDEX]
	var paint := PackedColorArray()
	if tinted and arrays[Mesh.ARRAY_COLOR] != null:
		paint = arrays[Mesh.ARRAY_COLOR]
	var indexed := not index.is_empty()
	var painted := not paint.is_empty()
	var least: float = profile.least * profile.least
	var from := _region.position
	var to := _region.end
	for i in range(0, index.size() if indexed else points.size(), 3):
		var ia := index[i] if indexed else i
		var ib := index[i + 1] if indexed else i + 1
		var ic := index[i + 2] if indexed else i + 2
		var a := points[ia]
		var b := points[ib]
		var c := points[ic]
		var low := a.min(b).min(c)
		var high := a.max(b).max(c)
		if high.x < from.x or high.y < from.y or high.z < from.z \
				or low.x > to.x or low.y > to.y or low.z > to.z:
			continue
		if (high - low).length_squared() < least:
			continue
		var e1 := b - a
		var e2 := c - a
		if e1.cross(e2).length_squared() < 1e-12:
			continue
		var colour := albedo * ((paint[ia] + paint[ib] + paint[ic]) / 3.0) if painted else albedo
		_tris.append_array([a.x, a.y, a.z, clampf(colour.r, 0.0, 0.95), e1.x, e1.y, e1.z, clampf(colour.g, 0.0, 0.95),
				e2.x, e2.y, e2.z, clampf(colour.b, 0.0, 0.95)])
		triangles += 1


## Call once after the last add_mesh(). Returns false where it cannot run.
func build() -> bool:
	if not available() or triangles == 0:
		_tris.clear()
		return false
	var began := Time.get_ticks_usec()
	_rd = RenderingServer.get_rendering_device()
	var grid := _grid()
	var source := RDShaderSource.new()
	source.source_compute = Kernel.CODE
	var spirv := _rd.shader_compile_spirv_from_source(source)
	if spirv.compile_error_compute != "":
		push_error("Bounce kernel: " + spirv.compile_error_compute)
		_rd = null
		return false
	_shader = _keep(_rd.shader_create_from_spirv(spirv))
	_pipeline = _keep(_rd.compute_pipeline_create(_shader))
	var buffers: Array[RID] = []
	for bytes in [_tris.to_byte_array(), grid.cells.to_byte_array(), grid.refs.to_byte_array()]:
		buffers.append(_keep(_rd.storage_buffer_create(bytes.size(), bytes)))
	buffers.append(_keep(_rd.storage_buffer_create(probes * int(profile.rays) * 16)))
	var format := RDTextureFormat.new()
	format.texture_type = RenderingDevice.TEXTURE_TYPE_3D
	format.format = RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	format.width = _atlas.x
	format.height = _atlas.y
	format.depth = _atlas.z
	format.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT \
			| RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT
	for i in 3:
		var map := _rd.texture_create(format, RDTextureView.new())
		_rd.texture_clear(map, Color(0, 0, 0, 0), 0, 1, 0, 1)
		_maps.append(_keep(map))
	_live = _maps[2]
	_texture.texture_rd_rid = _live
	var state := RDSamplerState.new()
	state.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	var sampler := _keep(_rd.sampler_create(state))
	_grid_low = grid.low
	_grid_n = grid.n
	_setup = _keep(_rd.uniform_buffer_create(_setup_bytes({"sun_dir": Vector3.UP, "sun": Vector3.ZERO, "sky": Vector3.ZERO, "lamps": []}).size()))
	for i in 2:
		var uniforms: Array[RDUniform] = []
		for b in 4:
			uniforms.append(_uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, b, [buffers[b]]))
		uniforms.append(_uniform(RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER, 4, [_setup]))
		uniforms.append(_uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 5, [sampler, _maps[i]]))
		uniforms.append(_uniform(RenderingDevice.UNIFORM_TYPE_IMAGE, 6, [_maps[1 - i]]))
		_sets.append(_keep(_rd.uniform_set_create(uniforms, _shader, 0)))
	_tris.clear()
	build_ms = (Time.get_ticks_usec() - began) / 1000.0
	return true


var _grid_low := Vector3.ZERO
var _grid_n := Vector3i.ONE


# Which triangles touch each cell of a uniform grid.
func _grid() -> Dictionary:
	var side: float = profile.cell
	var box := AABB()
	var spans := PackedInt32Array()
	spans.resize(triangles * 6)
	var count := triangles
	for pass_ in 2:
		if pass_ == 1:
			box = box.intersection(_region).grow(0.02)
			while box.size.x * box.size.y * box.size.z / (side * side * side) > 1.5e6:
				side *= 1.25
			_grid_cell = side
		for i in count:
			var k := i * 12
			var a := Vector3(_tris[k], _tris[k + 1], _tris[k + 2])
			var b := a + Vector3(_tris[k + 4], _tris[k + 5], _tris[k + 6])
			var c := a + Vector3(_tris[k + 8], _tris[k + 9], _tris[k + 10])
			var low := a.min(b).min(c)
			var high := a.max(b).max(c)
			if pass_ == 0:
				box = AABB(low, high - low) if i == 0 else box.merge(AABB(low, high - low))
			else:
				var n := Vector3i((box.size / side).ceil())
				var from := Vector3i(((low - box.position) / side - Vector3.ONE * 1e-3).floor()).clamp(Vector3i.ZERO, n - Vector3i.ONE)
				var to := Vector3i(((high - box.position) / side + Vector3.ONE * 1e-3).floor()).clamp(Vector3i.ZERO, n - Vector3i.ONE)
				spans[i * 6] = from.x
				spans[i * 6 + 1] = from.y
				spans[i * 6 + 2] = from.z
				spans[i * 6 + 3] = to.x
				spans[i * 6 + 4] = to.y
				spans[i * 6 + 5] = to.z
	var n := Vector3i((box.size / side).ceil())
	var cells := PackedInt32Array()
	cells.resize(n.x * n.y * n.z + 1)
	var refs := PackedInt32Array()
	for fill in 2:
		for i in count:
			var s := i * 6
			var k := i * 12
			# A long slanted triangle, such as ground, touches few of the
			# cells its box spans. Test its plane.
			var normal := Vector3(_tris[k + 4], _tris[k + 5], _tris[k + 6]).cross(Vector3(_tris[k + 8], _tris[k + 9], _tris[k + 10])).normalized()
			var plane := normal.dot(Vector3(_tris[k], _tris[k + 1], _tris[k + 2]) - box.position)
			var reach := (absf(normal.x) + absf(normal.y) + absf(normal.z)) * side * 0.51
			for z in range(spans[s + 2], spans[s + 5] + 1):
				for y in range(spans[s + 1], spans[s + 4] + 1):
					for x in range(spans[s], spans[s + 3] + 1):
						if absf(normal.x * (x + 0.5) * side + normal.y * (y + 0.5) * side + normal.z * (z + 0.5) * side - plane) > reach:
							continue
						var id := x + n.x * (y + n.y * z)
						if fill == 0:
							cells[id] += 1
						else:
							cells[id] -= 1
							refs[cells[id]] = i
		if fill == 0:
			# Running ends, which filling walks back to starts.
			var sum := 0
			for id in cells.size():
				sum += cells[id]
				cells[id] = sum
			refs.resize(maxi(sum, 1))
	return {"low": box.position, "n": n, "cells": cells, "refs": refs}


var _grid_cell := 0.3


func _uniform(type: RenderingDevice.UniformType, binding: int, ids: Array) -> RDUniform:
	var out := RDUniform.new()
	out.uniform_type = type
	out.binding = binding
	for id in ids:
		out.add_id(id)
	return out


func _keep(rid: RID) -> RID:
	_rids.append(rid)
	return rid


func _setup_bytes(light: Dictionary) -> PackedByteArray:
	var f := StreamPeerBuffer.new()
	var vec := func(v: Vector3, w: float):
		f.put_float(v.x); f.put_float(v.y); f.put_float(v.z); f.put_float(w)
	var ints := func(a: int, b: int, c: int, d: int):
		f.put_32(a); f.put_32(b); f.put_32(c); f.put_32(d)
	var lamps: Array = light.lamps
	vec.call(_grid_low, _grid_cell)
	ints.call(_grid_n.x, _grid_n.y, _grid_n.z, int(profile.rays))
	vec.call(light.sun_dir, 0.0)
	vec.call(light.sun, 0.0)
	vec.call(light.sky, 0.0)
	vec.call(_vector(profile.ground), 0.0)
	ints.call(mini(lamps.size(), LAMPS), _boxes.size(), _atlas.x / 6, probes)
	vec.call(Vector3.ONE / Vector3(_atlas), 0.0)
	for i in BOXES:
		var b: Dictionary = _boxes[mini(i, _boxes.size() - 1)]
		vec.call(b.low, 0.0)
		vec.call(b.step, 0.0)
		ints.call(b.n.x, b.n.y, b.n.z, b.layer)
		ints.call(b.first, 0, 0, 0)
	for i in LAMPS:
		if i < lamps.size():
			var lamp: Dictionary = lamps[i]
			vec.call(lamp.at, lamp.range)
			vec.call(lamp.light, 0.0)
			vec.call(Vector3(lamp.get("cone", -2.0), lamp.get("edge", 1.0), lamp.get("decay", 1.0)), 0.0)
		else:
			for k in 3:
				vec.call(Vector3.ZERO, 0.0)
	return f.data_array


## Call every frame. sun_direction points at the sun, in the parent's
## space. sun and sky are linear light in renderer energy: what a white
## surface facing the sun, or level under the whole sky, would show. lamps
## are Dictionaries from lamp(). Solving is spread over frames, fewer of
## them with hurry. The first solution always hurries.
func update(sun_direction: Vector3, sun: Vector3, sky: Vector3, lamps: Array = [], hurry := false) -> void:
	if _rd == null:
		return
	var previous := _light
	_light = {"sun_dir": (transform.basis.inverse() * sun_direction).normalized(), "sun": sun, "sky": sky, "lamps": lamps}
	# Compare consecutive inputs, not the age of a slow solve. Ordinary sun
	# motion must never keep restarting it. A jump of ten default steps in
	# one update (including time spent out of reach) invalidates old light.
	var jump := not previous.is_empty() and _changed(previous, true)
	if jump and _published:
		_published = false
		show_light(_shown)
	if jump or (_stage == IDLE and _changed(_solving)):
		_solving = _light
		var data := _setup_bytes(_solving)
		_rd.buffer_update(_setup, 0, data.size(), data)
		# Tracing is independent of light. Keep its progress, but discard
		# partial direct and bounce passes, including their warm start.
		if _stage != TRACE:
			_done = 0
		if jump and _traced:
			_rd.texture_clear(_maps[0], Color(0, 0, 0, 0), 0, 1, 0, 1)
		_stage = DIRECT if _traced else TRACE
		_pass = 0
	if _stage != IDLE:
		_hurry = _hurry or hurry or jump
		# Undrawn frames would pile up work for the first one that is.
		if _drawn.next():
			_step()


func _changed(before: Dictionary, jump := false) -> bool:
	if before.is_empty():
		return true
	var angle: float = DEFAULTS.sun_step * 10.0 if jump else profile.sun_step
	if before.sun_dir.angle_to(_light.sun_dir) > angle and (_light.sun as Vector3).length() + (before.sun as Vector3).length() > 1e-4:
		return true
	var scale := maxf(maxf((before.sky as Vector3).length(), (before.sun as Vector3).length() * 0.2), 0.002)
	for lamp in before.lamps:
		scale = maxf(scale, (lamp.light as Vector3).length() * 0.5)
	var step: float = (DEFAULTS.light_step * 10.0 if jump else profile.light_step) * scale
	if (before.sun as Vector3).distance_to(_light.sun) > step * 2.0 or (before.sky as Vector3).distance_to(_light.sky) > step:
		return true
	if before.lamps.size() != _light.lamps.size():
		return true
	for i in _light.lamps.size():
		if (before.lamps[i].light as Vector3).distance_to(_light.lamps[i].light) > step:
			return true
	return false


func _step() -> void:
	var rays: int = profile.rays
	var total := probes * rays if _stage != BOUNCE else probes
	var budget: int = profile.rush if _hurry else profile.budget
	if _stage == BOUNCE:
		# Adding up is far cheaper than tracing.
		budget = maxi(64, budget * 4 / rays)
	var count := mini(budget, total - _done)
	var push := PackedInt32Array([_stage - TRACE, _done, count, 0]).to_byte_array()
	var list := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(list, _pipeline)
	_rd.compute_list_bind_uniform_set(list, _sets[_pass % 2], 0)
	_rd.compute_list_set_push_constant(list, push, push.size())
	_rd.compute_list_dispatch(list, ceili(count / 64.0), 1, 1)
	_rd.compute_list_end()
	_done += count
	if _done < total:
		return
	_done = 0
	match _stage:
		TRACE:
			_traced = true
			_stage = DIRECT
		DIRECT:
			_stage = BOUNCE
		BOUNCE:
			_pass += 1
			# An even number of passes, so the next solution starts from this
			# one. The first starts from nothing and takes twice as many.
			var due: int = (int(profile.bounces) + int(profile.bounces) % 2) * (1 if solved > 0 else 2)
			if _pass >= due:
				_rd.texture_copy(_maps[0], _live, Vector3.ZERO, Vector3.ZERO, Vector3(_atlas), 0, 0, 0, 0)
				_stage = IDLE
				_hurry = false
				solved += 1
				if not _published:
					_published = true
					show_light(_shown)


## True while the light on show is not yet for the last update().
func settling() -> bool:
	return _rd != null and (_stage != IDLE or _light.is_empty() or _changed(_solving))


## Whether surfaces read the volume.
func active() -> bool:
	return _shown and _published


func show_light(on: bool) -> void:
	_shown = on
	for material in _followers:
		material.set_shader_parameter("anka_bounce_boxes", _boxes.size() if active() else 0)


## Keep a material that includes bounce.gdshaderinc in step. parent is where
## this node's parent stands in the world.
func bind(material: ShaderMaterial, parent := Transform3D.IDENTITY) -> void:
	_followers.append(material)
	var rows := {"low": [], "step": [], "n": [], "fade_low": [], "fade_high": []}
	for i in BOXES:
		var b: Dictionary = _boxes[mini(i, _boxes.size() - 1)]
		rows.low.append(_four(b.low))
		rows.step.append(_four(b.step))
		rows.n.append(_four(Vector3(b.n), b.layer))
		rows.fade_low.append(_four(b.fade_low))
		rows.fade_high.append(_four(b.fade_high))
	for key in rows:
		material.set_shader_parameter("anka_bounce_" + key, PackedVector4Array(rows[key]))
	material.set_shader_parameter("anka_bounce_frame", Projection((parent * transform).affine_inverse()))
	material.set_shader_parameter("anka_bounce_atlas", _four(Vector3.ONE / Vector3(_atlas), _atlas.x / 6))
	material.set_shader_parameter("anka_bounce_map", _texture)
	material.set_shader_parameter("anka_bounce_boxes", _boxes.size() if active() else 0)


static func _four(v: Vector3, w := 0.0) -> Vector4:
	return Vector4(v.x, v.y, v.z, w)


static func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


## A renderer light as update() wants it, relative to this node. Downlights
## only: a spot is taken to point straight down in the volume's frame.
func lamp(light: Light3D) -> Dictionary:
	var colour := light.light_color.srgb_to_linear()
	var out := {
		"at": transform.affine_inverse() * (get_parent().global_transform.affine_inverse() * light.global_position),
		"light": Vector3(colour.r, colour.g, colour.b) * (light.light_energy * light.light_indirect_energy if light.visible else 0.0),
	}
	if light is SpotLight3D:
		out.merge({"range": light.spot_range, "decay": light.spot_attenuation,
				"cone": cos(deg_to_rad(light.spot_angle)), "edge": light.spot_angle_attenuation})
	else:
		out.merge({"range": light.omni_range, "decay": light.omni_attenuation})
	return out


func _exit_tree() -> void:
	if _rd == null:
		return
	show_light(false)
	_texture.texture_rd_rid = RID()
	_rids.reverse()
	for rid in _rids:
		if rid.is_valid():
			_rd.free_rid(rid)
	_rids.clear()
	_rd = null
