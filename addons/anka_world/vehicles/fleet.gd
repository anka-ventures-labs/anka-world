extends Node3D
## Many vehicles of a few models. The nearest ones are the whole car, with wheels that turn. All others of one model are one
## draw, with their own paint and lamps.
##
##   var fleet := Fleet.new()
##   add_child(fleet)
##   fleet.add("van", "res://assets/cars/van")                     # reads far.glb.bin now, and the whole car on another thread
##   fleet.show_vehicles(dt, camera.position, vehicles)
##
## A vehicle is a dictionary that is kept from frame to frame: {"model": "van", "at": Transform3D, "paint": {pigment, metal,
## flake}, "speed": m/s, "angle": of the front wheels, "lamps": bits of LIT}. Folders are as tools/vehicles makes them. A model
## without files can borrow another's shape: `add("van", other_folder, Vector3(1.0, 1.1, 1.05))`.

const Motorcar := preload("motorcar.gd")
const Bodywork := preload("bodywork.gd")
const Distant := preload("distant.gdshader")
const LIT := {"on": 1, "slow": 2, "left": 4, "right": 8}
const KINDS := {"paint": 1, "glass": 2}
# Finishes of kind "lamp", by the start of their names.
const LAMPS := {"drl": 3, "beam": 3, "tail": 4, "turn-l": 5, "turn-fl": 5, "turn-rl": 5, "turn-r": 6, "turn-fr": 6, "turn-rr": 6, "brake": 7}

## Whole cars at once, and how near one must be. It goes back a little further out, so that nobody flickers between the two.
var most := 8
var near := 34.0
var reach := 900.0
var models := {}
## Vehicle -> its whole car.
var _whole := {}
var _free := {}
var _mine: Array = []
var _tasks := {}


func add(id: String, folder: String, size := Vector3.ONE) -> bool:
	var sheet = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json"))) if FileAccess.file_exists(folder.path_join("sheet.json")) else null
	var file := folder.path_join("far.glb.bin")
	if not FileAccess.file_exists(file): file = folder.path_join("body.glb.bin")
	if not sheet is Dictionary or not FileAccess.file_exists(file): return false
	var node := MultiMeshInstance3D.new()
	node.multimesh = MultiMesh.new()
	node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	node.multimesh.use_custom_data = true
	node.multimesh.mesh = distant(file, sheet)
	var look := ShaderMaterial.new()
	look.shader = Distant
	node.material_override = look
	node.custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)
	add_child(node)
	models[id] = {"folder": folder, "sheet": sheet, "node": node, "size": size, "whole": FileAccess.file_exists(folder.path_join("body.glb.bin"))}
	return true


## Every part and finish of a file in one surface, for distant.gdshader.
static func distant(path: String, sheet: Dictionary) -> ArrayMesh:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var error := doc.append_from_buffer(FileAccess.get_file_as_bytes(path), "", state)
	assert(error == OK, path)
	var root := doc.generate_scene(state)
	var at := PackedVector3Array()
	var out := PackedVector3Array()
	var shade := PackedColorArray()
	var looks := PackedByteArray()
	var index := PackedInt32Array()
	for part: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var finish := String(part.name).get_slice("_", 1)
		var row: Dictionary = sheet.finishes.get(finish, {"kind": "trim"})
		if row.kind == "inside": continue
		var kind: int = KINDS.get(row.kind, 0)
		if row.kind == "lamp":
			for name in LAMPS:
				if finish.begins_with(name): kind = LAMPS[name]
		# Clear covers of lamps would hide them.
		if row.kind == "glass" and row.get("passes", 0.0) > 0.8: continue
		var arrays := part.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var seen = arrays[Mesh.ARRAY_COLOR]
		var own := Color(row.get("pigment", "#202020")) if row.get("pigment", "#202020") is String else Color(0.1, 0.1, 0.1)
		var look := PackedByteArray([roundi(row.get("rough", 0.5) * 255), roundi(row.get("metal", 0.0) * 255), kind, roundi(row.get("flake", 0.0) * 255)])
		var from := at.size()
		at.append_array(points)
		out.append_array(arrays[Mesh.ARRAY_NORMAL])
		for i in points.size():
			own.a = seen[i].r if seen else 1.0
			shade.append(own)
			looks.append_array(look)
		for i in arrays[Mesh.ARRAY_INDEX]: index.append(from + i)
	root.free()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = out
	arrays[Mesh.ARRAY_COLOR] = shade
	arrays[Mesh.ARRAY_CUSTOM0] = looks
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return mesh


## A paint from a sheet by a number from 0 to 1, or a plain one.
func paint(id: String, pick: float) -> Dictionary:
	var paints: Dictionary = models[id].sheet.get("paints", {}) if models.has(id) else {}
	if paints.is_empty(): return {"pigment": "#c9cacb", "metal": 0.1, "flake": 0.3}
	return paints.values()[mini(int(pick * paints.size()), paints.size() - 1)]


## All that are to be seen. Call it each frame, also with an empty list.
func show_vehicles(dt: float, eye: Vector3, all: Array) -> void:
	_fetch()
	var close := []
	var rows := {}
	for id in models: rows[id] = []
	for v in all:
		if not models.has(v.model): continue
		var away: float = eye.distance_squared_to(v.at.origin)
		if away > reach * reach: continue
		if away < pow(near * (1.25 if _whole.has(v.key) else 1.0), 2) and models[v.model].get("ready", false): close.append([away, v])
		else: rows[v.model].append(v)
	close.sort_custom(func(a, b): return a[0] < b[0])
	var now := {}
	for i in close.size():
		var v: Dictionary = close[i][1]
		# One new whole car in a frame at the most.
		if i < most: now[v.key] = v
		else: rows[v.model].append(v)
	for key in _whole.keys():
		if now.has(key): continue
		var car: Motorcar = _whole[key].car
		car.visible = false
		_free[_whole[key].model].append(car)
		_whole.erase(key)
	var made := 0
	for key in now:
		var v: Dictionary = now[key]
		if not _whole.has(key):
			if _free[v.model].is_empty() and made > 0:
				rows[v.model].append(v)
				continue
			if _free[v.model].is_empty(): made += 1
			_whole[key] = {"car": _take(v), "model": v.model}
		_stand(_whole[key].car, v, dt)
	for id in models: _write(models[id], rows[id])


func _take(v: Dictionary) -> Motorcar:
	var car: Motorcar
	if _free[v.model].is_empty():
		car = Motorcar.new()
		add_child(car)
		car.open(models[v.model].folder, false)
	else: car = _free[v.model].pop_back()
	car.visible = true
	car.chassis.reset()
	car.paint(v.paint)
	return car


func _stand(car: Motorcar, v: Dictionary, dt: float) -> void:
	car.transform = v.at.scaled_local(models[v.model].size)
	car.roll(dt, v.get("speed", 0.0), v.get("angle", 0.0), v.at.basis.get_euler().y, v.get("speed", 0.0) == 0.0)
	var lit: int = v.get("lamps", 0)
	car.lamps({"on": lit & 1, "slow": lit & 2 != 0, "turn": 2 if lit & 12 == 12 else -1 if lit & 4 else 1 if lit & 8 else 0, "night": float(lit & 1), "throw": false})


func _write(model: Dictionary, rows: Array) -> void:
	var to: MultiMesh = model.node.multimesh
	if to.instance_count < rows.size(): to.instance_count = rows.size() + 8
	to.visible_instance_count = rows.size()
	for i in rows.size():
		var v: Dictionary = rows[i]
		to.set_instance_transform(i, v.at.scaled_local(model.size) if model.size != Vector3.ONE else v.at)
		var coat := Color(v.paint.pigment).srgb_to_linear() if v.paint.pigment is String else v.paint.pigment as Color
		coat.a = v.get("lamps", 0)
		to.set_instance_custom_data(i, coat)


# One whole car is read at a time, on another thread, the first time that it is wanted.
func _fetch() -> void:
	for id in _tasks.keys():
		if not WorkerThreadPool.is_task_completed(_tasks[id]): return
		WorkerThreadPool.wait_for_task_completion(_tasks[id])
		_tasks.erase(id)
		models[id].ready = true
		_free[id] = []
	for id in models:
		if models[id].get("ready", false) or not models[id].whole: continue
		var folder: String = models[id].folder
		_tasks[id] = WorkerThreadPool.add_task(func(): Motorcar.fetch(folder.path_join("body.glb.bin")))
		return


## Waits until every whole car is read, for a picture.
func ready_all() -> void:
	while true:
		for id in _tasks: WorkerThreadPool.wait_for_task_completion(_tasks[id])
		for id in _tasks:
			models[id].ready = true
			_free[id] = []
		_tasks.clear()
		_fetch()
		if _tasks.is_empty(): return


func _exit_tree() -> void:
	for id in _tasks: WorkerThreadPool.wait_for_task_completion(_tasks[id])
	_tasks.clear()
