extends SceneTree
# Opens every shared asset the way a place would, and checks that each carries its credits.
const Bodywork := preload("res://addons/anka_world/vehicles/bodywork.gd")
const Cabin := preload("res://addons/anka_world/vehicles/cabin.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Scanned := preload("res://addons/anka_world/environment/scanned.gd")
const KINDS := ["cars", "people", "sounds", "skies"]
const Seated := preload("res://addons/anka_world/people/seated.gd")

var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	failed = true
	push_error(what)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	check(DirAccess.get_directories_at("res://assets") == PackedStringArray(["cars", "people", "skies", "sounds"]), "Test the new kind of asset here")
	for kind in KINDS:
		for name in DirAccess.get_directories_at("res://assets/" + kind):
			var at := "res://assets/%s/%s" % [kind, name]
			for file in ["README.md", "CREDITS.md"]:
				check(FileAccess.get_file_as_string(at.path_join(file)).length() > 100, "%s has no %s" % [at, file])
			check(FileAccess.get_file_as_string("res://assets/README.md").contains("%s/%s" % [kind, name]), at + " is not in the list")
	for name in DirAccess.get_directories_at("res://assets/cars"): car("res://assets/cars/%s/" % name)
	for name in DirAccess.get_directories_at("res://assets/people"): people("res://assets/people/%s/" % name)
	for name in DirAccess.get_directories_at("res://assets/sounds"): sounds("res://assets/sounds/%s/" % name)
	for name in DirAccess.get_directories_at("res://assets/skies"): decks("res://assets/skies/%s/" % name)
	surfaces()
	if not failed: print("ASSETS OK")
	quit(1 if failed else 0)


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


func car(at: String) -> void:
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(at + "sheet.json"))
	var dressed := Bodywork.new()
	dressed.scan_folder = at + "scans"
	var body := Bodywork.read(at + "body.glb.bin")
	root.add_child(body)
	dressed.setup(body, sheet)
	var size := bounds(body)
	check(absf(size.position.y) < 0.02, at + " does not stand on the ground: %.3f" % size.position.y)
	check(size.size.z > 3 and size.size.z < 6 and size.size.x > 1.4 and size.size.x < 2.4 and size.size.y > 1 and size.size.y < 2.4,
		at + " has the size of no car: %s" % size.size)
	if FileAccess.file_exists(at + "cabin.glb.bin"):
		var inside := Bodywork.read(at + "cabin.glb.bin")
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
			check(FileAccess.file_exists(at + "scans/" + sheet.finishes[finish].scan + ".scan.bin"), at + " lacks the scan of " + finish)
	var ends := Car.ends(sheet)
	check(absf(ends.x + size.position.z) < 0.02 and absf(ends.y - size.end.z) < 0.02, at + " reaches %.3f ahead and %.3f behind, not as its sheet says" % [-size.position.z, size.end.z])
	for plate in sheet.get("plates", []): check(not plate.has("picture"), at + " brings one region's number plate")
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


# People by tools/people/seat.py. The origin is between their eyes.
func people(at: String) -> void:
	var credits := FileAccess.get_file_as_string(at + "CREDITS.md")
	for name in DirAccess.get_directories_at(at):
		var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://recipes/people/%s/%s/recipe.json" % [at.get_base_dir().get_file(), name]))
		for what in [recipe.source.author, recipe.source.page, recipe.source.commit, "Permission is hereby granted"]: check(credits.contains(what), at + " does not credit " + what)
		check(credits.contains(recipe.source.title.right(2)), at + " does not name " + name)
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
		check(recipe.sources[id].license == "CC0-1.0" and credits.contains(recipe.sources[id].page), at + " does not credit " + id)
	var bank = Bank.open(at + "sounds.json", at + "sounds.bin")
	for name in index.clips:
		var stream: AudioStreamWAV = bank.stream(name)
		check(stream != null and stream.get_length() > 0.02, at + " cannot play " + name)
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


# A folder as tools/polyhaven.py leaves it, with pictures that Godot has not imported.
func surfaces() -> void:
	var scans := Scanned.new()
	scans.rows = {"wall": {"metres": [2.0, 4.0], "files": {}}, "thing": {"files": {}}}
	var wall: StandardMaterial3D = scans.surface("wall")
	check(wall.uv1_scale.is_equal_approx(Vector3(0.5, 0.25, 0.5)) and wall.uv1_world_triplanar, "A scan is not laid at its true size")
	check(scans.surface("wall") == wall and scans.surface("wall", Color.RED) != wall, "Equal surfaces are not shared")
	check(not scans.surface("wall", Color.WHITE, true).uv1_triplanar, "A layout of its own is ignored")
	check(Scanned.open("res://nowhere").rows.is_empty(), "A missing folder")
