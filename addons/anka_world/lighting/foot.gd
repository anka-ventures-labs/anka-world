extends MultiMeshInstance3D
## The dark at the foot of whatever stands on the ground, all of it one draw: cars, scooters, posts and trunks. See foot.gdshader. It needs a level and no more, for the shader finds road, kerb and slope itself.
##
##   var foot := Foot.new()
##   foot.plant(Foot.upright(0.08, 4.0), poses)                      # radius and height, metres. Origins where they meet the ground, their own up away from it
##   foot.plant(Foot.upright_as(mesh), poses)                        # or measured on what stands there
##   for one in Foot.feet_of(mesh): foot.plant(one[0], poses.map(func(p): return p * one[1]))   # or whatever it stands on, square or thin
##   foot.follow(eye)                                                # every frame: a town has thousands, and only those a few steps away are drawn
##
## Vehicles have theirs already: one alone is Foot.one(numbers), and vehicles/distant.gd writes its own rows with kind().

const Look := preload("foot.gdshader")
const Surroundings := preload("../surroundings.gd")
## What a kind may say, and what it is if it does not: foot.gdshader has the words.
const SAYS := {"half_size": Vector2(0.9, 2.1), "middle": 0.0, "rim": 1.75, "heights": Vector2(0.2, 0.8), "solid": 1.0, "track": 0.0, "axles": Vector2.ZERO, "wheel": Vector2.ZERO}

## Metres to which what was planted has any: a post is thinner than a pixel's worth of shade beyond.
const REACH := 45.0
const CELL := 24.0

static var _box: BoxMesh
var _kinds := []
# What was planted, by squares of the ground, and from where it was last put out.
var _cells := {}
var _seen := Vector3.INF


func _init() -> void:
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_custom_data = true
	multimesh.mesh = box()
	_dress(self, look([]))
	custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)


static func box() -> BoxMesh:
	if _box == null:
		_box = BoxMesh.new()
		_box.size = Vector3.ONE * 2.0
	return _box


static func _dress(node: GeometryInstance3D, material: ShaderMaterial) -> void:
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# There is no depth to read in the pictures that paint mirrors.
	node.layers = Surroundings.SMALL


static func look(numbers: Array) -> ShaderMaterial:
	var out := ShaderMaterial.new()
	out.shader = Look
	# After the ground and before any glass, which would come first by its distance.
	out.render_priority = -100
	out.set_shader_parameter("kinds", rows(numbers))
	return out


static func rows(numbers: Array) -> ImageTexture:
	var image := Image.create_empty(3, maxi(numbers.size(), 1), false, Image.FORMAT_RGBAF)
	for i in numbers.size():
		var n: Dictionary = SAYS.merged(numbers[i], true)
		image.set_pixel(0, i, Color(n.half_size.x, n.half_size.y, n.middle, n.rim))
		image.set_pixel(1, i, Color(n.heights.x, n.heights.y, n.solid, n.track))
		image.set_pixel(2, i, Color(n.axles.x, n.axles.y, n.wheel.x, n.wheel.y))
	return ImageTexture.create_from_image(image)


## A post, a trunk or a leg: something round and upright. It takes half the sky at its foot, and little two hands further.
static func upright(radius: float, high: float) -> Dictionary:
	return {"half_size": Vector2(radius, radius), "heights": Vector2(0.0, high), "solid": -1.0, "rim": clampf(radius * 6.0, 0.25, 1.6)}


## The same from what is drawn: as thick as it is a foot over the ground, above plates and flares. `part` leaves out surfaces whose material has another name, such as leaves.
static func upright_as(mesh: Mesh, part := "") -> Dictionary:
	var corners := PackedVector3Array()
	for s in mesh.get_surface_count():
		if part != "" and mesh.surface_get_material(s).resource_name != part: continue
		var data := mesh.surface_get_arrays(s)
		var points: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
		if data[Mesh.ARRAY_INDEX] == null: corners.append_array(points)
		else:
			for i: int in data[Mesh.ARRAY_INDEX]: corners.append(points[i])
	var high := 0.0
	for p in corners: high = maxf(high, p.y)
	var cut := minf(0.3, high * 0.5)
	var ring := PackedVector2Array()
	for i in corners.size():
		var a := corners[i]
		var b := corners[i - 2 if i % 3 == 2 else i + 1]
		if (a.y < cut) == (b.y < cut): continue
		var p := a.lerp(b, (cut - a.y) / (b.y - a.y))
		ring.append(Vector2(p.x, p.z))
	if ring.is_empty(): return {}
	var middle := Vector2.ZERO
	for p in ring: middle += p / ring.size()
	var thick := 0.0
	for p in ring: thick += middle.distance_to(p) / ring.size()
	return upright(thick, high)


## Something square that stands flat on the ground, such as a booth or a cabinet: width, height and depth.
static func block(size: Vector3) -> Dictionary:
	return {"half_size": Vector2(size.x, size.z) * 0.5, "heights": Vector2(0.0, size.y), "rim": clampf(size.y * 0.7, 0.25, 1.6), "axles": Vector2.ONE * 1e3}


## Whatever a thing stands on, measured where it leaves the ground: [numbers, where that is], one for a booth, two for a bench on two feet, four for a shelter on four posts.
static func feet_of(mesh: Mesh) -> Array:
	var high := mesh.get_aabb().end.y
	var cut := minf(0.08, high * 0.5)
	var parts: Array[Rect2] = []
	for s in mesh.get_surface_count():
		var data := mesh.surface_get_arrays(s)
		var points: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
		var order: PackedInt32Array = data[Mesh.ARRAY_INDEX] if data[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(points.size()))
		for i in range(0, order.size(), 3):
			var line := PackedVector2Array()
			for k in 3:
				var a := points[order[i + k]]
				var b := points[order[i + (k + 1) % 3]]
				if (a.y < cut) == (b.y < cut): continue
				var p := a.lerp(b, (cut - a.y) / (b.y - a.y))
				line.append(Vector2(p.x, p.z))
			if line.size() < 2: continue
			var one := Rect2(line[0], Vector2.ZERO).expand(line[1])
			# With all that it touches it is one foot.
			var k := 0
			while k < parts.size():
				if not parts[k].grow(0.03).intersects(one, true):
					k += 1
					continue
				one = one.merge(parts[k])
				parts.remove_at(k)
				k = 0
			parts.append(one)
	var out := []
	for one in parts:
		var thin := maxf(one.size.x, one.size.y) < 0.14
		out.append([upright(maxf(one.size.x, one.size.y) * 0.5, high) if thin else block(Vector3(maxf(one.size.x, 0.02), high, maxf(one.size.y, 0.02))), Transform3D(Basis(), Vector3(one.get_center().x, 0, one.get_center().y))])
	return out


## The dark of one thing alone, for whoever moves by itself.
static func one(numbers: Dictionary) -> MeshInstance3D:
	var out := MeshInstance3D.new()
	out.mesh = box()
	_dress(out, look([numbers]))
	var n: Dictionary = SAYS.merged(numbers, true)
	var wide: Vector2 = n.half_size + Vector2.ONE * n.rim
	out.custom_aabb = AABB(Vector3(-wide.x, -0.5, n.middle - wide.y), Vector3(wide.x * 2.0, 0.75, wide.y * 2.0))
	return out


## The number that such things have in stand().
func kind(numbers: Dictionary) -> int:
	var i := _kinds.find(numbers)
	if i >= 0: return i
	_kinds.append(numbers)
	material_override.set_shader_parameter("kinds", rows(_kinds))
	return _kinds.size() - 1


## Things of one kind that stay where they are. Nothing is drawn before follow().
func plant(numbers: Dictionary, poses: Array) -> void:
	if numbers.is_empty() or poses.is_empty(): return
	var row := Color(kind(numbers), 0, 0, 0)
	for pose: Transform3D in poses:
		var key := Vector2i(floori(pose.origin.x / CELL), floori(pose.origin.z / CELL))
		if not _cells.has(key): _cells[key] = []
		_cells[key].append([pose, row])
	_seen = Vector3.INF
	material_override.set_shader_parameter("far", Vector2(REACH - 15.0, REACH))


## Nothing planted any more.
func clear() -> void:
	_cells.clear()
	_seen = Vector3.INF
	multimesh.visible_instance_count = 0


func follow(eye: Vector3) -> void:
	if _cells.is_empty() or _seen.distance_to(eye) < 6.0: return
	_seen = eye
	var reach := REACH + 6.0
	var rows := []
	for x in range(floori((eye.x - reach) / CELL), floori((eye.x + reach) / CELL) + 1):
		for z in range(floori((eye.z - reach) / CELL), floori((eye.z + reach) / CELL) + 1):
			for row in _cells.get(Vector2i(x, z), []):
				if row[0].origin.distance_squared_to(eye) < reach * reach: rows.append(row)
	if multimesh.instance_count < rows.size(): multimesh.instance_count = rows.size() + 16
	multimesh.visible_instance_count = rows.size()
	for i in rows.size():
		multimesh.set_instance_transform(i, rows[i][0])
		multimesh.set_instance_custom_data(i, rows[i][1])
