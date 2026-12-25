extends SceneTree
# The bent swell of tests/swell.py as water/sea.gd reads it: godot --headless --path . --script tests/anka_swell.gd -- FOLDER
const Sea := preload("res://addons/anka_world/water/sea.gd")

var bad := []


func expect(yes: bool, what: String) -> void: if not yes: bad.append(what)


func _initialize() -> void:
	var folder := OS.get_cmdline_user_args()[0].path_join("swell_place")
	var got := Sea.bent(folder)
	expect(not got.is_empty(), "nothing was read")
	if got:
		expect(got.frame.is_equal_approx(Rect2(-44, 56, 808, 608)), "it lies at %s" % got.frame)
		expect(got.way.is_equal_approx(Vector2(1, 0.5).normalized()) and got.length == 110.0, "it is another swell")
		var image: Image = got.late.get_image()
		var row := image.get_height() / 2
		expect(image.get_pixel(60, row).r > image.get_pixel(40, row).r and image.get_pixel(40, row).r > image.get_pixel(20, row).r, "it comes no later at the beach")
	# What is not there or cut short bends nothing, and says no error.
	expect(Sea.bent(folder.path_join("nowhere")).is_empty(), "a swell out of nothing")
	var other := folder.path_join("short")
	DirAccess.make_dir_recursive_absolute(other)
	# With the picture beside it, so that nothing is refused only for want of that.
	expect(DirAccess.copy_absolute(folder.path_join("swell.bin"), other.path_join("swell.bin")) == OK and DirAccess.copy_absolute(folder.path_join("swell.json"), other.path_join("swell.json")) == OK and not Sea.bent(other).is_empty(), "the copy is not read")
	var row: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("swell.json")))
	row.rows += 1
	var file := FileAccess.open(other.path_join("swell.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(row))
	file.close()
	expect(Sea.bent(other).is_empty(), "a swell with a row too few")
	for wrong in [{"version": 1}, {"way": [1]}, {"way": ["a", "b"]}, {"cell": 0}, {"bytes": "many"}, {"columns": 0, "bytes": 0}, {"columns": 101.5}, {"rows": 76.25}, {"bytes": 30704.5}]:
		var broken: Dictionary = wrong if wrong.has("version") else row.merged(wrong, true).merged({"rows": 76})
		file = FileAccess.open(other.path_join("swell.json"), FileAccess.WRITE)
		file.store_string(JSON.stringify(broken))
		file.close()
		expect(Sea.bent(other).is_empty(), "a swell out of %s" % wrong)
	if got: expect(Sea.fits(got, Vector2(2, 1), 110.0) and not Sea.fits(got, Vector2(1, 1), 110.0) and not Sea.fits(got, Vector2(2, 1), 90.0) and not Sea.fits({}, Vector2(2, 1), 110.0), "another swell bends as this one")
	# Without one the waves run straight.
	var sea := Sea.new()
	expect(sea.water.get_shader_parameter("bends") == null, "a sea bends by itself")
	if got: sea.bend(got.late, got.frame)
	expect(sea.water.get_shader_parameter("bends") == 1.0, "a sea does not bend")
	sea.free()
	print("ANKA SWELL OK" if bad.is_empty() else "FAIL: " + ", ".join(bad))
	quit(0 if bad.is_empty() else 1)
