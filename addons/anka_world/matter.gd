extends RefCounted
## What things are made of: matter.json, by the one name that breaking, marks and sounds share.

const FILE := "res://addons/anka_world/matter.json"

static var _all := {}


## What is known of it, or {}. Do not change it.
static func row(name: String) -> Dictionary:
	if _all.is_empty(): _all = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _all.get(name, {}) if name != "about" else {}


static func names() -> Array:
	row("")
	return _all.keys().filter(func(name): return name != "about")


## The name itself if `known` has it, or else the nearest one it is like that is there. If there is none, the name.
static func among(name: String, known: Dictionary) -> String:
	var at := name
	while at and not known.has(at): at = row(at).get("like", "")
	return at if at else name
