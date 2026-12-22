extends SceneTree
# The people module on made-up bodies, headless: baked shade and curvature
# against known shapes, a garment cut to a torso, and the same garment on a
# taller body in another frame of reference. No character assets needed.
const Body := preload("res://addons/anka_world/people/body.gd")
const Bake := preload("res://addons/anka_world/people/bake.gd")
const Drape := preload("res://addons/anka_world/people/drape.gd")
const Person := preload("res://addons/anka_world/people/person.gd")
const NAMES := ["Hips", "Chest", "UpperArm", "Eye"]
# One frame is upright and in metres. The other lies down, in centimetres.
const FRAMES := [
	{"up": Vector3.UP, "ahead": Vector3.BACK, "metre": 1.0, "tall": 1.0},
	{"up": Vector3(0, 0, 1), "ahead": Vector3(0, -1, 0), "metre": 100.0, "tall": 1.15},
]
var failed := false


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


# A closed lathe about `up`: rows of [height, half width, half depth].
func lathe(rows: Array, centre: Vector3, frame: Dictionary, bone: Callable, inward := false) -> Array:
	var side: Vector3 = frame.up.cross(frame.ahead)
	var at := PackedVector3Array()
	var normal := PackedVector3Array()
	var uv := PackedVector2Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var index := PackedInt32Array()
	var n := 32
	for r in rows.size():
		for i in n + 1:
			var a := TAU * i / n
			at.append(centre + (frame.up * rows[r][0] + side * cos(a) * rows[r][1] + frame.ahead * sin(a) * rows[r][2]) * frame.metre)
			uv.append(Vector2(float(i) / n, float(r) / rows.size()))
			bones.append_array([bone.call(rows[r][0]), 0, 0, 0])
			weights.append_array([1.0, 0.0, 0.0, 0.0])
	normal.resize(at.size())
	for r in rows.size() - 1:
		for i in n:
			var k := r * (n + 1) + i
			var quad := [k, k + 1, k + n + 1, k + 1, k + n + 2, k + n + 1]
			for t in [0, 3]:
				var way := (at[quad[t + 2]] - at[quad[t]]).cross(at[quad[t + 1]] - at[quad[t]])
				for j in 3: normal[quad[t + j]] += way
			index.append_array(quad)
	var facing := 0.0
	var middle := Vector3.ZERO
	for p in at: middle += p / at.size()
	for v in at.size(): facing += normal[v].dot(at[v] - middle)
	var sign_out := (1.0 if facing > 0.0 else -1.0) * (-1.0 if inward else 1.0)
	for r in rows.size():
		var seam := r * (n + 1)
		var both := normal[seam] + normal[seam + n]
		normal[seam] = both
		normal[seam + n] = both
	for v in at.size(): normal[v] = normal[v].normalized() * sign_out
	if sign_out < 0.0:
		for t in range(0, index.size(), 3):
			var swap := index[t]
			index[t] = index[t + 1]
			index[t + 1] = swap
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = at
	out[Mesh.ARRAY_NORMAL] = normal
	out[Mesh.ARRAY_TEX_UV] = uv
	out[Mesh.ARRAY_BONES] = bones
	out[Mesh.ARRAY_WEIGHTS] = weights
	out[Mesh.ARRAY_INDEX] = index
	return out


func ball(radius: float, centre: Vector3, frame: Dictionary, inward := false) -> Array:
	var rows := []
	for i in 25:
		var a := PI * (i + 0.02) / 24.04
		rows.append([-cos(a) * radius, sin(a) * radius, sin(a) * radius])
	return lathe(rows, centre, frame, func(_h): return 3, inward)


func _initialize() -> void:
	var garments := []
	for frame in FRAMES:
		var tall: float = frame.tall
		var unit: float = frame.metre
		# A ball in the open sees the whole sky and bends by one over radius.
		var sphere := ball(0.02, Vector3.ZERO, frame)
		var alone := Body.new()
		alone.add(sphere, NAMES)
		alone.finish()
		var colors := Bake.surface(alone, sphere, NAMES, ["Eye"], unit)
		var open := 0.0
		var bend := 0.0
		for c in colors:
			open += c.r / colors.size()
			bend += c.g * Bake.SHARPEST / colors.size()
			check(c.b == 1.0, "An eyeball vertex is not marked")
		check(open > 0.98, "A ball in the open is shaded: %.3f" % open)
		check(absf(bend - 50.0) < 4.0, "Curvature of a 20 mm ball: %.1f per metre" % bend)
		sphere[Mesh.ARRAY_TEX_UV].fill(Vector2.ZERO)
		check(Bake.iris(sphere, colors, frame.ahead, unit) == Vector4.ZERO, "Zero UV scale sent to the cornea")
		# Inside a closed shell there is no sky, and nothing curves outward.
		var shell := ball(0.1, Vector3.ZERO, frame, true)
		var closed := Body.new()
		closed.add(shell, NAMES)
		closed.finish()
		var dark := Bake.surface(closed, shell, NAMES, [], unit)
		var most := 0.0
		for c in dark: most = maxf(most, c.r)
		check(most < 0.25, "The inside of a shell sees sky: %.3f" % most)
		check(dark[200].g == 0.0, "A hollow counts as convex")

		# A torso with a chest, a waist, legs apart and one arm in the way.
		var rows := []
		for i in 41:
			var h := lerpf(0.75, 1.45, i / 40.0)
			var chest := exp(-pow((h - 1.25) / 0.09, 2.0)) * 0.05
			var waist := exp(-pow((h - 1.03) / 0.08, 2.0)) * 0.03
			var wide := 0.17 * sqrt(clampf((1.46 - h) / 0.1, 0.05, 1.0))
			rows.append([h * tall, wide - waist * 0.6, 0.11 * sqrt(clampf((1.47 - h) / 0.1, 0.1, 1.0)) + chest - waist])
		var torso := lathe(rows, Vector3.ZERO, frame, func(h): return 0 if h < 1.1 * tall else 1)
		var arm := lathe([[1.0, 0.05, 0.05], [1.1, 0.05, 0.05], [1.2, 0.05, 0.05]], frame.ahead * 0.4 * unit, frame, func(_h): return 2)
		var trunk := Body.new()
		trunk.add(torso, NAMES, ["UpperArm"])
		trunk.add(arm, NAMES, ["UpperArm"])
		trunk.finish()
		var drape := Drape.new(trunk, frame.up, frame.ahead, unit)
		var panel := []
		for i in 30: panel.append([lerpf(1.3, 0.8, i / 29.0) * tall, 0.16 * tall])
		var middle: Vector3 = frame.up * 1.05 * tall * unit
		var even := Drape.new(trunk, frame.up, frame.ahead, unit)
		even.panel(panel.slice(0, 2), middle, 20, 0.006, 1.03 * tall)
		for p in even._at:
			check(p.dot(frame.up) > 1.2 * tall * unit, "An even panel has a vertex at the origin")
		drape.panel(panel, middle, 21, 0.006, 1.03 * tall)
		var cut := drape._at.size()
		drape.belt(middle, 1.03 * tall, 0.03, 0.008)
		var round_waist := 0.0
		for i in 72: round_waist += drape._at[cut + 73 + i].distance_to(drape._at[cut + 74 + i]) / unit
		check(absf(drape._uv[cut + 73 + 72].x - round_waist) < 0.001, "The weave of the belt is stretched")
		for s in [-1.0, 1.0]:
			drape.strap(frame.up * 1.2 * tall * unit, PackedFloat32Array([s * 0.08, s * 0.07]), 0.024, deg_to_rad(27), deg_to_rad(230), 0.008)
		var cloth := drape.arrays()
		garments.append(cloth)
		var at: PackedVector3Array = cloth[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = cloth[Mesh.ARRAY_NORMAL]
		check(at.size() == cut + 73 * 3 + 2 * 48 * 3, "Pieces of the garment are missing")
		var out := 0
		for v in at.size():
			# From outside, along the cloth's own normal, the cloth comes first.
			var p := at[v]
			var from_axis: Vector3 = p - frame.up * p.dot(frame.up)
			var skin := trunk.outer(frame.up * p.dot(frame.up), from_axis.normalized(), 0.6 * unit)
			if v < cut: check(skin < 0.0 or from_axis.length() - skin > 0.001 * unit, "Cloth inside the body at %s" % p)
			if normals[v].dot(from_axis) > 0.0 or p.dot(frame.up) > 1.3 * tall * unit: out += 1
			var sum := 0.0
			for k in 4:
				sum += cloth[Mesh.ARRAY_WEIGHTS][v * 4 + k]
				check(cloth[Mesh.ARRAY_WEIGHTS][v * 4 + k] < 0.001 or cloth[Mesh.ARRAY_BONES][v * 4 + k] < 2, "Cloth follows an arm")
			check(absf(sum - 1.0) < 1e-4, "Skin weights do not add up")
		check(out > at.size() * 0.97, "Cloth faces inward: %d of %d" % [at.size() - out, at.size()])
		# The cloth runs straight from the chest to the tie: further off the
		# hollow between them than the 6 mm it is cut with.
		var hollow := trunk.outer(frame.up * 1.12 * tall * unit, frame.ahead, 0.6 * unit)
		var span := 0.0
		for v in cut:
			if absf(at[v].dot(frame.up) - 1.12 * tall * unit) < 0.02 * unit: span = maxf(span, at[v].dot(frame.ahead))
		check(span > hollow + 0.008 * unit, "Cloth sinks into the hollow: %.3f over %.3f" % [span / unit, hollow / unit])
		# The width asked for is a length of cloth.
		var run := 0.0
		for c in 20: run += at[c].distance_to(at[c + 1]) / unit
		check(absf(run - 0.32 * tall) < 0.012, "Cloth is %.3f m wide" % run)
		var under := Bake.surface(trunk, torso, NAMES, [], unit)
		Drape.cover(cloth, torso, under, 0.03 * unit)
		var hidden := 0
		for c in under: hidden += int(c.a > 0.5)
		check(hidden > 100 and hidden < under.size() * 0.7, "Covered skin: %d of %d" % [hidden, under.size()])
	check(garments[0][Mesh.ARRAY_VERTEX].size() == garments[1][Mesh.ARRAY_VERTEX].size(), "The frame changes the cut")

	# A bake made for another mesh is refused, not misapplied.
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ball(0.02, Vector3.ZERO, FRAMES[0]))
	var count: int = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size()
	var baked := Person.bake({"ball": {"mesh": mesh, "solid": true}}, NAMES, FRAMES[0], [], [])
	var part: Dictionary = baked.parts.ball
	var shaded := Person.shaded(mesh, part)
	check(shaded != mesh and shaded.surface_get_arrays(0)[Mesh.ARRAY_COLOR].size() == count, "Baked colours are not applied")
	var other := ArrayMesh.new()
	other.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ball(0.03, Vector3.ZERO, FRAMES[0]))
	check(Person.shaded(other, part) == other, "Different shape with same vertex count accepted")
	part.colors = part.colors.slice(0, -1)
	check(Person.shaded(mesh, part) == mesh, "Short colour array accepted")
	var card := Person.material(true, {"albedo": GradientTexture2D.new()})
	check(card.next_pass != null and card.shader != card.next_pass.shader, "Hair cards have no soft edge")
	check(Person.material(false, {}).next_pass == null, "Skin has a second pass")
	# Light spread under the skin is moved, never added.
	for w in [0.0, 0.1, 0.55]:
		var sum := 0.0
		for i in 2000:
			var c := -1.0 + (i + 0.5) / 1000.0
			sum += maxf((c + w) / ((1.0 + w) * (1.0 + w)), 0.0) * TAU / 1000.0
		check(absf(sum - PI) < 0.01, "Wrapped light gains energy at %.2f" % w)
	if failed:
		quit(1)
		return
	print("ANKA PEOPLE OK: two bodies, two frames, ", garments[0][Mesh.ARRAY_INDEX].size() / 3, " triangles of cloth")
	quit()
