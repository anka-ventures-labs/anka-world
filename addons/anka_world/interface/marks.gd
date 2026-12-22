extends Control
## Small marks over the things nearby that can be used.
##
## Each mark is {at: Vector3, label: String, key: String, near: float}.
## A far mark is a dot. It opens into a key and a name at `near` = 1.

var marks: Array = []
var text_size := 14
var ink := Color("fffaf2")
var plate := Color(0.03, 0.06, 0.075, 0.72)


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)


## Where a mark falls on the screen, or null behind the camera or off it.
static func place(camera: Camera3D, at: Vector3, frame: Vector2) -> Variant:
	if camera.is_position_behind(at): return null
	var p := camera.unproject_position(at)
	return p if Rect2(Vector2.ZERO, frame).grow(-24.0).has_point(p) else null


func show_marks(camera: Camera3D, next: Array) -> void:
	var frame := get_viewport_rect().size
	var seen := []
	# unproject_position answers in the pixels of the camera's own viewport,
	# which can be larger than the canvas on a Retina screen.
	var full := camera.get_viewport().get_visible_rect().size if camera.is_inside_tree() else frame
	for mark in next:
		var p = place(camera, mark.at, full)
		if p != null: seen.append(mark.merged({"p": p * frame / full}))
	if seen.is_empty() and marks.is_empty(): return
	marks = seen
	queue_redraw()


func _draw() -> void:
	var face := ThemeDB.fallback_font
	for mark in marks:
		var near: float = clampf(mark.near, 0.0, 1.0)
		var p: Vector2 = mark.p
		if near < 1.0:
			var fade := smoothstep(0.0, 0.25, near)
			draw_circle(p, 7.0, Color(plate, plate.a * fade), true, -1.0, true)
			draw_circle(p, 3.0, Color(ink, 0.9 * fade), true, -1.0, true)
			continue
		var tall := text_size * 1.7
		var name_wide := face.get_string_size(mark.label, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
		var wide := tall + 9.0 + name_wide + 12.0
		var box := StyleBoxFlat.new()
		box.bg_color = plate
		box.set_corner_radius_all(int(tall * 0.5))
		var at := p - Vector2(tall * 0.5, tall * 0.5)
		draw_style_box(box, Rect2(at, Vector2(wide, tall)))
		draw_circle(p, tall * 0.5 - 3.0, Color(ink, 0.92), true, -1.0, true)
		var key_wide := face.get_string_size(mark.key, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
		var drop := (face.get_ascent(text_size) - face.get_descent(text_size)) * 0.5
		draw_string(face, p + Vector2(-key_wide * 0.5, drop), mark.key, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, Color(plate, 1.0))
		draw_string(face, p + Vector2(tall * 0.5 + 7.0, drop), mark.label, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, ink)
