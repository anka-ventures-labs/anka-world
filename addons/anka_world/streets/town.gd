extends Node3D
## A town made by tools/streets, shown in sections around whoever moves through it.
##
##   var town := Town.new()
##   add_child(town)
##   town.materials = {"road": asphalt, "wall": plaster}       # by finish, plain colours for the rest
##   town.open("res://data/town")
##   town.follow(camera.position)                              # every frame
##
## Reading a large one takes a while, which another thread can spend: town.take(Town.read("res://data/town")). `own` keeps it to a part of its ground, where another town goes on.

signal came(id: String, node: Node3D)
signal left(id: String)

const Footing := preload("footing.gd")
const Network := preload("network.gd")
const Threads := preload("../threads.gd")
const Heights := preload("../landscape/heights.gd")
# Plain and honest, until a place brings its own surfaces.
const PLAIN := {
	"road": Color(0.16, 0.16, 0.165), "concrete_road": Color(0.4, 0.39, 0.36), "pavement": Color(0.42, 0.41, 0.39), "path": Color(0.45, 0.42, 0.37), "kerb": Color(0.5, 0.49, 0.47),
	"ground": Color(0.36, 0.33, 0.28), "grass": Color(0.17, 0.23, 0.09), "wood": Color(0.13, 0.17, 0.07), "sand": Color(0.62, 0.54, 0.4),
	"water": Color(0.05, 0.09, 0.1), "wall": Color(0.62, 0.57, 0.49), "roof": Color(0.36, 0.3, 0.27), "zebra": Color(0.72, 0.72, 0.7),
	"line_centre": Color(0.72, 0.72, 0.7), "line_lane": Color(0.72, 0.72, 0.7), "line_stop": Color(0.72, 0.72, 0.7)}

var materials := {}
## Fewer draws for a large town. Sections come in squares of so many metres, a multiple of theirs, and each square is one mesh for each finish.
## Set it before open(). 0 shows every section by itself.
var block := 0.0
## Finishes that lie in one mesh with one material, whatever they are: {"material": Material, "marks": {finish: Color}}. The Color of its finish is in
## CUSTOM0 of every corner, for the material to tell them apart: see paving.gd `together()`. Only with `block`.
var together := {}
## Finishes among those that throw a shadow, and to how many metres. Level ground throws none on itself.
var throws := ["kerb"]
var throws_to := 90.0
## Finishes that somebody else draws, the place itself, or fronts/ where it has the houses: "wall" and "roof" then.
var without := []
## Only sections that begin in here are drawn, in its own metres. Wheels and feet know the rest as well.
var own := Rect2(-1e9, -1e9, 2e9, 2e9)
## Metres around the point that follow() gets, to the edge of a section.
var reach := 320.0:
	set(to):
		reach = to
		_asked = Vector3.INF
var folder := ""
var plan := {}
var footing: Footing
## The open ground around it, for land.take(), or {}.
var ground := {}
var shown := {}
var _rows := {}
var _task := -1
# From where every section within reach was found to be there.
var _asked := Vector3.INF
var _loading := []
var _made: Array[Node3D] = []
var _plain := {}


func open(at: String) -> bool: return take(read(at))


## All that has to be read before anything is drawn: { folder, plan, footing, and land in open country }, or {} if there is no town.
static func read(at: String) -> Dictionary:
	var got = JSON.parse_string(FileAccess.get_file_as_string(at.path_join("town.json")))
	if not got is Dictionary or got.get("version") != 1.0:
		push_error("No town of version 1 in " + at)
		return {}
	var out := {"folder": at, "plan": got, "footing": Footing.new()}
	if got.has("land"):
		out.land = Heights.read(got.land, at)
		if out.land.is_empty(): return {}
	out.footing.open(got, at, out.land.heights if out.has("land") else null)
	return out


func take(got: Dictionary) -> bool:
	_asked = Vector3.INF
	close()
	if got.is_empty(): return false
	folder = got.folder
	plan = got.plan
	for row in plan.sections:
		if own.has_point(Vector2(row.at[0], row.at[1])): _rows[row.id] = row
	if block > 0.0: _in_blocks()
	footing = got.footing
	ground = got.get("land", {})
	return true


func _in_blocks() -> void:
	var all := {}
	for row in _rows.values():
		var id := "block_%d_%d" % [floori(row.at[0] / block), floori(row.at[1] / block)]
		if not all.has(id): all[id] = {"id": id, "low": row.low.duplicate(), "high": row.high.duplicate(), "of": []}
		all[id].of.append(row.id)
		for i in 3:
			all[id].low[i] = minf(all[id].low[i], row.low[i])
			all[id].high[i] = maxf(all[id].high[i], row.high[i])
	_rows = all


func close() -> void:
	_wait()
	for id in shown.keys(): _drop(id)
	_rows.clear()
	plan = {}


func _exit_tree() -> void:
	_wait()
	Threads.settle()


func network() -> Network:
	var net := Network.new()
	net.open(folder)
	return net


## Whoever built the place must be named in it.
func credit() -> String:
	return plan.map.credit


func box(id: String) -> AABB:
	var row: Dictionary = _rows[id]
	var low := Vector3(row.low[0], row.low[1], row.low[2])
	return AABB(low, Vector3(row.high[0], row.high[1], row.high[2]) - low)


func distance(id: String, at: Vector3) -> float:
	var b := box(id)
	return Vector2(maxf(maxf(b.position.x - at.x, at.x - b.end.x), 0.0), maxf(maxf(b.position.z - at.z, at.z - b.end.z), 0.0)).length()


## Fetches the nearest missing section on another thread, one at a time, and lets go of far ones.
func follow(at: Vector3) -> void:
	if is_inside_tree(): at -= global_position
	# A town has two thousand sections. Who stands still has them all already.
	if _task < 0 and at.distance_to(_asked) < 4.0: return
	for id in shown.keys():
		if distance(id, at) > reach * 1.2: _drop(id)
	if _task >= 0:
		if not WorkerThreadPool.is_task_completed(_task): return
		_finish()
	var best := ""
	var near := reach
	for id in _rows:
		if shown.has(id): continue
		var d := distance(id, at)
		if d < near:
			near = d
			best = id
	_asked = Vector3.INF if best else at
	if best: _start(best)


## Everything within reach at once: for a first picture, behind a curtain.
func fill(at: Vector3) -> void:
	while true:
		_wait()
		follow(at)
		if _task < 0: return


func complete(at: Vector3) -> bool:
	if is_inside_tree(): at -= global_position
	return _task < 0 and not _rows.keys().any(func(id): return not shown.has(id) and distance(id, at) < reach)


## Begins to read all that is within reach there on another thread, while the rest of a place is made ready. fill() takes it. Not before `together` and `without` are set, by finish.gd for instance.
func ahead(at: Vector3) -> void:
	_wait()
	if is_inside_tree(): at -= global_position
	var ids := _rows.keys().filter(func(id): return not shown.has(id) and distance(id, at) < reach)
	if ids: _begin(ids)


func _start(id: String) -> void: _begin([id])


func _begin(ids: Array) -> void:
	_loading = ids
	var marks: Dictionary = together.get("marks", {})
	var not_these := without.duplicate()
	var cast := throws.duplicate()
	var packed: bool = plan.get("packed", false)
	var jobs: Array[PackedStringArray] = []
	var many: Array[bool] = []
	for id in ids:
		many.append(_rows[id].has("of"))
		jobs.append(PackedStringArray((_rows[id].of if many[-1] else [id]).map(func(one): return folder.path_join(one + ".glb.bin"))))
	var made: Array[Node3D] = []
	made.resize(ids.size())
	_made = made
	_task = Threads.loading(func() -> void:
		for i: int in jobs.size(): made[i] = _join(jobs[i], marks, not_these, cast, packed) if many[i] else _read(jobs[i][0], packed))


static func _read(path: String, packed: bool) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_buffer(_bytes(path, packed), "", state) != OK: return null
	return doc.generate_scene(state)


static func _bytes(path: String, packed: bool) -> PackedByteArray:
	var data := FileAccess.get_file_as_bytes(path)
	return data.decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE) if packed else data


# Many sections as one: a mesh called "level" for all that have a mark, one for each other finish, and "cast" for what throws a shadow.
static func _join(paths: Array, marks: Dictionary, not_these: Array, cast: Array, packed := false) -> Node3D:
	var parts := {}
	for path in paths:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_buffer(_bytes(path, packed), "", state) != OK: return null
		var names := state.get_materials().map(func(m): return m.resource_name)
		for one in state.get_meshes():
			var mesh: ImporterMesh = one.mesh
			for i in mesh.get_surface_count():
				var material := mesh.get_surface_material(i)
				var finish: String = material.resource_name if material else names[0]
				if finish in not_these: continue
				_lay(parts, "level" if marks.has(finish) else finish, mesh.get_surface_arrays(i), marks.get(finish))
				if marks.has(finish) and finish in cast: _lay(parts, "cast", mesh.get_surface_arrays(i), null)
	var out := Node3D.new()
	for name in parts:
		var part: Dictionary = parts[name]
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = part.at
		arrays[Mesh.ARRAY_NORMAL] = part.normal
		if part.uv.size() == part.at.size(): arrays[Mesh.ARRAY_TEX_UV] = part.uv
		arrays[Mesh.ARRAY_INDEX] = part.index
		if part.mark: arrays[Mesh.ARRAY_CUSTOM0] = part.mark
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT if part.mark else 0)
		var node := MeshInstance3D.new()
		node.name = name
		node.mesh = mesh
		out.add_child(node)
	return out


static func _lay(parts: Dictionary, name: String, arrays: Array, mark) -> void:
	if not parts.has(name): parts[name] = {"at": PackedVector3Array(), "normal": PackedVector3Array(), "uv": PackedVector2Array(), "index": PackedInt32Array(), "mark": PackedByteArray()}
	var part: Dictionary = parts[name]
	var from: int = part.at.size()
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	part.at.append_array(arrays[Mesh.ARRAY_VERTEX])
	part.normal.append_array(arrays[Mesh.ARRAY_NORMAL])
	if arrays[Mesh.ARRAY_TEX_UV]: part.uv.append_array(arrays[Mesh.ARRAY_TEX_UV])
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX].duplicate()
	if from > 0:
		for i: int in index.size(): index[i] += from
	part.index.append_array(index)
	if mark is Color:
		var all := PackedInt32Array()
		all.resize(count)
		all.fill(PackedByteArray([mark.r8, mark.g8, mark.b8, mark.a8]).decode_s32(0))
		part.mark.append_array(all.to_byte_array())


func _wait() -> void:
	if _task >= 0: _finish()


func _finish() -> void:
	Threads.finish(_task)
	_task = -1
	var made := _made
	_made = []
	for i in _loading.size(): _show(_loading[i], made[i])


func _show(id: String, node: Node3D) -> void:
	if node == null:
		push_error("Unreadable section " + id)
		_rows.erase(id)
		return
	var joined: bool = _rows[id].has("of")
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if joined:
			mesh.material_override = together.material if mesh.name == "level" else null if mesh.name == "cast" else material(mesh.name)
			if mesh.name == "level": mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if mesh.name == "cast":
				mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
				# Measured to the middle of the square.
				mesh.visibility_range_end = throws_to + block * 0.71
			continue
		for i in range(mesh.mesh.get_surface_count() - 1, -1, -1):
			if mesh.mesh.surface_get_material(i).resource_name in without: mesh.mesh.surface_remove(i)
		for i in mesh.mesh.get_surface_count():
			mesh.set_surface_override_material(i, material(mesh.mesh.surface_get_material(i).resource_name))
	node.name = id
	shown[id] = node
	add_child(node)
	came.emit(id, node)


func _drop(id: String) -> void:
	_asked = Vector3.INF
	shown[id].queue_free()
	shown.erase(id)
	left.emit(id)


## Finishes in sight that no place has given a surface to, or that are one colour and nothing else: for whoever checks that a street is not bare.
func bare() -> Array:
	var out := []
	for finish in materials:
		var mat = materials[finish]
		if mat is StandardMaterial3D and mat.albedo_texture == null or mat is ShaderMaterial and mat.shader == preload("../weather/wettable.gdshader") and mat.get_shader_parameter("texture_albedo") == null: out.append(finish)
	for finish in _plain:
		if finish != "water" and not out.has(finish): out.append(finish)
	out.sort()
	return out


func material(finish: String) -> Material:
	if materials.has(finish): return materials[finish]
	if not _plain.has(finish):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = PLAIN.get(finish, Color(0.5, 0.5, 0.5))
		mat.roughness = 0.12 if finish == "water" else 0.9
		_plain[finish] = mat
	return _plain[finish]
