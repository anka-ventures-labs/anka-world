extends Node3D
## Bodies for a town, so that bullets, grenades, blasts and what falls meet its streets, walls and roofs. Feet and cars do not need it: they ask footing.gd.
##
##   solid.of["wall"] = "brick"                 # what this place is built of, by names of matter.json. See OF
##   add_child(solid)
##   solid.take(town)                           # before town.follow() or fill(), or after: what is there already is taken as well
##
## Each section gets one body out of the very triangles that are drawn, one shape for each finish, and goes with its section. `surfaces` in its metadata names what each shape
## is made of, as blow.gd reads it. Nobody can be inside a wall that is only a skin: it stops from both sides.

const Town := preload("town.gd")

## Finish -> matter. What is not here is stone. `wall` and `roof` are STAND-INS: a map does not say what a house is built of.
const OF := {"road": "asphalt", "zebra": "asphalt", "line_centre": "asphalt", "line_lane": "asphalt", "line_stop": "asphalt", "pavement": "concrete", "path": "earth", "kerb": "stone",
	"ground": "earth", "wood": "earth", "grass": "grass", "sand": "sand", "water": "water", "wall": "plaster", "roof": "ceramic"}

var of := OF.duplicate()
var layer := 1
var town: Town
## Section -> its body.
var bodies := {}


func take(from: Town) -> void:
	let_go()
	town = from
	town.solid_roads = self
	town.came.connect(_came)
	town.left.connect(_left)
	for id in town.shown: _came(id, town.shown[id])


func let_go() -> void:
	if is_instance_valid(town):
		if town.solid_roads == self: town.solid_roads = null
		town.came.disconnect(_came)
		town.left.disconnect(_left)
	town = null
	for id in bodies.keys(): _left(id)


func _came(id: String, section: Node3D) -> void:
	_left(id)
	var body := StaticBody3D.new()
	body.collision_layer = layer
	body.collision_mask = 0
	var names := []
	for part: MeshInstance3D in section.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var arrays: Array = part.mesh.surface_get_arrays(i)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			if arrays[Mesh.ARRAY_INDEX]:
				var at := points
				points = PackedVector3Array()
				for k in arrays[Mesh.ARRAY_INDEX]: points.append(at[k])
			if points.is_empty(): continue
			var shape := ConcavePolygonShape3D.new()
			shape.backface_collision = true
			shape.set_faces(section.transform.affine_inverse() * _within(part, section) * points if part != section else points)
			var holder := CollisionShape3D.new()
			holder.shape = shape
			holder.set_meta("finish", part.mesh.surface_get_material(i).resource_name if part.mesh.surface_get_material(i) else "")
			body.add_child(holder)
			names.append(of.get(part.mesh.surface_get_material(i).resource_name if part.mesh.surface_get_material(i) else "", "stone"))
	body.set_meta("surfaces", names)
	bodies[id] = body
	# With the section, so that it moves with the town and never outlives what is seen.
	section.add_child(body)


## The triangles of one finish of a section are others now: ruins.gd.
func swap(id: String, finish: String, faces: PackedVector3Array) -> void:
	if not is_instance_valid(bodies.get(id)): return
	for holder in bodies[id].get_children():
		if holder.get_meta("finish", "") != finish: continue
		holder.disabled = faces.is_empty()
		if faces.is_empty(): continue
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(faces)
		holder.shape = shape


static func _within(part: Node3D, top: Node3D) -> Transform3D:
	var out := part.transform
	var at := part.get_parent()
	while at and at != top:
		if at is Node3D: out = at.transform * out
		at = at.get_parent()
	return top.transform * out


func _left(id: String) -> void:
	if bodies.has(id) and is_instance_valid(bodies[id]): bodies[id].queue_free()
	bodies.erase(id)
