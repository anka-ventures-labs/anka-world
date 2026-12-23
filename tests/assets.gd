extends SceneTree
# Opens every shared asset the way a place would, and checks that each carries its credits.
const Bodywork := preload("res://addons/anka_world/vehicles/bodywork.gd")
const Cabin := preload("res://addons/anka_world/vehicles/cabin.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Scanned := preload("res://addons/anka_world/environment/scanned.gd")
const KINDS := ["cars", "sounds", "skies"]

var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	failed = true
	push_error(what)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	check(DirAccess.get_directories_at("res://assets") == PackedStringArray(["cars", "skies", "sounds"]), "Test the new kind of asset here")
	for kind in KINDS:
		for name in DirAccess.get_directories_at("res://assets/" + kind):
			var at := "res://assets/%s/%s" % [kind, name]
			for file in ["README.md", "CREDITS.md"]:
				check(FileAccess.get_file_as_string(at.path_join(file)).length() > 100, "%s has no %s" % [at, file])
			check(FileAccess.get_file_as_string("res://assets/README.md").contains("%s/%s" % [kind, name]), at + " is not in the list")
	for name in DirAccess.get_directories_at("res://assets/cars"): car("res://assets/cars/%s/" % name)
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
	var inside := Bodywork.read(at + "cabin.glb.bin")
	for model in [body, inside]:
		root.add_child(model)
		dressed.setup(model, sheet)
	Cabin.seat(dressed, sheet.cabin.seats)
	var cabin := Cabin.new()
	cabin.setup(dressed, sheet.cabin)
	cabin.daylight(Vector3.ONE, Vector3.ONE * 3, Vector3(0.4, 0.8, 0.2), true)
	var size := bounds(body)
	check(absf(size.position.y) < 0.02, at + " does not stand on the ground: %.3f" % size.position.y)
	check(size.size.z > 3 and size.size.z < 6 and size.size.x > 1.4 and size.size.x < 2.4 and size.size.y > 1 and size.size.y < 2.2,
		at + " has the size of no car: %s" % size.size)
	check(size.grow(0.02).encloses(bounds(inside)), at + " cabin reaches outside its body")
	for finish in sheet.finishes:
		if sheet.finishes[finish].has("scan"):
			check(FileAccess.file_exists(at + "scans/" + sheet.finishes[finish].scan + ".scan.bin"), at + " lacks the scan of " + finish)
	for plate in sheet.get("plates", []): check(not plate.has("picture"), at + " brings one region's number plate")
	print("%s %.3f x %.3f x %.3f m" % [at.get_base_dir().get_file(), size.size.x, size.size.y, size.size.z])
	body.free()
	inside.free()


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
