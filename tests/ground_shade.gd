extends SceneTree
# The dark under a car, as ground_shade.gdshader has it, against light traced under the same car (ground_shade.py). It has to be right alone, seen from anywhere: what a screen effect adds is not counted.
# It once was not. The curve was made lighter by what light found on the screen gave in a view from the side, and from behind, where a player sits, cars floated.
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const SHADER := "res://addons/anka_world/vehicles/ground_shade.gdshader"
var failed := false


func check(good: bool, what: String) -> void:
	if good: return
	failed = true
	push_error(what)


# The shader's own functions, as a script. They use little enough of the language.
func curve() -> Object:
	var text := FileAccess.get_file_as_string(SHADER)
	var out := "extends RefCounted\n"
	for uniform in RegEx.create_from_string("uniform (vec2|float) (\\w+)").search_all(text): out += "var %s\n" % uniform.get_string(2)
	out += "func most(a, b): return a.max(Vector2(b, b)) if a is Vector2 else maxf(a, b)\nfunc dot(a, b): return a.dot(b)\nfunc length(a): return a.length()\n"
	for function in ["between", "takes", "open_sky"]:
		var body := RegEx.create_from_string("(?s)float " + function + "\\(.*?\\n\\}").search(text).get_string()
		for line in body.split("\n"):
			line = line.get_slice("//", 0).rstrip(" ;{")
			if line.strip_edges() in ["", "}"]: continue
			if line.begins_with("float"): line = "func " + RegEx.create_from_string("(float|vec2) (?=\\w+[,)])").sub(line.trim_prefix("float "), "", true) + ":"
			line = line.replace("for (int i = 0; i < 2; i++)", "for i in 2:").replace("max(", "most(").replace("vec2(", "Vector2(")
			line = RegEx.create_from_string("(\\w+ > 0\\.) \\? ([\\w.]+) : ([\\w.]+)").sub(line, "$2 if $1 else $3")
			line = RegEx.create_from_string("^(\\t+)(float|vec2) (.*)").sub(line, "$1var $3")
			line = RegEx.create_from_string(", (\\w+) = ").sub(line, "; var $1 = ", true)
			out += line + "\n"
	var script := GDScript.new()
	script.source_code = out
	if script.reload() != OK:
		print(out)
		return null
	return script.new()


func _initialize() -> void:
	var traced: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/ground_shade.json"))
	var shade := curve()
	check(shade != null, "The shader's functions are no script")
	var told := []
	for folder in traced if shade else {}:
		var numbers := Car.shaded(JSON.parse_string(FileAccess.get_file_as_string("res://assets/" + folder + "/sheet.json")))
		for key in numbers: shade.set(key, numbers[key])
		var off := 0.0
		var light := 0.0
		var many := 0
		var behind := 0.0
		for row in traced[folder]:
			var drawn: float = shade.open_sky(Vector2(row[0], row[1]))
			check(drawn >= 0.0 and drawn <= 1.0, "%s: %.2f of the light" % [folder, drawn])
			if row[2] > 0.9: continue
			many += 1
			off += drawn - row[2]
			if drawn - row[2] > 0.1: light += 1.0
			# What the camera behind a car sees of its shade: from half a metre inside its end to a metre outside.
			if row[0] < 0.7 and row[1] > numbers.middle + numbers.half_size.y - 0.4: behind = maxf(behind, drawn - row[2])
		off /= many
		light /= many
		check(off < 0.01 and off > -0.06 and light < 0.05, "%s: the road beneath is %.3f lighter than traced on average, and at %.0f %% of the spots by more than 0.1" % [folder, off, light * 100])
		check(behind < 0.12, "%s: behind it the road is %.2f lighter than traced" % [folder, behind])
		told.append("%s %+.3f, behind %+.2f" % [folder.get_file(), off, behind])
	if not failed: print("GROUND SHADE OK: ", ", ".join(told))
	quit(1 if failed else 0)
