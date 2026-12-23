extends SceneTree
# What is seen where something lands: unlike surfaces and energies, in two unlike places, one of them turned and raised. Marks
# on a body that moves and goes, the cap, any frame rate, names nobody knows, and what a shell in one frame costs.
# With a screen (without --headless, in either renderer) it also draws: that a chip is seen where the script says the shader
# puts it, and that a mark is seen flat on, slantwise and from 200 m. Without one it says so.
const Impact := preload("res://addons/anka_world/weapons/impact.gd")
const PLACES := [Transform3D.IDENTITY, Transform3D(Basis(Vector3.UP, 2.1), Vector3(300, 1500, -80))]
const FRAMES := [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0]
const PELLET := 250.0 # J, one of nine
const BIG := 17000.0
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.5f, not %.5f" % [label, a, b])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	for place in PLACES:
		await sizes(place)
		await falls(place)
		await water(place)
		await moves(place)
	await air()
	names()
	blades()
	cap()
	frames()
	cost()
	if DisplayServer.get_name() == "headless": print("not drawn: headless")
	else: await drawn()
	if not failed: print("ANKA IMPACT OK")
	quit(int(failed))


# Runs only when it is told to.
func fresh(most := 160, seed := 3) -> Impact:
	var impact := Impact.new(most, seed)
	root.add_child(impact)
	impact.set_process(false)
	return impact


func solid(place: Transform3D, at: Vector3, size: Vector3, lean := Basis.IDENTITY) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.add_child(shape)
	body.transform = place * Transform3D(lean, at)
	root.add_child(body)
	return body


# What was written for one of a pool. A headless renderer keeps nothing, so it is read where it is kept.
func where(pool: Impact.Pool, i: int) -> Transform3D:
	var r := pool.rows.slice(i * 20, i * 20 + 12)
	return Transform3D(Vector3(r[0], r[4], r[8]), Vector3(r[1], r[5], r[9]), Vector3(r[2], r[6], r[10]), Vector3(r[3], r[7], r[11]))


func colour(pool: Impact.Pool, i: int) -> Color:
	var r := pool.rows.slice(i * 20 + 12, i * 20 + 16)
	return Color(r[0], r[1], r[2], r[3])


func own(pool: Impact.Pool, i: int) -> Color:
	var r := pool.rows.slice(i * 20 + 16, i * 20 + 20)
	return Color(r[0], r[1], r[2], r[3])


# How far the dust reaches along a way, its edges included.
func reach(impact: Impact, from: Vector3, way: Vector3) -> float:
	var far := 0.0
	for i in impact._dust.shown:
		var t := where(impact._dust, i)
		far = maxf(far, (t.origin - from).dot(way) + t.basis.x.length())
	return far


func sizes(place: Transform3D) -> void:
	var wall := solid(place, Vector3(0, 1.5, -0.5), Vector3(4, 3, 1))
	var floor_ := solid(place, Vector3(0, -0.5, 0), Vector3(40, 1, 40))
	await physics_frame
	await physics_frame
	var at := place * Vector3(0, 1.5, 0)
	var out := place.basis.z
	# A pellet of an air rifle, a pistol and a heavy rifle, on two unlike surfaces.
	for surface in ["stone", "wood"]:
		var before := []
		for energy in [15.0, 480.0, BIG]:
			var impact := fresh()
			var told := impact.strike(at, out, -out, energy, surface, wall)
			check(told.surface == surface, "the surface comes back")
			impact.tick(0.02)
			impact.tick(0.3)
			var mark := where(impact._marks, impact._order[0].i)
			var now := [reach(impact, at, out), float(impact.busy().y), mark.basis.y.length(), told.level]
			if before:
				check(now[0] > before[0] * 1.8 and now[2] > before[2] * 1.8, "%s: %.0f J throws and tears more: %s after %s" % [surface, energy, now, before])
				check(now[1] >= before[1] and now[3] > before[3] + 8.0, "%s: with more bits and louder: %s after %s" % [surface, now, before])
			before = now
			near(mark.origin.distance_to(at), 0.0, 1e-3, "the mark is where it struck")
			near(mark.basis.z.normalized().dot(out), 1.0, 1e-4, "and lies on the surface")
			check(mark.basis.determinant() > 0.0, "with its face out")
			impact.free()
	# As the craters that were measured: 22 to 74 mm across for rifles of 1000 to 2000 J.
	for energy in [1000.0, 2000.0]:
		var impact := fresh()
		impact.strike(at, out, -out, energy, "stone", wall)
		var across: float = 2.0 * impact._order[0].place.basis.y.length()
		check(across > 0.022 and across < 0.074, "a crater %.0f mm across" % (across * 1000.0))
		impact.free()
	# Metal throws sparks that are gone within the second, stone keeps chips.
	var impact := fresh()
	impact.strike(at, out, -out, 5400.0, "metal", wall)
	impact.tick(0.02)
	check(own(impact._dust, impact._dust.shown - 1).a == 3.0, "a flash for its first frame")
	impact.tick(0.02)
	for i in impact._dust.shown: check(own(impact._dust, i).a != 3.0, "and for that one alone")
	check(impact.busy().y > 10, "sparks")
	impact.tick(1.0)
	impact.tick(0.0)
	check(impact.busy().y == 0 and impact.marks() == 1, "the sparks are gone and the mark stays")
	impact.strike(at, out, -out, 5400.0, "stone", wall)
	impact.tick(0.02)
	impact.tick(1.0)
	check(impact.busy().y > 10, "chips lie there still")
	impact.tick(20.0)
	impact.tick(0.0)
	check(impact.busy() == Vector2i.ZERO and impact.marks() == 2, "and only marks are left at last")
	check(impact._clock == 0.0, "its clock begins again")
	impact.free()
	wall.free()
	floor_.free()


# Bits come down on what is there: the floor below a wall, a step on it, a slope that was struck itself.
func falls(place: Transform3D) -> void:
	var wall := solid(place, Vector3(0, 3, -0.5), Vector3(8, 6, 1))
	var slope := Basis(Vector3.RIGHT, 0.4)
	for case in [["stone", Vector3(0, 2, 0), Vector3(0, -0.5, 0), Basis.IDENTITY, Vector3.BACK], ["wood", Vector3(1, 5, 0), Vector3(1, 0.8, 0), Basis.IDENTITY, Vector3.BACK],
			["earth", slope * Vector3(0, 0.5, 0), Vector3.ZERO, slope, slope.y]]:
		var floor_ := solid(place, case[2], Vector3(60, 1, 60), case[3])
		if case[0] == "earth": wall.collision_layer = 0
		await physics_frame
		await physics_frame
		var impact := fresh()
		var at: Vector3 = place * case[1]
		impact.strike(at, place.basis * case[4], place.basis * Vector3(0.3, -0.5, -0.8), 5400.0, case[0])
		impact.tick(0.1)
		var up: Vector3 = place.basis * (case[3] as Basis).y
		var top: Vector3 = place * (case[2] + (case[3] as Basis).y * 0.5)
		for i in impact.busy().y:
			var row := where(impact._bits, i)
			var speed := row.basis.x
			var size := row.basis.z.z
			check(speed.dot(place.basis * case[4]) > 0.0, "%s: it flies away from the surface" % case[0])
			near(row.basis.z.x, up.x, 1e-3, "the ground's lean")
			check(row.basis.y.x > 0.0 and row.basis.y.x < 5.0, "it lands after %.2f s" % row.basis.y.x)
			var lies := Impact.flown(row.origin, speed, own(impact._bits, i).g, row.basis.y.x)
			near((lies - top).dot(up), size * 0.3, 0.003, "%s: and lies on it" % case[0])
			for part in 9: check((Impact.flown(row.origin, speed, own(impact._bits, i).g, row.basis.y.x * part / 9.0) - top).dot(up) > 0.0, "not through it before")
		impact.free()
		floor_.free()
	# No ground below, or nobody asks for it: they fall on.
	wall.collision_layer = 1
	await physics_frame
	await physics_frame
	for mask in [0xFFFFFFFF, 0]:
		var impact := fresh()
		impact.ground = mask
		impact.strike(place * Vector3(0, 5, 0), place.basis.z, -place.basis.z, 480.0, "stone")
		impact.tick(0.1)
		check(where(impact._bits, 0).basis.y.x > 1e5, "nothing to land on")
		impact.free()
	wall.free()


func water(place: Transform3D) -> void:
	await physics_frame
	var impact := fresh()
	var up := Vector3.UP
	impact.strike(place.origin, up, place.basis * Vector3(0, -0.6, -0.8), BIG, "water")
	impact.tick(0.02)
	impact.tick(0.2)
	var tall := reach(impact, place.origin, up)
	var wide := maxf(reach(impact, place.origin, place.basis.x), reach(impact, place.origin, -place.basis.x))
	check(tall > 1.2 and wide < tall * 0.35, "a tall thin column, %.2f m high and %.2f to each side" % [tall, wide])
	check(impact._rings.shown == 1 and impact.marks() == 0, "a ring and no mark")
	impact.tick(10.0)
	impact.tick(0.0)
	check(impact._rings.shown == 0 and impact.busy() == Vector2i.ZERO, "and nothing is left")
	impact.free()


# A door that turns, a scaled crate that drives, and one of them goes.
func moves(place: Transform3D) -> void:
	var door := AnimatableBody3D.new()
	door.sync_to_physics = false
	var crate := Node3D.new()
	crate.scale = Vector3(2, 2, 2)
	for body in [door, crate]: root.add_child(body)
	door.global_transform = place
	crate.global_transform = place * Transform3D(Basis.from_scale(Vector3.ONE * 2.0), Vector3(5, 0, 0))
	var impact := fresh()
	var here := [Vector3(0.4, 1, 0.05), Vector3(0.2, 0.5, 0.3)]
	var out := place.basis.z
	impact.strike(door.global_transform * here[0], out, -out, 480.0, "wood", door)
	impact.strike(crate.global_transform * here[1], out, -out, 5400.0, "metal", crate)
	impact.strike(place * Vector3(0, 9, 0), out, -out, 480.0, "stone") # on nothing
	impact.tick(0.016)
	var marks: Array = impact._order.duplicate()
	var size: float = where(impact._marks, marks[1].i).basis.y.length()
	near(size, 0.021 * pow(5.4, 1.0 / 3.0), 1e-4, "as large on a scaled body")
	for turn in 3:
		door.global_transform = place * Transform3D(Basis(Vector3.UP, 0.5 * turn), Vector3(0, 0.1 * turn, 0))
		crate.global_transform = place * Transform3D(Basis(Vector3.UP, -turn) * Basis.from_scale(Vector3.ONE * 2.0), Vector3(5, 0, 3 * turn))
		impact.tick(0.016)
		for k in 2:
			var body: Node3D = [door, crate][k]
			var mark := where(impact._marks, marks[k].i)
			near(mark.origin.distance_to(body.global_transform * here[k]), 0.0, 1e-3, "it goes with the body")
			near(mark.basis.z.normalized().dot(body.global_basis.z.normalized()), 1.0, 1e-4, "and turns with it")
	var still := where(impact._marks, marks[2].i)
	near(still.origin.distance_to(place * Vector3(0, 9, 0)), 0.0, 1e-3, "one on nothing stays where it is")
	door.free()
	impact.tick(0.016)
	check(impact.marks() == 2 and where(impact._marks, marks[0].i).basis.y.length() == 0.0, "gone with its body")
	impact.strike(place.origin, out, -out, 480.0, "stone", crate)
	root.remove_child(crate)
	impact.tick(0.016)
	check(impact.marks() == 1 and impact._bodies.is_empty(), "also when it is only taken out of the scene")
	crate.free()
	impact.clear()
	check(impact.marks() == 0 and impact.busy() == Vector2i.ZERO and impact._free.size() == impact.most, "and all of them when it is cleared")
	impact.free()


# Dust goes with the wind, and without a ground nothing is looked for.
func air() -> void:
	var ends := []
	for blow in [Vector3.ZERO, Vector3(5, 0, 0)]:
		var impact := fresh()
		impact.wind = blow
		impact.strike(Vector3(0, 1, 0), Vector3.BACK, Vector3.FORWARD, 3000.0, "stone")
		for i in 40: impact.tick(1.0 / 60.0)
		var middle := 0.0
		for i in impact.busy().x: middle += where(impact._dust, i).origin.x / impact.busy().x
		ends.append(middle)
		impact.free()
	check(ends[1] > ends[0] + 1.0, "dust goes with the wind: %s" % [ends])
	var floor := solid(Transform3D.IDENTITY, Vector3(0, -0.5, 0), Vector3(6, 1, 6))
	await physics_frame
	await physics_frame
	for mask in [0xFFFFFFFF, 0]:
		var impact := fresh()
		impact.ground = mask
		impact.strike(Vector3(0, 1, 0), Vector3.BACK, Vector3.FORWARD, 480.0, "stone")
		impact.tick(0.1)
		check((where(impact._bits, 0).basis.y.x < 1e5) == (mask != 0), "bits fall on what `ground` names, and on nothing when it is 0")
		impact.free()
	floor.free()


func names() -> void:
	var impact := fresh()
	for name in ["stone", "concrete", "brick", "metal", "wood", "earth", "soil", "sand", "grass", "water", "glass", "plaster", "cloth_body"]:
		check(impact.surfaces.has(name), "there is a " + name)
	for name in impact.surfaces:
		var before := impact.marks()
		var told := impact.strike(Vector3.ZERO, Vector3.UP, Vector3.DOWN, 480.0, name)
		check(told.surface == name and told.level > 50.0 and told.level < 90.0, "%s is heard, %.0f" % [name, told.level])
		check(impact.marks() - before == (0 if name in ["water", "cloth_body"] else 1), "%s keeps its mark or none" % name)
		check(not impact._new_bits.is_empty() and not impact._new_puffs.is_empty(), "%s throws dust and bits" % name)
	check(impact.strange.is_empty(), "none of them is strange")
	near(impact.strike(Vector3.ZERO, Vector3.UP, Vector3.DOWN, 10000.0, "stone").level - impact.strike(Vector3.ZERO, Vector3.UP, Vector3.DOWN, 1000.0, "stone").level,
		10.0, 1e-3, "ten times the energy is 10 dB")
	impact.clear()
	print("(a warning about jelly belongs here, once)")
	for i in 3: check(impact.strike(Vector3.ZERO, Vector3.UP, Vector3.DOWN, 480.0, "jelly").surface == "stone", "what nobody knows is stone")
	check(impact.strange.size() == 1 and impact.marks() == 3, "said once, shown each time")
	# A game adds its own, and changes no other by it.
	impact.surfaces.tile = {"like": "plaster", "loud": 77}
	check(impact.strike(Vector3.ZERO, Vector3.UP, Vector3.DOWN, 1000.0, "tile") == {"surface": "tile", "level": 77.0}, "a game's own surface")
	check(impact.look_of("plaster").loud == 68 and impact.look_of("tile").mark == impact.look_of("plaster").mark, "like another, but for what it says")
	# A shot inside a body has no normal, and nothing may come out as not a number.
	impact.clear()
	impact.strike(Vector3.ZERO, Vector3.ZERO, Vector3(0, 0, -1), 480.0, "stone")
	impact.strike(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, 0.0, "metal")
	impact.tick(0.016)
	check(impact._order[0].place.basis.z.normalized().is_equal_approx(Vector3.BACK), "it looks back along the shot")
	for i in 2: check(where(impact._marks, i).is_finite(), "finite")
	for i in impact.busy().y: check(where(impact._bits, i).is_finite(), "finite bits")
	impact.free()


func blades() -> void:
	var impact := fresh()
	var way := Vector3(0.7, -0.7, -0.2).normalized()
	impact.strike(Vector3.ZERO, Vector3.BACK, way, 90.0, "wood", null, "cut")
	impact.strike(Vector3.ZERO, Vector3.BACK, Vector3.FORWARD, 90.0, "wood", null, "thrust")
	impact.strike(Vector3.ZERO, Vector3.BACK, way, 90.0, "metal", null, "blunt")
	check(impact.marks() == 2, "a blow leaves no mark")
	var cut: Basis = impact._order[0].place.basis
	check(cut.y.length() > 5.0 * cut.x.length() and cut.y.length() > 0.04, "a cut is long and narrow")
	near(cut.y.normalized().dot(way.slide(Vector3.BACK).normalized()), 1.0, 1e-4, "along the way of the blade")
	check(impact._order[1].place.basis.y.length() < 0.5 * cut.y.length(), "a stab is short")
	impact.tick(0.016)
	for i in impact._dust.shown: check(own(impact._dust, i).a != 3.0, "steel on steel does not flash like a bullet")
	impact.free()


func cap() -> void:
	# As fast as an automatic gun: the oldest go first, and none of them at once.
	var impact := fresh(20)
	var seen := {} # mark: how much of it was seen last
	var order := []
	for k in 60:
		impact.strike(Vector3(k, 0, 0), Vector3.UP, Vector3.DOWN, 480.0, "stone")
		order.append(impact._order[-1])
		for i in 6:
			impact.tick(1.0 / 60.0)
			for mark in seen.keys():
				if mark in impact._order:
					var now: float = colour(impact._marks, mark.i).a
					check(now <= seen[mark] + 1e-3 and seen[mark] - now < 0.09, "it fades little by little")
					seen[mark] = now
				else:
					check(seen[mark] < 0.09, "it had faded before it went: %.2f" % seen[mark])
					seen.erase(mark)
			if not seen.has(order[-1]): seen[order[-1]] = 1.0
		check(impact.marks() <= 20, "never more than 20")
	check(impact._order == order.slice(60 - impact.marks()), "the youngest are left")
	check(impact.marks() >= 16, "and most of them are used: %d" % impact.marks())
	impact.free()
	# Hundreds in one frame, on a body and off it, take each other's place and nothing breaks.
	impact = fresh(20)
	var body := Node3D.new()
	root.add_child(body)
	for k in 400: impact.strike(Vector3(k, 0, 0), Vector3.UP, Vector3.DOWN, BIG, "metal" if k % 2 else "water", body if k % 3 else null)
	impact.tick(0.016)
	check(impact.marks() == 20 and impact.busy() == Vector2i(Impact.MOST_PUFFS, Impact.MOST_BITS), "all pools are full, none over: %d %s" % [impact.marks(), impact.busy()])
	check(impact._rings.shown == Impact.MOST_RINGS, "rings too")
	body.free()
	impact.tick(5.0)
	impact.tick(5.0)
	check(impact.marks() < 20 and impact.marks() + impact._free.size() == 20 and impact._going == 0, "their places are free again")
	impact.free()
	impact = fresh(1)
	for k in 3: impact.strike(Vector3(k, 0, 0), Vector3.UP, Vector3.DOWN, 480.0, "stone")
	impact.tick(5.0)
	check(impact.marks() == 1 and colour(impact._marks, 0).a == 1.0, "even one alone, and it stays")
	impact.free()


# Half a second after a strike all is where it is at any frame rate, and what struck in a long frame is seen from its beginning.
func frames() -> void:
	var first := []
	for dt in FRAMES + [0.5]:
		var impact := fresh(5)
		impact.wind = Vector3(2, 0, 1)
		for k in 6: impact.strike(Vector3(k, 0, 0), Vector3.UP, Vector3(0.6, -0.8, 0), 5400.0, "earth" if k % 2 else "metal")
		impact.tick(dt)
		check(impact._clock == impact._puffs[0].born and own(impact._dust, 0).b == 0.0, "drawn from its beginning, a frame of %.3f s" % dt)
		near(where(impact._bits, 0).basis.y.z, impact._clock, 1e-6, "its bits too")
		for i in roundi(0.5 / dt): impact.tick(dt)
		var now := []
		for i in impact._dust.shown:
			now.append(where(impact._dust, i).origin)
			now.append(Vector3(colour(impact._dust, i).a, where(impact._dust, i).basis.x.x, 0))
		now.append(Vector3(colour(impact._marks, impact._order[0].i).a, impact.marks(), 0))
		if first.is_empty(): first = now
		check(now.size() == first.size(), "as many")
		for i in mini(now.size(), first.size()): near(now[i].distance_to(first[i]), 0.0, 2e-3, "the same at %.0f frames" % (1.0 / dt))
		impact.free()


func cost() -> void:
	var impact := fresh()
	check(impact.get_child_count() == 4, "four draws")
	var worst := 0.0
	var all := 0.0
	for shell in 20:
		for i in 3: impact.tick(0.3)
		var began := Time.get_ticks_usec()
		for i in 9: impact.strike(Vector3(i, 1, 0), Vector3.UP, Vector3.DOWN, PELLET, "stone")
		impact.tick(1.0 / 60.0)
		var took := Time.get_ticks_usec() - began
		worst = maxf(worst, took)
		all += took
	print("a shell of nine pellets in one frame: %.2f ms, at worst %.2f" % [all / 20000.0, worst / 1000.0])
	# Fifteen rounds a second for ten seconds, every frame counted.
	var spent := []
	for i in 600:
		var began := Time.get_ticks_usec()
		if i % 4 == 0: impact.strike(Vector3(i, 1, 0), Vector3.UP, Vector3.DOWN, 1700.0, "earth")
		impact.tick(1.0 / 60.0)
		spent.append(Time.get_ticks_usec() - began)
	spent.sort()
	print("automatic fire: %.2f ms a frame in the middle, %.2f at the 99th of a hundred, with %s puffs and bits" % [spent[300] / 1000.0, spent[594] / 1000.0, impact.busy()])
	impact.clear()
	var began := Time.get_ticks_usec()
	for i in 1000: impact.tick(1.0 / 60.0)
	print("nothing going on: %.1f us a frame" % ((Time.get_ticks_usec() - began) / 1000.0))
	impact.free()


# --- with a screen

func picture(stage: SubViewport) -> Image:
	for i in 2: await process_frame
	stage.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	return stage.get_texture().get_image()


func drawn() -> void:
	var stage := SubViewport.new()
	stage.size = Vector2i(320, 320)
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_DISABLED
	root.add_child(stage)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color.BLACK
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color.WHITE
	stage.add_child(world)
	var camera := Camera3D.new()
	camera.near = 0.05
	stage.add_child(camera)
	var impact := Impact.new(160, 5)
	stage.add_child(impact)
	impact.set_process(false)
	# Large chips on their way: the light in the picture has its middle where the script says they are.
	impact.surfaces.lone = {"bits": [{"kind": "clod", "many": 2, "size": 0.12, "speed": 3.0, "cone": 40, "lean": 0.5, "drag": 0.8, "last": 9.0, "colour": [1, 1, 1]}]}
	impact.strike(Vector3.ZERO, Vector3.UP, Vector3(0.7, -0.7, 0), 1000.0, "lone")
	impact.tick(0.02)
	var clock := 0.0
	for t in [0.0, 0.15, 0.35]:
		impact.tick(t - clock)
		clock = t
		for i in 2:
			var row := where(impact._bits, i)
			var size := row.basis.z.z
			check(t < row.basis.y.x, "still on its first way")
			var at := Impact.flown(row.origin, row.basis.x, own(impact._bits, i).g, t)
			camera.look_at_from_position(at + Vector3(0, 0, 2), at)
			camera.fov = rad_to_deg(2.0 * atan(size * 1.5 / 2.0)) # three times its size fills the picture
			var shot := await picture(stage)
			var middle := Vector2.ZERO
			var light := 0.0
			for x in range(0, 320, 4):
				for y in range(0, 320, 4):
					var l := shot.get_pixel(x, y).get_luminance()
					middle += Vector2(x, y) * l
					light += l
			middle /= maxf(light, 1e-3)
			if i == 1 and t == 0.0: continue # still beside the other
			check(light > 100.0 and middle.distance_to(Vector2(160, 160)) < 40.0, "after %.2f s the chip is seen at %s, light %.0f" % [t, middle, light])
	# After their bounce they lie on the ground, seen level with it: nothing under it, nothing in the air.
	impact.tick(3.0)
	camera.look_at_from_position(Vector3(0, 0, 9), Vector3.ZERO)
	camera.set_orthogonal(4.0, 0.05, 500.0) # 80 pixels to the metre
	var ends := [320, 0]
	var ground := await picture(stage)
	for x in 320:
		for y in 320:
			if ground.get_pixel(x, y).get_luminance() > 0.5: ends = [mini(ends[0], y), maxi(ends[1], y)]
	check(ends[0] >= 145 and ends[0] < 160 and ends[1] >= 155 and ends[1] <= 162, "they lie on the ground: %s" % [ends])
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	impact.clear()
	# A mark on a pale wall is darker in its hole, flat on, slantwise, and through a long lens, from near and far, wherever the eye is.
	var wall := MeshInstance3D.new()
	wall.mesh = BoxMesh.new()
	wall.mesh.size = Vector3(60, 60, 0.1)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color.WHITE
	wall.material_override = paint
	wall.position = Vector3(0, 0, -0.05)
	stage.add_child(wall)
	impact.strike(Vector3.ZERO, Vector3.BACK, Vector3.FORWARD, BIG, "wood")
	impact.tick(0.02)
	impact.tick(30.0)
	impact.tick(0.0)
	var least := 1.0
	for view in [[0.4, 0.0, 30.0], [3.0, 60.0, 5.0], [3.0, 85.0, 5.0], [60.0, 30.0, 0.4], [200.0, 0.0, 0.12], [200.0, 75.0, 0.12]]:
		for step in 3:
			var angle := deg_to_rad(view[1] + step * 0.37)
			camera.fov = maxf(view[2], 1.0)
			camera.far = 500.0
			camera.look_at_from_position(Vector3(sin(angle), 0.01 * step, cos(angle)) * view[0], Vector3.ZERO)
			if view[2] < 1.0: # finer than a camera's own field may be: a part of a wider one
				camera.set_frustum(2.0 * tan(deg_to_rad(view[2]) * 0.5) * 0.05, Vector2.ZERO, 0.05, 500.0)
			else: camera.projection = Camera3D.PROJECTION_PERSPECTIVE
			var shot := await picture(stage)
			var beside := shot.get_pixel(4, 4).get_luminance()
			var dark := shot.get_pixel(160, 160).get_luminance()
			least = minf(least, beside - dark)
			check(beside - dark > 0.3, "seen from %.0f m at %.0f degrees: %.2f on %.2f" % [view[0], view[1], dark, beside])
	print("drawn with %s: marks at least %.2f darker than the wall" % [RenderingServer.get_current_rendering_method(), least])
	# Over an edge there is nothing of it: the wall ends under half of the mark.
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.fov = 10.0
	camera.look_at_from_position(Vector3(0, 0, 1), Vector3.ZERO)
	world.environment.background_color = Color(0, 0, 1)
	wall.position.x = 30.0
	var cut := await picture(stage)
	for x in range(20, 150, 10): check(cut.get_pixel(x, 160).b > 0.9 and cut.get_pixel(x, 160).r < 0.05, "nothing hangs over the edge at %d: %s" % [x, cut.get_pixel(x, 160)])
	stage.free()
