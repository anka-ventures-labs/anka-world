extends Control
## Rows of keys and what they do, drawn as one quiet panel.
##
## `show_rows([[["E", "Order cold brew"]], [["WASD", "Walk"], ["F", "Get in"]]])`
## An item is [key, label] or [key, label, strength]. An empty key draws
## plain text. Strength 1 is the thing to do now, 0.6 is a reminder.
## Rows are centred, or lined up from the left with `columns`.

var font: Font
var text_size := 15
var gap := 20.0
var leading := 11.0
var pad := Vector2(18, 12)
var ink := Color("fffaf2")
var plate := Color(0.03, 0.06, 0.075, 0.72)
var cap := Color(1, 1, 1, 0.14)
## Width of each column. Items then sit in a table instead of flowing.
var columns := PackedFloat32Array()
var rows: Array = []
## The same words without the drawing, for checks and screen readers.
var text := ""


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	# Until there is something to show. What stands beside a legend asks whether it is there.
	visible = false


## Draw again only when the words change.
func show_rows(next: Array) -> void:
	next = next.filter(func(row): return not row.is_empty())
	if next == rows: return
	rows = next.duplicate(true)
	var lines := PackedStringArray()
	for row in rows:
		var words := PackedStringArray()
		for item in row:
			words.append((item[0] + " " + item[1]).strip_edges())
		lines.append("   ".join(words))
	text = "\n".join(lines)
	visible = not rows.is_empty()
	size = measure()
	queue_redraw()


func _face() -> Font:
	return font if font else ThemeDB.fallback_font


func _wide(words: String) -> float:
	return _face().get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x


func _cap_width(key: String) -> float:
	return maxf(_line(), _wide(key) + 14.0) if key else 0.0


func _item(item: Array) -> float:
	var label := _wide(item[1])
	if not item[0]: return label
	return _cap_width(item[0]) + (9.0 + label if item[1] else 0.0)


func _line() -> float:
	return text_size * 1.6


func _row(row: Array) -> float:
	var total := gap * (row.size() - 1)
	for item in row: total += _item(item)
	return total


func measure() -> Vector2:
	if rows.is_empty(): return Vector2.ZERO
	var wide := 0.0
	for width in columns: wide += width
	if columns.is_empty():
		for row in rows: wide = maxf(wide, _row(row))
	return Vector2(wide, rows.size() * (_line() + leading) - leading) + pad * 2.0


func _draw() -> void:
	if rows.is_empty(): return
	var back := StyleBoxFlat.new()
	back.bg_color = plate
	back.set_corner_radius_all(12)
	back.anti_aliasing_size = 0.6
	draw_style_box(back, Rect2(Vector2.ZERO, size))
	var button := StyleBoxFlat.new()
	button.set_corner_radius_all(6)
	button.set_border_width_all(1)
	var face := _face()
	var tall := _line()
	var drop := (tall + face.get_ascent(text_size) - face.get_descent(text_size)) * 0.5
	var y := pad.y
	for row in rows:
		var x := pad.x if columns else (size.x - _row(row)) * 0.5
		var start := x
		for i in row.size():
			var item: Array = row[i]
			var strength: float = item[2] if item.size() > 2 else 0.8
			var shade := Color(ink, strength)
			if columns: x = start
			if item[0]:
				var wide := _cap_width(item[0])
				button.bg_color = Color(cap, cap.a * (1.0 + strength))
				button.border_color = Color(ink, 0.35 * strength)
				draw_style_box(button, Rect2(x, y, wide, tall))
				draw_string(face, Vector2(x + (wide - _wide(item[0])) * 0.5, y + drop), item[0], HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, shade)
				draw_string(face, Vector2(x + wide + 9.0, y + drop), item[1], HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, shade)
			else:
				draw_string(face, Vector2(x, y + drop), item[1], HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, shade)
			x += _item(item) + gap
			if columns and i < columns.size(): start += columns[i]
		y += tall + leading
