extends SceneTree
## Plants, paving, lakes and street furniture without a graphics device, on what tests/planting.py made in the folder that follows `--`.
## Shaders are read, books are kept, and things stand on the ground and face outwards.

const Grove := preload("res://addons/anka_world/planting/grove.gd")
const Lawn := preload("res://addons/anka_world/planting/lawn.gd")
const Paving := preload("res://addons/anka_world/paving/paving.gd")
const Lagoon := preload("res://addons/anka_world/lagoon/lagoon.gd")
const Kit := preload("res://addons/anka_world/roadside/kit.gd")
const Courts := preload("res://addons/anka_world/roadside/courts.gd")
const Lamps := preload("res://addons/anka_world/roadside/lamps.gd")
var failed := 0


func expect(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error(what)


func _init() -> void:
	var folder: String = OS.get_cmdline_user_args()[0].path_join("planting")
	grove(folder)
	surfaces(folder)
	scanned(folder.get_base_dir().path_join("scanned_plants/scanned"))
	furniture()
	if failed == 0: print("ANKA PLANTING OK")
	quit(1 if failed else 0)


# What tests/scanned_plants.py made of an invented scan. grove.gd opens it like any other plant, and the lawn wears its turf.
func scanned(folder: String) -> void:
	var plants := Grove.new()
	root.add_child(plants)
	expect(plants.open(folder), "Plants out of a scan do not open")
	for kind: String in plants.book.plants: plants.plant(kind, PackedFloat32Array([0, 0, 0, 0.4, 1.0, 60, 0, 0, 1.0, 1.0]))
	plants.finish()
	plants.update(Vector3(0, 1.6, 4))
	var told := plants.counts()
	expect(told.plants == plants.book.plants.size() * 2 and told.near >= plants.book.plants.size() and told.mid >= 1, "Plants out of a scan do not stand: %s" % told)
	plants.free()
	var image := Image.create(2, 2, false, Image.FORMAT_RGB8)
	image.fill(Color.RED)
	var many := []
	for turf in ["", folder]:
		var lawn := Lawn.new()
		root.add_child(lawn)
		lawn.setup(ImageTexture.create_from_image(image), Vector4(-50, -50, 100, 100), {"turf": turf})
		var count := 0
		for tile: MultiMeshInstance3D in lawn.get_children(): count += tile.multimesh.instance_count * tile.multimesh.mesh.surface_get_array_len(0) / 3
		many.append(count)
		expect(lawn.material.shader.resource_path.get_file() == ("turf.gdshader" if turf else "lawn.gdshader"), "The lawn wears the wrong grass")
		lawn.free()
	expect(many[1] < many[0], "Scanned turf costs more than blades: %s" % [many])


func grove(folder: String) -> void:
	# With an edge smoothed in the shader Godot draws leaves among the transparent things, at twice the price.
	for look in ["leaf", "far", "far_air"]:
		var code: String = (load("res://addons/anka_world/planting/%s.gdshader" % look) as Shader).code
		if look != "leaf": code += FileAccess.get_file_as_string("res://addons/anka_world/planting/far.gdshaderinc")
		expect(code.contains("ALPHA_SCISSOR_THRESHOLD =") and not code.contains("ALPHA_ANTIALIASING_EDGE =") and not code.contains("alpha_to_coverage"), look + " leaves the solid things")
	# One kind has the slopes of its leaves beside their picture, the others have not and are lit as before.
	var both := folder.path_join("sloped")
	DirAccess.make_dir_recursive_absolute(both)
	for file in DirAccess.get_files_at(folder.path_join("plants")): DirAccess.copy_absolute(folder.path_join("plants").path_join(file), both.path_join(file))
	var told: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(both.path_join("planting.json")))
	DirAccess.copy_absolute(both.path_join(told.plants.round.leaf), both.path_join("round.leaf_n.bin"))
	told.plants.round.leaf_n = "round.leaf_n.bin"
	FileAccess.open(both.path_join("planting.json"), FileAccess.WRITE).store_string(JSON.stringify(told))
	var tilted := Grove.new()
	root.add_child(tilted)
	expect(tilted.open(both), "A grove with slopes does not open")
	for kind in ["round", "feather"]: tilted.plant(kind, PackedFloat32Array([0, 0, 0, 0, 1]))
	tilted.finish()
	var leaves := tilted.materials().filter(func(m): return m.shader.resource_path.ends_with("/leaf.gdshader"))
	var round_: Texture2D = tilted._kinds.round.leaf
	expect(leaves.any(func(m): return m.get_shader_parameter("sloped")) and leaves.all(func(m): return (m.get_shader_parameter("sloped") == true and m.get_shader_parameter("slopes") != null) == (m.get_shader_parameter("map") == round_)), "Slopes on the wrong leaves")
	tilted.free()
	# Two groves unlike each other, one of them far from the origin.
	for place in [[Vector3.ZERO, {}], [Vector3(-4200, 3, 900), {"near": 20.0, "mid": 60.0, "band": 4.0}]]:
		var plants := Grove.new()
		root.add_child(plants)
		expect(plants.open(folder.path_join("plants"), place[1]), "The grove does not open")
		var rows := PackedFloat32Array()
		for i in 40: rows.append_array([place[0].x + i * 5.0, place[0].y, place[0].z, i * 0.7, 1.0])
		for kind in ["round", "feather", "row"]: plants.plant(kind, rows)
		plants.finish()
		var stems := plants.materials().filter(func(m): return m.shader.resource_path.ends_with("stem.gdshader") and m.get_shader_parameter("scan") != null)
		# Near and a street away, and each once more for its shade.
		expect(stems.size() == 4 and stems.all(func(m): return is_equal_approx(m.get_shader_parameter("metres"), 1.4)), "A plant with bark of its own does not wear it, or another one does")
		plants.update(place[0])
		var got := plants.counts()
		var near: float = plants.profile.near + plants.profile.step
		var mid: float = plants.profile.mid + plants.profile.step
		var from: float = plants.profile.near - plants.profile.band - plants.profile.step
		expect(plants.get_children().filter(func(n): return n is MultiMeshInstance3D and n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and n.visible).size() == 4, "Near plants throw no shade")
		expect(got.plants == 120, "Plants were lost")
		expect(got.near == 3 * range(40).filter(func(i): return i * 5.0 < near).size(), "Wrong number of plants near: %d" % got.near)
		expect(got.mid == 3 * range(40).filter(func(i): return i * 5.0 > from and i * 5.0 <= mid).size(), "Wrong number of plants a street away: %d" % got.mid)
		# On foot the plants are sorted on another thread, and come out as if one had been put there.
		var there := func(of: Grove) -> Array: return of.get_children().filter(func(n): return n is MultiMeshInstance3D and of._lies.has(n)).map(func(n): return of._lies[n])
		var asked := 0
		for i in 30:
			var was: Vector3 = plants._sorted
			plants.update(place[0] + Vector3(i, 0, 0))
			if plants._sorted != was: asked += 1
			if plants._sorts >= 0: plants._lay()
		expect(asked in range(12, 17), "Sorted %d times in 30 m" % asked)
		var walked: Array = there.call(plants)
		var from_there: Vector3 = plants._sorted
		plants._sorted = Vector3.INF
		plants.update(from_there)
		expect(walked == there.call(plants), "Whoever walks sees other plants")
		plants.update(place[0] + Vector3(100000, 0, 0))
		expect(plants.counts().near + plants.counts().mid == 0, "Plants follow the eye")
		plants.free()
	# With a limit for the shade of leaves, whatever its distance each plant throws shade by one form: leaves up to it, the panes from there on.
	for limit in [35.0, 80.0]:
		var plants := Grove.new()
		root.add_child(plants)
		plants.open(folder.path_join("plants"), {"near": 20.0, "mid": 60.0, "shade": limit})
		var rows := PackedFloat32Array()
		for i in 40: rows.append_array([i * 5.0, 0.0, 0.0, i * 0.7, 1.0])
		plants.plant("round", rows)
		plants.finish()
		plants.update(Vector3.ZERO)
		var spans := []
		for node: MultiMeshInstance3D in plants.get_children().filter(func(n): return n is MultiMeshInstance3D and n.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF):
			var look: ShaderMaterial = node.material_override if node.material_override else node.multimesh.mesh.surface_get_material(0)
			var span: Vector2 = look.get_shader_parameter("span")
			if span not in spans: spans.append(span)
		spans.sort()
		expect(spans.size() == 2 and spans[0].x == 0.0 and spans[0].y == spans[1].x and spans[1].y > 1e6, "Plants without a shade, or with two: %s with a limit of %.0f" % [spans, limit])
		plants.free()
	var lawn := Lawn.new()
	root.add_child(lawn)
	lawn.setup(ImageTexture.create_from_image(Image.create(8, 8, false, Image.FORMAT_RGB8)), Vector4(0, 0, 8, 8))
	lawn.update(Vector3(5, 1.6, 5))
	expect(lawn.visible, "No lawn at the feet")
	lawn.update(Vector3(5, 40, 5))
	expect(not lawn.visible, "A lawn of blades is drawn from the air")
	lawn.free()


func surfaces(folder: String) -> void:
	for scan in ["one", "two"]:
		var image := Image.create(64, 64, false, Image.FORMAT_RGB8)
		image.fill(Color(0.5, 0.5, 0.5))
		FileAccess.open(folder.path_join(scan + ".scan.bin"), FileAccess.WRITE).store_buffer(image.save_jpg_to_buffer())
	var paving := Paving.new()
	var rows := {"street": {"scan": "one", "metres": 2.0, "low": [0.2, 0.2, 0.2], "high": [0.4, 0.4, 0.4], "street": true},
		"stones": {"scan": "two", "metres": 1.0, "low": [0.4, 0.4, 0.4], "high": [0.6, 0.6, 0.6], "joint": [0.4, 0.2, 0.005, 0.5]}}
	expect(paving.open(folder, rows), "The paving does not open")
	paving.split("stones", "street", "stones", 2.0, 3.0)
	expect(paving.material("stones").get_shader_parameter("row") == 1 and paving.material("").get_shader_parameter("row") == -1, "Wrong rows")
	var lakes := Lagoon.new()
	root.add_child(lakes)
	var kind := {"level": -0.8, "loss": [1, 1, 1], "body": [0.1, 0.2, 0.2], "bed": {"scan": "one", "metres": 2.0, "tone": [0.5, 0.5, 0.5]}, "shore": {"scan": "two", "metres": 2.0, "low": [0.2, 0.2, 0.2], "high": [0.5, 0.5, 0.5]}}
	expect(lakes.open(folder.path_join("shores.glb.bin"), {"ditch": kind}, folder), "The lakes do not open")
	lakes.free()


func furniture() -> void:
	var kit := Kit.new()
	# What it is, a style unlike its own, and how high it may be.
	for row in [["lamp", {"height": 5.0, "arms": 2}, 5.6], ["lamp", {"height": 3.0, "globe": 0.2}, 3.5], ["signal_post", {"arm": 3.0}, 6.6], ["shelter", {"long": 5.0}, 2.8], ["bin", {"tones": ["777777"]}, 1.1],
			["charger", {"high": 1.4}, 1.7], ["bollard", {}, 0.8], ["planter", {}, 0.6], ["booth", {}, 2.7], ["lift_gate", {"up": 1.2}, 4.6], ["lounger", {}, 0.9], ["lounger", {"slats": true}, 0.9], ["parasol", {}, 2.6], ["parasol", {"thatch": true}, 3.6], ["railing", {"rails": 3}, 1.1],
			["fence", {"high": 3.0}, 3.1], ["hoop", null, 4.1], ["goal", null, 2.1], ["play_tower", null, 3.4], ["swings", null, 2.5], ["cable_pole", {}, 8.8], ["manhole", {}, 0.02], ["drain", {}, 0.02],
			["open_roof", {"long": 40.0, "deep": 9.0, "high": 4.0}, 4.6], ["crane", {"high": 30.0, "jib": 24.0}, 37.0], ["hoarding", {"high": 2.0}, 2.1], ["cabin", {"storeys": 3}, 8.0]]:
		var mesh: ArrayMesh = kit.call(row[0]) if row[1] == null else kit.call(row[0], row[1])
		var box := mesh.get_aabb()
		expect(box.end.y < row[2] and box.position.y > -0.06, "%s stands from %.2f to %.2f" % [row[0], box.position.y, box.end.y])
		expect(mesh.surface_get_array_index_len(0) / 3 < 1700, "%s has %d triangles" % [row[0], mesh.surface_get_array_index_len(0) / 3])
	# A roof covers its posts, and leaves the room between them open.
	var posts := Kit.open_roof_posts({"long": 40.0, "deep": 9.0, "every": 8.0})
	expect(posts.size() == 12, "%d posts" % posts.size())
	for at in posts: expect(absf(at.x) < 20.0 and absf(at.y) < 4.5 and absf(at.y) > 2.0, "A post at %s" % at)
	var ware := ShaderMaterial.new()
	ware.shader = load("res://addons/anka_world/roadside/ware.gdshader")
	for name in ["plate", "signal", "pool", "mesh_fence"]: expect(load("res://addons/anka_world/roadside/%s.gdshader" % name) != null, "No shader " + name)
	var courts := Courts.new()
	root.add_child(courts)
	var rows := []
	for sport in Courts.LOOK:
		for size in [[36.0, 18.0], [9.0, 8.0]]: rows.append({"id": sport + str(size), "sport": sport, "at": [10, 0.1, -20], "turn": 0.4, "size": size, "ring": [[4, -24], [18, -24], [18, -12], [4, -12]]})
	# One that brings its own colours.
	rows.append({"id": "own", "sport": "badminton", "at": [60, 0, 0], "turn": 0.0, "size": [16.0, 8.0], "look": ["ff0000", "0000ff", "ffffff", 0.0]})
	courts.setup(rows, ware)
	expect(courts.get_child_count() == rows.size(), "Courts are missing")
	var worn := false
	for part: MeshInstance3D in courts.get_child(courts.get_child_count() - 1).get_children():
		var tints = part.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
		if tints: worn = worn or tints[0].b > 0.9 and tints[0].r < 0.1
	expect(worn, "A court does not wear its own colours")
	for court in courts.get_children():
		for part: MeshInstance3D in court.get_children(): expect((part.transform * part.mesh.get_aabb()).position.y > -0.06, "Something of a court is under the ground")
	courts.free()
	var lamps := Lamps.new()
	root.add_child(lamps)
	var heads := []
	for i in 200: heads.append([Vector3(i * 20.0, 8, 0), 8.0])
	lamps.setup(heads, {"lights": 6})
	lamps.update(Vector3.ZERO)
	expect(not lamps.visible, "Lamps burn by day")
	lamps.update(Vector3(2000, 2, 0))
	# Turned on after the eye has stopped, as in a picture.
	lamps.night = 1.0
	var lights := lamps.get_children().filter(func(n): return n is SpotLight3D and n.visible and n.light_energy > 0.0)
	expect(lights.size() > 3 and lights.size() <= 6 and lights.all(func(l): return l.position.distance_to(Vector3(2000, 8, 0)) < 80.0 and not l.shadow_enabled), "The nearest lamps do not shine")
	lamps.free()
