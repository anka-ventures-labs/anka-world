extends SceneTree
# A yard on a slope with a raised pavement, as tools/streets/lot.py writes it: heights, where one may go, how cars stand, and the light copies that stand there.
const Lot := preload("res://addons/anka_world/streets/lot.gd")
const Walks := preload("res://addons/anka_world/walking/ground.gd")
const Parked := preload("res://addons/anka_world/streets/lot_cars.gd")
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
	# Whoever may walk somewhere stands on something, up to the very edge.
	for i in 4000:
		var p := Vector2(randf_range(-0.2, 40.2), randf_range(-3.2, 20.2))
		check(not lot.walks(p.x, p.y) or not is_nan(lot.height(p.x, p.y)), "nothing to stand on at %v" % p)
	check(not is_nan(lot.height(20, 0)) and not is_nan(lot.height(20, 10)), "a slit between triangles")
	light_copies()
	standing(all)
	beside()
	again()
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
		var size: Array = Distant.Folder.sheet(folder).get("size", [box.size.z, box.size.x, box.size.y])
		check(box.size.z > 3.0 and box.size.z < 19.0 and absf(box.position.y) < 0.06, "%s stands wrong: %s" % [folder, box])
		# Mirrors on arms may reach out before a bus.
		check(size.size() == 3 and box.size.z > size[0] - 0.1 and box.size.z < size[0] + (0.4 if size[0] > 6.0 else 0.1), "%s has a copy of another length: %.2f, not %s" % [folder, box.size.z, size])
		check(size.size() == 3 and mesh.surface_get_array_index_len(0) / 3 < 16000, "%s is no light copy: %d triangles" % [folder, mesh.surface_get_array_index_len(0) / 3])
	for turn in 2:
		distant.begin()
		for i in 30 - turn * 20: distant.put(folders[0], Transform3D(Basis.IDENTITY, Vector3(i * 3.0, 0, 0)), Color("#804020"))
		distant.finish()
	# Whoever puts a light copy need not think of its shadow, and each has one: from the copy that only throws, never from the one that is seen as well.
	for folder in distant.models:
		var one: Dictionary = distant.models[folder]
		check(one.shade.multimesh.visible_instance_count == one.node.multimesh.visible_instance_count and one.shade.visible, "a light copy without a shadow")
		check(one.node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and one.shade.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY, "a light copy with two")
	# A hull is as large as what it stands for, and costs next to nothing.
	for folder in distant.models:
		var whole_: AABB = distant.models[folder].node.multimesh.mesh.get_aabb()
		var hull: ArrayMesh = distant.models[folder].plain.multimesh.mesh
		var off := (hull.get_aabb().position - whole_.position).abs() + (hull.get_aabb().end - whole_.end).abs()
		check(maxf(off.x, maxf(off.y, off.z)) < 0.12 and hull.surface_get_array_len(0) / 3 < 160, "the hull of %s is off by %s, with %d triangles" % [folder, off, hull.surface_get_array_len(0) / 3])
	distant.begin()
	distant.put(folders[0], Transform3D(), Color.WHITE, 0, {}, false)
	distant.throw(folders[1], Transform3D())
	distant.finish()
	check(distant.models[folders[0]].shade.multimesh.visible_instance_count == 0 and distant.models[folders[1]].shade.multimesh.visible_instance_count == 1 and distant.models[folders[1]].node.multimesh.visible_instance_count == 0, "a whole one borrows no shadow, or one too far off has one")
	distant.begin()
	for i in 10: distant.put(folders[0], Transform3D(), Color.WHITE)
	distant.finish()
	check(distant.models[folders[0]].node.multimesh.visible_instance_count == 10 and distant.models[folders[1]].node.multimesh.visible_instance_count == 0, "how many are drawn")


# Eleven cars three metres apart: whole ones come near the eye, one a frame, and go again. Each is in the way once, whole or not.
func standing(rows: Array) -> void:
	var kinds := Array(DirAccess.get_directories_at("res://assets/cars")).slice(0, 2).map(func(name): return {"folder": "res://assets/cars/" + name, "paint": "#6f7274"})
	var cars := Parked.new()
	root.add_child(cars)
	cars.whole = 3
	cars.near = 12.0
	cars.setup(rows, kinds)
	# The light ones, both the richer copy a few steps away and the lightest beyond.
	var drawn := func() -> int: return cars.distant.models.values().reduce(func(sum, model): return sum + model.node.multimesh.visible_instance_count + (model.mid.multimesh.visible_instance_count if model.mid else 0), 0)
	# Where each stands that is drawn, whole or light: as many places as cars, so none is there twice while another is missing.
	var places := func() -> int:
		var out := {}
		for i in cars.shown: out[cars.cars[i].at.origin.snappedf(0.01)] = true
		for model in cars.distant.models.values():
			for row in model.rows + model.mids: out[row[0].origin.snappedf(0.01)] = true
		return out.size()
	var richer := 0
	for turn in [[Vector3(200, 1.6, 4), 0], [Vector3(3, 1.6, 10), 3], [Vector3(36, 1.6, 10), 3], [Vector3(200, 1.6, 4), 0]]:
		for i in 5:
			var before: int = cars.shown.size()
			cars.sync(turn[0])
			check(cars.shown.size() <= maxi(before, 0) + 1 and cars.shown.size() + drawn.call() == rows.size() and places.call() == rows.size(), "a car is drawn twice, or not at all")
			for model in cars.distant.models.values(): richer += model.mids.size()
		check(cars.shown.size() == turn[1], "%d whole cars from %s" % [cars.shown.size(), turn[0]])
		check(cars.distant.models.values().reduce(func(sum, model): return sum + model.shade.multimesh.visible_instance_count, 0) == rows.size(), "each throws one shadow")
		for i in cars.shown: check(cars.cars[i].body.origin.distance_to(turn[0]) < 14.5, "a far one is whole")
	check(richer > 0, "nobody a few steps away is the richer copy")
	for row in cars.cars:
		var at: Vector3 = row.body.origin
		check(cars.blocked(at, 0.2) and not cars.blocked(at + Vector3(0.05, 0, 0), 0.2, at), "a parked car is solid, but lets go")
		var side: Vector3 = row.body.basis.x
		check(cars.blocked(at + side * (row.half.x + 0.1), 0.2) and cars.blocked(at + row.body.basis.z * (row.half.y + 0.1), 0.2), "as wide and long as it is")
		check(not Parked.hits(row.body, row.half, at + side * (row.half.x + 0.3), 0.2), "and no wider")
		# Along its side one gets further from its middle all the time, and still not in.
		for way in 48:
			var p: Vector3 = at + side * (row.half.x + 0.25)
			for step in 200:
				var next := p + Vector3.RIGHT.rotated(Vector3.UP, way * TAU / 48.0) * 0.02
				if not Parked.hits(row.body, row.half, next, 0.2, p): p = next
			check(not Parked.hits(row.body, row.half, p, 0.199), "walked into a car")


# Two cars at places of their own on a slope, and one that this shelf has not. They stand on their wheels and stop whoever walks.
class Slope extends Walks:
	func ride(pose: Transform3D, axles: float, _width: float) -> Transform3D:
		var ahead := -pose.basis.z * axles
		ahead.y = ahead.x * 0.1
		return Transform3D(Basis.looking_at(ahead), Vector3(pose.origin.x, pose.origin.x * 0.1, pose.origin.z))


func beside() -> void:
	var names := Array(DirAccess.get_directories_at("res://assets/cars"))
	var rows := [{"at": [20, 5], "yaw": 0.4, "car": names[0], "paint": "#204060"}, {"at": [30, 5], "yaw": -PI * 0.5, "car": "none such"}, {"at": [40, 5], "yaw": -PI * 0.5, "car": names[1]}]
	var ground := Slope.new()
	ground.blocks.shed = {"at": Vector3(90, 0, 0), "size": Vector3.ONE}
	var cars := Parked.new()
	root.add_child(cars)
	for turn in 2: cars.beside(rows, "res://assets/cars", ground)
	check(cars.cars.size() == 2 and ground.blocks.size() == 3 and ground.blocks.has("shed"), "%d cars and %d blocks" % [cars.cars.size(), ground.blocks.size()])
	for i in 2:
		var row: Dictionary = rows[i * 2]
		var car: Dictionary = cars.cars[i]
		var at := Vector3(row.at[0], row.at[0] * 0.1, row.at[1])
		check(car.body.origin.distance_to(at) < 1e-3 and car.folder.ends_with(row.car) and car.paint == row.get("paint", "#dfe1e2"), "another car, or elsewhere")
		var nose: Vector3 = -car.body.basis.z
		check(absf(wrapf(atan2(-nose.x, -nose.z) - row.yaw, -PI, PI)) < 1e-3 and absf(nose.y / nose.x - 0.1) < 0.02, "it looks elsewhere, or does not stand on the slope")
		var across: Vector3 = car.body.basis.x * (car.half.x + 0.3)
		var along: Vector3 = car.body.basis.z * (car.half.y + 0.3)
		for way in [across, along]:
			check(not ground.passes(ground.blocks, at + way, at - way, 0.2) and ground.passes(ground.blocks, at + way, at + way * 1.5, 0.2), "one walks through a car, or not beside it")
	# Others may have cars on the same ground, and take only their own away with them.
	var more := Parked.new()
	root.add_child(more)
	more.beside([{"at": [60, 5], "yaw": 0.0, "car": names[0]}], "res://assets/cars", ground)
	check(ground.blocks.size() == 4 and more.bodies().size() == 1 and more.folders() == ["res://assets/cars/" + names[0]], "the second lot took the first one's blocks: %d" % ground.blocks.size())
	cars.setup([], [])
	check(ground.blocks.size() == 2, "cars that are gone still stop people")
	more.free()
	check(ground.blocks.size() == 1 and ground.blocks.has("shed"), "freed cars still stop people")
	cars.queue_free()


# Read without a picture, drawn, and opened again: nothing is left of the first.
func again() -> void:
	var file := FileAccess.open(spare, FileAccess.WRITE)
	file.store_string(JSON.stringify({"meshes": [slab("ground", "asphalt", Rect2(0, 0, 9, 9), 0.0)], "stalls": [], "walk": [ring(Rect2(0, 0, 9, 9))], "drive": [], "ground": [ring(Rect2(0, 0, 9, 9))]}))
	file.close()
	var lot := Lot.new()
	root.add_child(lot)
	check(lot.read(spare) and lot.get_child_count() == 0 and is_equal_approx(lot.height(4, 4), -0.2) and lot.walks(4, 4) and not lot.drives(4, 4), "ground without a picture")
	lot.draw()
	for turn in 2: check(lot.open(spare) and lot.get_child_count() == 1 and lot.materials.size() == 1, "%d nodes after another opening" % lot.get_child_count())
	DirAccess.remove_absolute(spare)
