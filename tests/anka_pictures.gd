extends SceneTree
# Pictures packed for the card: the same picture in a quarter of the bytes, never shown for another one, and nothing changes where nobody packs.
# godot --script tests/anka_pictures.gd -- WORK
const Pictures := preload("res://addons/anka_world/pictures.gd")
const Memory := preload("res://addons/anka_world/lab/memory.gd")
var failed := false


func check(ok: bool, what: String) -> void:
	if not ok:
		push_error(what)
		failed = true


func _initialize() -> void:
	var work: String = OS.get_cmdline_user_args()[0]
	Pictures.folder = work.path_join("pictures")
	for old in DirAccess.get_files_at(Pictures.folder) if DirAccess.dir_exists_absolute(Pictures.folder) else PackedStringArray(): DirAccess.remove_absolute(Pictures.folder.path_join(old))
	if DirAccess.dir_exists_absolute(Pictures.folder): DirAccess.remove_absolute(Pictures.folder)
	var source := work.path_join("scan.png")
	var draw := func(tone: Color) -> void:
		var image := Image.create(64, 64, false, Image.FORMAT_RGBA8)
		for x in 64:
			for y in 64: image.set_pixel(x, y, tone * (0.6 + 0.4 * sin(x * 0.4) * cos(y * 0.3)))
		image.save_png(source)
	var asked := [0]
	var make := func():
		asked[0] += 1
		var image := Image.load_from_file(source)
		image.generate_mipmaps()
		return image
	draw.call(Color(0.8, 0.5, 0.3, 1.0))
	var plain := Pictures.one([source], make)
	check(asked[0] == 1 and not plain.get_image().is_compressed() and not DirAccess.dir_exists_absolute(Pictures.folder), "a picture is packed though nobody asked")
	# Whoever asks for the same while it is held gets the same, and nobody keeps it after that.
	var again := Pictures.one([source], make)
	check(again == plain and asked[0] == 1, "the same picture lies on the card twice")
	var gone: WeakRef = weakref(again)
	var pixels := plain.get_image()
	again = null
	plain = null
	check(gone.get_ref() == null, "a picture that nobody holds stays")
	Pictures.packing = true
	var packed := Pictures.one([source], make)
	var both := Pictures.layers([source, source], func(): return [make.call(), make.call()])
	check(DirAccess.get_files_at(Pictures.folder).size() == 2 and packed.get_image().get_format() == Image.FORMAT_BPTC_RGBA and both.get_layers() == 2, "it was not packed")
	Pictures.packing = false
	asked[0] = 0
	packed = null
	both = null
	var read := Pictures.one([source], make)
	check(asked[0] == 0 and Pictures.layers([source, source], make).get_layers() == 2 and asked[0] == 0, "it is made again though it lies there")
	plain = ImageTexture.create_from_image(pixels)
	check(Memory.weight(read) * 4 == Memory.weight(plain), "%d bytes in place of %d" % [Memory.weight(read), Memory.weight(plain)])
	var a := pixels
	var b := read.get_image()
	check(b.has_mipmaps() and b.get_size() == a.get_size(), "it has lost its mipmaps or its size")
	b.decompress()
	b.convert(a.get_format())
	var worst := 0.0
	for x in 64:
		for y in 64:
			var off := a.get_pixel(x, y) - b.get_pixel(x, y)
			worst = maxf(worst, maxf(absf(off.r), maxf(absf(off.g), absf(off.b))))
	check(worst < 0.03, "a colour is off by %.3f" % worst)
	# Another scan under the same name is another picture.
	draw.call(Color(0.2, 0.7, 0.9, 1.0))
	check(Pictures.one([source], make).get_image().get_pixel(0, 0).b > 0.4 and asked[0] == 1, "an old file shows for a new scan")
	Pictures._asked.clear()
	Pictures.packing = true
	Pictures.one([source], make)
	check(Pictures.tidy() == 1 and Array(DirAccess.get_files_at(Pictures.folder)).filter(func(f): return f.ends_with(".bin")).size() == 1, "old files stay")
	check(JSON.parse_string(FileAccess.get_file_as_string(Pictures.folder.path_join("packed.json"))).from == {source: FileAccess.get_md5(source)}, "nobody knows what it was made from")
	if not failed: print("ANKA PICTURES OK")
	quit(int(failed))
