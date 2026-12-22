extends Node3D
## The near ring of a region's plants, drawn as kits.
##
## A region adapter registers kits (meshes from kit.gd with a material on
## plant.gdshader) and then every plant that should use one. Plants are
## kept in square cells, one MultiMesh per cell, kit and variant, each with
## a visibility range, so the engine draws only the cells round the eye and
## nothing is rebuilt while the eye moves. Inside the ring a plant is its
## kit. Across a band at the ring's edge the kit and the plant's far form
## (a card, an impostor) trade places pixel by pixel: bind() gives the far
## form's material the same ring, and vegetation.gdshaderinc gives its
## shader the test. No dependency on a game, its data or its origin.

const DEFAULTS := {
	"version": 1,
	# Metres from the eye inside which plants are kits, and the width of the
	# band over which kit and far form trade places.
	"radius": 64.0,
	"band": 10.0,
	# Side of a cell. Smaller cells cull closer to the ring and cost more
	# draws.
	"cell": 32.0,
	# Kits shade the ground and each other through the shadow map.
	"shadows": true,
	# Cells built per update() once plants have been added.
	"build_budget": 64,
}

## One plant: x, foot, z, height, radius, turn about Y in radians, tint red,
## green, blue, and how cured it is from 0 to 1.
const STRIDE := 10

class Kit:
	var meshes: Array[Mesh] = []
	var material: ShaderMaterial
	# Unit-dome radius and height of a plant as shares of its record.
	var fit := Vector2.ONE

var profile: Dictionary
## Plants registered, cells built and MultiMeshes made, for evidence.
var plants := 0
var cells_built := 0
var draws := 0

var _kits := {}
var _pending := {}
var _nodes := {}
var _followers: Array[ShaderMaterial] = []
var _eye := Vector3(INF, INF, INF)
var _ring := Vector2.ZERO


func setup(overrides: Dictionary = {}) -> void:
	profile = DEFAULTS.merged(overrides, true)
	assert(profile.version == 1)
	_ring = Vector2(profile.radius, profile.band)


## A kit under a name. Several meshes are variants: each plant keeps one,
## chosen from its position. fit scales a record's radius and height to the
## kit's unit dome.
func add_kit(id: StringName, meshes: Array, material: ShaderMaterial, fit := Vector2.ONE) -> void:
	var kit := Kit.new()
	for mesh in meshes:
		kit.meshes.append(mesh)
	kit.material = material
	kit.fit = fit
	_kits[id] = kit
	bind(material)


func has_kit(id: StringName) -> bool:
	return _kits.has(id)


## Plants for a kit, STRIDE floats each, in world metres. May be called any
## number of times, in any order, before or after the first update().
func add_plants(kit: StringName, records: PackedFloat32Array) -> void:
	assert(_kits.has(kit), "Unknown kit %s" % kit)
	var count := records.size() / STRIDE
	var size: float = profile.cell
	for i in count:
		var at := i * STRIDE
		var key := Vector3i(floori(records[at] / size), floori(records[at + 2] / size), 0)
		var row = _pending.get(key)
		if row == null:
			row = {}
			_pending[key] = row
		var list = row.get(kit)
		if list == null:
			list = PackedFloat32Array()
		list.append_array(records.slice(at, at + STRIDE))
		row[kit] = list
	plants += count


## Keep a material that includes vegetation.gdshaderinc in step: a kit's
## own, or a far form's that must give way inside the ring.
func bind(material: ShaderMaterial) -> void:
	if not _followers.has(material):
		_followers.append(material)
	material.set_shader_parameter("anka_stand_ring", _ring)
	if is_finite(_eye.x):
		material.set_shader_parameter("anka_stand_eye", _eye)


## Every frame, with the eye the player looks from.
func update(eye: Vector3) -> void:
	if not _pending.is_empty():
		_build(int(profile.build_budget))
	if eye != _eye:
		_eye = eye
		for material in _followers:
			material.set_shader_parameter("anka_stand_eye", eye)


## True while registered plants have not been built into cells yet.
func settling() -> bool:
	return not _pending.is_empty()


func wind(seconds: float, storm: float) -> void:
	for id in _kits:
		var material: ShaderMaterial = _kits[id].material
		material.set_shader_parameter("seconds", seconds)
		material.set_shader_parameter("storm", storm)


func _build(budget: int) -> void:
	var keys := _pending.keys()
	for n in mini(budget, keys.size()):
		var key: Vector3i = keys[n]
		var row: Dictionary = _pending[key]
		_pending.erase(key)
		for id in row:
			_build_cell(key, id, row[id])
		cells_built += 1


func _build_cell(key: Vector3i, id: StringName, records: PackedFloat32Array) -> void:
	var kit: Kit = _kits[id]
	var variants := kit.meshes.size()
	var buffers: Array[PackedFloat32Array] = []
	var boxes: Array[AABB] = []
	for v in variants:
		buffers.append(PackedFloat32Array())
		boxes.append(AABB())
	var count := records.size() / STRIDE
	for i in count:
		var at := i * STRIDE
		var x := records[at]
		var z := records[at + 2]
		# A plant keeps its variant and seed wherever it is registered from.
		var mark := absi(hash(Vector2i(roundi(x * 16.0), roundi(z * 16.0))))
		var v := mark % variants
		var radius: float = records[at + 4] * kit.fit.x
		var height: float = records[at + 3] * kit.fit.y
		var turn := records[at + 5]
		var c := cos(turn) * radius
		var s := sin(turn) * radius
		# Rows of a 3 by 4 transform, then colour, then custom data.
		buffers[v].append_array(PackedFloat32Array([
			c, 0.0, s, x,
			0.0, height, 0.0, records[at + 1],
			-s, 0.0, c, z,
			records[at + 6], records[at + 7], records[at + 8], 1.0,
			float(mark % 4096) / 4096.0, records[at + 9], 0.0, 0.0,
		]))
		var box := AABB(Vector3(x - radius, records[at + 1], z - radius), Vector3(2.0 * radius, height, 2.0 * radius))
		boxes[v] = box if boxes[v].size == Vector3.ZERO else boxes[v].merge(box)
	for v in variants:
		var held := buffers[v].size() / 20
		var node_key := "%d_%d_%s_%d" % [key.x, key.y, id, v]
		var node: MultiMeshInstance3D = _nodes.get(node_key)
		if node != null:
			# The cell was built before more of its plants arrived.
			var before: PackedFloat32Array = node.multimesh.buffer
			before.append_array(buffers[v])
			buffers[v] = before
			held = before.size() / 20
			boxes[v] = boxes[v].merge(node.custom_aabb) if boxes[v].size != Vector3.ZERO else node.custom_aabb
		if held == 0:
			continue
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_colors = true
		multi.use_custom_data = true
		multi.mesh = kit.meshes[v]
		multi.instance_count = held
		multi.buffer = buffers[v]
		if node == null:
			node = MultiMeshInstance3D.new()
			node.name = node_key
			node.material_override = kit.material
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if profile.shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(node)
			_nodes[node_key] = node
			draws += 1
		node.multimesh = multi
		# Wind and the lift onto the measured ground move a plant a little.
		node.custom_aabb = boxes[v].grow(0.5)
		# Godot culls from the box centre in 3D. Keep every root inside
		# the shader's sphere visible, including after a cell expands.
		node.visibility_range_end = profile.radius + node.custom_aabb.size.length() * 0.5
