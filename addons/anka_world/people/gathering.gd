extends Node3D
## People who come to a place for some hours, with what they bring: a beach, a park, a market place. When it is full, many are there; early, late and in the
## rain few or none. Nobody appears or vanishes before one's eyes.
##
##   gathering.set_down(plan, "res://assets/people", footing)
##       plan: {"people": [{"at": [x, z], "yaw": 0, "who": "chairs/f03", "habits": {}, "from": 0.25}, ...],
##              "things": [{"what": "parasol", "at": [x, z], "from": 0.25, ...}, ...]}
##   gathering.step(delta, camera, Gathering.full(hour, rain), cut)       # every drawn frame. `cut` when the picture jumps, and everybody may change
##
## full() is 0 for an empty place and 1 for its busiest hour. `from` is how full it has to be before that one is there. What belongs together shares that number
## and a `party`, any number of its own: then it comes and goes as one, wherever the squares below end.
## visitors.gd says what a person needs, props/beach.gd what things there are. tools/people/gathering.py makes a plan of what an aerial photograph shows.
## `footing` has floor_height_at(Vector3), NAN where nobody can be, and `blocks`, as visitors.gd wants them. This node lies in the
## footing's own frame: move the parent of both, not this.

const Visitors := preload("visitors.gd")
const Beach := preload("../props/beach.gd")
const CELL := 40.0
const FAR := 320.0
## How finely `from` is told apart. More steps come and go in smaller groups and cost more draws.
const STEPS := 4
## How full it is by the hour of a dry day at a beach. A chosen curve: photographs show one hour of one day.
const DAY := [[7.0, 0.0], [8.5, 0.2], [10.5, 0.6], [12.0, 1.0], [16.0, 1.0], [18.0, 0.6], [19.5, 0.2], [20.5, 0.0]]

## One for each square and step: {"from", "middle", "wide", "visitors", "things", "here"}.
var parties: Array[Dictionary] = []
## What lies and stands there, as rows of the plan.
var things: Array = []
## Where the player sits, in this node's frame. Whoever sat there goes, and comes back unseen once it is free again. INF for nowhere.
var kept_free := Vector3.INF
var _sent: Array = []
var _footing
# Nobody has looked yet, so whoever belongs there is there.
var _new := true


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE: _lift()


func _lift() -> void:
	if not is_instance_valid(_footing): return
	for party in parties:
		for name in party.solid: _footing.blocks.erase(name)


## From 0 to 1 at an hour of a day like `day`, rows of hour and share. Rain sends them home.
static func full(hour: float, rain := 0.0, day: Array = DAY) -> float:
	var share := 0.0
	for i in day.size() - 1:
		if hour >= day[i][0] and hour <= day[i + 1][0]: share = remap(hour, day[i][0], day[i + 1][0], day[i][1], day[i + 1][1])
	return share * (1.0 - smoothstep(0.02, 0.2, rain))


func set_down(plan: Dictionary, shelf: String, footing) -> void:
	_lift()
	# At once, or their blocks would stand for another frame.
	for party in parties:
		party.visitors.free()
		party.things.free()
	parties.clear()
	_sent.clear()
	if transform != Transform3D.IDENTITY: push_warning("A gathering stands in the footing's own frame. Move the parent of both, or it is drawn beside its blocks")
	things.clear()
	_footing = footing
	_new = true
	var ground := func(p: Vector2) -> float: return footing.floor_height_at(Vector3(p.x, 1e4, p.y))
	var squares := {}
	var of := {}
	for kind in ["people", "things"]:
		for row in plan.get(kind, []):
			var at := Vector2(row.at[0], row.at[1])
			if is_nan(footing.floor_height_at(Vector3(at.x, row.get("y", 1e4), at.y))): continue
			var from := floorf(clampf(row.get("from", 0.0), 0.0, 0.999) * STEPS) / STEPS
			var key := Vector3(floorf(at.x / CELL), floorf(at.y / CELL), from)
			if row.has("party"):
				if not of.has(row.party): of[row.party] = key
				key = of[row.party]
			if not squares.has(key): squares[key] = {"people": [], "things": []}
			squares[key][kind].append(row)
	for key in squares:
		var visitors := Visitors.new()
		add_child(visitors)
		visitors.set_down(squares[key].people, shelf, footing)
		var lies := Node3D.new()
		add_child(lies)
		var laid: Array = Beach.lay(lies, squares[key].things, ground, CELL, FAR)
		things.append_array(laid)
		var solid := {}
		for i in laid.size():
			var size: float = Beach.STOPS.get(laid[i].what, 0.0) * 2.0
			if size == 0.0: continue
			var at := Vector2(laid[i].at[0], laid[i].at[1])
			solid["brought %d.%d" % [lies.get_instance_id(), i]] = {"at": Vector3(at.x, ground.call(at) + 0.5, at.y), "size": Vector3(size, 1.0, size), "rotation": laid[i].get("yaw", 0.0)}
		var box := AABB()
		for child in lies.get_children() + visitors.get_children():
			var its: AABB = child.transform * child.get_aabb()
			box = its if box.size == Vector3.ZERO else box.merge(its)
		visitors.here = false
		lies.visible = false
		# A shadow reaches further than what throws it.
		parties.append({"from": key.z, "middle": box.get_center(), "wide": box.size.length() * 0.5 + 6.0, "visitors": visitors, "things": lies, "solid": solid, "here": false})


func _come(party: Dictionary, there: bool) -> void:
	party.here = there
	party.visitors.here = there
	party.things.visible = there
	for name in party.solid:
		if there: _footing.blocks[name] = party.solid[name]
		else: _footing.blocks.erase(name)


## How many people are here now.
func count() -> int:
	return parties.reduce(func(n, party): return n + (party.visitors.people.filter(func(one): return is_instance_valid(one) and one.visible).size() if party.here else 0), 0)


## Whether somebody sits or stands within `radius` of a place in this node's frame.
func taken(at: Vector3, radius := 0.5) -> bool: return not _near(at, radius).is_empty()


func _near(at: Vector3, radius: float) -> Array:
	var out := []
	for party in parties:
		if not party.here or party.middle.distance_to(at) > party.wide: continue
		for one in party.visitors.people:
			if is_instance_valid(one) and one.visible and absf(one.position.y - at.y) < 1.0 and Vector2(one.position.x - at.x, one.position.z - at.z).length() < radius: out.append([party, one])
	return out


func step(dt: float, camera: Camera3D, share: float, cut := false) -> void:
	cut = cut or _new
	_new = false
	var eye: Vector3 = global_transform.affine_inverse() * camera.global_position
	for party in parties:
		var due: bool = share > party.from
		if due != party.here and (cut or not _seen(party, eye, camera)): _come(party, due)
		party.visitors.tidy()
		if party.here and eye.distance_to(party.middle) < FAR + party.wide: party.visitors.step(dt, eye)
	for i in range(_sent.size() - 1, -1, -1):
		var one = _sent[i][1]
		if is_instance_valid(one):
			if kept_free.is_finite() and one.position.distance_to(kept_free) < 1.0: continue
			if not cut and _seen({"middle": one.position, "wide": 2.0}, eye, camera): continue
			_sent[i][0].visitors.send(one, true)
		_sent.remove_at(i)
	if kept_free.is_finite():
		for row in _near(kept_free, 0.5):
			row[0].visitors.send(row[1], false)
			_sent.append(row)


func _seen(party: Dictionary, eye: Vector3, camera: Camera3D) -> bool:
	if eye.distance_to(party.middle) > FAR + party.wide: return false
	var middle: Vector3 = global_transform * party.middle
	for plane in camera.get_frustum():
		if plane.distance_to(middle) > party.wide: return false
	return true
