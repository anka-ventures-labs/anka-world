extends SceneTree
## Whether the water of a town lies open. A place that draws a sheet of plain land under its streets must leave holes in it for lakes and ponds, and no other check sees when that fails:
## the plan that tells the sheet where water is changed once, and a town's lakes lay under grass for a day, in every picture.
##
##   {"name": "water", "args": ["--sheet", "country.gdshader"], "passed": "^WATER OK"}        # in tests/checks.json
##
## A sheet is whatever wears a shader that asks anka_lies() (paving/lies.gdshaderinc), and with `--sheet` whatever wears a shader whose file is called so. One that asks and discards is taken to
## leave a hole where its map says water. Any other covers all that it lies over. Which ground is wet comes from the town, as feet know it, and how high the water lies from lagoon/ or else from the streets.
## What stands over water on purpose, a pier or a bridge, is no sheet and not looked at. Whether water is beautiful, or drawn at all, this does not say.
## `--town FOLDER` if it is not in data/town, and any words that the game itself wants.

const Footing := preload("res://addons/anka_world/streets/footing.gd")
const STILL := preload("res://addons/anka_world/lagoon/still.gdshader")
const WATER := 9   # ANKA_WATER
const HIGH := 4000.0


func _initialize() -> void: run.call_deferred()


func fail(why: String) -> void:
	print("WATER FAILED ", why)
	quit(1)


func said(word: String, other: String) -> String:
	var args := OS.get_cmdline_user_args()
	var i := args.find(word)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else other


# A mesh to ask from above.
class Lid:
	var name := ""
	var faces: TriangleMesh
	var back: Transform3D
	var there: Transform3D
	var box: AABB
	var map: Image
	var frame: Vector4

	func height(p: Vector3) -> float:
		if p.x < box.position.x or p.z < box.position.z or p.x > box.end.x or p.z > box.end.z: return NAN
		var hit := faces.intersect_ray(back * Vector3(p.x, HIGH, p.z), (back.basis * Vector3.DOWN).normalized())
		return NAN if hit.is_empty() else (there * (hit.position as Vector3)).y

	func hole(p: Vector3) -> bool:
		if map == null: return false
		var at := Vector2i(floori((p.x - frame.x) / frame.z * map.get_width()), floori((p.z - frame.y) / frame.w * map.get_height()))
		return Rect2i(Vector2i.ZERO, map.get_size()).has_point(at) and roundi(map.get_pixelv(at).r * 255.0) == WATER


func lid(node: MeshInstance3D) -> Lid:
	var out := Lid.new()
	out.name = String(node.name)
	out.faces = node.mesh.generate_triangle_mesh()
	out.there = node.global_transform
	out.back = out.there.affine_inverse()
	out.box = out.there * node.mesh.get_aabb()
	return out


func run() -> void:
	var folder := said("--town", "res://data/town")
	if not FileAccess.file_exists(folder.path_join("town.json")): return fail("There is no town in " + folder)
	var main = load("res://main.tscn").instantiate()
	if "saves" in main: main.saves = "user://water-check"
	root.add_child(main)
	await process_frame
	var named := said("--sheet", "")
	var sheets: Array[Lid] = []
	var lakes: Array[Lid] = []
	for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if node.mesh == null: continue
		for s in node.mesh.get_surface_count():
			var look := node.get_active_material(s) as ShaderMaterial
			if look == null or look.shader == null: continue
			var asks := look.shader.code.contains("anka_lies(") and look.shader.code.contains("discard")
			if look.shader == STILL: lakes.append(lid(node))
			elif asks or look.shader.code.contains("anka_lies(") or named != "" and look.shader.resource_path.get_file() == named:
				var one := lid(node)
				var map = look.get_shader_parameter("anka_lies_map") if asks else null
				var frame = look.get_shader_parameter("anka_lies_frame")
				if map is Texture2D and frame is Vector4:
					one.map = map.get_image()
					one.frame = frame
				sheets.append(one)
			else: continue
			break
	if sheets.is_empty(): return fail("No sheet of land asks anka_lies(). Name its shader with --sheet, or leave this check out")
	var feet := Footing.new()
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("town.json")))
	feet.open(plan, folder)
	# One question for each square metre, section by section.
	var rows := []
	var open := 0
	var covered := 0
	for part in plan.sections:
		var wet := 0
		var under := 0
		var by := ""
		var middle := Vector3.ZERO
		for i in int(feet.size):
			for j in int(feet.size):
				var p := Vector3(part.at[0] + i + 0.5, 0, part.at[1] + j + 0.5)
				if feet.kind(p.x, p.z) != Footing.WET: continue
				wet += 1
				var level := NAN
				for one in lakes:
					level = one.height(p)
					if not is_nan(level): break
				if is_nan(level): level = feet.base(p.x, p.z)
				for one in sheets:
					var y := one.height(p)
					# As high as the water flickers with it.
					if is_nan(y) or y < level - 0.01 or one.hole(p): continue
					under += 1
					middle += p
					by = one.name
					break
		open += wet - under
		covered += under
		if under: rows.append([under, wet, middle / under, by])
	if open + covered == 0: return fail("The town has no water. Leave this check out")
	rows.sort_custom(func(a, b): return a[0] > b[0])
	for row in rows.slice(0, 5): print("%d of %d m2 lie under %s around %.0f, %.0f" % [row[0], row[1], row[3], row[2].x, row[2].z])
	# The map counts in squares of a metre, so along each bank a little lies under it. More than a third of the water of a section is no bank.
	var lost := rows.filter(func(row): return row[1] > 100 and row[0] * 3 > row[1]).size()
	var ok := covered * 20 < open + covered and lost == 0
	print("%s %d m2 of water lie open and %d under %d sheets of land, %d sections with more than a third" % ["WATER OK" if ok else "WATER FAILED", open, covered, sheets.size(), lost])
	main.free()
	preload("res://addons/anka_world/threads.gd").settle()
	quit(0 if ok else 1)
