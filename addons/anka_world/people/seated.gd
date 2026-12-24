extends MeshInstance3D
## Somebody seen from the street and never spoken to: a driver behind glass, a rider. One still mesh in the pose that tools/people/seat.py
## gave it, one picture, one draw. Only the head turns.
##
##   var driver := Seated.new()
##   car.add_child(driver)
##   driver.open("res://assets/people/m08")
##   driver.position = eyes            # the origin is between the eyes, -Z is ahead
##   driver.look(0.4)                  # radians to the left
##
## Somebody who walks, or is seen from close by, needs person.gd.

const Painted := preload("seated.gdshader")
const Bodywork := preload("../vehicles/bodywork.gd")

# Folder -> mesh, look and seat. One of each, however many drive.
static var _seen := {}
var _turned := 0.0


## Reads somebody beforehand, so that the first car with them in it does not wait for that: 20 ms.
static func know(folder: String) -> void:
	if _seen.has(folder): return
	var from := Bodywork.read(folder.path_join("person.glb.bin"))
	var image := Image.new()
	image.load_webp_from_buffer(FileAccess.get_file_as_bytes(folder.path_join("person.webp.bin")))
	image.generate_mipmaps()
	var skin := ShaderMaterial.new()
	skin.shader = Painted
	skin.set_shader_parameter("map", ImageTexture.create_from_image(image))
	# Body, head and hair stand side by side in squares, over a strip of 16 for the seat and the wheel.
	if image.get_width() > (image.get_height() - 16) * 2: skin.set_shader_parameter("hair", 2.0 / 3.0)
	skin.set_shader_parameter("neck", Vector3(0, -0.17, 0.09))
	var chair := from.find_child("chair*", true, false)
	_seen[folder] = [from.find_child("person*", true, false).mesh, skin, chair.mesh if chair else null]
	from.free()


func open(folder: String) -> void:
	know(folder)
	mesh = _seen[folder][0]
	material_override = _seen[folder][1]


## The seat alone, for the place beside them. Null if the person came without one.
static func chair(folder: String) -> MeshInstance3D:
	if not _seen.has(folder) or not _seen[folder][2]: return null
	var out := MeshInstance3D.new()
	out.mesh = _seen[folder][2]
	out.material_override = _seen[folder][1]
	return out


## The head, radians to the left.
func look(turn: float) -> void:
	if is_equal_approx(turn, _turned): return
	_turned = turn
	set_instance_shader_parameter("turn", turn)
