extends SceneTree
## Hair on made-up parts: the spring behind long hair, the lighter sets of
## cards at a distance, and that hair is really given the settings it needs.

const Hair := preload("res://addons/anka_world/people/hair.gd")
const People := preload("res://addons/anka_world/people/people.gd")
const Part := preload("res://addons/anka_world/people/part.gd")
const Pack := preload("res://tools/people/godot/pack.gd")
const Person := preload("res://addons/anka_world/people/person.gd")
const FOLDER := "user://anka_hair"
var failed := false


class Lifts extends SkeletonModifier3D:
	func _process_modification_with_delta(_delta: float) -> void:
		get_skeleton().set_bone_pose_position(0, Vector3(0, 0.3, 0))


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	trails()
	shares()
	await worn()
	faces()
	if not failed: print("ANKA HAIR OK")
	quit(1 if failed else 0)


func trails() -> void:
	var peaks := []
	for rate in [30.0, 60.0, 144.0]:
		var hair := Hair.new()
		var paint := ShaderMaterial.new()
		paint.shader = Person.shader("card")
		hair.materials = [paint]
		var head := Vector3(3, 1.6, -2)
		var dt: float = 1.0 / rate
		hair.follow(head, dt)
		hair.follow(head, dt)
		check(hair.lag == Vector3.ZERO, "Hair should hang still where it is first seen")
		var most := 0.0
		for i in int(rate):          # set off at walking speed
			head += Vector3(1.4, 0, 0) * dt
			hair.follow(head, dt)
			most = maxf(most, -hair.lag.x)
			check(hair.lag.length() <= Hair.REACH + 1e-4, "Hair swings further than it may")
		check(most > 0.02, "Hair should trail when the head leaves, at %d frames a second: %.3f m" % [rate, most])
		check(absf(paint.get_shader_parameter("swing").x - hair.lag.x) < 1e-5, "The shader is not told")
		for i in int(rate * 4.0):
			head += Vector3(1.4, 0, 0) * dt
			hair.follow(head, dt)
		check(hair.lag.length() < 0.002, "At a steady walk hair should hang, not be blown back %.0f mm, at %d frames a second" % [hair.lag.length() * 1000, rate])
		peaks.append(most)
		hair.follow(head, dt)
		var back := 0.0
		for i in int(rate):
			hair.follow(head, dt)
			back = maxf(back, hair.lag.x)
		check(back > 0.02, "Hair should swing on when the head stops")
		for i in int(rate * 4.0): hair.follow(head, dt)
		check(hair.lag.length() < 0.002, "Hair should come to rest, %.4f m left at %d frames a second" % [hair.lag.length(), rate])
		hair.follow(head + Vector3(0.05, 0, 0), dt)
		hair.follow(head + Vector3(40, 0, 0), dt)
		check(hair.lag == Vector3.ZERO, "Somebody put elsewhere should not have hair in the air")
		hair.follow(head + Vector3(40.05, 0, 0), dt)
		for i in 3: hair.follow(head + Vector3(40.05, 0, 0), dt)
		hair.follow(head + Vector3(40.4, 0, 0), dt)
		check(hair.lag == Vector3.ZERO, "A person moved by a hand's breadth at once should not have hair in the air")
		hair.on = false
		check(paint.get_shader_parameter("swing") == Vector3.ZERO, "Switched off, hair should hang")
		# a stall of a second must not throw it about
		hair.on = true
		hair.follow(head + Vector3(40.2, 0, 0), 1.0)
		check(hair.lag.is_finite() and hair.lag.length() <= Hair.REACH + 1e-4, "A stall upsets the spring")
		hair.free()
	check(peaks.max() - peaks.min() < 0.006, "Hair swings differently at other frame rates: %s" % [peaks])
	riding()


## In something that drives, over uneven steps, hair hangs as in a chair, if told what it rides in;
## and with nothing to tell it, at a steady speed all the same.
func riding() -> void:
	for told in [true, false]:
		for rate in [30.0, 144.0]:
			var car := Node3D.new()
			root.add_child(car)
			var hair := Hair.new()
			if told: hair.frame = car
			var most := 0.0
			for i in int(rate) * 2:
				# A car moved at 60 steps a second and drawn at another rate jerks along.
				car.position.z = (-3.0 if told else -14.0) * (floorf(i / rate * 60.0) / 60.0 if told else i / rate)
				hair.follow(car.global_transform * Vector3(-0.4, 1.2, 0), 1.0 / rate)
				most = maxf(most, hair.lag.length())
			check(most < 0.001, "Riding along hair flies by %.0f mm at %d frames a second" % [most * 1000, rate])
			hair.free()
			car.free()


## `count` cards of two triangles, each somewhere else.
func cards(count: int) -> Array:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var at := PackedVector3Array()
	var index := PackedInt32Array()
	for c in count:
		var o := Vector3(c * 0.02, 0, 0)
		at.append_array([o, o + Vector3(0.01, 0, 0), o + Vector3(0, 0.03, 0), o + Vector3(0.01, 0.03, 0)])
		for v in [0, 1, 2, 1, 3, 2]: index.append(c * 4 + v)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_INDEX] = index
	var normal := PackedVector3Array()
	normal.resize(at.size())
	normal.fill(Vector3.BACK)
	arrays[Mesh.ARRAY_NORMAL] = normal
	return arrays


func shares() -> void:
	var pack: Object = Pack.new()
	pack.game = true
	var arrays := cards(100)
	var whole: PackedInt32Array = arrays[Mesh.ARRAY_INDEX].duplicate()
	var out: Dictionary = pack.levels("ribbons", arrays, {"head": {"levels": {"ribbons": [[0.003, 100], [0.007, 36], [0.015, 6]]}}}, 20, Part.new())
	check(out.arrays[Mesh.ARRAY_INDEX] == whole, "Cards should stay whole however many there are")
	check(out.lods.size() == 3 and out.lods[0.003].size() == 300 and out.lods[0.015].size() == 18, "Distance levels should be shares of the cards")
	for edge in out.lods: check(whole.slice(0, out.lods[edge].size()) == out.lods[edge], "A lighter level should keep the first cards as they are")
	pack.free()


## An expression moves the skin and leaves the light on the rest of the head alone.
func faces() -> void:
	var arrays := cards(3)
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	var normal := PackedVector3Array()
	var tangent := PackedFloat32Array()
	var move := PackedVector3Array()
	for v in count:
		normal.append(Vector3(1, v % 4, -1).normalized())
		tangent.append_array([0.0, 0.0, 1.0, 1.0])
		move.append(Vector3(0, -0.01, 0) if v < 4 else Vector3.ZERO)
	arrays[Mesh.ARRAY_NORMAL] = normal
	arrays[Mesh.ARRAY_TANGENT] = tangent
	var rig := Skeleton3D.new()
	People._add(Node3D.new(), rig, Skin.new(), "head", {"arrays": arrays, "shapes": {"blink_l": move, "blink_r": move}, "lods": {}}, Person.material(false, {}), PackedByteArray())
	var mesh: ArrayMesh = rig.get_child(0).mesh
	var base := mesh.surface_get_arrays(0)
	for shape in mesh.surface_get_blend_shape_arrays(0):
		for v in count:
			var full: bool = mesh.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED
			var turned: Vector3 = shape[Mesh.ARRAY_NORMAL][v] - (base[Mesh.ARRAY_NORMAL][v] if full else Vector3.ZERO)
			var went: Vector3 = shape[Mesh.ARRAY_VERTEX][v] - (base[Mesh.ARRAY_VERTEX][v] if full else Vector3.ZERO)
			check(turned.length() < 0.01, "An expression turns the normals by %.2f" % turned.length())
			check(went.distance_to(move[v]) < 1e-4, "An expression moves the skin wrongly")
	rig.free()
	# Skin folded away inside an open eyelid turns right over when the lid comes down.
	for laid in [Vector3.FORWARD, Vector3.BACK]:
		var flap := []
		flap.resize(Mesh.ARRAY_MAX)
		flap[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3(0.01, 0, 0), Vector3(0, 0.01, 0)])
		flap[Mesh.ARRAY_NORMAL] = PackedVector3Array([laid, laid, laid])
		flap[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2])
		var over: Array = People._moved(flap, PackedVector3Array([Vector3.ZERO, Vector3.ZERO, Vector3(0, -0.02, 0)]))
		for n: Vector3 in over[Mesh.ARRAY_NORMAL]: check(n.dot(Vector3.BACK) > 0.99, "A lid that turned over is lit from behind")


func worn() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FOLDER + "/game"))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FOLDER + "/textures"))
	var arrays := cards(6)
	var count: int = arrays[Mesh.ARRAY_VERTEX].size()
	var bones := PackedInt32Array()
	bones.resize(count * 4)
	var weights := PackedFloat32Array()
	var colors := PackedColorArray()
	for v in count:
		weights.append_array([1.0, 0.0, 0.0, 0.0])
		colors.append(Color(1, 0.4, 1, 0))
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	arrays[Mesh.ARRAY_COLOR] = colors
	for swings in [true, false]:
		var hair := Part.new()
		hair.surfaces = {"cap": {"arrays": arrays, "shapes": {}, "lods": {}}, "ribbons": {"arrays": arrays, "shapes": {}, "lods": {}}}
		hair.about = {"kind": "hair", "name": "x", "swings": swings, "loose": 0.5, "textures": {"cap": "x_cap", "ribbons": "x_ribbons"}}
		var people := People.new(FOLDER, "game")
		var rig := Skeleton3D.new()
		var who := Node3D.new()
		rig.add_bone("Head")
		who.add_child(rig)
		root.add_child(who)
		people.style(who, rig, Skin.new(), hair, {"hair_color": Color(0.2, 0.1, 0.05), "swing": true})
		await process_frame
		for id in ["Cap", "Ribbons"]:
			var paint: ShaderMaterial = rig.get_node(id).get_active_material(0)
			check(paint.shader == Person.shader("card") and paint.next_pass, "%s should be cut out along its strands" % id)
			for layer in [paint, paint.next_pass]:
				check(layer.get_shader_parameter("grown") == true and layer.get_shader_parameter("loose") == 0.5, "%s was not told what hair it is" % id)
				check(layer.get_shader_parameter("dye").a == 1.0, "The dye did not reach both layers of the %s" % id)
		check(who.has_node("Hair") == swings, "Only hair that hangs free should trail")
		if swings:           # the head as it is drawn, not as the clip left it
			rig.add_child(Lifts.new())
			for i in 4: await process_frame
			check(absf(who.get_node("Hair")._head.y - 0.3) < 0.001, "The hair follows a head that is not where it is drawn")
		who.free()
