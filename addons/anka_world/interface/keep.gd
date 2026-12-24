extends RefCounted
## Saved games that survive a crash, a full disk and the next version of the game.
##
##   var keep := Keep.new("user://my-place", 2, func(from, data): if from < 2: data.coins = 0; return data)
##   var data := keep.read("auto", snapshot())  # {} if there is none
##   keep.write("auto", {"car": car.transform, "hour": clock.hour})
##   func _process(dt): keep.tick(dt, snapshot) # every `every` seconds into "auto"
##   func _notification(what): if what == NOTIFICATION_WM_CLOSE_REQUEST: keep.write("auto", snapshot())
##
## A file is written beside the old one, read back, and only then takes its name. The one before stays as .old and is read if the newest is damaged. A save from a
## newer version of the game is never read and never written over.

const MARK := "ATUMKEEP"
const SHUT := "The last save cannot be opened. It is left as it is, and nothing is saved over it"
const NEWER := "This save belongs to a newer version of the game"

var every := 12.0
## Why the last read or write did not do what was asked, for the player to read. Empty if all is well.
var trouble := ""
var _path: String
var _version: int
var _upgrade: Callable
var _since := 0.0
# Slots with something in them that this game has not got to see, and why.
var _shut := {}


func _init(path: String, version := 1, upgrade := Callable()) -> void:
	_path = path
	_version = version
	_upgrade = upgrade


func file(slot: String) -> String: return "%s.%s" % [_path, slot]


func write(slot: String, data: Dictionary) -> bool:
	trouble = ""
	var path := file(slot)
	# Nothing is put in the place of what this game could not read, not even once it could: whoever plays began without it. Read it first.
	if _shut.has(slot): return _fail(_shut[slot])
	for name in [path, path + ".old"]:
		var there := _look(name)
		if there.get("locked", false): return _bar(slot, SHUT)
		if there.get("version", 0) > _version: return _bar(slot, NEWER)
	var body := var_to_bytes(data)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var out := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if not out: return _fail()
	out.store_buffer(MARK.to_ascii_buffer())
	out.store_32(_version)
	out.store_buffer(_sum(body))
	out.store_buffer(body)
	out.flush()
	var fine := out.get_error() == OK
	out.close()
	if not fine or _look(path + ".tmp").get("data") == null: return _fail()
	# A damaged one is no reserve, but somebody may still get something out of it.
	if FileAccess.file_exists(path) and DirAccess.rename_absolute(path, path + (".old" if _look(path).get("data") != null else ".damaged")) != OK: return _fail()
	return DirAccess.rename_absolute(path + ".tmp", path) == OK or _fail()


## The game cannot use what it has read, such as a place that is not there today. Nothing is saved over it until somebody reads it again.
func refuse(slot: String, why: String) -> void: _bar(slot, why)


func _bar(slot: String, why: String) -> bool:
	_shut[slot] = why
	return _fail(why)


func _fail(why := "Could not save") -> bool:
	trouble = why
	return false


## What was saved, or {}. `like` is what the game would save now: whatever the file lacks, or has as something else, is taken from there, so that a game which
## has learned to keep more still reads its old saves. What the file has besides is kept.
func read(slot: String, like := {}) -> Dictionary:
	trouble = ""
	_shut.erase(slot)
	var path := file(slot)
	for name in [path, path + ".old"]:
		var found := _look(name)
		if found.get("version", 0) > _version:
			_bar(slot, NEWER)
			return {}
		if found.get("data") == null:
			if found.get("locked", false): _bar(slot, SHUT)
			elif FileAccess.file_exists(name) and name == path:
				trouble = "The last save was damaged"
				DirAccess.copy_absolute(name, path + ".damaged")
			continue
		# Without the types that a typed one insists on.
		var data := {}.merged(found.data)
		if found.version < _version and _upgrade.is_valid(): data = _upgrade.call(found.version, data)
		if _odd(data, like):
			trouble = "Part of the last save could not be read"
			DirAccess.copy_absolute(name, path + ".damaged")
		return data
	return {}


# Completes `data`, and says whether anything in it was of the wrong kind.
static func _odd(data: Dictionary, like: Dictionary) -> bool:
	var odd := false
	for key in like:
		if not data.has(key): data[key] = like[key]
		elif like[key] is Dictionary and data[key] is Dictionary:
			data[key] = {}.merged(data[key])
			odd = _odd(data[key], like[key]) or odd
		elif not _same_kind(data[key], like[key]):
			data[key] = like[key]
			odd = true
	return odd


static func _same_kind(a, b) -> bool:
	if a is int and b is float: return true
	if typeof(a) != typeof(b): return false
	if a is float: return is_finite(a)
	return a.is_finite() if a is Vector2 or a is Vector3 or a is Transform3D or a is Basis or a is Quaternion else true


func has(slot: String) -> bool:
	return FileAccess.file_exists(file(slot)) or FileAccess.file_exists(file(slot) + ".old")


## Every frame. `make` is only called when it is time. False if a save was due and failed.
func tick(dt: float, make: Callable, slot := "auto") -> bool:
	_since += dt
	if _since < every: return true
	_since = 0.0
	return write(slot, make.call())


static func _sum(body: PackedByteArray) -> PackedByteArray:
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	if not body.is_empty(): hash.update(body)
	return hash.finish()


# { version, data }, where data is null if the file is no whole save, or { locked } if it cannot be opened.
func _look(path: String) -> Dictionary:
	var from := FileAccess.open(path, FileAccess.READ)
	if not from: return {"locked": true} if FileAccess.file_exists(path) else {}
	if from.get_length() < MARK.length() + 36 or from.get_buffer(MARK.length()).get_string_from_ascii() != MARK: return {}
	var out := {"version": from.get_32(), "data": null}
	var sum := from.get_buffer(32)
	var body := from.get_buffer(from.get_length() - from.get_position())
	if sum != _sum(body): return out
	# Never objects: a save is somebody else's file.
	var data = bytes_to_var(body)
	if data is Dictionary: out.data = data
	return out
