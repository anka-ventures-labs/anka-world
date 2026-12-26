extends RefCounted
## Separates a complete door from a loaded car. Release after the last dent,
## before the next physics step. The caller owns the returned sibling and
## decides when to remove it. Car.open restores all panels on a new car.
const Car := preload("car.gd")
const MASS := 32.0 # kg, estimated complete front door
const SAMPLES := 128 # approximate convex hull for the solid part of the door


## Inherited and additional linear velocity in world metres per second.
## Returns null when a door is absent or already released. The visible glass
## follows the door but does not enlarge the hull if it was blown away.
static func door(car: Car, key: String, inherited: Vector3, kick: Vector3) -> RigidBody3D:
	if not car.is_inside_tree() or car.sheet.parts.get(key, {}).get("role") != "door": return null
	var pieces: Array = car.body.parts.get(key, [])
	if pieces.is_empty(): return null
	var frame: Transform3D = pieces[0].global_transform.orthonormalized()
	var local := frame.affine_inverse()
	var points := PackedVector3Array()
	for part: MeshInstance3D in pieces:
		var finish := String(part.name).get_slice("_", 1)
		var glass: bool = car.sheet.finishes[finish].kind == "glass"
		if glass and (car.windows.get(finish, 0.0) > 0.0 or _gone(car, finish)): continue
		var to := local * part.global_transform
		var vertices: PackedVector3Array = part.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for i in range(0, vertices.size(), maxi(1, ceili(float(vertices.size()) / SAMPLES))):
			var p := vertices[i]
			if car.wreck: p += car.wreck.at(p)
			points.append(to * p)
	if points.size() < 4: return null
	var box := AABB(points[0], Vector3.ZERO)
	for p in points: box = box.expand(p)
	var center := box.get_center()
	for i in points.size(): points[i] -= center
	var hull := ConvexPolygonShape3D.new()
	hull.points = points
	hull.margin = 0.006
	var shape := CollisionShape3D.new()
	shape.shape = hull
	var panel := RigidBody3D.new()
	panel.name = "Released_" + key
	panel.mass = MASS
	panel.collision_layer = 0
	panel.collision_mask = 1
	panel.continuous_cd = true
	panel.physics_material_override = PhysicsMaterial.new()
	panel.physics_material_override.friction = 0.65
	panel.physics_material_override.bounce = 0.12
	panel.add_child(shape)
	panel.top_level = true
	panel.transform = frame.translated_local(center)
	panel.linear_velocity = inherited + kick
	# Estimated centre of pressure below the middle and towards the hinge.
	# A kick through that side sets the panel tumbling as it clears the car.
	var lever := frame.basis * (box.size * Vector3(0, -0.10, -0.14))
	var inertia := maxf(0.03, box.size.length_squared() / 12.0)
	panel.angular_velocity = (lever.cross(kick) / inertia).limit_length(13.0)
	car.get_parent().add_child(panel)
	car.body.parts.erase(key)
	car.doors.erase(key)
	for part: MeshInstance3D in pieces:
		# Wreck.dress allocates a new deformation texture on every change.
		# Duplicating each material freezes the current texture and cracks.
		if part.material_override:
			part.material_override = part.material_override.duplicate()
			if part.material_override is ShaderMaterial:
				part.material_override.set_shader_parameter("bent_fraction", 1.)
				part.material_override.set_shader_parameter("bent_before", null)
		part.reparent(panel, true)
	return panel


static func _gone(car: Car, finish: String) -> bool:
	if not car.wreck: return false
	for index in car.wreck.gone:
		if car.wreck.form.panes[index].finish == finish: return true
	return false


## Estimate hinge failure from the lateral velocity change at the door.
## The frame is car-local. Avoid freeing either panel on a nose or roof hit.
static func shear(car: Car, point: Vector3, delta: Vector3, carry: Vector3) -> RigidBody3D:
	if not car.wreck or absf(delta.x) < 4.5 or point.y < .05 or point.y > 1.45: return null
	var key := "door-fr" if point.x > 0. else "door-fl"
	if not car.sheet.parts.has(key) or not car.body.parts.has(key): return null
	var hinge: Vector3 = Car.Cabin.vector(car.sheet.parts[key].pivot)
	var lever := point.z - hinge.z
	if absf(point.x - hinge.x) > .52 or lever < -.16 or lever > 1.33: return null
	# Estimate a weaker frame where the steel around the hinge is crushed.
	var dent := minf(.35, car.wreck.at(hinge).length())
	var strain := absf(delta.x) * clampf(.62 + .46 * lever, .5, 1.2)
	if strain < 5.4 * (1. - dent): return null
	var pieces: Array = car.body.parts[key]
	if pieces.is_empty(): return null
	var copies := []
	var names := []
	for mesh in pieces:
		names.append(mesh.name)
		var replacement: MeshInstance3D = mesh.duplicate()
		replacement.visible = false
		mesh.get_parent().add_child(replacement)
		copies.append(replacement)
	var outward := Vector3(signf(point.x), .35, -.14).normalized()
	var panel := door(car, key, carry, car.global_basis * outward * minf(7., strain * .71))
	if panel:
		# Put the original names back once their siblings have left. Bodywork
		# uses these names to look up materials after a repair.
		for i in copies.size(): copies[i].name = names[i]
		# A top-level Node3D inherits lifetime but no motion from the car.
		panel.reparent(car, true)
		car._repairs[key] = {"panel":panel, "pieces":copies}
	else:
		for copy in copies: copy.queue_free()
	return panel
