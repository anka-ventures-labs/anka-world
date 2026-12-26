extends RefCounted
## What lies in a car's folder. One whose sheet says `"base": "vinfast_vf5"` builds on the folder of that name beside it and brings only what differs:
##   sheet.json          the keys that are another here. In `finishes`, `parts` and `lights` entry by entry, everything else as a whole
##   extra.glb.bin       parts that it has more, named as in body.glb.bin. One that the base has too takes its place
##   mid.glb.bin, far.glb.bin   light copies of its own, each of the whole vehicle. Without them the base's are taken
## `without` in the sheet names nodes of the base that are left out: ["wheel-*_rim", "body_name"].
## The base's meshes are read and kept once for both. car.gd, distant.gd and fleet.gd ask here, so nobody else needs to know.

const EXTRA := {"body.glb.bin": "extra.glb.bin"}
const BY_ENTRY := ["finishes", "parts", "lights"]


static func _own(folder: String) -> Dictionary:
	var read = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	assert(read is Dictionary, folder)
	return read


## The folder that this one builds on, or nothing.
static func base(folder: String, own := {}) -> String:
	if own.is_empty(): own = _own(folder)
	return folder.trim_suffix("/").get_base_dir().path_join(own.base) if own.has("base") else ""


## Nothing if it can be used, or what is wrong with it.
static func wrong(folder: String) -> String:
	var under := base(folder)
	if under == "": return ""
	if not FileAccess.file_exists(under.path_join("sheet.json")): return "%s builds on %s, which is not there. Add that folder as well" % [folder, under]
	return "%s builds on %s, which builds on another one itself" % [folder, under] if _own(under).has("base") else ""


## The whole sheet, a new copy each time.
static func sheet(folder: String) -> Dictionary:
	var own := _own(folder)
	var under := base(folder, own)
	if under == "": return own
	var bad := wrong(folder)
	if bad != "": push_error(bad)
	assert(bad == "", bad)
	var out := _own(under)
	for key in own:
		if key in BY_ENTRY and out.has(key): out[key].merge(own[key], true)
		else: out[key] = own[key]
	return out


## Its own file or folder of that name, or else the base's.
static func file(folder: String, name: String) -> String:
	var own := folder.path_join(name)
	if FileAccess.file_exists(own) or DirAccess.dir_exists_absolute(own): return own
	var under := base(folder)
	return own if under == "" else under.path_join(name)


## The files that make up a body or a light copy: its own, or else the base's and what this folder adds to it.
static func files(folder: String, name: String) -> PackedStringArray:
	var under := base(folder)
	if under == "" or FileAccess.file_exists(folder.path_join(name)): return [folder.path_join(name)]
	var out := PackedStringArray([under.path_join(name)])
	if EXTRA.has(name) and FileAccess.file_exists(folder.path_join(EXTRA[name])): out.append(folder.path_join(EXTRA[name]))
	return out


## Leaves out of `root` what the sheet does without, and moves the parts of `more` in, if any. `more` is gone after that.
static func fit(root: Node, of: Dictionary, more: Node) -> void:
	var there := {}
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		if of.get("without", []).any(func(name): return String(node.name).match(name)): node.free()
		else: there[String(node.name)] = node
	if not more: return
	for node: Node in more.find_children("*", "MeshInstance3D", true, false):
		var name := String(node.name)
		if there.has(name): there[name].free()
		node.owner = null
		node.get_parent().remove_child(node)
		root.add_child(node)
		node.name = name
	more.free()
