extends SceneTree
# The Anka World vegetation addon without a GPU: kits are built the same
# way twice and fit their dome, the stand and the cover keep their books in
# two profiles and two places, nothing reaches outside the addon and every
# shader parses. Needs any project with res://addons/anka_world. No Malibu
# data or scripts.
#   godot --headless --path <project> --script anka_vegetation.gd
const DIR := "res://addons/anka_world/vegetation/"
const Kit := preload("res://addons/anka_world/vegetation/kit.gd")
const Stand := preload("res://addons/anka_world/vegetation/stand.gd")
const Cover := preload("res://addons/anka_world/vegetation/cover.gd")
const Debris := preload("res://addons/anka_world/vegetation/debris.gd")
const Field := preload("res://addons/anka_world/environment/field.gd")
# A plate of this test's own: nothing here is a real plant.
const RECIPE := {
	"plate": [0.25, 0.5, 0.75, 1.0], "seed": 4,
	"sprigs": [
		{"root": [0.5, 0.99], "tip": [0.5, 0.02], "width": 0.98},
		{"root": [0.4, 0.6], "tip": [0.1, 0.5], "width": 0.3},
	],
	"layers": [
		{"sprigs": [0], "count": 3, "pitch": [84, 90], "start": [0.0, 0.05], "lift": [0.0, 0.0], "size": [0.9, 1.0], "width": 2.0, "taper": 1.0},
		{"sprigs": [1], "count": 9, "pitch": [5, 60], "start": [0.1, 0.4], "lift": [0.1, 0.4], "reach": [0.7, 1.0], "roll": 60, "droop": 0.1},
	],
}
var failed := false


func check(condition: bool, message: String) -> void:
	if not condition:
		failed = true
		push_error(message)


func _initialize():
	# Nothing in the addon may reach outside Anka World.
	var shaders := 0
	for file in DirAccess.get_files_at(DIR):
		if file.ends_with(".uid") or file.ends_with(".import") or file.ends_with(".md"):
			continue
		var text := FileAccess.get_file_as_string(DIR + file)
		var at := text.find("res://")
		while at >= 0:
			check(text.substr(at).begins_with("res://addons/anka_world/"), file + " reaches outside the addon")
			at = text.find("res://", at + 6)
		if file.ends_with(".gdshader"):
			var shader: Shader = load(DIR + file)
			check(shader != null and not shader.get_shader_uniform_list().is_empty(), file + " does not parse")
			shaders += 1
	check(shaders == 4, "expected four shaders, found %d" % shaders)
	var far := Shader.new()
	far.code = "shader_type spatial;\n#include \"%svegetation.gdshaderinc\"\n#include \"%scover.gdshaderinc\"\nvoid fragment(){ if (!anka_stand_far_keeps(vec3(0.0), FRAGCOORD.xy) || anka_cover_blocked(vec2(0.0)).x > 0.5) discard; }" % [DIR, DIR]
	var names := far.get_shader_uniform_list().map(func(u): return u.name)
	check(names.has("anka_stand_ring") and names.has("anka_cover_mask"), "a far form cannot include the ring and the mask")

	# Kits: valid recipes build, the same recipe builds the same mesh, a
	# different seed a different one, and every card stays by its dome.
	check(Kit.faults(RECIPE).is_empty(), "recipe faults: %s" % [Kit.faults(RECIPE)])
	var broken := RECIPE.duplicate(true)
	broken.layers[1].sprigs = [5]
	broken.layers[0].erase("size")
	broken.sprigs[0].tip = [0.5, 1.4]
	check(Kit.faults(broken).size() == 3, "three faults expected: %s" % [Kit.faults(broken)])
	check(not Kit.faults({"plate": [0, 0, 1, 1]}).is_empty(), "a recipe without sprigs is at fault")
	var first := Kit.build(RECIPE)
	var again := Kit.build(RECIPE)
	var other_recipe := RECIPE.duplicate(true)
	other_recipe.seed = 5
	var other := Kit.build(other_recipe)
	var a: Array = first.surface_get_arrays(0)
	var b: Array = again.surface_get_arrays(0)
	check(first.get_meta("cards") == 12 and a[Mesh.ARRAY_INDEX].size() == 12 * 2 * 6, "card and triangle counts")
	check(a[Mesh.ARRAY_VERTEX] == b[Mesh.ARRAY_VERTEX] and a[Mesh.ARRAY_TEX_UV] == b[Mesh.ARRAY_TEX_UV], "one seed, one mesh")
	check(a[Mesh.ARRAY_VERTEX] != other.surface_get_arrays(0)[Mesh.ARRAY_VERTEX], "another seed, another mesh")
	var box := first.get_aabb()
	check(box.position.y >= -0.001 and box.end.y <= 1.2 and box.position.x > -1.5 and box.end.x < 1.5, "kit leaves its dome: %s" % box)
	check(box.size.x > 1.2 and box.size.z > 1.2 and box.size.y > 0.8, "kit does not fill its dome: %s" % box)
	for uv: Vector2 in a[Mesh.ARRAY_TEX_UV]:
		if uv.x < 0.25 or uv.x > 0.75 or uv.y < 0.5 or uv.y > 1.0:
			check(false, "a card samples outside its plate: %s" % uv)
			break
	check(a[Mesh.ARRAY_CUSTOM0].size() == a[Mesh.ARRAY_VERTEX].size() * 4 and a[Mesh.ARRAY_TEX_UV2].size() == a[Mesh.ARRAY_VERTEX].size(), "depth and wind data")
	for recipe in [{"seed": 2, "detail": 0}, {"seed": 3, "detail": 1, "flat": 0.5}]:
		var stone: ArrayMesh = Debris.stone(recipe)
		check(stone.get_aabb().size.length() > 0.5 and stone.get_aabb().size.y <= 1.01, "stone %s" % stone.get_aabb())
	var litter: ArrayMesh = Debris.litter({"seed": 1, "leaves": 6, "twigs": 2, "tones": [Color(0.4, 0.3, 0.2)]})
	check(litter.get_aabb().size.y < 0.2 and litter.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size() > 0, "litter lies flat")

	# The stand: plants land in cells whatever the order or the place, and a
	# cell that gains plants later keeps the ones it had.
	for place in [
		{"origin": Vector3.ZERO, "profile": {}},
		{"origin": Vector3(5000.0, 37.0, -2000.0), "profile": {"radius": 30.0, "band": 8.0, "cell": 16.0, "build_budget": 2, "shadows": false}},
	]:
		var stand := Stand.new()
		root.add_child(stand)
		stand.setup(place.profile)
		var material := ShaderMaterial.new()
		material.shader = load(DIR + "plant.gdshader")
		stand.add_kit(&"mound", [first, other], material, Vector2(0.9, 1.0))
		check(stand.has_kit(&"mound") and not stand.has_kit(&"tree"), "kit names")
		check(material.get_shader_parameter("anka_stand_ring") == Vector2(stand.profile.radius, stand.profile.band), "ring reaches the kit's material")
		var o: Vector3 = place.origin
		var records := PackedFloat32Array()
		for i in 40:
			# Two clusters 100 m apart, so at least two cells of any size.
			var x := o.x + (i % 5) * 1.7 + (100.0 if i >= 20 else 0.0)
			records.append_array([x, o.y + 0.1 * i, o.z + (i / 5) * 1.3, 1.2, 0.8, 0.3 * i, 0.5, 0.6, 0.4, 0.0])
		stand.add_plants(&"mound", records.slice(0, 15 * Stand.STRIDE))
		check(stand.plants == 15 and stand.settling(), "registered plants wait to be built")
		for i in 40:
			stand.update(o)
		check(not stand.settling() and stand.cells_built >= 1, "first plants built")
		stand.add_plants(&"mound", records.slice(15 * Stand.STRIDE))
		for i in 40:
			stand.update(o + Vector3(1.0, 0.0, 0.0))
		var held := 0
		var boxed := 0
		var far_form := ShaderMaterial.new()
		stand.bind(far_form)
		for node in stand.get_children():
			held += node.multimesh.instance_count
			var radius: float = stand.profile.radius
			for i in 8:
				var corner: Vector3 = node.custom_aabb.get_endpoint(i)
				var extent: float = node.custom_aabb.get_center().distance_to(corner)
				check(node.visibility_range_end + .001 >= radius + extent, "premature slope cull")
			for point in [o + Vector3(0.0, 0.2, 0.0), Vector3(o.x + 106.8, o.y + 4.1, o.z + 9.1)]:
				if node.custom_aabb.has_point(point):
					boxed += 1
			check((node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON) == stand.profile.shadows, "shadow profile")
		check(held == 40 and stand.plants == 40 and stand.draws == stand.get_child_count(), "every plant is drawn once: %d in %d draws" % [held, stand.draws])
		check(boxed >= 2, "the cells' boxes hold the first and the last plant")
		check(stand.draws >= 2 and stand.draws <= 8, "two clusters, two variants: %d draws" % stand.draws)
		check(far_form.get_shader_parameter("anka_stand_eye") == o + Vector3(1.0, 0.0, 0.0), "the far form follows the eye")
		stand.queue_free()

	# The cover: handles, layers, slot counts and the three-step capture.
	for place in [
		{"origin": Vector3.ZERO, "profile": {}},
		{"origin": Vector3(5000.0, 137.0, -2000.0), "profile": {"extent": 80.0, "size": 512, "snap": 20.0, "floor": 100.0, "reach": 0.5, "shadows": false}},
	]:
		var cover := Cover.new()
		root.add_child(cover)
		cover.setup(place.profile)
		var o: Vector3 = place.origin
		var plane := PlaneMesh.new()
		plane.size = Vector2(200.0, 200.0)
		var ground: int = cover.add_ground(plane, Transform3D(Basis.IDENTITY, o))
		var slab: int = cover.add_blocker(BoxMesh.new(), Transform3D(Basis.IDENTITY, o))
		var house: int = cover.add_blocker(BoxMesh.new(), Transform3D(Basis.IDENTITY, o + Vector3(9.0, 0.0, 0.0)), Cover.SOLID)
		check(ground > 0 and slab > ground and house > slab and cover.count() == 3, "handles")
		var material: ShaderMaterial = cover.add_layer({"id": "stones", "mesh": Debris.stone({"seed": 1}), "spacing": 2.0, "radius": 20.0, "shadows": true, "params": {"density": 0.5}})
		var reach := ceili(20.0 * cover.profile.reach / 2.0)
		var expected := 0
		for j in range(-reach, reach + 1):
			for i in range(-reach, reach + 1):
				if i * i + j * j <= reach * reach:
					expected += 1
		check(cover.slots == expected and cover.layers.size() == 1, "slots %d, expected %d" % [cover.slots, expected])
		check(is_equal_approx(material.get_shader_parameter("radius"), 20.0 * cover.profile.reach), "the profile scales a layer's reach")
		check((cover.layers[0].cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON) == cover.profile.shadows, "shadow profile")
		check(cover.settling(o), "a new cover has a mask to draw")
		var kit_material := ShaderMaterial.new()
		cover.bind(kit_material)
		for i in 6:
			cover.update(o)
		check(not cover.settling(o) and cover.captures == 1, "one capture settles it: %d" % cover.captures)
		var frame: Vector4 = kit_material.get_shader_parameter("anka_cover_frame")
		check(is_equal_approx(frame.x, snappedf(o.x, 20.0)) and is_equal_approx(frame.z, 1.0 / cover.profile.extent), "published frame %s" % frame)
		for i in 6:
			cover.update(o + Vector3(4.0, 0.0, 0.0))
		check(cover.captures == 1, "a short walk redraws nothing")
		check(cover.settling(o + Vector3(31.0, 0.0, 0.0)), "a mask step away needs a redraw")
		for i in 6:
			cover.update(o + Vector3(31.0, 0.0, 0.0))
		check(cover.captures == 2 and material.get_shader_parameter("anka_stand_eye") == o + Vector3(31.0, 0.0, 0.0), "second capture and eye")
		cover.remove(slab)
		cover.remove(slab)
		check(cover.count() == 2 and cover.settling(o + Vector3(31.0, 0.0, 0.0)), "removal makes work, once")
		cover.queue_free()

	# The field the cover reads heights from is the environment addon's.
	check(Field.DEFAULTS.has("levels"), "environment field is present")
	if failed:
		print("ANKA VEGETATION FAILED")
	else:
		print("ANKA VEGETATION OK")
	quit(1 if failed else 0)
