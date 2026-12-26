extends SceneTree
## Plants without a graphics device, on what tests/planting.py made in the folder that follows `--`: shaders are read and books are kept.

const Grove := preload("res://addons/anka_world/planting/grove.gd")
const Lawn := preload("res://addons/anka_world/planting/lawn.gd")
var failed := 0


func expect(ok: bool, what: String) -> void:
	if ok: return
	failed += 1
	push_error(what)


func _init() -> void:
	var folder: String = OS.get_cmdline_user_args()[0].path_join("planting")
	grove(folder)
	if failed == 0: print("ANKA PLANTING OK")
	quit(1 if failed else 0)


func grove(folder: String) -> void:
	# With an edge smoothed in the shader Godot draws leaves among the transparent things, at twice the price.
	for look in ["leaf.gdshader", "far.gdshaderinc"]:
		var code: String = load("res://addons/anka_world/planting/" + look).code
		expect(code.contains("ALPHA_SCISSOR_THRESHOLD =") and not code.contains("ALPHA_ANTIALIASING_EDGE =") and not code.contains("alpha_to_coverage"), look + " leaves the solid things")
	# Far plants have air of one sort or the other. A shader that writes FOG gets none of the scene's.
	for fogged in [false, true]:
		var some := Grove.new()
		some.profile = Grove.DEFAULTS.merged({"scene_fog": fogged}, true)
		var code: String = some._afar().code
		expect(code.contains("far.gdshaderinc") and code.contains("#define FAR_AIR") != fogged, "far plants stand in the wrong air")
		some.free()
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
		plants.update(place[0] + Vector3(100000, 0, 0))
		expect(plants.counts().near + plants.counts().mid == 0, "Plants follow the eye")
		plants.free()
	var lawn := Lawn.new()
	root.add_child(lawn)
	lawn.setup(ImageTexture.create_from_image(Image.create(8, 8, false, Image.FORMAT_RGB8)), Vector4(0, 0, 8, 8))
	lawn.update(Vector3(5, 1.6, 5))
	expect(lawn.visible, "No lawn at the feet")
	lawn.update(Vector3(5, 40, 5))
	expect(not lawn.visible, "A lawn of blades is drawn from the air")
	lawn.free()
