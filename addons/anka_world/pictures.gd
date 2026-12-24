extends RefCounted
## Pictures in a form that graphics cards read by themselves, at a quarter of the memory. A scan of 1024 pixels takes 5.3 MB on the card as it is decoded, and 1.3 packed.
##
##   var leaf := Pictures.one([path], func(): return Grove.read(path))           # an ImageTexture
##   var scans := Pictures.layers(paths, func(): return paths.map(read))          # a Texture2DArray
##
## Packing takes seconds for each picture and only an editor build can do it, so it is done once, beforehand: tools/play/pack.gd runs the game without a screen and
## writes what the game asks for into data/pictures. Whoever has not packed gets the picture as `make` reads it, and nothing else changes. The files are named by
## what they were made from: a new scan is never shown by an old file. They are built, so keep them out of version control, and in the export.
##
## Not for maps and fields, whose numbers must stay as they are.

## Where they lie. Set it before anything is read, if at all.
static var folder := "res://data/pictures"
## Raise it when what lies in a file changes.
const VERSION := 1

## Set by tools/play/pack.gd: pack whatever is asked for and not there yet.
static var packing := false
static var _asked := {}
static var _told := false
# What somebody holds now, by its name: whoever asks for the same gets the same, and it goes with the last of them.
static var _held := {}
static var _lock := Mutex.new()


## `sources` are the files that it is made of, `make` returns the Image with its mipmaps. `how` tells apart two pictures out of the same files.
static func one(sources: Array, make: Callable, how := "") -> ImageTexture:
	var name := _name(sources, how)
	var kept = _kept(name)
	if kept: return kept
	var packed := _read(sources, how)
	if packed.is_empty():
		var image: Image = make.call()
		if image == null: return null
		packed = _pack([image], sources, how)
	return _hold(name, ImageTexture.create_from_image(packed[0]))


## The same for pictures of one size in one array. `make` returns an Array of them, or null if one is missing.
static func layers(sources: Array, make: Callable, how := "") -> Texture2DArray:
	var name := _name(sources, how + " layers")
	var kept = _kept(name)
	if kept: return kept
	var packed := _read(sources, how + " layers")
	if packed.is_empty():
		var images = make.call()
		if images == null or images.is_empty(): return null
		packed = _pack(images, sources, how + " layers")
	var out := Texture2DArray.new()
	var typed: Array[Image] = []
	typed.assign(packed)
	return _hold(name, out) if out.create_from_images(typed) == OK else null


static func _kept(name: String) -> Texture:
	if packing: return null
	# Vehicles and stretches of a road are read on other threads.
	_lock.lock()
	var out = _held[name].get_ref() if _held.has(name) else null
	_lock.unlock()
	return out


static func _hold(name: String, what: Texture) -> Texture:
	_lock.lock()
	for other in _held.keys():
		if _held[other].get_ref() == null: _held.erase(other)
	_held[name] = weakref(what)
	_lock.unlock()
	return what


static func _name(sources: Array, how: String) -> String:
	var said := "%d %s" % [VERSION, how]
	for path in sources: said += " " + FileAccess.get_md5(path)
	return folder.path_join(said.md5_text() + ".bin")


static func _read(sources: Array, how: String) -> Array:
	if not packing and not DirAccess.dir_exists_absolute(folder):
		if not _told and DisplayServer.get_name() != "headless" and OS.has_feature("editor"): print("The pictures of this place are not packed, so the graphics card holds four times as much of them. Once: godot --headless --path game --script .../tools/play/pack.gd")
		_told = true
		return []
	var path := _name(sources, how)
	_asked[path.get_file()] = sources
	if not OS.has_feature("bptc") or not FileAccess.file_exists(path): return []
	var file := FileAccess.open(path, FileAccess.READ)
	var about = JSON.parse_string(file.get_line())
	if not about is Dictionary: return []
	var out := []
	for i in int(about.many):
		var bytes := file.get_buffer(int(about.packed[i])).decompress(int(about.bytes), FileAccess.COMPRESSION_ZSTD)
		if bytes.size() != int(about.bytes): return []
		out.append(Image.create_from_data(int(about.wide), int(about.high), about.mipmaps, int(about.format), bytes))
	return out


static func _pack(images: Array, sources: Array, how: String) -> Array:
	if not packing: return images
	var out := []
	for image: Image in images:
		var small: Image = image.duplicate()
		if small.is_compressed() or small.compress(Image.COMPRESS_BPTC, Image.COMPRESS_SOURCE_GENERIC) != OK: return images
		out.append(small)
	var about := {"many": out.size(), "wide": out[0].get_width(), "high": out[0].get_height(), "mipmaps": out[0].has_mipmaps(), "format": out[0].get_format(), "bytes": out[0].get_data().size(), "packed": []}
	if out.any(func(i): return i.get_data().size() != about.bytes): return images
	var parts := out.map(func(i): return i.get_data().compress(FileAccess.COMPRESSION_ZSTD))
	about.packed = parts.map(func(p): return p.size())
	DirAccess.make_dir_recursive_absolute(folder)
	var file := FileAccess.open(_name(sources, how), FileAccess.WRITE)
	if file == null: return images
	file.store_line(JSON.stringify(about))
	for part in parts: file.store_buffer(part)
	return out


## Takes away files that nobody has asked for since the game began, and writes down what the others were made from, for tools/play/packed.py. Returns how many stay.
static func tidy() -> int:
	var stay := 0
	for name in DirAccess.get_files_at(folder) if DirAccess.dir_exists_absolute(folder) else PackedStringArray():
		if _asked.has(name): stay += 1
		elif name.ends_with(".bin"): DirAccess.remove_absolute(folder.path_join(name))
	var from := {}
	for name in _asked:
		for path in _asked[name]: from[path] = FileAccess.get_md5(path)
	if stay: FileAccess.open(folder.path_join("packed.json"), FileAccess.WRITE).store_string(JSON.stringify({"about": "Written by tools/play/pack.gd: what the pictures here were made from", "from": from}, " "))
	return stay
