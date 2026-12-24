extends RefCounted
## A square drawn once on the graphics card by a canvas shader, read back
## and given mipmaps. sand_relief.gd bakes its two squares of relief this
## way and strand.gd the pictures its flat layers are cut from. Nothing is
## kept on disk and nothing is drawn again.
## No dependency on a game, its data or its origin.

## Starts the draw. The view is a child of `parent` until read() frees it.
## half_float keeps values outside 0 to 1 and sixteen bits a channel, for
## squares that hold numbers. Otherwise the square is an ordinary picture.
## Alpha is kept either way.
static func stage(parent: Node, shader: Shader, size: int, params: Dictionary, half_float: bool) -> SubViewport:
	var view := SubViewport.new()
	view.size = Vector2i(size, size)
	view.disable_3d = true
	view.use_hdr_2d = half_float
	# Alpha is data here, so the target keeps it.
	view.transparent_bg = true
	view.gui_disable_input = true
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	var material := ShaderMaterial.new()
	material.shader = shader
	for key in params:
		material.set_shader_parameter(key, params[key])
	var sheet := ColorRect.new()
	sheet.size = Vector2(size, size)
	sheet.material = material
	view.add_child(sheet)
	parent.add_child(view)
	return view


## The square as a texture with mipmaps, or null when the graphics card has
## not drawn it yet (no drawable this frame), in which case the draw is
## asked for again. Blocks on the graphics card. Does not free the view.
## `format`: of Image, to keep it smaller than it was drawn.
static func read(view: SubViewport, format := -1) -> ImageTexture:
	var image := view.get_texture().get_image()
	if image == null or image.is_empty():
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		return null
	if format >= 0: image.convert(format)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
