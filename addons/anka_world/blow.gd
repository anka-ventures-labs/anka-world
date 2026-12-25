extends RefCounted
## What a blow is, and how whatever is hit answers. This is the one place that says so, for bullets, blades, fragments, cars and what falls. Metres, joules, newton seconds.
##
## A blow is a Dictionary, made by of():
##   at        where it lands, in the world
##   way       where it goes, of length 1
##   energy    J that it brings
##   push      N s that it brings: mass times speed, and up to twice that if it bounces off
##   kind      "shot", "fragment", "cut", "thrust", "blunt", "blast", "car" or "fall"
##   wide      metres it is spread over, 0 for a point
##   normal    out of the surface, ZERO if nobody knows
##   on        the body it lands on, `shape` which of its shapes, -1 if nobody knows
##   by        who did it, or null
##
## Whatever wants to feel blows puts itself into the metadata of its bodies with feel(), and has
##   struck(blow) -> Dictionary     what came of it. {} is nothing worth telling. Else any of
##       broke     true: it came apart there, so no mark is left on it
##       part      which limb it was
##       mass      kg that a car sets in motion with it, if it stands fast
##       busy      true if it is still coming apart from the blow before: a car waits for it
## and may have
##   mass() -> float                what it weighs, if that is not its body's own mass. Whoever has neither stands fast
##   carried(way, speed, box, place)      a car's front goes on pushing: whatever of it lies in that box goes at least so fast. Every physics frame while they touch
## A loose body that feels nothing is pushed. Everything else stands as if nothing had been.
##
## A blast reaches many at once. weapons/blast.gd finds bodies. What is made of hundreds of them, such as a wall, joins the group BLASTS instead and has
##   blast(at, radius, energy, cover)     `energy` in joules at one metre, `cover` the layers that may stand in the way
##
## A body says what it is made of by its metadata `surface`, a name of matter.json. One of many materials has `surfaces`, a name for each of its shapes. One made of triangles, which have no size,
## says by `box`, an AABB in its own space, how large it is, or a blast passes it by and a car drives through.

const FEELS := "feels"
const BLASTS := "anka_blasts"


static func of(at: Vector3, way: Vector3, energy: float, push: float, kind := "blunt", more := {}) -> Dictionary:
	var blow := {"at": at, "way": way.normalized(), "energy": maxf(energy, 0.0), "push": maxf(push, 0.0), "kind": kind, "wide": 0.0, "normal": Vector3.ZERO, "on": null, "shape": -1, "by": null}
	blow.merge(more, true)
	return blow


## The same out of what flies: a hit as flight.gd and blade.gd tell it, or Godot's ray with `direction`, `speed` and `energy` added.
static func out_of(hit: Dictionary, kind := "shot", more := {}) -> Dictionary:
	var push: float = 2.0 * hit.energy / maxf(hit.get("speed", 0.0), 1.0) if not hit.has("mass") else sqrt(2.0 * hit.energy * hit.mass)
	var blow := of(hit.position, hit.direction, hit.energy, push, kind, {"normal": hit.get("normal", Vector3.ZERO), "on": hit.get("collider"), "shape": hit.get("shape", -1)})
	blow.merge(more, true)
	return blow


static func feel(body: Object, who: Object) -> void: body.set_meta(FEELS, who)


## Who feels it when this body is hit, or null.
static func feeler(body) -> Object:
	if not is_instance_valid(body) or not body.has_meta(FEELS): return null
	var who = body.get_meta(FEELS)
	return who if is_instance_valid(who) else null


## Gives it to whoever it lands on, and says what came of it.
static func land(blow: Dictionary) -> Dictionary:
	if not (blow.at.is_finite() and blow.way.is_finite() and is_finite(blow.energy) and is_finite(blow.push)): return {}
	var who := feeler(blow.on)
	if who: return who.struck(blow)
	if is_instance_valid(blow.on) and blow.on is RigidBody3D and not blow.on.freeze: blow.on.apply_impulse(blow.way * blow.push, blow.at - blow.on.global_position)
	return {}


## Whatever lies in a shape, as intersect_shape tells it, however much of it there is. Jolt counts each triangle of a mesh, so one street or one car fills any list and hides who stands on it. So long as
## the list is full, those found are put aside and it is asked again.
static func around(space: PhysicsDirectSpaceState3D, query: PhysicsShapeQueryParameters3D, most := 64) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var but := query.exclude
	while true: # each time at least one more is put aside
		var found := space.intersect_shape(query, most)
		out.append_array(found)
		if found.size() < most: break
		var more := query.exclude
		var had := more.size()
		for one in found: if one.rid not in more: more.append(one.rid)
		if more.size() == had: break
		query.exclude = more
	query.exclude = but
	return out


## How large a shape is, in its own space. Triangles and heights of the ground have no size here.
static func bounds(shape: RID) -> AABB:
	var data = PhysicsServer3D.shape_get_data(shape)
	var half := Vector3.ZERO
	match PhysicsServer3D.shape_get_type(shape):
		PhysicsServer3D.SHAPE_SPHERE: half = Vector3.ONE * data
		PhysicsServer3D.SHAPE_BOX: half = data
		PhysicsServer3D.SHAPE_CAPSULE, PhysicsServer3D.SHAPE_CYLINDER: half = Vector3(data.radius, data.height * 0.5, data.radius)
		PhysicsServer3D.SHAPE_CONVEX_POLYGON:
			if data.is_empty(): return AABB()
			var box := AABB(data[0], Vector3.ZERO)
			for point in data: box = box.expand(point)
			return box
	return AABB(-half, half * 2.0)


## What a body is made of there.
static func surface(body, shape := -1, usual := "stone") -> String:
	if not is_instance_valid(body): return usual
	if shape >= 0 and body.has_meta("surfaces"):
		var names: Array = body.get_meta("surfaces")
		if shape < names.size(): return names[shape]
	return body.get_meta("surface", usual)
