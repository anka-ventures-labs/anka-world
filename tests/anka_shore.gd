extends SceneTree
# The Atum World shore addon without a GPU: its meshes are built the same
# way twice, fit their unit and face the light, the relief and the strand
# keep their books in two profiles, nothing reaches outside the addon and
# every shader parses. Needs any project with res://addons/anka_world. No
# Malibu data or scripts.
#   godot --headless --path <project> --script anka_shore.gd
const DIR := "res://addons/anka_world/shore/"
const Relief := preload("res://addons/anka_world/shore/sand_relief.gd")
const Strand := preload("res://addons/anka_world/shore/strand.gd")
const Flotsam := preload("res://addons/anka_world/shore/flotsam.gd")
var failed := false


func check(condition: bool, message: String) -> void:
	if not condition:
		failed = true
		push_error(message)


# Triangles, how many face the way their normals point by the engine's
# clockwise rule, the summed upward area and the box the mesh fills.
func shape(mesh: ArrayMesh) -> Dictionary:
	var arrays := mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var agree := 0
	var up := 0.0
	for i in range(0, indices.size(), 3):
		var front := (points[indices[i + 2]] - points[indices[i]]).cross(points[indices[i + 1]] - points[indices[i]])
		up += front.y
		if front.dot(normals[indices[i]] + normals[indices[i + 1]] + normals[indices[i + 2]]) > 0.0:
			agree += 1
	var box := AABB(points[0], Vector3.ZERO)
	for p in points:
		box = box.expand(p)
	return {"faces": indices.size() / 3, "agree": agree, "up": up, "box": box, "points": points,
		"values": arrays[Mesh.ARRAY_CUSTOM0], "custom": (arrays[Mesh.ARRAY_CUSTOM0] as PackedFloat32Array).size() / 4}


func _initialize():
	# Nothing in the addon may reach outside Atum World.
	var shaders := 0
	for file in DirAccess.get_files_at(DIR):
		if file.ends_with(".uid") or file.ends_with(".import") or file.ends_with(".md"):
			continue
		var text := FileAccess.get_file_as_string(DIR + file)
		var at := text.find("res://")
		while at >= 0:
			check(text.substr(at).begins_with("res://addons/anka_world/"), file + " reaches outside the addon")
			at = text.find("res://", at + 6)
		check(text.to_lower().find("malibu") < 0, file + " names a place")
		if file.ends_with(".gdshader"):
			var shader: Shader = load(DIR + file)
			check(shader != null and not shader.get_shader_uniform_list().is_empty(), file + " does not parse")
			shaders += 1
	check(shaders == 5, "expected five shaders, found %d" % shaders)
	# A ground shader of another game can include the sand by itself.
	var ground := Shader.new()
	ground.code = "shader_type spatial;\n#include \"%ssand.gdshaderinc\"\nvoid fragment(){ AnkaSand s = anka_sand(vec2(0.0), 1.0, 1.0, vec2(1.0, 0.0), vec3(0.0, 1.0, 0.0), vec3(0.0, 1.0, 0.0), 1.0); ALBEDO = vec3(s.shade * anka_sand_patch(vec2(0.0), 1.0) + anka_sand_ruts(0.0, 0.0, 1.6, 1.0, 0.01).x); }" % DIR
	var names := ground.get_shader_uniform_list().map(func(u): return u.name)
	check(names.has("anka_sand_tread") and names.has("anka_sand_ripple") and names.has("anka_sand_frame"), "a ground shader cannot include the sand")

	# Meshes: the same recipe builds the same mesh, another seed another
	# one, each fits its unit, is cheap and faces the light.
	var makers := {
		"wrack": [func(seed_): return Flotsam.wrack({"seed": seed_}), 96],
		"mat": [func(seed_): return Flotsam.wrack({"seed": seed_, "sheets": 1, "grid": 2, "pile": 0.0}), 8],
		"shell": [func(seed_): return Flotsam.shell({"seed": seed_}), 60],
		"driftwood": [func(seed_): return Flotsam.driftwood({"seed": seed_}), 140],
	}
	for name in makers:
		var make: Callable = makers[name][0]
		var one := shape(make.call(4))
		var again := shape(make.call(4))
		var other := shape(make.call(5))
		check(one.points == again.points and one.values == again.values, "%s: the same recipe builds the same mesh" % name)
		# A single flat mat differs only in what each corner tells the shader.
		check(one.points != other.points or one.values != other.values, "%s: another seed builds another mesh" % name)
		check(one.faces > 0 and one.faces <= makers[name][1], "%s has %d faces, budget %d" % [name, one.faces, makers[name][1]])
		check(one.agree >= one.faces - 1, "%s: %d of %d faces look the way their normals point" % [name, one.agree, one.faces])
		check(one.custom == one.points.size(), "%s carries a custom value at each point" % name)
		var box: AABB = one.box
		check(box.position.x > -0.62 and box.end.x < 0.62 and box.position.z > -0.62 and box.end.z < 0.62 and box.position.y > -0.02 and box.end.y < 0.5,
				"%s leaves its unit: %s" % [name, box])
		if name == "wrack" or name == "mat":
			check(one.up > 0.5, "%s: sheets face up (%f)" % [name, one.up])

	# Relief: without a graphics card the squares are level and say so.
	for overrides in [{}, {"tread_size": 512, "tread_tile": 6.4, "ripple_size": 256, "detail": 0.0}]:
		var relief := Relief.new()
		root.add_child(relief)
		relief.setup(overrides)
		check(relief.baked and not relief.settling(), "headless relief is ready at once")
		var material := ShaderMaterial.new()
		material.shader = ground
		relief.bind(material)
		var frame: Vector4 = material.get_shader_parameter("anka_sand_frame")
		check(is_equal_approx(frame.x, 1.0 / relief.profile.tread_tile) and is_equal_approx(frame.y, 1.0 / relief.profile.ripple_tile)
				and is_equal_approx(frame.z, relief.profile.height_range) and is_equal_approx(frame.w, relief.profile.detail), "frame %s" % frame)
		check(material.get_shader_parameter("anka_sand_tread") == relief.tread, "a bound material holds the square")
		var level := relief.measure(relief.tread)
		check(level.relief == 0.0 and level.steepest == 0.0 and level.open == 1.0, "a level square measures level: %s" % level)
		var stats := relief.stats()
		check(stats.baked and stats.tread_tile == relief.profile.tread_tile, "stats %s" % stats)
		relief.update()
		relief.queue_free()

	# Measured relief: any folder with two grey pictures and their sizes, laid along any beach. Headless it stays level.
	var folder := OS.get_cache_dir().path_join("anka_shore_%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(folder)
	var picture := Image.create(256, 256, false, Image.FORMAT_RGB8)
	for x in 256: picture.fill_rect(Rect2i(x, 0, 1, 256), Color.from_hsv(0.0, 0.0, 0.5 + 0.3 * sin(x * TAU / 32.0)))
	for name in ["trodden", "rippled"]:
		var file := FileAccess.open(folder.path_join(name + ".webp.bin"), FileAccess.WRITE)
		file.store_buffer(picture.save_webp_to_buffer())
		file.close()
	var said := FileAccess.open(folder.path_join("sheet.json"), FileAccess.WRITE)
	said.store_string('{"trodden": {"metres": 12.0, "range": 0.2}, "rippled": {"metres": 3.0, "range": 0.1}}')
	said.close()
	# A straight shore, and one that bends by 80 degrees, in uneven steps.
	var bend := PackedVector2Array()
	for i in 90: bend.append(Vector2(700.0, -40.0) + 500.0 * Vector2.from_angle(0.9 - pow(i / 89.0, 1.4) * 1.4))
	for line in [PackedVector2Array([Vector2(3.0, 4.0), Vector2(3.0, -900.0)]), bend]:
		var got := Relief.scanned(folder, line, 128)
		check(got.tread_size == 128 and got.ripple_size == 64 and got.tread_heights.get_width() == 128 and got.tread_tile == 12.0
				and got.ripple_tile == 3.0 and got.tread_span == 0.2 and got.ripple_span == 0.1, "a folder of relief gives %s" % got)
		var relief := Relief.new()
		root.add_child(relief)
		relief.setup(got)
		var material := ShaderMaterial.new()
		material.shader = ground
		relief.bind(material)
		check(relief.baked and is_equal_approx(material.get_shader_parameter("anka_sand_frame").x, 1.0 / 12.0) and material.get_shader_parameter("anka_sand_trade") == got.trade, "measured relief is bound")
		var points: PackedVector4Array = material.get_shader_parameter("anka_sand_shore")
		var way: Vector4 = material.get_shader_parameter("anka_sand_way")
		check(points.size() == material.get_shader_parameter("anka_sand_shore_count") and Vector2(points[0].x, points[0].y).is_equal_approx(line[0])
				and Vector2(points[-1].x, points[-1].y).is_equal_approx(line[-1]), "the line keeps its ends")
		for i in points.size():
			var at := Vector2(points[i].x, points[i].y)
			var t: Vector2 = Relief.line({"points": points, "way": way}, way.z + i / way.w)[1]
			check(absf((at.dot(Vector2(way.x, way.y)) - way.z) * way.w - i) < 0.01, "point %d is out of step" % i)
			var off := INF
			var true_way := Vector2.ZERO
			for j in line.size() - 1:
				var near := Geometry2D.get_closest_point_to_segment(at, line[j], line[j + 1])
				if near.distance_to(at) < off:
					off = near.distance_to(at)
					true_way = (line[j + 1] - line[j]).normalized()
			check(off < 0.05 and absf(t.angle_to(true_way)) < 0.03, "point %d lies %.2f off the line and %.3f askew" % [i, off, t.angle_to(true_way)])
		# Where one stretch hands over to the next both put a rut in the same place, far out beside the bend as well, and past the ends.
		var shore := {"points": points, "way": way}
		var worst := 0.0
		for i in range(-3, 104):
			var q: float = way.z + i / 100.0 * (points.size() - 1) / way.w
			var on := Relief.line(shore, q)
			for out in [-40.0, -15.0, 20.0, 40.0]:
				var at: Vector2 = on[0] + on[1].orthogonal() * -out + (on[1] * (q - clampf(q, way.z, way.z + (points.size() - 1) / way.w)))
				var seen := Relief.facing(shore, at)
				check(absf(absf(seen.y) - absf(out)) < 0.05, "%s lies %.2f off the shore, not %.2f" % [at, seen.y, out])
				var a := Relief.line(shore, seen.x - got.trade / 2.0)
				var b := Relief.line(shore, seen.x + got.trade / 2.0)
				worst = maxf(worst, absf(a[1].cross(at - a[0]) - b[1].cross(at - b[0])))
		check(worst < 0.03, "ruts jump by %.3f m between stretches" % worst)
		# A material that another place's sand held before keeps nothing of its shore.
		var plain := Relief.new()
		root.add_child(plain)
		plain.setup()
		plain.bind(material)
		check(material.get_shader_parameter("anka_sand_shore_count") == 0, "drawn sand follows a shore of before")
		plain.queue_free()
		relief.queue_free()
	check(Relief.scanned(folder, PackedVector2Array([Vector2.ZERO, Vector2.ONE]), 1).ripple_size == 16, "a scan shrinks for ever")
	check(Relief.along(PackedVector2Array([Vector2.ZERO, Vector2(50, 0), Vector2(40, 30), Vector2(100, 40)])).is_empty() and Relief.along(PackedVector2Array([Vector2.ONE])).is_empty(), "a line that turns back is taken")
	for name in DirAccess.get_files_at(folder): DirAccess.remove_absolute(folder.path_join(name))
	DirAccess.remove_absolute(folder)

	# Strand: slots are the cells of a disc, a smaller reach draws fewer,
	# and a layer's material carries what the shader needs.
	var held := []
	for overrides in [{"datum": 0.0}, {"datum": 11.0, "reach": 0.5, "shadows": false}]:
		var strand := Strand.new()
		root.add_child(strand)
		strand.setup(overrides)
		var plate := strand.add_plate({"seed": 3, "size": 128})
		check(plate == 0 and strand.plates.size() == 1 and not strand.settling(), "a headless plate is clear and ready")
		var heap: ShaderMaterial = strand.add_layer({"id": "heap", "mesh": Flotsam.wrack({}), "plate": plate, "spacing": 2.0, "radius": 20.0, "shadows": true,
			"params": {"band": Vector2(1.0, 0.2)}})
		var bits: ShaderMaterial = strand.add_layer({"mesh": Flotsam.shell({}), "spacing": 1.0, "radius": 8.0})
		var reach := ceili(20.0 * strand.profile.reach / 2.0)
		var cells := 0
		for j in range(-reach, reach + 1):
			for i in range(-reach, reach + 1):
				if i * i + j * j <= reach * reach:
					cells += 1
		check(strand.layers[0].multimesh.instance_count == cells, "heap slots %d, cells %d" % [strand.layers[0].multimesh.instance_count, cells])
		check(heap.get_shader_parameter("datum") == strand.profile.datum and heap.get_shader_parameter("radius") == 20.0 * strand.profile.reach
				and heap.get_shader_parameter("band") == Vector2(1.0, 0.2), "a layer carries its datum, reach and band")
		check(heap.get_shader_parameter("map") == strand.plates[0] and heap.get_shader_parameter("cutoff") > 0.0, "a plate layer is cut out of its plate")
		check(bits.get_shader_parameter("map") == null and heap.get_shader_parameter("salt") != bits.get_shader_parameter("salt"), "layers differ in salt, and a solid one has no plate")
		var casts := strand.layers[0].cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		check(casts == strand.profile.shadows and strand.layers[1].cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "shadows follow the profile and the layer")
		check(str(strand.layers[0].name) == "heap", "a layer is named for its id")
		var counts := strand.counts()
		check(counts.layers == 2 and counts.slots == strand.slots and counts.slot_triangles == cells * 96 + strand.layers[1].multimesh.instance_count * 54
				and counts.plates == 1, "counts %s" % counts)
		strand.weather(3.0, 0.5, 1.0)
		check(heap.get_shader_parameter("rain") == 1.0 and bits.get_shader_parameter("seconds") == 3.0, "weather reaches every layer")
		strand.update(Vector3(4.0, 1.0, -9.0))
		check(heap.get_shader_parameter("anka_stand_eye") == Vector3(4.0, 1.0, -9.0), "the eye reaches every layer")
		held.append(counts.slots)
		strand.queue_free()
	check(held[1] < held[0] / 3, "half the reach draws about a quarter of the slots: %s" % [held])
	if failed:
		print("ANKA SHORE FAILED")
	else:
		print("ANKA SHORE OK")
	quit(1 if failed else 0)
