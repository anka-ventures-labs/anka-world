extends RefCounted
## What every key does, said once. The game asks it what was pressed, and the hints and the full list are drawn from the same rows, so they
## cannot be wrong.
##
##   var keys := Keys.new([
##       {"id": "walk", "keys": [KEY_W, KEY_A, KEY_S, KEY_D], "says": "Walk", "in": ["foot"], "hint": true},
##       {"id": "enter", "keys": [KEY_F], "says": "Get in", "in": ["foot"], "hint": true},
##       {"id": "photo", "keys": [KEY_7], "says": "Take a photo", "group": "Picture"}])
##   func _unhandled_key_input(event):
##       match keys.pressed(event, "foot"):
##           "enter": get_in()
##   walker.step(dt, keys.way("walk", "foot"), ...)
##   legend.show_rows(keys.hint("foot"))
##
## `in` names the states in which it works, all of them if left out. `group` is its heading in the full list, the first state if left out. `shift` true for a
## key that needs Shift, false for one that must not have it. `shows` replaces what the cap says. Keys are places on the keyboard: a French one shows ZQSD.

var rows: Array = []


func _init(all: Array) -> void:
	for said in all:
		var row: Dictionary = said.duplicate()
		assert(row.has_all(["id", "keys", "says"]), "A key needs id, keys and says: %s" % [said])
		row.merge({"in": [], "hint": false, "group": row.get("in", [""])[0].capitalize() if row.get("in") else "Always"})
		rows.append(row)
	for line in clashes(): push_error(line)


## Two things on one key at one time.
func clashes() -> PackedStringArray:
	var out := PackedStringArray()
	for i in rows.size():
		for k in i:
			var a: Dictionary = rows[k]
			var b: Dictionary = rows[i]
			if a.id == b.id: out.append("Two rows are called %s" % a.id)
			var together: bool = a["in"].is_empty() or b["in"].is_empty() or a["in"].any(func(s): return b["in"].has(s))
			var apart: bool = a.has("shift") and b.has("shift") and a.shift != b.shift
			if not together or apart: continue
			for key in a["keys"]:
				if b["keys"].has(key): out.append("%s and %s are both on %s" % [a.id, b.id, OS.get_keycode_string(key)])
	return out


func _row(id: String) -> Dictionary:
	for row in rows:
		if row.id == id: return row
	push_error("No key called " + id)
	return {}


func _works(row: Dictionary, state: String) -> bool:
	return row["in"].is_empty() or row["in"].has(state)


## The id of what a key press asks for, or "". Held keys do not repeat.
func pressed(event: InputEvent, state: String) -> String:
	if not event is InputEventKey or not event.pressed or event.echo or event.meta_pressed or event.ctrl_pressed or event.alt_pressed: return ""
	var code: int = event.physical_keycode if event.physical_keycode else event.keycode
	for row in rows:
		if row["keys"].has(code) and _works(row, state) and row.get("shift", event.shift_pressed) == event.shift_pressed: return row.id
	return ""


static func _shifted(row: Dictionary) -> bool:
	return not row.has("shift") or row.shift == Input.is_physical_key_pressed(KEY_SHIFT)


func held(id: String, state: String) -> bool:
	var row := _row(id)
	return not row.is_empty() and _works(row, state) and _shifted(row) and row["keys"].any(Input.is_physical_key_pressed)


## For four keys, given as forward, left, back, right: x to the right and y forward, from -1 to 1.
func way(id: String, state: String) -> Vector2:
	var row := _row(id)
	if row.is_empty() or not _works(row, state) or not _shifted(row): return Vector2.ZERO
	var on: Array = row["keys"].map(func(k): return int(Input.is_physical_key_pressed(k)))
	return Vector2(on[3] - on[1], on[0] - on[2])


## What the cap says on this keyboard.
func cap(id: String) -> String:
	var row := _row(id)
	if row.is_empty(): return ""
	if row.has("shows"): return row.shows
	var names: Array = row["keys"].map(_name)
	return ("Shift " if row.get("shift", false) else "") + ("" if names.size() == 4 and names.all(func(n): return n.length() == 1) else " ").join(names)


static func _name(key: int) -> String:
	var label := 0
	if DisplayServer.get_name() != "headless": label = DisplayServer.keyboard_get_label_from_physical(key)
	return OS.get_keycode_string(label if label else key).replace("Escape", "Esc").replace("Slash", "/").replace("Comma", ",").replace("Period", ".")


## The few that matter now, for legend.gd. `also` puts a row in front, such as what can be used here: [["E", "Order"]].
func hint(state: String, also := []) -> Array:
	var few := rows.filter(func(r): return r.hint and _works(r, state)).map(func(r): return [cap(r.id), r.says])
	return ([[also]] if also else []) + ([few] if few else [])


## All of them under their headings, side by side, for a legend with `columns`. `words` may replace what a row says, by id, such as "Lamps · On".
func guide(words := {}) -> Array:
	var groups := {}
	for row in rows:
		if not groups.has(row.group): groups[row.group] = [["", String(row.group).to_upper(), 1.0]]
		groups[row.group].append([cap(row.id), words.get(row.id, row.says)])
	var out := []
	var most: int = groups.values().map(func(g): return g.size()).max()
	for i in most: out.append(groups.values().map(func(g): return g[i] if i < g.size() else ["", ""]))
	return out
