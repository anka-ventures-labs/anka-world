extends SceneTree
# Opens every shared asset the way a place would, and checks that each carries its credits.
const Bodywork := preload("res://addons/anka_world/dressing/bodywork.gd")
const Cabin := preload("res://addons/anka_world/vehicles/cabin.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Scanned := preload("res://addons/anka_world/environment/scanned.gd")
const Shelf := preload("res://addons/anka_world/vegetation/shelf.gd")
const Stand := preload("res://addons/anka_world/vegetation/stand.gd")
const Relief := preload("res://addons/anka_world/shore/sand_relief.gd")
const KINDS := ["bikes", "cars", "finish", "forecourt", "goods", "people", "plants", "sand", "sounds", "skies", "stones", "walkers", "walls"]
const Fixture := preload("res://addons/anka_world/props/fixture.gd")
const Crowd := preload("res://addons/anka_world/people/crowd.gd")
const Grove := preload("res://addons/anka_world/planting/grove.gd")
const Paving := preload("res://addons/anka_world/paving/paving.gd")
const Hands := preload("res://addons/anka_world/weapons/hands.gd")
const Seated := preload("res://addons/anka_world/people/seated.gd")
const Standing := preload("res://addons/anka_world/people/standing.gd")

# What a light copy may differ from its body: see `calm`. A scooter has far more edges for its size than a car.
const MAY := {"car": {"mid.glb.bin": [0.9, 15.0, 0.08, 0.01], "far.glb.bin": [2.0, 18.0, 0.12, 0.01]}, "bike": {"mid.glb.bin": [4.5, 27.0, 0.08, 0.01], "far.glb.bin": [7.5, 32.0, 0.12, 0.02]}}

var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	failed = true
	push_error(what)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	check(DirAccess.get_directories_at("res://assets") == PackedStringArray(["bikes", "cars", "finish", "forecourt", "goods", "hands", "people", "plants", "sand", "skies", "sounds", "stones", "walkers", "walls"]), "Test the new kind of asset here")
	for kind in KINDS:
		for name in DirAccess.get_directories_at("res://assets/" + kind):
			var at := "res://assets/%s/%s" % [kind, name]
			for file in ["README.md", "CREDITS.md"]:
				check(FileAccess.get_file_as_string(at.path_join(file)).length() > 100, "%s has no %s" % [at, file])
			check(FileAccess.get_file_as_string("res://assets/README.md").contains("%s/%s" % [kind, name]), at + " is not in the list")
	for name in DirAccess.get_directories_at("res://assets/cars"): car("res://assets/cars/%s/" % name)
	for name in DirAccess.get_directories_at("res://assets/bikes"): bike("res://assets/bikes/%s/" % name)
	for name in DirAccess.get_directories_at("res://assets/forecourt"): fixture("res://assets/forecourt/%s" % name)
	for name in DirAccess.get_directories_at("res://assets/people"): people("res://assets/people/%s/" % name)
	arms()
	for name in DirAccess.get_directories_at("res://assets/sounds"): sounds("res://assets/sounds/%s/" % name)
	for name in DirAccess.get_directories_at("res://assets/skies"): decks("res://assets/skies/%s/" % name)
	dressed()
	for name in DirAccess.get_directories_at("res://assets/plants"): plants("res://assets/plants/%s" % name)
	for name in DirAccess.get_directories_at("res://assets/sand"): sand("res://assets/sand/%s" % name)
	goods()
	for name in DirAccess.get_directories_at("res://assets/walls"): walls("res://assets/walls/%s" % name)
	for name in DirAccess.get_directories_at("res://assets/walkers"): walkers("res://assets/walkers/%s/" % name)
	surfaces()
	if not failed: print("ASSETS OK")
	quit(1 if failed else 0)


# Shelves and stands come in pairs, a stand has a clear ground, and every trade that a sign of a pack names is drawn.
func goods() -> void:
	var at := "res://assets/goods/shops/"
	var trades := []
	for file in DirAccess.get_files_at(at):
		if not file.ends_with(".shelves.bin"): continue
		var name := file.trim_suffix(".shelves.bin")
		trades.append(name)
		var wall := Image.new()
		var stand := Image.new()
		check(wall.load_webp_from_buffer(FileAccess.get_file_as_bytes(at + file)) == OK and wall.get_size() == Vector2i(768, 768), "No shelves of " + name)
		check(stand.load_webp_from_buffer(FileAccess.get_file_as_bytes(at + name + ".stand.bin")) == OK and stand.get_size() == Vector2i(512, 384) and stand.get_pixel(256, 2).a < 0.1, "No stand of " + name)
	# Whole rooms: a wall that is full, and two rows with clear ground above them.
	var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "rooms/rooms.json"))
	for name: String in book.layers:
		var room := Image.new()
		check(room.load_webp_from_buffer(FileAccess.get_file_as_bytes(at + "rooms/" + name + ".bin")) == OK and room.get_size() == Vector2i(768, 384), "No room " + name)
		if name.ends_with(".near") or name.ends_with(".mid"): check(room.get_pixel(384, 2).a < 0.1 and range(0, 768, 8).any(func(x): return room.get_pixel(x, 300).a > 0.9), "Nothing stands in " + name)
	for kind in book.kinds: check(["back", "near", "mid"].all(func(row): return "%s.%s" % [kind, row] in book.layers), "Half a room: " + kind)
	check(book.layers.filter(func(name): return name.begins_with("over.")).size() == 4 and book.layers[-1] == "hang.1", "Ceilings are missing")
	trades.append_array(book.kinds.filter(func(kind): return not kind in trades))
	var trays: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "goods.json"))
	var heaps := Image.new()
	check(heaps.load_webp_from_buffer(FileAccess.get_file_as_bytes(at + "trays.bin")) == OK and heaps.get_height() == 240 * trays.trays.size(), "Trays that nobody named")
	for file in DirAccess.get_files_at("res://addons/anka_world/finish/packs/"):
		if not file.ends_with(".json"): continue
		for row in JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/finish/packs/" + file)).get("walls", {}).get("signs", []):
			if row is Dictionary: check(row.trade in trades, "%s sells what nobody has drawn: %s" % [file, row.trade])


# Every pack finds the scans, the plants and the assets that it asks for, and no plant is taller than its sheet says.
func dressed() -> void:
	var packs := "res://addons/anka_world/finish/packs/"
	var base: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(packs + "base.json"))
	for row in base.ground.rows.values():
		for scan in [row.scan] + ([row.second.scan] if row.has("second") else []): check(Paving.scan("res://assets/finish/common/%s.scan.bin" % scan) != null, "No scan " + scan)
	for skin in base.walls.skins.values():
		if skin.has("scan"): check(FileAccess.file_exists("res://assets/finish/common/walls/{0}/{0}_diff.bin".format([skin.scan])), "No scan " + skin.scan)
	for file in DirAccess.get_files_at(packs):
		if file == "base.json" or not file.ends_with(".json"): continue
		var pack: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(packs + file))
		check("stand-in" in pack.from, file + " does not say that it is made of stand-ins")
		for asset in pack.life.assets: check(DirAccess.dir_exists_absolute("res://" + asset), "%s asks for %s" % [file, asset])
		var grove := Grove.new()
		root.add_child(grove)
		if not grove.open("res://assets/finish/%s/plants" % file.get_basename()): check(false, file + " has no plants")
		else:
			for where in ["street", "yard"]:
				for kind in pack.plants[where].get("kinds", {}): check(grove.book.plants.has(kind), "%s has no plant %s" % [file, kind])
		grove.free()


func bounds(from: Node3D) -> AABB:
	var out := AABB()
	for node: MeshInstance3D in from.find_children("*", "MeshInstance3D", true, false):
		var box := node.transform * node.get_aabb()
		var up := node.get_parent()
		while up != from and up is Node3D:
			box = up.transform * box
			up = up.get_parent()
		out = box if out.size == Vector3.ZERO else out.merge(box)
	return out


# Scans for the skins of `fronts/`: a picture and its relief of the same size, and the mean colour that the sheet promises.
func walls(at: String) -> void:
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "/sheet.json"))
	check(sheet.keys() == Array(DirAccess.get_directories_at(at)) or sheet.keys().all(func(name): return DirAccess.dir_exists_absolute(at + "/" + name)), at + " lists what is not there")
	for name in sheet:
		var pictures := []
		for part in ["diff", "nor_gl"]:
			var image := Image.new()
			check(image.load_jpg_from_buffer(FileAccess.get_file_as_bytes("%s/%s/%s_%s.bin" % [at, name, name, part])) == OK, "%s has no %s" % [name, part])
			pictures.append(image)
		check(pictures[0].get_size() == pictures[1].get_size() and pictures[0].get_width() >= 512 and sheet[name].metres > 0.2, name + " is no surface")
		var sum := Vector3.ZERO
		for i in 1024:
			var c: Color = pictures[0].get_pixel((i % 32) * pictures[0].get_width() / 32, (i / 32) * pictures[0].get_height() / 32).srgb_to_linear()
			sum += Vector3(c.r, c.g, c.b) / 1024.0
		check(sum.distance_to(Vector3(sheet[name].mean[0], sheet[name].mean[1], sheet[name].mean[2])) < 0.06, "%s has a mean of %s" % [name, sum])


# People with a skeleton, and the clips that move it. `tests/anka_reacting.gd` knocks them over.
func walkers(at: String) -> void:
	var clips: AnimationLibrary = load(at + "clips.res")
	for clip in ["Idle", "Walk", "Run", "HurtLeg", "HurtStomach", "HurtBadly", "UpFront1", "UpSide1", "UpBack1"]: check(clips.has_animation(clip), at + " has no " + clip)
	for file in DirAccess.get_files_at(at):
		if not file.ends_with(".glb.bin"): continue
		var state := GLTFState.new()
		var document := GLTFDocument.new()
		check(document.append_from_buffer(FileAccess.get_file_as_bytes(at + file), "", state) == OK, file + " does not open")
		var who := document.generate_scene(state)
		var sk: Skeleton3D = who.find_children("*", "Skeleton3D", true, false)[0]
		var head := sk.get_bone_global_rest(sk.find_bone("Head")).origin
		check(head.y > 1.4 and head.y < 1.8, "%s has its head at %.2f m" % [file, head.y])
		check(sk.get_bone_global_rest(sk.find_bone("LeftToes")).origin.z > sk.get_bone_global_rest(sk.find_bone("LeftFoot")).origin.z + 0.05, file + " does not look along +Z")
		for i in sk.get_bone_count(): check(sk.get_bone_rest(i).basis.is_equal_approx(Basis.IDENTITY), "%s: %s rests turned" % [file, sk.get_bone_name(i)])
		var walk := clips.get_animation("Walk")
		for t in walk.get_track_count(): check(sk.find_bone(walk.track_get_path(t).get_concatenated_subnames()) >= 0, "%s has no bone for %s" % [file, walk.track_get_path(t)])
		who.free()


func fixture(at: String) -> void:
	var post := Fixture.new()
	root.add_child(post)
	post.open(at)
	# On the ground, of its published size, and as deep in front as behind. What reaches into the ground does not count.
	var size := bounds(post)
	for axis in [0, 1, 2]:
		var top: float = size.end[axis] if axis == 1 else size.size[axis]
		check(absf(top - post.sheet.size[axis]) < 0.02, "%s is %.3f m along %d" % [at, top, axis])
	check(size.position.y <= 0.001 and absf(size.get_center().z) < 0.03, at + " does not stand in its middle")
	var sheet: Dictionary = post.sheet
	check(sheet.finishes.keys().all(func(finish): return post.body.finishes.has(finish)), at + " has a finish that nothing wears")
	var painted: Array = sheet.finishes.keys().filter(func(finish): return sheet.finishes[finish].kind == "print")
	for finish in painted: check(post.body.finishes[finish].get_shader_parameter("picture").get_width() > 256, at + " has no picture on " + finish)
	# Another in a place of its own: turned round, without a part, in other colours, and darker by day than at night.
	var other := Fixture.new()
	other.transform = Transform3D(Basis(Vector3.UP, 1.1), Vector3(4, 0.5, -7))
	root.add_child(other)
	var part: String = "mark" if post.body.parts.has("mark") else "lead-back"
	var with := {"without": [part], "pigments": {"steel": "#334455"}}
	if painted: with.pictures = {painted[0]: ImageTexture.create_from_image(Image.create(300, 8, false, Image.FORMAT_RGBA8))}
	other.open(at, with)
	check(other.body.parts[part].all(func(node): return not node.visible) and post.body.parts[part].all(func(node): return node.visible), at + " cannot leave a part out of one copy")
	check(other.body.finishes.steel.get_shader_parameter("pigment") != post.body.finishes.steel.get_shader_parameter("pigment"), at + " shares its colours with a copy")
	if painted: check(other.body.finishes[painted[0]].get_shader_parameter("picture").get_width() == 300, at + " does not take a place's picture")
	check(other.body.parts.values()[0][0].mesh == post.body.parts.values()[0][0].mesh, at + " reads its meshes again for a copy")
	for name in sheet.points:
		var here := other.transform.affine_inverse() * other.point(name)
		check(size.grow(0.05).has_point(here), "%s of %s is not on it" % [name, at])
	for finish in sheet.lights:
		other.light(0.0)
		var day: float = other.body.finishes[finish].get_shader_parameter("power")
		other.light(1.0)
		check(is_equal_approx(day, sheet.lights[finish][0]) and is_equal_approx(other.body.finishes[finish].get_shader_parameter("power"), sheet.lights[finish][1]), at + " does not follow the night")
	post.free()
	other.free()


func car(at: String) -> void:
	var sheet := Car.sheet_of(at)
	var dressed := Bodywork.new()
	dressed.scan_folder = Car.Folder.file(at, "scans")
	dressed.picture_folder = at
	var body: Node3D = Car.kept(at).instantiate()
	root.add_child(body)
	dressed.setup(body, sheet)
	var size := bounds(body)
	check(absf(size.position.y) < 0.02, at + " does not stand on the ground: %.3f" % size.position.y)
	check(size.size.z > 3 and size.size.z < 6 and size.size.x > 1.4 and size.size.x < 2.4 and size.size.y > 1 and size.size.y < 2.4 or sheet.has("displays") and size.size.z < 19 and size.size.x < 3.1 and size.size.y < 4,
		at + " has the size of no car: %s" % size.size)
	var cabin_file := Car.Folder.file(at, "cabin.glb.bin")
	if FileAccess.file_exists(cabin_file):
		var inside := Bodywork.read(cabin_file)
		root.add_child(inside)
		dressed.setup(inside, sheet)
		Cabin.seat(dressed, sheet.cabin.seats)
		var cabin := Cabin.new()
		cabin.setup(dressed, sheet.cabin)
		cabin.daylight(Vector3.ONE, Vector3.ONE * 3, Vector3(0.4, 0.8, 0.2), true)
		check(size.grow(0.02).encloses(bounds(inside)), at + " cabin reaches outside its body")
		inside.free()
	else: adopted(at, sheet, dressed)
	for finish in sheet.finishes:
		if sheet.finishes[finish].has("scan"):
			check(FileAccess.file_exists(dressed.scan_folder + "/" + sheet.finishes[finish].scan + ".scan.bin"), at + " lacks the scan of " + finish)
	calm(at, sheet, {"mid.glb.bin": 14000, "far.glb.bin": 3500} if size.size.z > 6 else {"mid.glb.bin": 12000, "far.glb.bin": 2500})
	var ends := Car.ends(sheet)
	check(absf(ends.x + size.position.z) < 0.02 and absf(ends.y - size.end.z) < 0.02, at + " reaches %.3f ahead and %.3f behind, not as its sheet says" % [-size.position.z, size.end.z])
	for plate in sheet.get("plates", []): check(not plate.has("picture"), at + " brings one region's number plate")
	print("%s %.3f x %.3f x %.3f m" % [at.get_base_dir().get_file(), size.size.x, size.size.y, size.size.z])
	body.free()


# Points on paint and glass, one for each `step` square metres: by finish, their places, directions, whether that is a side that the triangle shows, and shades. Triangles smaller than that share one.
func spread(meshes: Array, sheet: Dictionary, step: float) -> Dictionary:
	var out := {}
	for part: MeshInstance3D in meshes:
		var finish := String(part.name).get_slice("_", 1)
		var look: Dictionary = sheet.finishes.get(finish, {})
		if not look.get("kind", "") in ["paint", "glass"] or look.get("lamp", false) or look.get("passes", 0.0) > 0.8: continue
		var arrays := part.mesh.surface_get_arrays(0)
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var way: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var seen = arrays[Mesh.ARRAY_COLOR]
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var rows: Array = out.get_or_add(finish, [])
		var sum := 0.0
		for i in range(0, index.size(), 3):
			var a := index[i]
			var b := index[i + 1]
			var c := index[i + 2]
			var face := (at[c] - at[a]).cross(at[b] - at[a])
			sum += face.length() * 0.5
			while sum > step:
				sum -= step
				var u := fposmod(rows.size() * 0.7548776662, 1.0)
				var v := fposmod(rows.size() * 0.5698402910, 1.0)
				if u + v > 1.0: u = 1.0 - u; v = 1.0 - v
				var w := 1.0 - u - v
				var looks := (way[a] * w + way[b] * u + way[c] * v).normalized()
				rows.append([at[a] * w + at[b] * u + at[c] * v, looks, looks.dot(face) > 0.0, seen[a].r * w + seen[b].r * u + seen[c].r * v if seen else 1.0])
	return out


# How far its meshes reach to the left and to the right.
func sides(meshes: Array) -> Vector2:
	var out := Vector2(INF, -INF)
	for one: MeshInstance3D in meshes:
		var box: AABB = one.transform * one.mesh.get_aabb()
		out = Vector2(minf(out.x, box.position.x), maxf(out.y, box.end.x))
	return out


# A light copy that was thinned badly is crumpled: its paint and glass look other ways than the body's, or are dark where that is light. In degrees and in shares of the light,
# for the middle one of all places and for nine tenths of them. And the share that lies 5 cm off the body, as torn triangles do.
func calm(at: String, sheet: Dictionary, most: Dictionary) -> void:
	var body := Bodywork.read(Car.Folder.files(at, "body.glb.bin")[0])
	var more = Car.Folder.files(at, "body.glb.bin")
	Car.Folder.fit(body, sheet, Bodywork.read(more[1]) if more.size() > 1 else null)
	var full := spread(body.find_children("*", "MeshInstance3D", true, false), sheet, 0.0001 if sheet.has("rider") else 0.0004)     # covers of a scooter are no wider than a hand
	var wide := sides(body.find_children("*", "MeshInstance3D", true, false))
	body.free()
	var near := {}
	for finish in full:
		for row in full[finish]: near.get_or_add([finish, Vector3i((row[0] * 25.0).floor())], []).append(row)
	for file in most:
		check(FileAccess.file_exists(at.path_join(file)), "%s has no %s: python3 -m tools.vehicles.far %s" % [at, file, at.trim_prefix("res://")])
		if not FileAccess.file_exists(at.path_join(file)): continue
		var copy := Bodywork.read(at.path_join(file))
		var meshes := copy.find_children("*", "MeshInstance3D", true, false)
		var faces: int = meshes.reduce(func(sum, one): return sum + one.mesh.surface_get_array_index_len(0) / 3, 0)
		# Outside mirrors and grips make the outline. A pixel of a picture 1080 high that shows 60 degrees is 11 mm wide at 10 m, where the first copy may begin, and 43 mm at 40 m, where the second does:
		# the one may be a pixel off on each side, the other half a pixel. A mirror that was thinned away is some 100.
		var reach := sides(meshes)
		var may_lack := 0.011 if file == "mid.glb.bin" else 0.022
		check(absf(reach.x - wide.x) < may_lack and absf(reach.y - wide.y) < may_lack, "%s%s ends %.0f mm off its body on the left and %.0f on the right: is a mirror gone?" % [at, file, absf(reach.x - wide.x) * 1000.0, absf(reach.y - wide.y) * 1000.0])
		# Whoever wrecks a car has to know its wheels from its body: see tools/vehicles/parts.py.
		for key in sheet.parts:
			if sheet.parts[key].get("role") == "wheel": check(meshes.any(func(one): return String(one.name).begins_with(key + "_")), "%s%s does not say which part is %s: python3 -m tools.vehicles.far" % [at, file, key])
		# Up to three times as many where fewer would tear it, as with a cage of tubes on the roof.
		check(faces <= most[file] * 3 and faces > most[file] * 0.8, "%s%s has %d triangles" % [at, file, faces])
		var turned := []
		var dark := []
		var astray := 0
		var asked := 0
		var made := spread(meshes, sheet, 0.012 if most[file] > 6000 else 0.004 if sheet.size[0] > 2.5 else 0.0015)
		for finish in made:
			for row in made[finish]:
				var cell := Vector3i((row[0] * 25.0).floor())
				var best := INF
				var found: Array
				for x in [-1, 0, 1]: for y in [-1, 0, 1]: for z in [-1, 0, 1]:
					for one in near.get([finish, cell + Vector3i(x, y, z)], []):
						# A mudguard is a thin shell, of which the body has only one side.
						var off: float = one[0].distance_squared_to(row[0]) + (1.0 - absf(one[1].dot(row[1]))) * 8e-4
						if off < best: best = off; found = one
				asked += 1
				if best > 0.0025: astray += 1
				if best < INF:
					turned.append(rad_to_deg(acos(clampf(absf(row[1].dot(found[1])), 0.0, 1.0))) if row[2] else 180.0)
					dark.append(found[3] - row[3])
		copy.free()
		turned.sort()
		dark.sort()
		var n := turned.size()
		var got := [turned[n / 2], turned[n * 9 / 10], dark[n * 9 / 10], astray / float(asked)]
		if OS.has_environment("CALM"): print("CALM %s %s %d of %d: %.1f %.1f %.2f %.3f" % ([at.trim_suffix("/").get_file(), file, faces, n] + got))
		var may: Array = MAY["bike" if sheet.has("rider") else "car"][file]
		check(n > 200 and got[0] < may[0] and got[1] < may[1] and got[2] < may[2] and got[3] < may[3], "%s%s is crumpled: turned by %.1f degrees in the middle and %.1f for a tenth, darker by %.2f, and %.3f of it lies 5 cm off" % ([at, file] + got))


# Two wheels, one behind the other: upright on the ground, no larger than published, and as light as a street full of them needs. How they steer and stand
# is in tests/anka_bike.gd.
func bike(at: String) -> void:
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "sheet.json"))
	var dressed := Bodywork.new()
	dressed.picture_folder = at
	var body := Bodywork.read(at + "body.glb.bin")
	root.add_child(body)
	dressed.setup(body, sheet)
	var size := bounds(body)
	check(absf(size.position.y) < 0.015, at + " does not stand on the ground: %.3f" % size.position.y)
	var ends := Car.ends(sheet)
	check(absf(ends.x + size.position.z) < 0.015 and absf(ends.y - size.end.z) < 0.015, at + " reaches %.3f ahead and %.3f behind, not as its sheet says" % [-size.position.z, size.end.z])
	check(absf(size.size.z / sheet.size[0] - 1.0) < 0.02, at + " is %.3f m long, and published are %.3f" % [size.size.z, sheet.size[0]])
	var wide := 0.0
	for node: MeshInstance3D in dressed.parts.bar:
		if String(node.name).ends_with("_rubber"): wide = node.get_aabb().size.x
	check(wide > sheet.size[1] * 0.88 and wide < sheet.size[1] + 0.01, at + " has grips %.3f m apart, and %.3f are published over all" % [wide, sheet.size[1]])
	for key in ["wheel-f", "wheel-r"]:
		var wheel: Dictionary = sheet.parts[key]
		var tyre := dressed.node(key, "rubber").get_aabb()
		check(absf(tyre.position.y) < 0.004 and absf(tyre.get_center().z - wheel.pivot[2]) < 0.005 and absf(tyre.get_center().x) < 0.002 and absf(tyre.size.y * 0.5 - wheel.radius) < 0.004, at + key + " is not where the sheet says")
	check(absf(sheet.parts["wheel-f"].pivot[2] + sheet.parts["wheel-r"].pivot[2]) < 0.01, at + " does not have its origin between the axles")
	for finish in ["beam", "tail", "turn-fl", "turn-fr", "turn-rl", "turn-rr"]: check(dressed.finishes.has(finish), at + " has no " + finish)
	for finish in sheet.finishes: check(dressed.finishes.has(finish), at + " has a finish that nothing wears: " + finish)
	# A picture on a mesh that lost its places shows one flat colour. The far copy has room for few finishes that change with the paint.
	for node: MeshInstance3D in body.find_children("*_print*", "MeshInstance3D", true, false): check(node.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_TEX_UV, at + " has print without its places")
	var changes := {}
	for one in sheet.paints.values(): changes.merge(one.get("also", {}))
	for finish in sheet.finishes: if sheet.finishes[finish].kind == "paint" and finish != "paint": changes[finish] = ""
	check(changes.size() <= Distant.SLOTS, "%s has %d finishes that change with the paint" % [at, changes.size()])
	for name in ["rider", "pillion"]:
		for point in ["hip", "hands", "feet"]: check(sheet[name].has(point), at + " does not say where the %s of its %s are" % [point, name])
	for plate in sheet.plates: check(not plate.has("picture"), at + " brings one region's number plate")
	check(sheet.paints.size() > 1, at + " comes in one colour")
	calm(at, sheet, {"mid.glb.bin": 6000, "far.glb.bin": 1500})
	var count := {"body.glb.bin": 90000}
	for file in count:
		var read := Bodywork.read(at + file)
		var faces := 0
		for node: MeshInstance3D in read.find_children("*", "MeshInstance3D", true, false): faces += node.mesh.surface_get_array_index_len(0) / 3
		check(faces <= count[file], "%s%s has %d triangles" % [at, file, faces])
		read.free()
	print("%s %.3f x %.3f x %.3f m" % [at.get_base_dir().get_file(), size.size.x, size.size.y, size.size.z])
	body.free()


# Somebody else's model, by tools/vehicles/adopt.py: its recipe names the source, and the credits pass it on.
func adopted(at: String, sheet: Dictionary, dressed: Bodywork) -> void:
	var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recipes/cars/%s/recipe.json" % sheet.id))
	var credits := FileAccess.get_file_as_string(at + "CREDITS.md")
	for what in [recipe.source.author, recipe.source.page, recipe.source.title]: check(credits.contains(what), at + " does not credit " + what)
	for i in 3: check(absf(sheet.size[i] / recipe.size[i] - 1.0) < recipe.get("slack", 0.05), at + " is not as large as the real one")
	for end in ["fl", "fr", "rl", "rr"]:
		var wheel: Dictionary = sheet.parts["wheel-" + end]
		var tyre := dressed.node("wheel-" + end, "rubber")
		check(tyre and absf(tyre.get_aabb().position.y) < 0.015 and absf(tyre.get_aabb().get_center().z - wheel.pivot[2]) < 0.01, at + " has no wheel standing at " + end)
		check(dressed.finishes.has("turn-" + end), at + " cannot signal at " + end)
	check(absf(sheet.parts["wheel-rl"].pivot[2] + sheet.parts["wheel-fl"].pivot[2]) < 0.02, at + " does not have its origin between the axles")
	check(dressed.finishes.has("beam"), at + " has no headlamps")
	check(sheet.lights.beam.at[2] < bounds(dressed.node("body", "paint").get_parent()).position.z, at + " shines from behind its own nose")
	check(sheet.paints == recipe.paints and sheet.paints.size() > 1 and sheet.share == recipe.share, at + " is not what its recipe says")
	for what in [recipe.source.author, recipe.source.title, recipe.source.page.trim_prefix("https://")]: check(sheet.credit.contains(what), at + " tells no game to credit " + what)


# Arms by tools/weapons/hands.py, all from one maker, so one list of credits for all of them.
func arms() -> void:
	var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tools/weapons/hands.json"))
	var credits := FileAccess.get_file_as_string("res://assets/hands/CREDITS.md")
	check(credits.contains("MIT License") and credits.contains("Copyright (c) 2020 Microsoft") and credits.contains("shall be included in all"), "The arms lack Microsoft's notice")
	check(FileAccess.get_file_as_string("res://assets/README.md").contains("[hands](hands)"), "The arms are not in the list")
	var used := FileAccess.get_file_as_string("res://assets/hands/README.md")
	check(DirAccess.get_directories_at("res://assets/hands").size() >= 3, "Arms are missing")
	for name in DirAccess.get_directories_at("res://assets/hands"):
		var at := "res://assets/hands/" + name
		var told: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "/arms.json"))
		var who: String = told.source.split(", ")[-1]
		check(credits.contains("| `%s` | %s |" % [name, who]) and used.contains("| `%s` |" % name) and JSON.stringify(recipe).contains(who), at + " has no credit or recipe for " + who)
		var hands := Hands.new()
		root.add_child(hands)
		if not hands.wear(at): check(false, at + " cannot be worn")
		else:
			check(hands.rig.get_bone_count() == 2 * Hands.BONES and hands.arms.mesh.get_surface_count() == 1, at + " has other bones or more than one draw")
			var corners: PackedVector3Array = hands.arms.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			check(corners.size() > 5000 and corners.size() < 40000, "%s has %d corners" % [at, corners.size()])
			# Upper arm and forearm of a grown person.
			var joint := func(i: int) -> Vector3: return hands.rig.get_bone_global_rest(i).origin
			var long: float = joint.call(0).distance_to(joint.call(1)) + joint.call(1).distance_to(joint.call(Hands.HAND))
			check(long > 0.48 and long < 0.65, "%s: %.2f m from shoulder to wrist" % [at, long])
			for picture in ["colour", "relief", "surface"]:
				check(hands.look.get_shader_parameter(picture).get_size() == Vector2(1024, 2048), at + " lacks its " + picture)
		hands.free()


# People by tools/people/seat.py, whose origin is between their eyes, and by stand.py. tests/anka_visitors.gd looks closer at those.
func people(at: String) -> void:
	if FileAccess.file_exists(at + "crowd.json"):
		# Those who walk: every one of them has the clips and poses that a street needs.
		var crowd := Crowd.new()
		root.add_child(crowd)
		check(crowd.open(at) and crowd.people.size() > 3 and crowd.credit != "", at + " cannot be opened")
		for who in crowd.people.size():
			for clip in ["walk", "idle", "ride", "pillion", "sit"]: check(crowd.people[who].clips.has(clip), "%s %d cannot %s" % [at, who, clip])
			check(crowd.travel("walk", who) > 0.9 and crowd.travel("walk", who) < 1.9, "%s %d walks %.2f m a round" % [at, who, crowd.travel("walk", who)])
		# Only those near by throw a shadow, by their far form.
		crowd.show_people(Vector3.ZERO, [4.0, 90.0].map(func(z): return {"who": 0, "at": Transform3D(Basis(), Vector3(0, 0, z)), "clip": "walk", "phase": 0.0, "helmet": false, "tint": Color.WHITE}))
		check(crowd._near[0].multimesh.visible_instance_count == 1 and crowd._far[0].multimesh.visible_instance_count == 1 and crowd._shades[0].multimesh.visible_instance_count == 1 and crowd._shades[0].multimesh.mesh == crowd._far[0].multimesh.mesh, "the shadow of a near one")
		crowd.free()
		return
	var credits := FileAccess.get_file_as_string(at + "CREDITS.md")
	for name in DirAccess.get_directories_at(at):
		var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recipes/people/%s/%s/recipe.json" % [at.get_base_dir().get_file(), name]))
		for what in [recipe.source.author, recipe.source.page, recipe.source.commit, "Permission is hereby granted"]: check(credits.contains(what), at + " does not credit " + what)
		check(credits.contains(recipe.source.title.right(2)), at + " does not name " + name)
		if recipe.has("motions"):
			var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + name + "/standing.json"))
			check(sheet.id == name and recipe.motions.keys() == sheet.motions.keys(), name + " does not move as the recipe says")
			var who := Standing.new()
			root.add_child(who)
			who.open(at + name)
			check(who.mesh.get_surface_count() == 1 and who.mesh.get_faces().size() / 3 < 8000, name + " is too heavy")
			check((who.material_override.get_shader_parameter("hair") == null) == (not recipe.files.has("hair")), name + " wears the wrong hair")
			who.free()
			continue
		var one := Seated.new()
		root.add_child(one)
		one.open(at + name)
		var box := one.get_aabb()
		check(box.position.x < -0.2 and box.end.x > 0.2 and box.end.y > 0.05 and box.end.y < 0.25 and box.position.z < -0.4, "%s%s sits oddly: %s" % [at, name, box])
		check(one.mesh.get_surface_count() == 1 and one.mesh.get_faces().size() / 3 < 8000, name + " is too heavy")
		var colour: PackedColorArray = one.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]
		var points: PackedVector3Array = one.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var turned := 0
		for i in points.size():
			if points[i].y > 0.03: check(colour[i].g > 0.95, "%s leaves some of the head behind at %s" % [name, points[i]])
			if points[i].y < -0.3: check(colour[i].g < 0.05, "%s turns more than the head at %s" % [name, points[i]])
			turned += int(colour[i].g > 0.95)
		check(turned > 200, name + " has no head to turn")
		check((one.material_override.get_shader_parameter("hair") == null) == (not recipe.files.has("hair")), name + " wears the wrong hair")
		var chair := Seated.chair(at + name)
		check(chair != null, name + " has no seat")
		if chair: chair.free()
		one.free()


func sounds(at: String) -> void:
	var index: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "sounds.json"))
	check(index.recipe == FileAccess.get_sha256(at + "recipe.json"), at + " was not packed from its recipe")
	var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "recipe.json"))
	var credits := FileAccess.get_file_as_string(at + "CREDITS.md")
	for id in recipe.sources:
		var source: Dictionary = recipe.sources[id]
		check(credits.contains(source.page), at + " does not credit " + id)
		# CC BY asks for the maker, the licence's address and word of what was changed. Nothing stricter is let in.
		check(source.license == "CC0-1.0" or (source.license == "CC-BY-4.0" and credits.contains(source.by)
			and credits.contains("https://creativecommons.org/licenses/by/4.0/") and credits.contains("Changed: ")), at + " lacks what the licence of " + id + " asks for")
	var bank = Bank.open(at + "sounds.json", at + "sounds.bin")
	for name in index.clips:
		var stream: AudioStreamWAV = bank.stream(name)
		check(stream != null and stream.get_length() > 0.02, at + " cannot play " + name)
	if FileAccess.file_exists(at + "calls.json"):
		var kinds: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "calls.json")).kinds
		check(kinds.keys().all(func(k): return index.clips.has(k)) and index.clips.keys().all(func(k): return kinds.has(k)), at + " has birds without a call, or calls of no bird")
		for name in kinds: check(kinds[name].has_all(["level", "lives", "share", "songs", "every", "rest"]) and kinds[name].lives in ["tree", "scrub", "either"], at + " does not say how lives " + name)
	print("%s %d sounds" % [at.get_base_dir().get_file(), index.clips.size()])


func decks(at: String) -> void:
	for name in ["low", "high"]:
		var image := Image.new()
		check(image.load_webp_from_buffer(FileAccess.get_file_as_bytes(at + name + ".webp")) == OK, at + name)
		var covered := 0
		var spots := 0
		for y in range(0, image.get_height(), 16):
			for x in range(0, image.get_width(), 16):
				covered += int(image.get_pixel(x, y).r > 0.5)
				spots += 1
		check(covered > spots * 0.03 and covered < spots * 0.9, at + name + " is all cloud or none")


# What tools/planting has made: every kind of the recipe stands, as high as the book says, and light enough for a street of them.
func planted(at: String) -> void:
	var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recipes/plants/%s/plants.json" % at.get_file())).plants
	var credits := FileAccess.get_file_as_string(at.path_join("CREDITS.md"))
	for scan in JSON.parse_string(FileAccess.get_file_as_string("res://recipes/plants/%s/polyhaven.json" % at.get_file())).values():
		check(scan.license == "CC0-1.0" and credits.contains(scan.page), "%s does not say that it has %s" % [at, scan.title])
	var grove := Grove.new()
	root.add_child(grove)
	check(grove.open(at), at + " does not open")
	var kinds: Array = grove.book.plants.keys()
	var wanted: Array = recipe.keys()
	kinds.sort()
	wanted.sort()
	check(kinds == wanted, "%s has not the kinds of its recipe" % at)
	for kind: String in kinds:
		var row: Dictionary = grove.book.plants[kind]
		# The nearest of its kind decides: one at the eye, one a street away.
		grove.plant(kind, PackedFloat32Array([0, 0, 0, 0, 1, 60, 0, 0, 0, 1]))
		var forms: Array = grove._kinds[kind].forms
		for v in row.variants.size():
			var box: AABB = forms[v * 2].multimesh.mesh.get_aabb()
			check(absf(box.end.y - row.variants[v].height) < 0.02 and box.position.y > -0.5, "%s stands %.2f high and says %.2f" % [kind, box.end.y, row.variants[v].height])
			check(row.variants[v].triangles[0] < 13000 and row.variants[v].triangles[1] < 1500, "%s is too heavy: %s" % [kind, row.variants[v].triangles])
		if row.has("leaf_n"): check(Grove.picture(at.path_join(row.leaf_n)).get_size() == Grove.picture(at.path_join(row.leaf)).get_size(), "The slopes of %s are laid out for another picture" % kind)
	grove.finish()
	grove.update(Vector3(0, 1.6, 6))
	check(grove.counts().plants == kinds.size() * 2, "Not every plant of %s stands" % at)
	grove.free()
	if FileAccess.file_exists(at.path_join("turf.json")):
		var turf: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at.path_join("turf.json")))
		check(turf.means.size() == turf.down and Grove.picture(at.path_join("turf.bin")).get_width() == int(turf.across) * 256, at + " has grass that is laid out in another way")


# Leaves from tools/sprigs.py and the kits made of them.
func plants(at: String) -> void:
	if FileAccess.file_exists(at.path_join("planting.json")): return planted(at)
	var shelf := Shelf.new(at)
	var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recipes/plants/%s/sprigs.json" % at.get_file()))
	var credits := FileAccess.get_file_as_string(at.path_join("CREDITS.md"))
	check(shelf.credits.size() == recipe.photos.size() and shelf.atlas.get_image().has_mipmaps(), at + " is not what its recipe says")
	for photo in recipe.photos.values():
		check(photo.license in ["CC0 1.0", "CC BY 4.0"], at + " has a photograph that may not be passed on")
		for what in [photo.by, photo.page]: check(credits.contains(what) and str(shelf.credits).contains(what), at + " does not credit " + what)
	if str(shelf.credits).contains("CC BY 4.0"): check(credits.contains("https://creativecommons.org/licenses/by/4.0/") and credits.contains("Changed: "), at + " lacks what CC BY asks for")
	var stand := Stand.new()
	root.add_child(stand)
	stand.setup({})
	for id in shelf.kinds:
		var kind: Dictionary = shelf.kinds[id]
		var meshes := shelf.meshes(id)
		check(meshes.size() == kind.seeds.size() and Shelf.Kit.faults(shelf.recipe(id, int(kind.seeds[0]))).is_empty(), "%s of %s cannot be built" % [id, at])
		for mesh: ArrayMesh in meshes:
			var box := mesh.get_aabb()
			check(box.end.y > 0.6 and box.end.y < 1.4 and maxf(box.size.x, box.size.z) > 1.2 and maxf(box.size.x, box.size.z) < 2.8, "%s does not fill its dome: %s" % [id, box])
			check(mesh.get_faces().size() / 3 < 2500, "%s has %d triangles" % [id, mesh.get_faces().size() / 3])
		stand.add_kit(id, meshes, shelf.material())
		var tall := PackedFloat32Array()
		for i in 200:
			var one := shelf.plant(id, Vector3(i, 2, -i), i)
			check(one.size() == Stand.STRIDE and one == shelf.plant(id, Vector3(i, 2, -i), i) and one[3] > kind.height[0] - 1e-5 and one[3] < kind.height[1] + 1e-5
				and one[4] > kind.radius[0] - 1e-5 and one[4] < kind.radius[1] + 1e-5, "%s grows out of its size: %s" % [id, one])
			tall.append(one[4])
			stand.add_plants(id, one)
		tall.sort()
		check(tall[100] < lerpf(kind.radius[0], kind.radius[1], 0.45) and tall[199] > lerpf(kind.radius[0], kind.radius[1], 0.9), "%s are all of one age" % id)
	check(stand.plants == 200 * shelf.kinds.size(), "Not every plant stands")
	stand.free()


# Relief from tools/measuring/relief.py: in the middle of its range, never cut, and it repeats.
func sand(at: String) -> void:
	var got := Relief.scanned(at)
	for square in ["tread", "ripple"]:
		var image: Image = got[square + "_heights"].get_image()
		var across := image.get_width()
		var data := image.get_data()
		var sum := 0.0
		var cut := 0
		var inside := 0
		var edge := 0
		for y in across:
			for x in across:
				var here := data[y * across + x]
				sum += here
				cut += int(here == 0 or here == 255)
				if x > 0: inside += absi(here - data[y * across + x - 1])
			edge += absi(data[y * across] - data[y * across + across - 1])
		check(image.get_format() == Image.FORMAT_R8 and across >= 512 and across == image.get_height() and absf(sum / across / across - 127.5) < 2.0 and cut < across * across / 1000, "%s of %s" % [square, at])
		check(float(edge) / across < 1.5 * inside / across / (across - 1), "%s of %s shows its edge" % [square, at])
	var less := Relief.scanned(at, PackedVector2Array([Vector2.ZERO, Vector2.UP]), 512)
	check(less.tread_size == 512 and less.ripple_size == 256, at + " has no light copy")


# A folder as tools/polyhaven.py leaves it, with pictures that Godot has not imported.
func surfaces() -> void:
	var scans := Scanned.new()
	scans.rows = {"wall": {"metres": [2.0, 4.0], "files": {}}, "thing": {"files": {}}}
	var wall: StandardMaterial3D = scans.surface("wall")
	check(wall.uv1_scale.is_equal_approx(Vector3(0.5, 0.25, 0.5)) and wall.uv1_world_triplanar, "A scan is not laid at its true size")
	check(scans.surface("wall") == wall and scans.surface("wall", Color.RED) != wall, "Equal surfaces are not shared")
	check(not scans.surface("wall", Color.WHITE, true).uv1_triplanar, "A layout of its own is ignored")
	var bright: StandardMaterial3D = scans.surface("wall", Color(1.4, 1.2, 1.0))
	check(bright != scans.surface("wall", Color(1.9, 1.2, 1.0)) and bright.albedo_color.r > 1.3, "Two tints brighter than white share one surface")
	var large: StandardMaterial3D = scans.surface("wall", Color.WHITE, false, 2.0)
	check(large != wall and large.uv1_scale.is_equal_approx(Vector3(0.25, 0.125, 0.25)) and wall.uv1_scale.is_equal_approx(Vector3(0.5, 0.25, 0.5)), "A scan is not drawn larger")
	check(Scanned.open("res://nowhere").rows.is_empty(), "A missing folder")
