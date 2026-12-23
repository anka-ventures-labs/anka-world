extends MultiMeshInstance3D
## Number plates for a whole street in one draw. What a plate looks like and says comes from the place.
##
##   var plates := Plates.new()
##   add_child(plates)
##   plates.setup()                                      # or setup(font) with the place's own
##   var says := Plates.invent({"places": ["29", "30"], "series": "ABCDEFGHK", "digits": 5}, random)       # "30K12345"
##   plates.show_plates([{"at": rear, "size": Vector2(0.33, 0.165), "says": says, "ground": Color.WHITE, "rows": 2}])
##
## `at` is the middle of the plate, its face towards +Z. One row and two rows break after the third sign, or after the fourth if nine
## are given, as on a motorbike. Numbers are invented: never copy one from a photograph.

const SIGNS := "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
const LOOK := preload("plate.gdshader")
const BOX := Vector2i(80, 128)


func setup(font: Font = null) -> void:
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.use_custom_data = true
	var quad := QuadMesh.new()
	multimesh.mesh = quad
	var look := ShaderMaterial.new()
	look.shader = LOOK
	look.set_shader_parameter("letters", ImageTexture.create_from_image(alphabet(font if font else ThemeDB.fallback_font)))
	material_override = look
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)


## Every sign in a box of its own, eight to a row, drawn on the processor so that it needs no screen.
static func alphabet(font: Font) -> Image:
	var page := Image.create(BOX.x * 8, BOX.y * 5, false, Image.FORMAT_L8)
	var server := TextServerManager.get_primary_interface()
	var face: RID = font.get_rids()[0]
	var size := Vector2i(150, 0)
	for i in SIGNS.length():
		var glyph := server.font_get_glyph_index(face, size.x, SIGNS.unicode_at(i), 0)
		server.font_render_glyph(face, size, glyph)
		var from := server.font_get_glyph_uv_rect(face, size, glyph)
		var sheet := server.font_get_texture_image(face, size, server.font_get_glyph_texture_idx(face, size, glyph))
		if sheet == null or sheet.is_empty() or from.size.x < 2: continue
		var one := sheet.get_region(Rect2i(from))
		var mask := Image.create(one.get_width(), one.get_height(), false, Image.FORMAT_L8)
		for y in one.get_height():
			for x in one.get_width():
				var c := one.get_pixel(x, y)
				mask.set_pixel(x, y, Color(c.a, c.a, c.a) if one.get_format() != Image.FORMAT_L8 else c)
		# Plates have signs of one height and one width, only 1 and I are narrow.
		var wide := BOX.x - 12 if from.size.x > from.size.y * 0.42 else 34
		mask.resize(wide, BOX.y - 8, Image.INTERPOLATE_LANCZOS)
		page.blit_rect(mask, Rect2i(0, 0, wide, BOX.y - 8), Vector2i(i % 8 * BOX.x + (BOX.x - wide) / 2, i / 8 * BOX.y + 4))
	page.generate_mipmaps()
	return page


## A number that nobody has: `places` codes, a letter of `series`, for a motorbike a digit as well, and `digits` more.
static func invent(rule: Dictionary, random: RandomNumberGenerator) -> String:
	var says: String = rule.places[random.randi() % rule.places.size()] + rule.series[random.randi() % rule.series.length()]
	if rule.get("second", false): says += str(random.randi_range(1, 9))
	for i in int(rule.digits): says += str(random.randi() % 10)
	return says


static func encode(says: String) -> Array:
	var c := []
	for i in 9: c.append(SIGNS.find(says[i]) + 1 if i < says.length() else 0)
	return c


func show_plates(rows: Array) -> void:
	if multimesh.instance_count < rows.size(): multimesh.instance_count = rows.size() + 16
	multimesh.visible_instance_count = rows.size()
	for i in rows.size():
		var one: Dictionary = rows[i]
		var c := encode(one.says)
		multimesh.set_instance_transform(i, one.at.scaled_local(Vector3(one.size.x, one.size.y, 1.0)))
		multimesh.set_instance_custom_data(i, Color(c[0] * 40 + c[1], c[2] * 40 + c[3], c[4] * 40 + c[5], c[6] * 40 + c[7]))
		var ground: Color = one.ground.srgb_to_linear()
		ground.a = (c[8] + 40 * (0 if one.get("rows", 1) == 1 else 2 if one.says.length() > 8 else 1)) / 255.0
		multimesh.set_instance_color(i, ground)
