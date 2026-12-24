extends Node3D
## People who stand about at places of their own: at a lookout, before a shop, two who talk. All of them solid.
##
##   visitors.set_down(rows, "res://assets/people/lookout", town.footing)
##       rows: [{"at": [x, z], "yaw": 0 looks north, "who": folder in the shelf, "habits": {"look": 2, "picture": 1}}, ...]
##   visitors.step(delta, eye)                        # every drawn frame
##
## Measure where people stand, or say that you chose it. standing.gd says what one of them can do.

const Standing := preload("standing.gd")
## Metres from which on nobody is drawn, and up to which each moves in every frame. Further off a third of that is enough.
const FAR := 260.0
const NEAR := 30.0

var people: Array[Standing] = []
## Whether they are here at all. Gone, nobody is drawn, moves or stands in the way. They come back to where they were.
var here := true: set = _come
var _footing
var _solid := []
var _late := PackedFloat32Array()
var _turn := 0


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE: _lift()


func _come(there: bool) -> void:
	if there == here: return
	here = there
	visible = there
	if there:
		for i in people.size(): _block(i)
	elif is_instance_valid(_footing):
		for name in _solid: _footing.blocks.erase(name)


## One of them goes, or comes back to where they were: somebody who sat where the player sits now.
func send(one: Standing, there: bool) -> void:
	var i := people.find(one)
	if i < 0: return
	one.visible = there
	if here and there: _block(i)
	elif is_instance_valid(_footing): _footing.blocks.erase(_solid[i])


func _block(i: int) -> void:
	if is_instance_valid(_footing) and is_instance_valid(people[i]) and people[i].visible:
		_footing.blocks[_solid[i]] = {"at": people[i].position + Vector3.UP * 0.9, "size": Vector3(0.5, 1.8, 0.4), "rotation": people[i].rotation.y}


# Whoever is not there any more stops nobody.
func _lift() -> void:
	if is_instance_valid(_footing):
		for name in _solid: _footing.blocks.erase(name)
	_solid.clear()


## On the ground of `footing`, which knows them from then on as blocks. Somebody whose folder is not there is left out, and so is who would stand on no ground.
func set_down(rows: Array, shelf: String, footing) -> void:
	_lift()
	_footing = footing
	if transform != Transform3D.IDENTITY: push_warning("Visitors stand in the footing's own frame. Move the parent of both, or they are drawn beside their blocks")
	for one in people:
		if is_instance_valid(one): one.queue_free()
	people.clear()
	for i in rows.size():
		var row: Dictionary = rows[i]
		var folder: String = shelf.path_join(row.who)
		var high: float = footing.floor_height_at(Vector3(row.at[0], row.get("y", 1e4), row.at[1]))
		if is_nan(high):
			push_warning("No ground under visitor %d" % i)
			continue
		var one := Standing.new()
		add_child(one)
		one.habits = row.get("habits", {})
		if not one.open(folder, hash([i, row.at])):
			one.free()
			continue
		one.transform = Transform3D(Basis(Vector3.UP, row.yaw), Vector3(row.at[0], high, row.at[1]))
		one.visibility_range_end = FAR
		people.append(one)
		_solid.append("visitor %d.%d" % [get_instance_id(), i])
		if here: _block(people.size() - 1)
	_late.resize(people.size())
	_late.fill(0.0)


## `eye` in this node's own frame.
func step(dt: float, eye: Vector3) -> void:
	tidy()
	if not here: return
	_turn += 1
	for i in people.size():
		_late[i] += dt
		var away := people[i].position.distance_to(eye)
		if away > NEAR and (_turn + i) % (3 if away < FAR else 30): continue
		people[i].step(_late[i])
		_late[i] = 0.0


## Whoever was freed by somebody else stops nobody either. step() does this.
func tidy() -> void:
	for i in range(people.size() - 1, -1, -1):
		if is_instance_valid(people[i]): continue
		if is_instance_valid(_footing): _footing.blocks.erase(_solid[i])
		for list in [people, _solid]: list.remove_at(i)
		_late.remove_at(i)
