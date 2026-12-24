extends Node3D
## Many small things of many kinds, melted together by squares near the eye: two draws for a square, one that casts shadows and one that does not, instead of
## one for each kind in it. All wear one material and bring their colour in their corners, as those of kit.gd and trade.gd do.
##
##   var gather := Gather.new()
##   add_child(gather)
##   gather.look = ware
##   gather.add(Trade.stool(), poses, true, tints)
##   gather.follow(eye)          # every frame. Squares are put together on another thread, one at a time
##   gather.fill(eye)            # or all at once, behind a curtain

const Surroundings := preload("../vehicles/surroundings.gd")
const Threads := preload("../threads.gd")
const SIDE := 32.0

var look: Material
## Metres to which they are drawn.
var reach := 75.0
## Metres to which their squares throw shadows. Past that a stool or a crate is a few pixels high, and its shadow is less.
var shade := 40.0
var _lit := Vector3.INF
var _kinds: Array[Dictionary] = []
var _cells := {}
var _here := {}
var _task := -1
var _key := Vector2i.ZERO
var _made: Array = []
var _from := Vector3.INF


## `tints`: a colour for each, by which the white parts of its mesh are painted. None for a mesh that has its own.
func add(mesh: ArrayMesh, poses: Array[Transform3D], shade := true, tints := PackedColorArray()) -> void:
	if poses.is_empty(): return
	var first := {}
	for i in poses.size():
		var tint: Color = tints[i] if tints else Color.WHITE
		if not first.has(tint):
			first[tint] = _kinds.size()
			_kinds.append({"mesh": _painted(mesh, tint), "shade": shade})
		var key := Vector2i(floori(poses[i].origin.x / SIDE), floori(poses[i].origin.z / SIDE))
		if not _cells.has(key): _cells[key] = []
		_cells[key].append([first[tint], poses[i]])


static func _painted(mesh: ArrayMesh, tint: Color) -> Mesh:
	var arrays := mesh.surface_get_arrays(0)
	if tint != Color.WHITE:
		var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		# Corners are linear, colours are said as they look. Roughness, in alpha, stays.
		var to := tint.srgb_to_linear()
		for i in colours.size():
			var c := colours[i]
			if minf(c.r, minf(c.g, c.b)) > 0.98: colours[i] = Color(to.r, to.g, to.b, c.a)
		arrays[Mesh.ARRAY_COLOR] = colours
	var out := Kept.new()
	out.arrays = arrays
	return out


# A mesh that no graphics card knows. Another thread that asks the renderer for the corners of a real one waits for the next frame, each time, and at the end
# of the game for ever.
class Kept extends Mesh:
	var arrays: Array
	func _get_surface_count() -> int: return 1
	func _surface_get_arrays(_index: int) -> Array: return arrays
	func _surface_get_primitive_type(_index: int) -> int: return Mesh.PRIMITIVE_TRIANGLES
	func _surface_get_format(_index: int) -> int: return Mesh.ARRAY_FORMAT_VERTEX | Mesh.ARRAY_FORMAT_NORMAL | Mesh.ARRAY_FORMAT_COLOR | Mesh.ARRAY_FORMAT_TEX_UV | Mesh.ARRAY_FORMAT_INDEX
	func _surface_get_array_len(_index: int) -> int: return arrays[Mesh.ARRAY_VERTEX].size()
	func _surface_get_array_index_len(_index: int) -> int: return arrays[Mesh.ARRAY_INDEX].size()
	func _surface_get_material(_index: int) -> Material: return null
	func _get_aabb() -> AABB: return AABB()


static func _far(key: Vector2i, eye: Vector3) -> float:
	var off := Vector2(eye.x, eye.z) - (Vector2(key) + Vector2(0.5, 0.5)) * SIDE
	return Vector2(maxf(absf(off.x) - SIDE * 0.5, 0.0), maxf(absf(off.y) - SIDE * 0.5, 0.0)).length()


func _next(eye: Vector3) -> Variant:
	var best = null
	var least := reach
	var n := ceili(reach / SIDE)
	var middle := Vector2i(floori(eye.x / SIDE), floori(eye.z / SIDE))
	for x in range(-n, n + 1):
		for z in range(-n, n + 1):
			var key := middle + Vector2i(x, z)
			if _here.has(key) or not _cells.has(key): continue
			var far := _far(key, eye)
			if far < least:
				least = far
				best = key
	return best


# Runs on any thread.
func _melt(rows: Array) -> Array:
	var tools := [null, null]
	for row in rows:
		var kind: Dictionary = _kinds[row[0]]
		var k := 0 if kind.shade else 1
		if tools[k] == null:
			tools[k] = SurfaceTool.new()
			tools[k].begin(Mesh.PRIMITIVE_TRIANGLES)
		tools[k].append_from(kind.mesh, 0, row[1])
	return tools.map(func(t): return t.commit_to_arrays() if t else [])


func _put(key: Vector2i, arrays: Array) -> void:
	var holder := Node3D.new()
	for k in 2:
		if arrays[k].is_empty(): continue
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays[k])
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.layers = Surroundings.SMALL
		node.material_override = look
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if k == 0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if k == 0: node.set_meta("throws", true)
		holder.add_child(node)
	add_child(holder)
	_here[key] = holder
	_throw(key)


# Which squares throw shadows, by where the eye is now.
func _cast(eye: Vector3) -> void:
	if eye.distance_to(_lit) < 4.0: return
	_lit = eye
	for key in _here: _throw(key)


func _throw(key: Vector2i) -> void:
	var near := _lit == Vector3.INF or _far(key, _lit) <= shade
	for node in _here[key].get_children():
		if node.has_meta("throws"): node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if near else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func follow(eye: Vector3) -> void:
	_cast(eye)
	if _task >= 0:
		if not WorkerThreadPool.is_task_completed(_task): return
		_finish()
	elif eye.distance_to(_from) < 2.0: return
	for key in _here.keys():
		if _far(key, eye) > reach + 12.0:
			_here[key].queue_free()
			_here.erase(key)
	var next = _next(eye)
	if next == null:
		_from = eye
		return
	_key = next
	_task = WorkerThreadPool.add_task(func(): _made = _melt(_cells[next]))


func _finish() -> void:
	Threads.finish(_task)
	_task = -1
	_put(_key, _made)
	_made = []


func fill(eye: Vector3) -> void:
	if _task >= 0: _finish()
	_cast(eye)
	while true:
		var next = _next(eye)
		if next == null: return
		_put(next, _melt(_cells[next]))


func _exit_tree() -> void:
	if _task >= 0: Threads.finish(_task)
	_task = -1
