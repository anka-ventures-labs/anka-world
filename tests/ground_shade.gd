extends SceneTree
# The dark under a car, as lighting/foot.gdshader has it, against light traced under the same car (ground_shade.py). It has to be right alone, seen from anywhere: what a screen effect adds is not counted.
# It once was not. The curve was made lighter by what light found on the screen gave in a view from the side, and from behind, where a player sits, cars floated.
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Foot := preload("res://addons/anka_world/lighting/foot.gd")
const Distant := preload("res://addons/anka_world/vehicles/distant.gd")
const SHADER := "res://addons/anka_world/lighting/foot.gdshader"
var failed := false


func check(good: bool, what: String) -> void:
	if good: return
	failed = true
	push_error(what)


# The shader's own functions, as a script. They use little enough of the language.
func curve() -> Object:
	var text := FileAccess.get_file_as_string(SHADER)
	var out := "extends RefCounted\n"
	for one in RegEx.create_from_string("varying flat (vec2|float) (\\w+)").search_all(text): out += "var %s\n" % one.get_string(2)
	out += "func most(a, b): return a.max(Vector2(b, b)) if a is Vector2 else maxf(a, b)\nfunc dot(a, b): return a.dot(b)\nfunc length(a): return a.length()\n"
	for function in ["between", "takes", "round_takes", "open_sky"]:
		var body := RegEx.create_from_string("(?s)float " + function + "\\(.*?\\n\\}").search(text).get_string()
		for line in body.split("\n"):
			line = line.get_slice("//", 0).rstrip(" ;{")
			if line.strip_edges() in ["", "}"]: continue
			if line.begins_with("float"): line = "func " + RegEx.create_from_string("(float|vec2) (?=\\w+[,)])").sub(line.trim_prefix("float "), "", true) + ":"
			line = line.replace("for (int i = 0; i < 2; i++)", "for i in 2:").replace("max(", "most(").replace("vec2(", "Vector2(")
			line = RegEx.create_from_string("(\\w+ > 0\\.) \\? ([\\w.]+) : ([\\w.]+)").sub(line, "$2 if $1 else $3")
			line = RegEx.create_from_string("^(\\t+)if \\((.*?)\\) return").sub(line, "$1if $2: return")
			line = RegEx.create_from_string("^(\\t+)(float|vec2) (.*)").sub(line, "$1var $3")
			line = RegEx.create_from_string(", (\\w+) = ").sub(line, "; var $1 = ", true)
			out += line + "\n"
	var script := GDScript.new()
	script.source_code = out
	if script.reload() != OK:
		print(out)
		return null
	return script.new()


# Radius, height, and light lost so many metres off the surface, traced with 400 000 rays under an even sky.
const TRACED := [[0.09, 9.0, {0.01: 0.357, 0.05: 0.223, 0.1: 0.158, 0.2: 0.101}], [0.05, 3.6, {0.01: 0.315, 0.05: 0.167, 0.1: 0.109}], [0.24, 7.0, {0.01: 0.410, 0.1: 0.250, 0.2: 0.184, 0.4: 0.123}], [0.09, 0.9, {0.05: 0.222, 0.1: 0.155, 0.2: 0.096}]]


func posts(shade: Object) -> void:
	for row in TRACED:
		var numbers: Dictionary = Foot.SAYS.merged(Foot.upright(row[0], row[1]), true)
		for key in numbers: shade.set(key, numbers[key])
		for off in row[2]: check(absf(1.0 - shade.open_sky(Vector2(0.6, 0.8) * (row[0] + off)) - row[2][off]) < 0.006, "A post of %s at %s: %.3f" % [row[0], off, 1.0 - shade.open_sky(Vector2(0.6, 0.8) * (row[0] + off))])
		check(shade.open_sky(Vector2(row[0] + numbers.rim, 0)) > 0.9999, "Its shade ends at the side of its box")


# The same for what stands there square: a booth 1.6 m wide, 2.56 m high, off the middle of a side, and at a corner.
func blocks(shade: Object) -> void:
	var numbers: Dictionary = Foot.SAYS.merged(Foot.block(Vector3(1.6, 2.56, 1.6)), true)
	for key in numbers: shade.set(key, numbers[key])
	for row in [[Vector2(0.82, 0), 0.492], [Vector2(0.9, 0), 0.457], [Vector2(0, -1.0), 0.415], [Vector2(1.2, 0), 0.338], [Vector2(0.9, 0.9), 0.224]]:
		check(absf(1.0 - shade.open_sky(row[0]) - row[1]) < 0.045, "A booth at %s: %.3f" % [row[0], 1.0 - shade.open_sky(row[0])])
	# A table on four thin legs with a cabinet beside it, all in one mesh, stands on five feet.
	var made := SurfaceTool.new()
	for part in [[Vector3(0.05, 0.7, 0.05), Vector3(-0.5, 0.35, -0.3)], [Vector3(0.05, 0.7, 0.05), Vector3(0.5, 0.35, -0.3)], [Vector3(0.05, 0.7, 0.05), Vector3(-0.5, 0.35, 0.3)], [Vector3(0.05, 0.7, 0.05), Vector3(0.5, 0.35, 0.3)], [Vector3(1.2, 0.04, 0.8), Vector3(0, 0.72, 0)], [Vector3(0.6, 1.1, 0.4), Vector3(2.0, 0.55, 0.1)]]:
		var bar := BoxMesh.new()
		bar.size = part[0]
		made.append_from(bar, 0, Transform3D(Basis(), part[1]))
	var feet := Foot.feet_of(made.commit())
	check(feet.size() == 5 and feet.filter(func(one): return one[0].get("solid", 1.0) < 0.0).size() == 4, "%d feet" % feet.size())
	for one in feet:
		if one[0].get("solid", 1.0) > 0.0: check(one[0].half_size.is_equal_approx(Vector2(0.3, 0.2)) and one[1].origin.is_equal_approx(Vector3(2.0, 0, 0.1)), "the cabinet's: %s" % [one])


# Of a town's posts only those near the eye are drawn, each once.
func planted() -> void:
	var pipe := CylinderMesh.new()
	pipe.top_radius = 0.1
	pipe.bottom_radius = 0.1
	pipe.height = 6.0
	var numbers := Foot.upright_as(pipe)
	check(absf(numbers.half_size.x - 0.1) < 0.002 and is_equal_approx(numbers.heights.y, 3.0), "A pipe is measured wrongly: %s" % numbers)
	var foot := Foot.new()
	root.add_child(foot)
	var poses := []
	for i in 400: poses.append(Transform3D(Basis(), Vector3(i % 20, 0, i / 20) * 12.0))
	foot.plant(numbers, poses)
	foot.plant(Foot.upright(0.3, 8.0), [Transform3D(Basis(), Vector3(50, 0, 50))])
	for eye in [Vector3(50, 2, 50), Vector3(-400, 2, 0), Vector3(230, 2, 230)]:
		foot.follow(eye)
		var there := poses.filter(func(p): return p.origin.distance_to(eye) < Foot.REACH).size()
		var drawn := foot.multimesh.visible_instance_count
		check(drawn >= there and drawn <= there * 1.6 + 1, "%d of %d posts are drawn" % [drawn, there])
	foot.clear()
	check(foot.multimesh.visible_instance_count == 0, "They stay")
	foot.free()


# Light copies have it, all in one draw. The shadow of a whole car and one a hundred metres off have none.
func vehicles() -> void:
	# A light copy may say its size and nothing else, or not even that.
	var plain := Car.shaded({"size": [4.5, 1.85, 1.5]})
	check(plain.track > 0.5 and plain.axles.x > 100.0 and not plain.has("wheel") and Car.shaded({"size": [1.9, 0.7, 1.1]}).solid < 1.0 and Car.shaded({}).is_empty(), "A sheet with a size alone: %s" % plain)
	var far := Distant.new()
	root.add_child(far)
	for name in ["cars/vinfast_vf3", "bikes/honda_vision"]: far.add("res://assets/" + name)
	far.hold("res://assets/cars/vinfast_vf3", 7)
	far.put("res://assets/cars/vinfast_vf3", Transform3D(), Color.RED)
	far.done()
	far.begin()
	far.put("res://assets/bikes/honda_vision", Transform3D(Basis(), Vector3(3, 0, 0)), Color.RED)
	far.put("res://assets/cars/vinfast_vf3", Transform3D(Basis(), Vector3(9, 0, 0)), Color.RED, 0, Distant.PLAIN)
	far.throw("res://assets/cars/vinfast_vf3", Transform3D(Basis(), Vector3(6, 0, 0)))
	far.finish()
	var many: MultiMesh = far._foot.multimesh
	check(many.visible_instance_count == 2 and far._foot._kinds.size() == 2, "%d light copies have a dark foot" % many.visible_instance_count)
	far.begin()
	far.let(7)
	far.finish()
	check(many.visible_instance_count == 0, "It stays when they have gone")
	far.free()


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
	if shade:
		posts(shade)
		blocks(shade)
	planted()
	vehicles()
	if not failed: print("GROUND SHADE OK: ", ", ".join(told))
	quit(1 if failed else 0)
