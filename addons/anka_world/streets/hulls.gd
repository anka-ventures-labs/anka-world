extends Node3D
## Bodies for cars, so that they stop bullets and fragments and feel what hits them: those that drive, those that stand and the player's own.
##
##   hulls.sync(Hulls.driving(traffic, models) + Hulls.standing(lot) + [{"id": "own", "folder": mine, "at": ride.car.transform}], eye)   # every physics frame, after the traffic has moved
##   hulls.struck.connect(func(id, blow, surface): ...)                                               # by the id of the row
##
## A hull is the light copy that is drawn from afar, `far.glb.bin`, one shape for each finish, so glass is glass and a tyre is rubber. Cars of one folder share their shapes. The hull is as
## stiff as the drawing: doors stay shut and wheels straight, but `bend` pushes it in as a wreck.gd says. Nobody is moved by a blow here: see the signal.

const Blow := preload("../blow.gd")
const Car := preload("../vehicles/car.gd")
const Bodywork := preload("../dressing/bodywork.gd")

signal struck(id: Variant, blow: Dictionary, surface: String)
## A car has a body now, a whole one: whoever knows better bends it.
signal made(id: Variant)

## Metres from the eye within which cars have bodies.
var reach := 150.0
var layer := 1
## id -> body.
var bodies := {}
# A dynamic chassis owns these vehicles, including their incoming blows.
var _suspended := {}

func suspend(id, paused: bool) -> void:
	if not paused:
		_suspended.erase(id)
		return
	_suspended[id] = true
	if bodies.has(id): bodies[id].collision_layer = 0
	_drop(id)

var _folder := {}
var _bends := {} # id -> what a thread makes of it, or what waits for one
static var _made := {}


class Feels:
	var id: Variant
	var hulls: WeakRef
	func struck(blow: Dictionary) -> Dictionary:
		var to = hulls.get_ref()
		if to: to.struck.emit(id, blow, Blow.surface(blow.on, blow.shape, "metal"))
		return {}


## One row for each car: `id`, `folder`, and `at`, on the ground under the middle of its axles, as car.gd is placed.
func sync(rows: Array, eye: Vector3) -> void:
	var there := {}
	for row in rows:
		if _suspended.has(row.id) or row.at.origin.distance_to(eye) > reach: continue
		there[row.id] = true
		if _folder.get(row.id) != row.folder: _make(row.id, row.folder)
		if bodies.has(row.id): bodies[row.id].transform = row.at
	for id in _folder.keys(): if not there.has(id): _drop(id)


func folder(id) -> String: return _folder.get(id, "")


## A car was pushed in: its hull follows, some tenths of a second later, since another thread bends it. Null for a whole one. See ../vehicles/wreck.gd.
func bend(id, wreck) -> void:
	if not bodies.has(id): return
	if wreck == null or wreck.whole():
		_bends.erase(id)
		_wear(id, shapes(_folder[id]).shapes)
		return
	var faces: Array = shapes(_folder[id]).shapes.map(func(shape): return shape.get_faces())
	var job := {"out": [], "body": bodies[id]}
	job.task = WorkerThreadPool.add_task(_push_in.bind(wreck.snapshot(), faces, job))
	_waits.append(job)
	_bends[id] = job


var _waits := []
static func _push_in(wreck, faces: Array, job: Dictionary) -> void:
	var out := []
	for points: PackedVector3Array in faces:
		var seen := {}
		for i in points.size():
			# Six triangles share a corner.
			var p := points[i]
			var q = seen.get(p)
			if q == null:
				q = p + wreck.at(p)
				seen[p] = q
			points[i] = q
		out.append(points)
	job.out = out


func _wear(id, all: Array) -> void:
	for i in all.size(): bodies[id].get_child(i).shape = all[i]


func _physics_process(_dt: float) -> void:
	for job in _waits.duplicate():
		if not job.has("made"):
			if not WorkerThreadPool.is_task_completed(job.task): continue
			WorkerThreadPool.wait_for_task_completion(job.task)
			job.made = []
		var ids := _bends.keys().filter(func(id): return is_same(_bends[id], job) and is_same(bodies.get(id), job.body))
		if ids and job.made.size() < job.out.size():
			# One shape a frame: the engine sorts its triangles while everybody waits.
			var shape := ConcavePolygonShape3D.new()
			shape.backface_collision = true
			shape.set_faces(job.out[job.made.size()])
			job.made.append(shape)
			return
		_waits.erase(job)
		for id in ids:
			_bends.erase(id)
			_wear(id, job.made)
		return


func _exit_tree() -> void:
	for job in _waits: if not job.has("made"): WorkerThreadPool.wait_for_task_completion(job.task)
	_waits.clear()
	_bends.clear()


func _drop(id) -> void:
	_bends.erase(id)
	if bodies.has(id): bodies[id].queue_free()
	bodies.erase(id)
	_folder.erase(id)


func _make(id, folder: String) -> void:
	_drop(id)
	_folder[id] = folder
	var of := shapes(folder)
	if of.is_empty(): return
	var body := StaticBody3D.new()
	body.collision_layer = layer
	body.collision_mask = 0
	for shape in of.shapes:
		var holder := CollisionShape3D.new()
		holder.shape = shape
		body.add_child(holder)
	body.set_meta("surfaces", of.surfaces)
	body.set_meta("box", of.box) # for blasts
	var feels := Feels.new()
	feels.id = id
	feels.hulls = weakref(self)
	body.set_meta("car", id)
	Blow.feel(body, feels)
	bodies[id] = body
	add_child(body)
	made.emit(id)


## {shapes, surfaces} of a car's folder, made once, or {} if it has no light copy.
static func shapes(folder: String) -> Dictionary:
	if _made.has(folder): return _made[folder]
	var path := folder.path_join("far.glb.bin")
	if not FileAccess.file_exists(path):
		push_error("No light copy of %s, so nothing stops at it" % folder)
		_made[folder] = {}
		return {}
	var sheet := Car.sheet_of(folder)
	var points := {}
	var model := Bodywork.read(path)
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var finish := String(part.name).get_slice("_", 1)
		var matter := matter_of(finish, sheet.finishes.get(finish, {}))
		if not points.has(matter): points[matter] = PackedVector3Array()
		var place := part.transform
		var up := part.get_parent()
		while up and up != model:
			if up is Node3D: place = up.transform * place
			up = up.get_parent()
		points[matter].append_array(place * part.mesh.get_faces())
	model.free()
	var out := {"shapes": [], "surfaces": [], "box": AABB()}
	for matter in points:
		if out.shapes.is_empty(): out.box = AABB(points[matter][0], Vector3.ZERO)
		for p in points[matter]: out.box = out.box.expand(p)
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(points[matter])
		out.shapes.append(shape)
		out.surfaces.append(matter)
	_made[folder] = out
	return out


static func matter_of(finish: String, row: Dictionary) -> String:
	if row.has("matter"): return row.matter
	if row.get("kind") in ["glass", "lamp"]: return "glass"
	return "rubber" if finish == "rubber" else "metal"


static func driving(traffic, models: Array) -> Array:
	var out := []
	for v in traffic.vehicles:
		if v.away or not v.kind.has("model"): continue
		var folder: String = models[v.kind.model].folder
		out.append({"id": v.id, "folder": folder, "at": axles_of(folder, traffic.pose(v))})
	return out


## Cars that streets/lot_cars.gd has put somewhere.
static func standing(lot) -> Array:
	return range(lot.cars.size()).map(func(i): return {"id": [lot.get_instance_id(), i], "folder": lot.cars[i].folder, "at": lot.cars[i].at})


# From the middle of the body, which the traffic knows, to that of the axles.
static var _ends := {}
static func axles_of(folder: String, at: Transform3D) -> Transform3D:
	if not _ends.has(folder): _ends[folder] = Car.ends(Car.sheet_of(folder))
	return at.translated_local(Vector3(0, 0, (_ends[folder].x - _ends[folder].y) * 0.5))
