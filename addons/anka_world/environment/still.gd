extends RefCounted
## The sky share of a whole town at once, worked out beforehand by tools/finish, for the shaders that read field.gd. A street of houses does not
## change, so nothing is drawn for it at run time. It knows no shade of a moving sun under trees: use field.gd where that is wanted.
##
##   var still := Still.new()
##   still.open("FOLDER/sky.bin", {"size": 910, "frame": [x, z, 1 / side, 0]})
##   still.bind(material)                                    # any ShaderMaterial that includes field.gdshaderinc

var map: ImageTexture
var frame := Vector4.ZERO
## Half of the sky, and four tenths of the rest thrown back by walls: what tools/finish writes down there.
const FOOT := 0.7


func open(path: String, row: Dictionary) -> bool:
	var n := int(row.size)
	var bytes := FileAccess.get_file_as_bytes(path).decompress(n * n * 8, FileAccess.COMPRESSION_DEFLATE)
	if bytes.size() != n * n * 8:
		push_error("Unreadable " + path)
		return false
	map = ImageTexture.create_from_image(Image.create_from_data(n, n, false, Image.FORMAT_RGBAH, bytes))
	frame = Vector4(row.frame[0], row.frame[1], row.frame[2], row.frame[3])
	return true


func bind(material: ShaderMaterial) -> void:
	material.set_shader_parameter("anka_field_far", map)
	material.set_shader_parameter("anka_field_far_frame", frame)
	material.set_shader_parameter("anka_field_foot", FOOT)
