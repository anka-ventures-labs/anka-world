extends Node3D
## A thing that stands in its place and is used: a charging post, a fuel pump. Its folder holds body.glb.bin and sheet.json as a car's does,
## and has the same finishes, so whatever makes one look right in the sun or at night does so for the other.
##
##   var post := Fixture.new()
##   add_child(post)
##   post.open("res://assets/forecourt/charging_post", {"without": ["mark"]})
##   post.part("lead", not charging)      # a part of it that comes and goes
##   post.light(rig.night)

const Bodywork := preload("../vehicles/bodywork.gd")

var body := Bodywork.new()
var sheet: Dictionary
# Copies of one kind share their meshes.
static var _read := {}


## `with`: `pigments` {finish: colour} for a brand's own, `without` the parts that this place's do not have, `pictures` {finish: Texture2D}
## for what is printed or shown on it, `reach` metres after which it is not drawn (300).
func open(folder: String, with := {}) -> void:
	sheet = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("sheet.json")))
	for finish in with.get("pigments", {}): sheet.finishes[finish].pigment = with.pigments[finish]
	if not _read.has(folder) or _read[folder].get_ref() == null:
		var made := Bodywork.read(folder.path_join("body.glb.bin"))
		for node in made.find_children("*", "", true, false): node.owner = made
		var kept := PackedScene.new()
		kept.pack(made)
		made.free()
		set_meta("kind", kept)
		_read[folder] = weakref(kept)
	var kind: PackedScene = _read[folder].get_ref()
	set_meta("kind", kind)
	var model: Node3D = kind.instantiate()
	add_child(model)
	body.picture_folder = folder
	body.pictures = with.get("pictures", {})
	body.setup(model, sheet)
	for name in body.parts:
		if name in with.get("without", []): part(name, false)
		for node: MeshInstance3D in body.parts[name]: node.visibility_range_end = with.get("reach", 300.0)


## Show or hide a part.
func part(name: String, on: bool) -> void:
	for node in body.parts.get(name, []): node.visible = on


## Where something of it is, in the parent's frame: a point of the sheet's `points`.
func point(name: String) -> Vector3:
	return transform * spot(name)


## The same in its own frame.
func spot(name: String) -> Vector3:
	var at: Array = sheet.points[name]
	return Vector3(at[0], at[1], at[2])


## `night` from 0 to 1. Lamps come on as it gets dark, and screens are always lit and turn down.
func light(night: float) -> void:
	for finish in sheet.get("lights", {}):
		var row: Array = sheet.lights[finish]
		body.finishes[finish].set_shader_parameter("power", lerpf(row[0], row[1], night))
