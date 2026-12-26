extends MeshInstance3D
## Somebody who stands about and moves as a real person did, for the middle distance: visitors at a lookout, a queue, two who talk. One mesh, one picture, one
## draw. The motions are recorded ones that tools/people/stand.py put into a small picture, and the graphics card bends the mesh by it.
##
##   var visitor := Standing.new()
##   add_child(visitor)
##   visitor.open("res://assets/people/lookout/f17")
##   visitor.position = on_the_ground                     # the origin is between the feet, -Z is ahead
##   visitor.habits = {"stand": 3, "look": 2, "picture": 1}     # how often each, all motions alike if left out
##   visitor.step(delta)                                  # every drawn frame
##
## All motions begin and end in one stance, so any follows any. The same `number` always does the same. Nobody speaks or blinks: for that there is person.gd. Who also walks is in walking.gd.

const Painted := preload("standing.gdshader")
const Bodywork := preload("../dressing/bodywork.gd")

# Folder -> mesh, look and sheet. One of each, however many stand there.
static var _seen := {}
var sheet := {}
## Motion -> how often it comes, against the others. What is not named never comes.
var habits := {}
## What it does now, and for how long already.
var doing := ""
var since := 0.0
var _dice := RandomNumberGenerator.new()


## False, with a word in the log, if something of it is missing.
func open(folder: String, number := 1) -> bool:
	if not _seen.has(folder):
		var read := _read(folder)
		if read.is_empty(): return false
		_seen[folder] = read
	mesh = _seen[folder][0]
	material_override = _seen[folder][1]
	sheet = _seen[folder][2]
	var room: Array = sheet.room
	var low := Vector3(room[0][0], room[0][1], room[0][2])
	custom_aabb = AABB(low, Vector3(room[1][0], room[1][1], room[1][2]) - low)
	_dice.seed = hash(number)
	doing = ""
	since = 0.0
	step(0.0)
	# Not all of them begin at once.
	step(_dice.randf() * seconds(doing))
	return true


## How long a motion takes.
func seconds(motion: String) -> float:
	return (sheet.motions[motion].frames - 1) / sheet.motions[motion].rate


## Time goes on. Whoever is out of sight need not be told every frame, only how much has gone by.
func step(dt: float) -> void:
	if sheet.is_empty(): return
	since += dt
	while doing == "" or since >= seconds(doing):
		if doing != "": since -= seconds(doing)
		doing = _next()
	var row: Dictionary = sheet.motions[doing]
	set_instance_shader_parameter("row", row.first + minf(since * row.rate, row.frames - 1.001))


func _next() -> String:
	var known := {}
	for name in sheet.motions:
		var often: float = habits.get(name, 0.0) if habits else 1.0
		if often > 0.0: known[name] = often
	if known.is_empty(): return sheet.motions.keys()[0]
	var left: float = _dice.randf() * known.values().reduce(func(a, b): return a + b, 0.0)
	for name in known:
		left -= known[name]
		if left <= 0.0: return name
	return known.keys()[-1]


static func _read(folder: String) -> Array:
	for name in ["standing.json", "standing.glb.bin", "standing.webp.bin", "standing.motion.bin"]:
		if not FileAccess.file_exists(folder.path_join(name)):
			push_warning("No %s in %s" % [name, folder])
			return []
	var about: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("standing.json")))
	var frames := 0
	for kind in ["motions", "walk"]:
		for name in about.get(kind, {}): frames += int(about[kind][name].frames)
	var moved := FileAccess.get_file_as_bytes(folder.path_join("standing.motion.bin"))
	if moved.size() != about.bones.size() * 2 * frames * 8:
		push_warning("%s holds other motions than its sheet says" % folder)
		return []
	var from := Bodywork.read(folder.path_join("standing.glb.bin"))
	var image := Image.new()
	image.load_webp_from_buffer(FileAccess.get_file_as_bytes(folder.path_join("standing.webp.bin")))
	image.generate_mipmaps()
	var skin := ShaderMaterial.new()
	skin.shader = Painted
	skin.set_shader_parameter("map", ImageTexture.create_from_image(image))
	skin.set_shader_parameter("motion", ImageTexture.create_from_image(Image.create_from_data(about.bones.size() * 2, frames, false, Image.FORMAT_RGBAH, moved)))
	if about.has("hair"): skin.set_shader_parameter("hair", about.hair)
	var out := [from.find_child("person*", true, false).mesh, skin, about]
	from.free()
	return out
