extends RefCounted
## The material of open ground: ground.gdshader with the scans of environment/scanned.gd and the photograph of tools/landscape/colour.py.
##
##   land.material = Ground.surface(scans, load("res://data/ground.webp"), Rect2(-1100, -2400, 3500, 4800), {"plants": "grass_ground", "soil": "dry_ground_rocks", "rock": "rock_face_03", "cliff": "aerial_rocks_02"})

const Look := preload("ground.gdshader")


static func surface(scans: RefCounted, photo: Texture2D, frame: Rect2, names: Dictionary) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = Look
	mat.set_shader_parameter("photo", photo)
	mat.set_shader_parameter("photo_frame", Vector4(frame.position.x, frame.position.y, 1.0 / frame.size.x, 1.0 / frame.size.y))
	var sizes := Vector4.ZERO
	var part := 0
	for kind in ["plants", "soil", "rock", "cliff"]:
		var scan: StandardMaterial3D = scans.surface(names[kind])
		mat.set_shader_parameter(kind, scan.albedo_texture)
		mat.set_shader_parameter(kind + "_relief", scan.normal_texture)
		mat.set_shader_parameter(kind + "_mean", mean(scan.albedo_texture))
		sizes[part] = scans.rows[names[kind]].metres[0]
		part += 1
	mat.set_shader_parameter("sizes", sizes)
	return mat


## The mean colour of a picture, linear.
static func mean(picture: Texture2D) -> Vector3:
	var image := picture.get_image()
	if image.is_compressed(): image.decompress()
	image.clear_mipmaps()
	image.convert(Image.FORMAT_RGB8)
	image.srgb_to_linear()
	image.resize(1, 1, Image.INTERPOLATE_TRILINEAR)
	var c := image.get_pixel(0, 0)
	return Vector3(c.r, c.g, c.b).max(Vector3.ONE * 0.003)
