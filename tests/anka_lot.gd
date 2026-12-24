extends SceneTree
# A yard on a slope with a raised pavement, as tools/streets/lot.py writes it: heights, where one may go, how cars stand, and the light copies that stand there.
const Lot := preload("res://addons/anka_world/streets/lot.gd")
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
var spare := OS.get_temp_dir().path_join("anka_lot_%d_%d.json" % [OS.get_process_id(), Time.get_ticks_usec()])
var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	push_error(what)
	failed = true


# Falls by one in twenty towards +Z. Two triangles, counter-clockwise from above.
func slab(kind: String, finish: String, box: Rect2, lift: float) -> Dictionary:
	var at := []
	for p in [box.position, Vector2(box.position.x, box.end.y), box.end, Vector2(box.end.x, box.position.y)]: at.append([p.x, lift - 0.05 * p.y, p.y])
	var up := Vector3(0, 1, 0.05).normalized()
	var normal := []
	for i in 4: normal.append([up.x, up.y, up.z])
	return {"kind": kind, "finish": finish, "at": at, "normal": normal, "lay": at.map(func(p): return [p[0], p[2]]), "tone": [1.0, 1.0, 0.8, 1.2], "index": [0, 1, 2, 0, 2, 3]}


func ring(box: Rect2) -> Array:
	return [[box.position.x, box.position.y], [box.end.x, box.position.y], [box.end.x, box.end.y], [box.position.x, box.end.y]]


func _initialize():
	var yard := Rect2(0, 0, 40, 20)
	var walk := Rect2(0, -3, 40, 3)
	var stalls := []
	for i in 12: stalls.append({"row": 0, "at": [3.0 + i * 3.0, -0.05 * 4.0, 4.0], "nose": [0.0, -1.0], "up": [0.0, 1.0, 0.05]})
	stalls[5].closed = true
	var file := FileAccess.open(spare, FileAccess.WRITE)
	file.store_string(JSON.stringify({"meshes": [slab("ground", "asphalt", yard, 0.0), slab("ground", "paving", walk, 0.12), slab("paint", "white", Rect2(4, 4, 0.1, 5), 0.0)],
		"stalls": stalls, "things": [{"kind": "lamp", "at": [5, 1, 6], "nose": [1.0, 0.0]}], "walk": [ring(yard.merge(walk))], "drive": [ring(yard)], "ground": [ring(yard.merge(walk))]}))
	file.close()
	var lot := Lot.new()
	root.add_child(lot)
	var own := StandardMaterial3D.new()
	lot.finishes = {"paving": own}
	check(lot.open(spare), "a lot is not read")
	DirAccess.remove_absolute(spare)
	check(is_equal_approx(lot.height(10, 10), -0.5) and absf(lot.height(10, -1) - 0.17) < 1e-4, "the ground is elsewhere")
	check(is_nan(lot.height(-1, 5)) and is_nan(lot.height(10, 25)), "there is ground beside it")
	check(lot.walks(10, -1.5) and lot.walks(10, 10, 0.3) and not lot.walks(0.2, 10, 0.3) and not lot.walks(50, 10), "walking")
	check(lot.drives(10, 10, 1.0) and not lot.drives(10, -1.5) and not lot.drives(10, 0.5, 1.0), "driving")
	check(lot.get_node("ground_paving").material_override == own and lot.materials.size() == 2, "a place's own material")
	# Seen from above it is its front: Godot's front faces run clockwise.
	var mesh: ArrayMesh = lot.get_node("ground_asphalt").mesh
	var arrays := mesh.surface_get_arrays(0)
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	check((at[index[1]] - at[index[0]]).cross(at[index[2]] - at[index[0]]).y < 0.0, "the ground is seen from below")
	# Down the slope the nose points down, across it the body leans.
	var down: Transform3D = lot.stand(Vector3(20, 0, 10), PI)
	check(absf(down.origin.y + 0.5) < 1e-4 and absf(-down.basis.z.y + 0.05) < 1e-3 and -down.basis.z.z > 0.99, "a car on a slope")
	check(absf(lot.stand(Vector3(20, 0, 10), PI * 0.5).basis.y.z - 0.05) < 1e-3, "a car across a slope")
	var lamp: Transform3D = Lot.place(lot.things[0])
	check(lamp.origin == Vector3(5, 1, 6) and lamp.basis.z.distance_to(Vector3.LEFT) < 1e-4, "a thing looks elsewhere")
	var models := [{"share": 3.0}, {"share": 1.0}]
	var some: Array = lot.parked(4, 0.5, models)
	var all: Array = lot.parked(4, 1.0, models)
	check(all.size() == 11 and some.size() < 11 and some.size() > 1 and lot.parked(4, 0.0, models).is_empty(), "how full it is")
	check(str(some) == str(lot.parked(4, 0.5, models)) and str(all) != str(lot.parked(5, 1.0, models)), "by chance, but the same")
	for row in some: check(all.any(func(other): return str(other) == str(row)), "somebody left when others came")
	for row in all:
		check(absf(row.at.origin.x - stalls[row.stall].at[0]) < 0.3 and absf(row.at.origin.z - 4.0) < 0.4 and absf(row.at.basis.z.z) > 0.99, "a car beside its stall")
	light_copies()
	if not failed: print("ANKA LOT OK")
	quit(1 if failed else 0)


# Every car of the shelf has a copy of the same size and its wheels on the ground.
func light_copies() -> void:
	var distant := Distant.new()
	root.add_child(distant)
	var folders := Array(DirAccess.get_directories_at("res://assets/cars")).map(func(name): return "res://assets/cars/" + name)
	check(folders.size() > 1 and not distant.add("res://addons"), "what is no car")
	for folder in folders:
		check(distant.add(folder), "no copy of " + folder)
		var mesh: ArrayMesh = distant.models[folder].node.multimesh.mesh
		var box := mesh.get_aabb()
		var size: Array = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json"))).get("size", [box.size.x, box.size.y, box.size.z])
		check(box.size.z > 3.0 and box.size.z < 6.0 and absf(box.position.y) < 0.06, "%s stands wrong: %s" % [folder, box])
		check(size.size() == 3 and mesh.surface_get_array_index_len(0) / 3 < 16000, "%s is no light copy: %d triangles" % [folder, mesh.surface_get_array_index_len(0) / 3])
	for turn in 2:
		distant.begin()
		for i in 30 - turn * 20: distant.put(folders[0], Transform3D(Basis.IDENTITY, Vector3(i * 3.0, 0, 0)), Color("#804020"))
		distant.finish()
	check(distant.models[folders[0]].node.multimesh.visible_instance_count == 10 and distant.models[folders[1]].node.multimesh.visible_instance_count == 0, "how many are drawn")
