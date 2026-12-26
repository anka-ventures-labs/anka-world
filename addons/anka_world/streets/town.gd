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
## Only sections that begin in here are drawn, in its own metres. Wheels and feet know the rest as well.
var own := Rect2(-1e9, -1e9, 2e9, 2e9)
## Finishes that somebody else draws, such as "wall" and "roof" where fronts/ has the houses.
var without := []
## Metres around the point that follow() gets, to the edge of a section.
var reach := 320.0
var folder := ""
var plan := {}
var footing: Footing
## The open ground around it, for land.take(), or {}.
var ground := {}
## Present while a Solid supplies the collision geometry for this town.
var solid_roads: Node
var shown := {}
var _rows := {}
var _task := -1
var _loading := ""
var _made: Node3D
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
	close()
	if got.is_empty(): return false
	folder = got.folder
	plan = got.plan
	for row in plan.sections:
		if own.has_point(Vector2(row.at[0], row.at[1])): _rows[row.id] = row
	footing = got.footing
	ground = got.get("land", {})
	return true


func close() -> void:
	_wait()
	for id in shown.keys(): _drop(id)
	_rows.clear()
	plan = {}


func _exit_tree() -> void:
	_wait()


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


func _start(id: String) -> void:
	_loading = id
	var path := folder.path_join(id + ".glb.bin")
	var packed: bool = plan.get("packed", false)
	_task = Threads.loading(func(): _made = _read(path, packed))


static func _read(path: String, packed: bool) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var data := FileAccess.get_file_as_bytes(path)
	if packed: data = data.decompress_dynamic(-1, FileAccess.COMPRESSION_DEFLATE)
	if doc.append_from_buffer(data, "", state) != OK: return null
	return doc.generate_scene(state)


func _wait() -> void:
	if _task >= 0: _finish()


func _finish() -> void:
	Threads.finish(_task)
	_task = -1
	var node := _made
	_made = null
	if node == null:
		push_error("Unreadable section " + _loading)
		_rows.erase(_loading)
		return
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for i in range(mesh.mesh.get_surface_count() - 1, -1, -1):
			if mesh.mesh.surface_get_material(i).resource_name in without: mesh.mesh.surface_remove(i)
		for i in mesh.mesh.get_surface_count():
			mesh.set_surface_override_material(i, material(mesh.mesh.surface_get_material(i).resource_name))
	node.name = _loading
	shown[_loading] = node
	add_child(node)
	came.emit(_loading, node)


func _drop(id: String) -> void:
	shown[id].queue_free()
	shown.erase(id)
	left.emit(id)


func material(finish: String) -> Material:
	if materials.has(finish): return materials[finish]
	if not _plain.has(finish):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = PLAIN.get(finish, Color(0.5, 0.5, 0.5))
		mat.roughness = 0.12 if finish == "water" else 0.9
		_plain[finish] = mat
	return _plain[finish]
