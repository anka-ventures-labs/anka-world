extends Node3D
## Many plants grown by tools/planting, each drawn in one of three forms by its distance from the eye.
##
##   var grove := Grove.new()
##   add_child(grove)
##   grove.open("res://assets/plants", {"near": 34.0})        # any key of DEFAULTS
##   grove.bark("bark_palm", texture, 0.8, 0.09)              # a packed scan, its height in metres, metres between rings
##   grove.plant("royal", rows)                               # x, y, z, turn, size, five floats each
##   grove.finish()                                           # after the last one
##   grove.update(camera.position)                            # every frame

const Threads := preload("../threads.gd")
const Pictures := preload("../pictures.gd")
const Foot := preload("../lighting/foot.gd")
const DEFAULTS := {
	# Metres to which a plant is drawn leaf by leaf, then with a tenth of the triangles, then as a picture on two panes.
	"near": 34.0, "mid": 115.0, "far": 2600.0, "band": 7.0,
	# How far the eye moves before the plants around it are sorted again.
	"step": 3.0,
	"bodies": 900.0, "cell": 48.0, "block": 320.0, "breeze": 0.1,
	# Whether plants in the second form throw shade.
	"mid_shadows": true,
	# Metres to which plants throw the shade of their simple form, and past that of the panes. 0: as far as that form is drawn.
	"shade": 0.0,
}
const STRIDE := 5
# Lower plants have leaves down to the ground, and no trunk to speak of.
const TREE := 3.0

var profile := {}
var book := {}
var _folder := ""
var _cells := {}
var _kinds := {}
var _far_rows := {}
var _bodies := {}
# What finish() made.
var _far: Array[Node] = []
var _materials: Array[ShaderMaterial] = []
var _barks := {}
var _sorted := Vector3.INF
var _count := 0
# Which plants are drawn in which form from where: worked out on another thread while somebody walks or drives, for it takes 5 ms. thicket.gd does so in the same way.
var _sorts := -1
var _found := [{}]
# What lies on the card.
var _lies := {}
## The dark at the foot of each trunk.
var foot := Foot.new()


func _init() -> void: add_child(foot)


static func picture(path: String) -> ImageTexture:
	return Pictures.one([path], func():
		var image := Image.new()
		var data := FileAccess.get_file_as_bytes(path)
		# Bark is a JPEG: WebP would halve the colours, and two of them are the way its relief faces.
		var jpeg := data.size() > 2 and data[0] == 0xff and data[1] == 0xd8
		if (image.load_jpg_from_buffer(data) if jpeg else image.load_webp_from_buffer(data)) != OK: return null
		image.generate_mipmaps()
		return image)


func open(folder: String, more := {}) -> bool:
	clear()
	profile = DEFAULTS.merged(more, true)
	# Farther than their simple form is drawn it cannot throw anything.
	profile.shade = minf(profile.shade, profile.mid)
	_folder = folder
	var read = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("planting.json")))
	if not read is Dictionary or read.get("version") != 1.0:
		push_error("No plants of version 1 in " + folder)
		return false
	book = read
	return true


## Nothing planted and no material any more, as before open(). Scans of bark stay.
func clear() -> void:
	for kind in _kinds.values():
		for node in kind.forms + kind.shades: node.free()
	for node in _far: node.free()
	_far = []
	_kinds = {}
	_cells = {}
	_far_rows = {}
	_bodies = {}
	_materials = []
	_drop_sort()
	_sorted = Vector3.INF
	_count = 0
	_lies = {}
	foot.clear()


func bark(name: String, scan: Texture2D, metres := 1.0, rings := 0.0) -> void:
	_barks[name] = [scan, metres, rings]


func _material(shader: Shader, from: float, to: float) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = shader
	mat.set_shader_parameter("span", Vector2(from, to))
	mat.set_shader_parameter("band", profile.band)
	mat.set_shader_parameter("breeze", profile.breeze)
	_materials.append(mat)
	return mat


## Light that falls on level ground in display units, lighting/light_rig.gd: some of it comes through the leaves, so that a crown is green from below
## and not black. Never called, crowns are as dark as they were.
func light(day: Vector3) -> void:
	if profile.is_empty(): return
	for mat in _materials: mat.set_shader_parameter("daylight", day)


## Every material in use, once all is planted: for whoever lights them.
func materials() -> Array[ShaderMaterial]: return _materials


# How far the meshes that only throw shade do so. What the second form throws besides begins there.
func _shade() -> float: return profile.shade if profile.shade > 0.0 else profile.near


# Meshes and materials of one kind, when it is first planted.
func _open_kind(kind: String) -> Dictionary:
	if _kinds.has(kind): return _kinds[kind]
	var row: Dictionary = book.plants[kind]
	var leaf := picture(_folder.path_join(row.leaf))
	var made := {"forms": [], "shades": [], "variants": row.variants, "trunks": [], "leaf": leaf, "number": _kinds.size()}
	var ends := [[0.0, profile.near], [profile.near, profile.mid]]
	var looks := []
	for i in 2:
		var leaves := _material(preload("leaf.gdshader"), ends[i][0], ends[i][1])
		leaves.set_shader_parameter("map", leaf)
		if row.has("leaf_n"):
			leaves.set_shader_parameter("slopes", picture(_folder.path_join(row.leaf_n)))
			leaves.set_shader_parameter("sloped", true)
		var stem := _material(preload("stem.gdshader"), ends[i][0], ends[i][1])
		var tone: Array = row.bark_tone
		stem.set_shader_parameter("tone", Color(tone[0], tone[1], tone[2]))
		var own: Array = [picture(_folder.path_join(row.bark_scan[0])), row.bark_scan[1], 0.0] if row.has("bark_scan") else [null, 1.0, 0.0]
		var scan: Array = _barks.get(row.bark, own)
		if scan[0]: stem.set_shader_parameter("scan", scan[0])
		stem.set_shader_parameter("metres", scan[1])
		stem.set_shader_parameter("rings", scan[2])
		looks.append({"leaf": leaves, "wood": stem})
	for variant in row.variants:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_buffer(FileAccess.get_file_as_bytes(_folder.path_join(variant.mesh)), "", state) != OK:
			push_error("Unreadable plant " + variant.mesh)
			return {}
		var scene := doc.generate_scene(state)
		for i in 2:
			var mesh: ArrayMesh = (scene.find_child(["near", "mid"][i]) as MeshInstance3D).mesh
			if i == 0: made.trunks.append(Foot.upright_as(mesh, "wood") if variant.height >= TREE else {})
			for s in mesh.get_surface_count(): mesh.surface_set_material(s, looks[i][mesh.surface_get_material(s).resource_name])
			made.forms.append(_many(mesh, GeometryInstance3D.SHADOW_CASTING_SETTING_ON if i == 1 and profile.mid_shadows and profile.shade <= 0.0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF))
			if i == 0: continue
			# Near plants throw the shade of the simpler form: nobody can tell, and it is a tenth of the triangles in each of four shadow maps.
			var shade: ArrayMesh = mesh.duplicate()
			for s in shade.get_surface_count():
				var look: ShaderMaterial = mesh.surface_get_material(s).duplicate()
				look.set_shader_parameter("span", Vector2(0.0, _shade()))
				_materials.append(look)
				shade.surface_set_material(s, look)
			made.shades.append(_many(shade, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY))
		scene.free()
	_kinds[kind] = made
	return made


func _many(mesh: ArrayMesh, shade: GeometryInstance3D.ShadowCastingSetting) -> MultiMeshInstance3D:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.cast_shadow = shade
	add_child(node)
	return node


func plant(kind: String, rows: PackedFloat32Array) -> void:
	if not book.plants.has(kind):
		push_error("No plant " + kind)
		return
	var made := _open_kind(kind)
	var variants: Array = made.variants
	var feet := variants.map(func(_v): return [])
	for i in range(0, rows.size() - STRIDE + 1, STRIDE):
		var at := Vector3(rows[i], rows[i + 1], rows[i + 2])
		var v := posmod(hash(Vector2i(roundi(at.x * 10.0), roundi(at.z * 10.0))), variants.size())
		var pose := Transform3D(Basis(Vector3.UP, rows[i + 3]).scaled(Vector3.ONE * rows[i + 4]), at)
		feet[v].append(pose)
		var key := Vector2i(floori(at.x / profile.cell), floori(at.z / profile.cell))
		if not _cells.has(key): _cells[key] = [PackedVector3Array(), PackedInt32Array(), PackedFloat32Array()]
		_cells[key][0].append(at)
		_cells[key][1].append(made.number * 256 + v)
		var b := pose.basis
		_cells[key][2].append_array(PackedFloat32Array([b.x.x, b.y.x, b.z.x, at.x, b.x.y, b.y.y, b.z.y, at.y, b.x.z, b.y.z, b.z.z, at.z]))
		var block := Vector2i(floori(at.x / profile.block), floori(at.z / profile.block))
		if variants[v].far < 0:
			# A hedge keeps its body at any distance.
			var key_ := [block, kind, v]
			if not _bodies.has(key_): _bodies[key_] = []
			_bodies[key_].append(pose)
		else:
			if not _far_rows.has(block): _far_rows[block] = []
			_far_rows[block].append([pose, variants[v].far, variants[v].side])
		_count += 1
	for v in variants.size(): foot.plant(made.trunks[v], feet[v])


func finish() -> void:
	var panes := _panes()
	var look := _material(preload("far.gdshader"), profile.mid, 1e7)
	look.set_shader_parameter("map", picture(_folder.path_join("far.bin")))
	look.set_shader_parameter("faces", picture(_folder.path_join("far_n.bin")))
	look.set_shader_parameter("cells", Vector2(book.far.across * 3, book.far.down))
	# Where leaves stop throwing shade the panes begin, or a ring of trees would stand without any.
	var throws: ShaderMaterial
	if profile.shade > 0.0:
		throws = _material(preload("far.gdshader"), profile.shade, 1e7)
		for key in ["map", "faces", "cells"]: throws.set_shader_parameter(key, look.get_shader_parameter(key))
	for block in _far_rows:
		var rows: Array = _far_rows[block]
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.use_custom_data = true
		many.mesh = panes
		many.instance_count = rows.size()
		var low := Vector3.INF
		var high := -Vector3.INF
		for i in rows.size():
			many.set_instance_transform(i, rows[i][0])
			many.set_instance_custom_data(i, Color(rows[i][1], rows[i][2], book.far.across, 0.0))
			var side: float = rows[i][2] * rows[i][0].basis.y.length()
			low = low.min(rows[i][0].origin - Vector3(side, 1, side))
			high = high.max(rows[i][0].origin + Vector3(side, side * 1.1, side))
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.material_override = look
		node.custom_aabb = AABB(low, high - low)
		node.visibility_range_end = profile.far
		add_child(node)
		_far.append(node)
		if throws:
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var shade: MultiMeshInstance3D = node.duplicate()
			shade.material_override = throws
			shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			add_child(shade)
			_far.append(shade)
	_far_rows.clear()
	var looks := {}
	for key in _bodies:
		var kind: Dictionary = _kinds[key[1]]
		if not looks.has(key[1]):
			looks[key[1]] = _material(preload("leaf.gdshader"), profile.mid, 1e7)
			looks[key[1]].set_shader_parameter("map", kind.leaf)
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = kind.forms[key[2] * 2 + 1].multimesh.mesh
		many.instance_count = _bodies[key].size()
		for i in _bodies[key].size(): many.set_instance_transform(i, _bodies[key][i])
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.material_override = looks[key[1]]
		node.visibility_range_end = profile.bodies
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		_far.append(node)
	_bodies.clear()


static func _panes() -> ArrayMesh:
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var which := PackedVector2Array()
	for pane in 2:
		for c in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			at.append(Vector3(c.x - 0.5, 1.0 - c.y, 0.0))
			uv.append(c)
			which.append(Vector2(pane, 0))
	data[Mesh.ARRAY_VERTEX] = at
	data[Mesh.ARRAY_TEX_UV] = uv
	data[Mesh.ARRAY_TEX_UV2] = which
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	return mesh


## Call every drawn frame. Most calls only tell the shaders where the eye is.
func update(eye: Vector3) -> void:
	if profile.is_empty(): return
	foot.follow(eye)
	for mat in _materials: mat.set_shader_parameter("eye", eye)
	if _sorts >= 0 and WorkerThreadPool.is_task_completed(_sorts): _lay()
	# Begun before the room that it leaves is used up, since the eye goes on meanwhile.
	var went := eye.distance_to(_sorted)
	if _sorts >= 0 or went < profile.step * 0.6: return
	_sorted = eye
	var reach: float = profile.mid + profile.step
	var n := ceili(reach / profile.cell)
	var middle := Vector2i(floori(eye.x / profile.cell), floori(eye.z / profile.cell))
	var cells: Array[Array] = []
	for i in range(-n, n + 1):
		for j in range(-n, n + 1):
			var cell: Array = _cells.get(middle + Vector2i(i, j), [])
			if cell: cells.append(cell)
	var ends := _ends()
	_sort(func() -> Dictionary: return _pick(cells, eye, ends))
	# Put there, and not walked.
	if went > profile.step * 5.0: _lay()


# Metres to which each form is drawn: near ends, middle begins, middle ends, shade ends. Both forms while they trade places.
func _ends() -> Vector4: return Vector4(profile.near + profile.step, profile.near - profile.band - profile.step, profile.mid + profile.step, _shade() + profile.step)


# `work` returns the rows for each form as the card wants them: { (number of the kind, variant, 0 near, 1 middle, 2 shade): floats }. It gets all that it needs and nothing of this node: Godot
# refuses to free whoever has a method running on another thread.
func _sort(work: Callable) -> void:
	var out := [{}]
	_found = out
	_sorts = WorkerThreadPool.add_task(func(): out[0] = work.call())


func _drop_sort() -> void:
	if _sorts >= 0: Threads.finish(_sorts)
	_sorts = -1


func _exit_tree() -> void: _drop_sort()


# For each cell the places, the kinds and variants, and the poses as the card wants them, twelve numbers each.
static func _pick(cells: Array[Array], eye: Vector3, ends: Vector4) -> Dictionary:
	var lists := {}
	for cell: Array in cells:
		var at: PackedVector3Array = cell[0]
		var which: PackedInt32Array = cell[1]
		var pose: PackedFloat32Array = cell[2]
		for i: int in at.size():
			var away: float = eye.distance_to(at[i])
			if away <= ends.z: _note(lists, which[i] >> 8, which[i] & 255, pose.slice(i * 12, i * 12 + 12), away, ends)
	return lists


static func _note(lists: Dictionary, kind: int, variant: int, row: PackedFloat32Array, away: float, ends: Vector4) -> void:
	if away < ends.x: _add(lists, Vector3i(kind, variant, 0), row)
	if away > ends.y: _add(lists, Vector3i(kind, variant, 1), row)
	if away < ends.w: _add(lists, Vector3i(kind, variant, 2), row)


static func _add(lists: Dictionary, key: Vector3i, row: PackedFloat32Array) -> void:
	if not lists.has(key): lists[key] = PackedFloat32Array()
	var list: PackedFloat32Array = lists[key]
	list.append_array(row)
	lists[key] = list


# What was sorted goes to the card, once it is done.
func _lay() -> void:
	_drop_sort()
	var lists: Dictionary = _found[0]
	for kind: Dictionary in _kinds.values():
		for f: int in kind.forms.size():
			_put(kind.forms[f], lists.get(Vector3i(kind.number, f / 2, f % 2), PackedFloat32Array()))
			if f % 2 == 0: _put(kind.shades[f / 2], lists.get(Vector3i(kind.number, f / 2, 2), PackedFloat32Array()))


func _put(node: MultiMeshInstance3D, rows: PackedFloat32Array) -> void:
	if _lies.has(node) and _lies[node] == rows: return
	_lies[node] = rows
	var many := node.multimesh
	var count := rows.size() / (16 if many.use_custom_data else 12)
	if many.instance_count != count: many.instance_count = count
	if count: many.buffer = rows
	node.visible = count > 0


## What there is: plants, and triangles drawn near and a street away right now.
func counts() -> Dictionary:
	var out := {"plants": _count, "near": 0, "mid": 0, "triangles": 0}
	for kind in _kinds:
		var forms: Array = _kinds[kind].forms
		for f in forms.size():
			var many: MultiMesh = forms[f].multimesh
			out[["near", "mid"][f % 2]] += many.instance_count
			var row: Array = _kinds[kind].variants[f / 2].triangles
			out.triangles += many.instance_count * int(row[f % 2])
	return out
