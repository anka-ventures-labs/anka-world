extends RefCounted
## Saved games that survive a crash, a full disk and the next version of the game.
##
##   var keep := Keep.new("user://my-place", 2, func(from, data): if from < 2: data.coins = 0; return data)
##   var data := keep.read("auto")              # {} if there is none
##   keep.write("auto", {"car": car.transform, "hour": clock.hour})
##   func _process(dt): keep.tick(dt, snapshot) # every `every` seconds into "auto"
##   func _notification(what): if what == NOTIFICATION_WM_CLOSE_REQUEST: keep.write("auto", snapshot())
##
## A file is written beside the old one, read back, and only then takes its name. The one before stays as .old and is read if the newest is damaged. A save from a
## newer version of the game is never read and never written over.

const MARK := "ATUMKEEP"

var every := 12.0
## Why the last read or write did not do what was asked, for the player to read. Empty if all is well.
var trouble := ""
var _path: String
var _version: int
var _upgrade: Callable
var _newer := {}
var _since := 0.0


func _init(path: String, version := 1, upgrade := Callable()) -> void:
	_path = path
	_version = version
	_upgrade = upgrade


func file(slot: String) -> String: return "%s.%s" % [_path, slot]


func write(slot: String, data: Dictionary) -> bool:
	trouble = ""
	var path := file(slot)
	if _newer.has(slot) or _look(path).get("version", 0) > _version:
		_newer[slot] = true
		trouble = "This save belongs to a newer version of the game"
		return false
	var body := var_to_bytes(data)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var out := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if out:
		out.store_buffer(MARK.to_ascii_buffer())
		out.store_32(_version)
		out.store_buffer(_sum(body))
		out.store_buffer(body)
		out.flush()
		var fine := out.get_error() == OK
		out.close()
		if fine and _look(path + ".tmp").get("data") != null:
			# A damaged one is no reserve.
			if _look(path).get("data") != null: DirAccess.rename_absolute(path, path + ".old")
			if DirAccess.rename_absolute(path + ".tmp", path) == OK: return true
	trouble = "Could not save"
	return false


func read(slot: String) -> Dictionary:
	trouble = ""
	var path := file(slot)
	for name in [path, path + ".old"]:
		var found := _look(name)
		if found.get("version", 0) > _version:
			_newer[slot] = true
			trouble = "This save belongs to a newer version of the game"
			return {}
		if found.get("data") == null:
			if FileAccess.file_exists(name) and name == path:
				trouble = "The last save was damaged"
				# Somebody may still get something out of it.
				DirAccess.copy_absolute(name, path + ".damaged")
			continue
		var data: Dictionary = found.data
		if found.version < _version and _upgrade.is_valid(): data = _upgrade.call(found.version, data)
		return data
	return {}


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


# { version, data }, where data is null if the file is no whole save.
func _look(path: String) -> Dictionary:
	var from := FileAccess.open(path, FileAccess.READ)
	if not from or from.get_length() < MARK.length() + 36 or from.get_buffer(MARK.length()).get_string_from_ascii() != MARK: return {}
	var out := {"version": from.get_32(), "data": null}
	var sum := from.get_buffer(32)
	var body := from.get_buffer(from.get_length() - from.get_position())
	if sum != _sum(body): return out
	# Never objects: a save is somebody else's file.
	var data = bytes_to_var(body)
	if data is Dictionary: out.data = data
	return out
