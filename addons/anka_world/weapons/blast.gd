extends RefCounted
# Who is reached by a blast, and who by a flash. Counts how much of a body can be seen from where it went off. What that
# does to the body is for the game to say. All static, nothing is kept.

const Blow := preload("../blow.gd")
const RAYS := 4 # 4 x 4 over the body as the blast sees it, so half a body behind a wall is half covered


# `blast` is a data sheet's: `core`, metres of full effect, and `radius`, where it ends. Between them it falls evenly:
# a source's "half of those standing there" radius lies half way. Returns {collider, rid, position: its nearest point,
# distance, share: 0 to 1, open: how much of it is not covered, area: m2 of it that the blast sees, way: from the blast to its middle, for a push}, the
# most hurt first. Bodies fully covered are left out. Meshes and height maps of the ground have no size here and are left out too, unless the
# body's metadata has a `box`.
# `most` is how many shapes are asked for at once. Give a `mask` with what can be hurt: a city's walls cost time.
# With `areas` it also finds hitboxes made of Area3D, one entry for each. Only bodies give cover, and the body that wears the
# hitboxes would hide them: leave it out by `cover` or `exclude`.
static func reach(space: PhysicsDirectSpaceState3D, at: Vector3, blast: Dictionary, mask := 0xFFFFFFFF, exclude: Array[RID] = [],
		cover := 0xFFFFFFFF, most := 128, areas := false) -> Array:
	if blast.radius <= 0.0: return []
	var ball := SphereShape3D.new()
	ball.radius = blast.radius
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.transform.origin = at
	query.collision_mask = mask
	query.exclude = exclude
	query.collide_with_areas = areas
	# One box in the body's own axes around those of its shapes that are near.
	var boxes := {}
	var owners := {}
	for found in Blow.around(space, query, most):
		var area := found.collider is Area3D
		var size := _size(PhysicsServer3D.area_get_shape(found.rid, found.shape) if area else PhysicsServer3D.body_get_shape(found.rid, found.shape))
		if size.size == Vector3.ZERO:
			# Triangles have no size of their own.
			if area or not found.collider.has_meta("box"): continue
			boxes[found.rid] = found.collider.get_meta("box")
			owners[found.rid] = found.collider
			continue
		var box: AABB = (PhysicsServer3D.area_get_shape_transform(found.rid, found.shape) if area
			else PhysicsServer3D.body_get_shape_transform(found.rid, found.shape)) * size
		boxes[found.rid] = boxes[found.rid].merge(box) if boxes.has(found.rid) else box
		owners[found.rid] = found.collider
	var reached := []
	for rid: RID in boxes:
		var place: Transform3D = (PhysicsServer3D.area_get_transform(rid) if owners[rid] is Area3D
			else PhysicsServer3D.body_get_state(rid, PhysicsServer3D.BODY_STATE_TRANSFORM))
		var here := place.affine_inverse() * at
		var box: AABB = boxes[rid]
		var near := place * here.clamp(box.position, box.end)
		var distance := at.distance_to(near)
		var share := fall(distance, blast)
		if share <= 0.0: continue
		var way := place * box.get_center() - at
		# Of something large only the part within reach counts.
		var part := box.intersection(AABB(here - Vector3.ONE * blast.radius, Vector3.ONE * 2.0 * blast.radius))
		var open := _open(space, at, place, part, rid, exclude, cover)
		if open <= 0.0: continue
		reached.append({"collider": owners[rid], "rid": rid, "position": near, "distance": distance, "share": share * open, "open": open, "area": _seen(place, part, way) * open,
			"way": way.normalized() if way.length() > 1e-3 else Vector3.UP})
	reached.sort_custom(func(a, b): return a.share > b.share)
	return reached


# How much of a flash an eye gets, 0 to 1. `eye` looks along its -Z. `exclude` holds the bodies of whoever looks. With the
# back to it a little still comes round from the walls: `behind`, 0.15 unless the sheet says. ESTIMATE for play.
static func dazzle(space: PhysicsDirectSpaceState3D, at: Vector3, eye: Transform3D, blast: Dictionary, exclude: Array[RID] = [],
		cover := 0xFFFFFFFF) -> float:
	if blast.radius <= 0.0: return 0.0
	var way := at - eye.origin
	var bright := fall(way.length(), blast)
	if bright <= 0.0: return 0.0
	if way.length() > 0.01 and space.intersect_ray(PhysicsRayQueryParameters3D.create(eye.origin, at, cover, exclude)): return 0.0
	var off := (-eye.basis.z).angle_to(way) if way.length() > 0.01 else 0.0
	# In full while it is on the screen, and down to the rest where the eye's own field ends.
	return bright * lerpf(1.0, blast.get("behind", 0.15), smoothstep(deg_to_rad(40.0), deg_to_rad(100.0), off))


# The pieces of a grenade's body, each along a line of its own, evenly to all sides. `fragments` is a data sheet's: `many`, `mass` in kg, `speed` in m/s when they part, and `slows`, metres
# after which one has 1/e of that. Returns what each met that still brings `least` joules, as flight.gd tells a hit: {position, normal, collider, shape, rid, direction, distance, speed, energy, mass}.
# All in one go: at 2 km/s they are where they stop within a frame. One ray each.
static func fragments(space: PhysicsDirectSpaceState3D, at: Vector3, of: Dictionary, rng: RandomNumberGenerator, mask := 0xFFFFFFFF, exclude: Array[RID] = [], least := 8.0) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var far: float = of.slows * log(of.speed / sqrt(2.0 * least / of.mass))
	if far <= 0.0: return out
	var ray := PhysicsRayQueryParameters3D.create(at, at, mask, exclude)
	ray.hit_from_inside = false
	# Along a spiral from pole to pole, turned by chance and each a little beside its place.
	var turn := Basis(Quaternion(Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized(), rng.randf() * TAU))
	var many: int = of.many
	var beside := sqrt(4.0 * PI / many) * 0.5
	for i in many:
		var y := 1.0 - 2.0 * (i + 0.5) / many
		var wide := sqrt(1.0 - y * y)
		var round_ := i * 2.399963
		var way := (turn * Vector3(cos(round_) * wide, y, sin(round_) * wide) + Vector3(rng.randf_range(-beside, beside), rng.randf_range(-beside, beside), rng.randf_range(-beside, beside))).normalized()
		ray.to = at + way * far
		var hit := space.intersect_ray(ray)
		if hit.is_empty(): continue
		hit.direction = way
		hit.distance = at.distance_to(hit.position)
		hit.speed = of.speed * exp(-hit.distance / of.slows)
		hit.mass = of.mass
		hit.energy = 0.5 * of.mass * hit.speed * hit.speed
		out.append(hit)
	return out


static func fall(distance: float, blast: Dictionary) -> float:
	if distance <= blast.core: return 1.0
	return clampf((blast.radius - distance) / maxf(blast.radius - blast.core, 1e-6), 0.0, 1.0)


# Share of a grid across the body, square to the blast, that a straight line reaches.
static func _open(space: PhysicsDirectSpaceState3D, at: Vector3, place: Transform3D, box: AABB, rid: RID, exclude: Array[RID], cover: int) -> float:
	var middle := place * box.get_center()
	var way := middle - at
	if way.length() < 0.05: return 1.0
	way = way.normalized()
	var side := way.cross(Vector3.UP if absf(way.y) < 0.95 else Vector3.RIGHT).normalized()
	var up := side.cross(way)
	var half := box.size * 0.5
	var wide := 0.0
	var tall := 0.0
	for i in 3:
		wide += absf(place.basis[i].dot(side)) * half[i]
		tall += absf(place.basis[i].dot(up)) * half[i]
	var but := exclude.duplicate()
	but.append(rid)
	var ray := PhysicsRayQueryParameters3D.create(at, at, cover, but)
	var clear := 0
	for x in RAYS:
		for y in RAYS:
			ray.to = middle + side * wide * ((x + 0.5) * 2.0 / RAYS - 1.0) + up * tall * ((y + 0.5) * 2.0 / RAYS - 1.0)
			if not space.intersect_ray(ray): clear += 1
	return float(clear) / (RAYS * RAYS)


# Square metres of a box as they are seen along a way.
static func _seen(place: Transform3D, box: AABB, way: Vector3) -> float:
	var to := way.normalized() * place.basis.orthonormalized()
	return absf(to.x) * box.size.y * box.size.z + absf(to.y) * box.size.x * box.size.z + absf(to.z) * box.size.x * box.size.y


static func _size(shape: RID) -> AABB:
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
