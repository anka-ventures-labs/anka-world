extends SceneTree
# People who walk and people who cross, headless: godot --script tests/anka_crossers.gd. `-- screen OUT.png` draws the moments of a walk.
const Walking := preload("res://addons/anka_world/people/walking.gd")
const Crossers := preload("res://addons/anka_world/people/crossers.gd")
const Clock := preload("res://addons/anka_world/streets/signal_clock.gd")
const SHELF := "res://assets/people/lookout"
const WHO := ["f03", "f08", "f13", "m04", "m06", "m09"]
var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	failed = true
	push_error(what)


# Where a bone is in the world, as the shader has it.
func bone(one: Walking, name: String) -> Vector3:
	var motion: Image = one.get_meta("motion")
	var k: int = one.sheet.bones.find(name)
	var out := Vector3.ZERO
	var home: Vector3 = one.get_meta("home")[name]
	for part in 2:
		var much: float = one.get_instance_shader_parameter("fading") if one.get_instance_shader_parameter("fading") != null else 0.0
		if part == 0: much = 1.0 - much
		if much <= 0.0: continue
		var row: float = one.get_instance_shader_parameter("row" if part == 0 else "before")
		for f in 2:
			var q := motion.get_pixel(k * 2, int(row) + f)
			var w := motion.get_pixel(k * 2 + 1, int(row) + f)
			var turned := Quaternion(q.r, q.g, q.b, q.a).normalized() * home + Vector3(w.r, w.g, w.b)
			if part == 1: turned.z += float(one.get_instance_shader_parameter("ahead"))
			out += turned * much * (1.0 - fposmod(row, 1.0) if f == 0 else fposmod(row, 1.0))
	return one.transform * out


func walker(who: String) -> Walking:
	var one := Walking.new()
	root.add_child(one)
	check(one.open(SHELF.path_join(who), 3) and one.can_walk(), who + " cannot walk")
	one.set_meta("motion", (one.material_override.get_shader_parameter("motion") as Texture2D).get_image())
	# Corners that are wholly a foot's say where the foot is.
	var home := {}
	var rows: PackedFloat32Array = one.mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0]
	var corners: PackedVector3Array = one.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for name in ["L Foot", "R Foot", "Head"]:
		var k: int = one.sheet.bones.find(name)
		var low := Vector3(0, 9, 0)
		for i in corners.size():
			if int(rows[i * 4]) == k and fposmod(rows[i * 4], 1.0) > 0.9 and corners[i].y < low.y: low = corners[i]
		home[name] = low
	one.set_meta("home", home)
	return one


func walks() -> void:
	for who in WHO:
		var one := walker(who)
		check(one.speed() > 1.1 and one.speed() < 1.6, "%s walks %.2f m/s" % [who, one.speed()])
		one.position = Vector3(2, 0, 5)
		one.rotation.y = 0.0
		for i in 40: one.step(0.1)
		var path := PackedVector3Array([Vector3(2, 0, 5), Vector3(2, 0, -7), Vector3(12, 0, -7)])
		check(one.go(path), who + " does not set out")
		check(one.at().distance_to(path[0]) < 0.01, "sets out elsewhere")
		var seen := [0]
		one.arrived.connect(func(): seen[0] += 1)
		var before := one.at()
		var feet := [bone(one, "L Foot"), bone(one, "R Foot")]
		var slides := 0.0
		var most := 0.0
		var time := 0.0
		var steps := 0
		var stood := -1
		while seen[0] == 0 and time < 40.0:
			one.step(1 / 60.0)
			time += 1 / 60.0
			var now := one.at()
			most = maxf(most, now.distance_to(before))
			before = now
			var next := [bone(one, "L Foot"), bone(one, "R Foot")]
			# The foot that carries is the lower one, and it stays where it is. Not while they set out or turn.
			var straight := (now.z > -5.5 and now.z < 3.5) or now.x > 3.5
			var low := 0 if next[0].y < next[1].y else 1
			if low != stood: steps += 1
			stood = low
			if straight and next[low].y < 0.015 and feet[low].y < 0.015: slides += Vector2(next[low].x - feet[low].x, next[low].z - feet[low].z).length()
			feet = next
		check(seen[0] == 1 and one.at().distance_to(path[2]) < 0.01 and absf(angle_difference(one.rotation.y, -PI / 2)) < 0.05, "%s ends at %s" % [who, one.at()])
		check(absf(22.0 / time - one.speed()) < 0.25, "%s took %.1f s" % [who, time])
		check(most < 0.05, "%s jumps %.3f m in a frame" % [who, most])
		check(steps > 20 and slides / 22.0 < 0.12, "%s slides %.2f m of 22 in %d steps" % [who, slides, steps])
		print(who, " %.2f m/s, %d steps, feet slide %.1f %% of the way" % [one.speed(), steps, slides / 0.22])
		# Stops in the middle, and nothing jumps: not the head, not the feet.
		one.go(PackedVector3Array([one.at(), one.at() + Vector3(9, 0, 0)]))
		for i in 200: one.step(1 / 60.0)
		var head := bone(one, "Head")
		one.halt()
		check(bone(one, "Head").distance_to(head) < 0.02, "%s jumps %.2f m when they stop" % [who, bone(one, "Head").distance_to(head)])
		for i in 60:
			one.step(1 / 60.0)
			check(bone(one, "Head").distance_to(head) < 0.06, "the head is flung about")
			head = bone(one, "Head")
		check(not one.walks() and one.go(one.rest()), "does not go on")
		check(bone(one, "Head").distance_to(head) < 0.03, "%s jumps %.2f m when they go on" % [who, bone(one, "Head").distance_to(head)])
		for i in 900: one.step(1 / 60.0)
		check(not one.walks() and one.at().distance_to(path[2] + Vector3(9, 0, 0)) < 0.05, "arrives at %s" % one.at())
		one.free()
	var sitter := Walking.new()
	root.add_child(sitter)
	sitter.open(SHELF.path_join("f17"))
	check(not sitter.go(PackedVector3Array([Vector3.ZERO, Vector3(9, 0, 0)])), "somebody without steps walks")
	sitter.free()


func crosses(turned: float) -> void:
	var by := Transform3D(Basis(Vector3.UP, turned), Vector3(300 * turned, 0, 40))
	var side := func(z: float) -> Dictionary:
		var out := signf(z)
		return {"wait": by * Vector3(0, 0, z), "ways": [[by * Vector3(0, 0, z), by * Vector3(0, 0, z + out), by * Vector3(30, 0, z + out)], [by * Vector3(0, 0, z), by * Vector3(0, 0, z + out), by * Vector3(-26, 0, z + out)]]}
	var all := Crossers.new()
	root.add_child(all)
	var clock := Clock.new({"green": 8.0})
	var presses := [0]
	all.setup([{"id": "one", "sides": [side.call(12.0), side.call(-12.0)]}, {"id": "far", "sides": [side.call(1000.0), side.call(1012.0)]}], SHELF, WHO, func(p): return 0.1 if absf((by.affine_inverse() * p).z) > 11.5 else 0.0, {"every": 8.0})
	all.asked.connect(func(id):
		check(id == "one", "somebody far off")
		presses[0] += 1
		clock.call_())
	all.shows = func(_id): return [clock.walk(), clock.left()]
	all.prepare()
	check(all._spare.size() == WHO.size() and all._known.size() == 40, "%d are ready, %d ways" % [all._spare.size(), all._known.size()])
	var eye := Camera3D.new()
	root.add_child(eye)
	eye.look_at_from_position(by * Vector3(20, 2, 0), by * Vector3(60, 2, 0))
	var crossed := 0
	var had := {}
	var close := 9.0
	for i in 30 * 400:
		clock.step(1 / 30.0)
		all.step(1 / 30.0, eye)
		for one in all.people:
			var p: Vector3 = by.affine_inverse() * one.body.at()
			if one.doing == "cross":
				if not had.has(one.who):
					had[one.who] = true
					crossed += 1
					check(clock.walk() == "walk", "sets out while it says " + clock.walk())
				check(absf(p.x) < 1.9, "beside the crossing at %s" % p)
			else:
				had.erase(one.who)
				check(absf(p.z) > 11.6, "%s stands on the road at %s" % [one.doing, p])
			if clock.lamp() != "red": check(absf(p.z) > 11.4, "on the road at " + clock.lamp())
			for other in all.people:
				if other.who != one.who and one.doing == "wait" and other.doing == "wait" and one.side == other.side: close = minf(close, one.body.at().distance_to(other.body.at()))
	check(crossed > 12 and presses[0] >= crossed / 3, "%d crossed after %d presses" % [crossed, presses[0]])
	check(close > 0.45, "two stand in each other, %.2f m" % close)
	check(all.people.size() <= 3, "%d at once" % all.people.size())
	# A car that does not stop. Whoever is before its lane waits, and nobody is under it.
	var hits := 0
	var over := 0
	var waited := 0
	var car := [200.0]
	all.shows = func(_id): return ["walk", 99.0]
	all.cars = func(_id): return [[8.6, car[0], 18.0], [15.6, car[0] + 30.0, 18.0]]
	for i in 30 * 300:
		car[0] = car[0] - 18.0 / 30.0 if car[0] > -100.0 - (i % 5) * 20.0 else 45.0 + (i % 7) * 9.0
		all.step(1 / 30.0, eye)
		for one in all.people:
			var here: Vector3 = by.affine_inverse() * one.body.at()
			var gone: float = 12.0 - here.z
			if one.doing == "cross": over += 1
			if one.doing == "cross" and not one.body.walks(): waited += 1
			for row in all.cars.call(""):
				# Its nose is at -row[1] and its tail 4.8 m behind.
				if absf(gone - row[0]) < 1.0 and here.x < -row[1] and here.x > -row[1] - 4.8: hits += 1
	check(hits == 0 and waited > 10 and over > 1000, "%d frames under a car, %d waited of %d" % [hits, waited, over])
	# Somebody stands on the pavement: they stop before them, and go on when the way is free.
	all.cars = Callable()
	all.clear()
	var met := 9.0
	var stood := 0
	for i in 30 * 120:
		all.step(1 / 30.0, eye)
		for one in all.people:
			if one.doing == "leave" and one.body.left() > 6.0 and one.body.left() < 20.0 and all.others.is_empty(): all.others = PackedVector3Array([one.body.at() - one.body.basis.z * 3.0])
			if one.has("halted"): stood += 1
			for p in all.others: met = minf(met, p.distance_to(one.body.at()))
	check(met > 0.45 and stood > 30, "somebody walks into another, %.2f m, and %d waited" % [met, stood])
	all.others = PackedVector3Array()
	for i in 30 * 5: all.step(1 / 30.0, eye)
	_trouble(all, by, eye)
	check(all.people.all(func(one): return not one.has("halted")), "they never go on")
	eye.position += Vector3(0, 5000, 0)
	all.step(0.1, eye)
	check(all.people.is_empty() and all.get_child_count() == 0, "they stay when nobody is near")
	all.free()
	eye.free()


# What a player does to them: parks across the way, stands in the middle of it, and masts and a light that never comes.
func _trouble(all: Crossers, by: Transform3D, eye: Camera3D) -> void:
	all.clear()
	all.shows = func(_id): return ["walk", 99.0]
	# A car that stands there keeps everybody at the kerb.
	all.cars = func(_id): return [[16.0, -1.0, 0.0]]
	for i in 30 * 40:
		all.step(1 / 30.0, eye)
		check(all.on("one").is_empty(), "somebody walks towards a car that stands in the way")
	# One that comes to stand there when they are on their way sends them back.
	for turn in [0.0, PI / 2, 0.6]:
		all.clear()
		all.cars = Callable()
		for i in 30 * 120:
			all.step(1 / 30.0, eye)
			if all.on("one").any(func(row): return row[0] > 4.0 and row[0] < 11.0 and row[1]): break
		var stands := by * Transform3D(Basis(Vector3.UP, turn - PI / 2), Vector3(-1.0, 0, -2.5))
		all.cars = func(_id): return [[14.5, 0.0, 0.0, stands, Vector2(1.0, 2.4)]]
		var inside := 0
		var on := {}
		for i in 30 * 80:
			all.step(1 / 30.0, eye)
			inside += int(all.under(stands, Vector2(0.8, 2.2)))
			for one in all.people:
				on[one.who] = on.get(one.who, 0) + 1 if one.doing == "cross" else 0
				check(on[one.who] < 30 * 45, "%s stays on the road before a car" % one.who)
		check(inside == 0, "%d frames in a car" % inside)
	# Somebody stands in the middle of the road, or just before a kerb: they go round and get over.
	all.cars = Callable()
	for spot in [Vector3(0.1, 0, 0.5), Vector3(0, 0, -11.7), Vector3(0.6, 0, 11.6)]: _stands(all, by * spot, eye)
	all.others = PackedVector3Array()
	# No light for them, ever: they give up.
	all.clear()
	all.shows = func(_id): return ["wait", 0.0]
	var home := 0
	for i in 30 * 200:
		all.step(1 / 30.0, eye)
		if all.people.any(func(one): return one.doing == "leave"): home += 1
	check(home > 30, "they wait for ever")
	# Watched all the time, nobody can disappear. They stroll back instead of standing there for good.
	all.clear()
	all.shows = func(_id): return ["walk", 99.0]
	var from := eye.transform
	eye.look_at_from_position(by * Vector3(75, 25, 0), by * Vector3.ZERO)
	var begun := 0
	var was := {}
	for i in 30 * 400:
		all.step(1 / 30.0, eye)
		for one in all.people:
			if one.doing == "cross" and was.get(one.who) != "cross": begun += 1
			was[one.who] = one.doing
	check(begun > 4, "only %d crossed while one looked on" % begun)
	eye.transform = from
	# A mast on one of their lines: nobody takes that line.
	all.clear()
	all.shows = func(_id): return ["walk", 99.0]
	all._known.clear()
	for spot in [Vector3(0.75, 0, 12.4), Vector3(-0.8, 0, 1.0)]:
		all.clear()
		all._known.clear()
		var mast: Vector3 = by * spot
		all.open = func(a: Vector3, b: Vector3): return Geometry3D.get_closest_point_to_segment(mast, a, b).distance_to(mast) > 0.45
		var near := 9.0
		var came := {}
		for i in 30 * 240:
			all.step(1 / 30.0, eye)
			for one in all.people:
				came[one.body.get_instance_id()] = true
				near = minf(near, Vector2(one.body.at().x - mast.x, one.body.at().z - mast.z).length())
		check(near > 0.4 and came.size() > 3, "%d came, as near as %.2f m to a mast" % [came.size(), near])
	# A line that one can leave by and not come back by: they take another.
	all.clear()
	all._known.clear()
	var shut := []
	for side in 1: for lane in [0.0, -0.8]: shut.append(all._way(all._places["one"], side, all._places["one"].sides[side].ways[0], lane)[0])
	all.open = func(a: Vector3, b: Vector3): return not shut.any(func(p): return b.distance_to(p) < 0.01 and a.distance_to(p) < 0.75)
	eye.look_at_from_position(by * Vector3(75, 25, 0), by * Vector3.ZERO)
	var idle := 0.0
	for i in 30 * 300:
		all.step(1 / 30.0, eye)
		for one in all.people: idle = maxf(idle, one.stood if one.doing == "leave" else 0.0)
	check(idle < 12.0, "somebody stands at the end of their way for %.0f s" % idle)
	eye.transform = from
	all.open = Callable()


func _stands(all: Crossers, at: Vector3, eye: Camera3D) -> void:
	all.clear()
	all.others = PackedVector3Array([at])
	var close := 9.0
	var over := 0
	var longest := {}
	for i in 30 * 240:
		all.step(1 / 30.0, eye)
		for one in all.people:
			var p: Vector3 = one.body.at()
			close = minf(close, Vector2(p.x - all.others[0].x, p.z - all.others[0].z).length())
			if one.doing == "cross": longest[one.who] = longest.get(one.who, 0) + 1
			elif longest.has(one.who):
				check(longest[one.who] < 30 * 45, "%s was on the road for %d s" % [one.who, longest[one.who] / 30])
				longest.erase(one.who)
				over += 1
	check(close > 0.45 and over > 6, "%d got past the player, as near as %.2f m" % [over, close])
	all.others = PackedVector3Array()


# A road that is crossed at an angle, and a car that stands on it here and there: nobody gets into it.
func skewed() -> void:
	var all := Crossers.new()
	root.add_child(all)
	var side := func(x: float, z: float) -> Dictionary:
		var out := signf(z)
		return {"wait": Vector3(x, 0, z), "ways": [[Vector3(x, 0, z), Vector3(x + 1, 0, z + out), Vector3(x + 26, 0, z + out)], [Vector3(x, 0, z), Vector3(x - 1, 0, z + out), Vector3(x - 26, 0, z + out)]]}
	all.setup([{"id": "one", "sides": [side.call(-3.0, 12.0), side.call(3.0, -12.0)]}], SHELF, WHO, Callable(), {"every": 5.0})
	var eye := Camera3D.new()
	root.add_child(eye)
	eye.look_at_from_position(Vector3(20, 2, 0), Vector3(60, 2, 0))
	var over := 0
	for z in [7.0, -7.0]:
		for x in range(-9, 10, 2):
			all.clear()
			var stands := Transform3D(Basis(Vector3.UP, -PI / 2), Vector3(x, 0, z))
			all.cars = func(_id): return [[12.0 - z, 0.0, 0.0, stands, Vector2(1.0, 2.4)]]
			for i in 30 * 60:
				all.step(1 / 30.0, eye)
				check(not all.under(stands, Vector2(0.85, 2.25)), "somebody is in the car at %d, %d" % [x, z])
				over = maxi(over, i * int(all.people.any(func(one): return one.doing == "leave")))
	check(over > 0, "nobody gets over")
	all.free()
	eye.free()


func screen(to: String) -> void:
	root.size = Vector2i(1400, 500)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 30, 0)
	sun.shadow_enabled = true
	root.add_child(sun)
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_COLOR
	air.environment.background_color = Color("9fb4c4")
	air.environment.ambient_light_color = Color.WHITE
	air.environment.ambient_light_energy = 0.5
	root.add_child(air)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(40, 40)
	root.add_child(ground)
	for i in 12:
		var one := walker(WHO[i % 2 * 3])
		one.position = Vector3(i * 1.0 - 5.5, 0, 0)
		one.go(PackedVector3Array([one.position, one.position + Vector3(0.0, 0, 6)]))
		for k in roundi((0.2 + i * 0.13) * 60): one.step(1 / 60.0)
		# Seen from the side, all on one line.
		one.global_transform = Transform3D(Basis(Vector3.UP, PI / 2), Vector3(i * 1.0 - 5.5, 0, 0)) * Transform3D(Basis(), Vector3(0, 0, one._baked))
	var eye := Camera3D.new()
	eye.fov = 25
	root.add_child(eye)
	eye.look_at_from_position(Vector3(0, 1.4, 11), Vector3(0, 0.9, 0))
	for i in 8: await process_frame
	root.get_texture().get_image().save_png(to)


func _initialize() -> void:
	await process_frame
	walks()
	for turned in [0.0, 1.1]: crosses(turned)
	skewed()
	var args := OS.get_cmdline_user_args()
	if args.size() > 1 and args[0] == "screen": await screen(args[1])
	print("ANKA CROSSERS FAILED" if failed else "ANKA CROSSERS OK")
	quit(1 if failed else 0)
