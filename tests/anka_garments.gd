extends SceneTree
## Clothes on made-up bodies: an open edge turned in by pack.gd, a strap that
## makes room for what is under it, a watch lost in a cuff, hair under a cap,
## and a dye laid over cloth without its captured light. No scan is needed.

const Pack := preload("res://tools/people/godot/pack.gd")
const People := preload("res://addons/anka_world/people/people.gd")
const Part := preload("res://addons/anka_world/people/part.gd")
const FOLDER := "user://anka_garments"
var failed := false


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


## A sheet of cells in x and y facing +z, wound as Godot winds. Split down the
## middle as a texture seam splits a mesh: two vertices in one place.
func sheet(across: int, up: int, cell: float) -> Array:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var index := PackedInt32Array()
	for half in 2:
		var first := at.size()
		var wide := across / 2 + 1
		for y in up + 1:
			for x in wide:
				at.append(Vector3((x + half * (wide - 1)) * cell, y * cell, 0))
				uv.append(Vector2(x + half * 9, y) * 0.05)
		for y in up:
			for x in wide - 1:
				var a := first + y * wide + x
				index.append_array([a, a + wide, a + 1, a + 1, a + wide, a + wide + 1])
	var normal := PackedVector3Array()
	normal.resize(at.size())
	normal.fill(Vector3.BACK)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = normal
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = index
	return arrays


func hem() -> void:
	var arrays := sheet(6, 4, 0.05)
	var faces: int = arrays[Mesh.ARRAY_INDEX].size() / 3
	var from: int = arrays[Mesh.ARRAY_VERTEX].size()
	var source: PackedInt32Array = Pack.hemmed(arrays, 0.003, 0.012)
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normal: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	# Twenty edges round the sheet, four triangles each. The seam gets none.
	check(index.size() / 3 - faces == 20 * 4, "A turned edge of %d triangles, not 80: a seam was taken for an edge" % (index.size() / 3 - faces))
	check(at.size() == from + source.size() and normal.size() == at.size() and arrays[Mesh.ARRAY_TEX_UV].size() == at.size(), "Added vertices lack some of their values")
	var low := 0.0
	for i in range(from, at.size()):
		low = minf(low, at[i].z)
		check(at[i].x > -0.0001 and at[i].x < 0.3001 and at[i].y > -0.0001 and at[i].y < 0.2001, "The turned edge runs outwards")
	check(low < -0.003 and low > -0.004, "The edge is %.1f mm thick" % (-low * 1000))
	check(Pack.hemmed(sheet(6, 4, 0.05), 0.0012, 0.012).size() == 21 * 2 + 2, "Thin cloth should get a facing and no wall")
	var wrong := 0
	for t in range(faces * 3, index.size(), 3):
		var a := at[index[t]]
		var side := -(at[index[t + 1]] - a).cross(at[index[t + 2]] - a).normalized()
		if side.dot(normal[index[t]] + normal[index[t + 1]] + normal[index[t + 2]]) < 0.0: wrong += 1
	check(wrong == 0, "%d triangles of the turned edge face the wrong way" % wrong)


func garment(name: String, slot: String, count: int) -> Resource:
	var out := Part.new()
	out.surfaces = {"cloth": {"arrays": sheet(2, 1, 0.1), "shapes": {}, "lods": {}}}
	var ids := PackedInt32Array()
	for v in out.surfaces.cloth.arrays[Mesh.ARRAY_VERTEX].size(): ids.append(v % count)
	out.ids = {"cloth": ids}
	for what in ["cover", "rim", "off"]:
		var bytes := PackedByteArray()
		bytes.resize(count)
		out.set(what, bytes)
	out.about = {"kind": "garment", "name": name, "slot": slot, "textures": {"cloth": name}}
	return out


func worn() -> void:
	const COUNT := 8
	var sweater := garment("sweater", "top", COUNT)
	var coat := garment("coat", "over", COUNT)
	var bag := garment("bag", "bag", COUNT)
	sweater.off.fill(40)
	coat.off.fill(20)
	coat.off[3] = 80
	bag.out.resize(bag.ids.cloth.size())
	bag.out.fill(Vector3.BACK)
	var bare: Dictionary = People._over(bag, [bag])
	var over: Dictionary = People._over(bag, [sweater, coat, bag])
	for v in bag.ids.cloth.size():
		var want := 0.02 if bag.ids.cloth[v] == 3 else 0.01
		check(is_zero_approx(bare.arrays[Mesh.ARRAY_VERTEX][v].z), "A strap on bare skin moved")
		check(is_equal_approx(over.arrays[Mesh.ARRAY_VERTEX][v].z, want), "A strap lies %.1f mm off, the clothes under it %.1f" % [over.arrays[Mesh.ARRAY_VERTEX][v].z * 1000, want * 1000])
	check(is_zero_approx(bag.surfaces.cloth.arrays[Mesh.ARRAY_VERTEX][0].z), "The library's own strap was changed")
	var watch := Part.new()
	watch.about = {"on": [1, 2, 3, 4]}
	check(not People._buried(watch, [[sweater.cover, sweater.rim]]), "A watch on a bare wrist was left out")
	for v in [1, 2, 3]:
		sweater.cover[v] = 1
		sweater.rim[v] = 30
	check(People._buried(watch, [[sweater.cover, sweater.rim]]), "A watch under a long cuff was drawn")
	sweater.rim.fill(2)
	check(not People._buried(watch, [[sweater.cover, sweater.rim]]), "A watch at the very edge of a cuff was left out")


## A collar under a lapel must not sink into the neck it stands off.
func spared() -> void:
	var shirt := garment("shirt", "top", 4)
	shirt.off = PackedByteArray([0, 16, 40, 40])
	var gone := PackedByteArray()
	gone.resize(shirt.ids.cloth.size())
	gone.fill(2 + People.SOFT)
	gone[4] = 1
	People._spare(gone, shirt, shirt.ids.cloth, PackedByteArray([0, 0, 0, 1]))
	var depth := func(v: int) -> float: return (gone[v] - 2) / float(People.SOFT) * People.TUCK
	check(depth.call(0) == 0.0 and depth.call(1) < 0.0021 and depth.call(2) < 0.0081 and depth.call(2) > 0.005, "Cloth 0, 4 and 10 mm off bare skin is drawn in by %.1f, %.1f and %.1f mm" % [depth.call(0) * 1000, depth.call(1) * 1000, depth.call(2) * 1000])
	check(is_equal_approx(depth.call(3), People.TUCK) and gone[4] == 1, "Over skin that is gone, cloth should be drawn in all the way")


## Under an open coat the first stretch keeps its place, so a collar beside a
## lapel has one line; a sweater draws in what is under it from its edge on.
func lapel() -> void:
	var ids := PackedInt32Array(range(5))
	var cover := PackedByteArray([1, 1, 1, 1, 0])
	var rim := PackedByteArray([4, People.FREE, People.FREE + 5, 90, 90])
	var coat: PackedByteArray = People._hidden(ids, [[cover, rim, People.EDGE_TUCKED, People.FREE]])
	var sweater: PackedByteArray = People._hidden(ids, [[cover, rim, People.EDGE, 0]])
	check(coat == PackedByteArray([2, 2, 7, 1, 0]), "Under a coat: %s" % coat)
	check(sweater == PackedByteArray([6, 2 + People.SOFT, 1, 1, 0]), "Under a sweater: %s" % sweater)


## A cap whose rim is level in front and 0.5 rad lower behind, 100 mm out.
func capped() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(FOLDER + "/game"))
	var rings := []
	for i in 6:
		var ring := []
		ring.resize(9)
		ring.fill(0.1)
		rings.append(ring)
	var low := range(9).map(func(i): return -0.5 * (0.5 - 0.5 * cos(TAU * i / 8)))
	var cap := Part.new()
	cap.about = {"kind": "piece", "name": "cap", "dome": [[0.0, 1.0, 0.0], rings, low]}
	ResourceSaver.save(cap, FOLDER + "/game/piece.cap.one.res")
	var hair := []
	hair.resize(Mesh.ARRAY_MAX)
	var way := func(up: float, far: float) -> Vector3: return Vector3(0, 1, 0) + Vector3(0, sin(up), -cos(up)) * far
	hair[Mesh.ARRAY_VERTEX] = PackedVector3Array([way.call(0.8, 0.09), way.call(-0.2, 0.12), way.call(-0.6, 0.13), way.call(-1.45, 0.4)])
	var people := People.new(FOLDER, "game")
	var out: Array = people._pressed({"arrays": hair}, {"body": "one", "wear": ["cap"]})
	var places: PackedVector3Array = out[0].arrays[Mesh.ARRAY_VERTEX]
	check(out[1][0] == 1 and out[1][1] == 1, "Hair inside the cap, down to its low rim behind, should be left out")
	check(out[1][2] == 0 and absf(places[2].z) < 0.099 and is_equal_approx(places[2].y, hair[Mesh.ARRAY_VERTEX][2].y), "Hair just below the rim stands out %.0f mm, wider than the cap" % (absf(places[2].z) * 1000))
	check(out[1][3] == 0 and places[3].distance_to(hair[Mesh.ARRAY_VERTEX][3]) < 0.02, "Long hair far below the cap was moved")
	var free: Array = people._pressed({"arrays": hair}, {"body": "one"})
	check(free[1].is_empty() and free[0].arrays[Mesh.ARRAY_VERTEX][2] == hair[Mesh.ARRAY_VERTEX][2], "Hair without a cap was changed")


func _initialize() -> void:
	hem()
	worn()
	spared()
	lapel()
	capped()
	if not failed: print("ANKA GARMENTS OK")
	quit(1 if failed else 0)
