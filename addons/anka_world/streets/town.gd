extends Node3D
## A town made by tools/streets, shown in sections around whoever moves through it.
##
##   var town := Town.new()
##   add_child(town)
##   town.materials = {"road": asphalt, "wall": plaster}       # by finish, plain colours for the rest
##   town.open("res://data/town")
##   town.follow(camera.position)                              # every frame

signal came(id: String, node: Node3D)
signal left(id: String)

const Footing := preload("footing.gd")
const Network := preload("network.gd")
# Plain and honest, until a place brings its own surfaces.
const PLAIN := {
	"road": Color(0.16, 0.16, 0.165), "pavement": Color(0.42, 0.41, 0.39), "path": Color(0.45, 0.42, 0.37), "kerb": Color(0.5, 0.49, 0.47),
	"ground": Color(0.36, 0.33, 0.28), "grass": Color(0.17, 0.23, 0.09), "wood": Color(0.13, 0.17, 0.07), "sand": Color(0.62, 0.54, 0.4),
	"water": Color(0.05, 0.09, 0.1), "wall": Color(0.62, 0.57, 0.49), "roof": Color(0.36, 0.3, 0.27), "zebra": Color(0.72, 0.72, 0.7),
	"line_centre": Color(0.72, 0.72, 0.7), "line_lane": Color(0.72, 0.72, 0.7), "line_stop": Color(0.72, 0.72, 0.7)}

var materials := {}
## Metres around the point that follow() gets, to the edge of a section.
var reach := 320.0
var folder := ""
var plan := {}
var footing: Footing
var shown := {}
var _rows := {}
var _task := -1
var _loading := ""
var _made: Node3D
var _plain := {}


func open(at: String) -> bool:
	close()
	folder = at
	var read = JSON.parse_string(FileAccess.get_file_as_string(at.path_join("town.json")))
	if not read is Dictionary or read.get("version") != 1.0:
		push_error("No town of version 1 in " + at)
		return false
	plan = read
	for row in plan.sections: _rows[row.id] = row
	footing = Footing.new()
	footing.open(plan, at)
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
	return _task < 0 and not _rows.keys().any(func(id): return not shown.has(id) and distance(id, at) < reach)


func _start(id: String) -> void:
	_loading = id
	var path := folder.path_join(id + ".glb.bin")
	_task = WorkerThreadPool.add_task(func(): _made = _read(path))


static func _read(path: String) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_buffer(FileAccess.get_file_as_bytes(path), "", state) != OK: return null
	return doc.generate_scene(state)


func _wait() -> void:
	if _task >= 0: _finish()


func _finish() -> void:
	WorkerThreadPool.wait_for_task_completion(_task)
	_task = -1
	var node := _made
	_made = null
	if node == null:
		push_error("Unreadable section " + _loading)
		_rows.erase(_loading)
		return
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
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
