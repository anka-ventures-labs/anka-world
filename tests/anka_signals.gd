extends SceneTree
# Traffic lights: their clock, who stops for them, masts in the sizes of the drawings, and the posts of a mapped town. With a screen it also draws two of them:
#   godot --path . --script tests/anka_signals.gd -- screen OUT.png
const Signals := preload("res://addons/anka_world/streets/signals.gd")
const Clock := preload("res://addons/anka_world/streets/signal_clock.gd")
const Traffic := preload("res://addons/anka_world/streets/traffic.gd")
const Network := preload("res://addons/anka_world/streets/network.gd")
const WIDE := {"id": "coast", "arm": 13.72, "lamp": 4.57, "heads": [13.5, 5.8], "beside": [0.0], "walk": [0.0], "button": 90.0}
const POST := {"id": "lane", "by": "plain", "beside": [0.0, 180.0], "walk": [90.0]}
var failed := false


func check(ok: bool, what: String) -> void:
	if ok: return
	push_error(what)
	failed = true


func near(a: float, b: float, slack: float, what: String) -> void:
	check(absf(a - b) <= slack, "%s: %.3f is not %.3f" % [what, a, b])


func _initialize():
	run.call_deferred()


func run():
	clock()
	drivers()
	masts()
	town()
	warns()
	if OS.get_cmdline_user_args().has("screen"): await screen()
	if not failed: print("ANKA SIGNALS OK")
	quit(int(failed))


func clock() -> void:
	# A wide road at 45 mph and a narrow street at 30 km/h.
	for row in [[20.12, 24.8, 4.3, 24.0], [8.33, 7.0, 3.0, 7.0]]:
		var plan := Clock.times(row[0], row[1])
		near(plan.amber, row[2], 0.051, "amber")
		near(plan.hurry, row[3], 0.01, "time to walk over")
		var c := Clock.new(plan)
		for i in 6000: c.step(0.1)
		check(c.lamp() == "green" and c.walk() == "wait", "it changes though nobody wants to cross")
		check(is_equal_approx(c.wait(), c.plan.amber + c.plan.clear), "who presses after a long time waits %.1f" % c.wait())
		c.call_()
		var seen := {}
		var before := "green"
		var order := ["green"]
		var said := c.wait()
		var t := 0.0
		while order.size() < 4 and t < 200.0:
			c.step(0.05)
			t += 0.05
			seen[c.walk()] = seen.get(c.walk(), 0.0) + 0.05
			if c.walk() == "walk" and not seen.has("began"): seen.began = t
			check(c.walk() == "wait" or c.lamp() == "red", "people walk and the road has " + c.lamp())
			if c.lamp() != before:
				before = c.lamp()
				order.append(before)
		check(order == ["green", "amber", "red", "green"], "the order is " + str(order))
		near(seen.began, said, 0.11, "how long it said one waits")
		near(seen.walk, c.plan.walk, 0.11, "setting out")
		near(seen.hurry, row[3], 0.11, "walking on")
		# Pressed again at once it keeps the road's share of green, and a save goes on where it was.
		c.call_()
		near(c.wait(), c.plan.green + c.plan.amber + c.plan.clear, 0.11, "pressed again")
		c.step(5.0)
		var kept := Clock.new(plan)
		kept.restore(JSON.parse_string(JSON.stringify(c.state())))
		check(kept.now == c.now and is_equal_approx(kept.since, c.since) and kept.called, "a save forgets")
	# Pressing again while it changes is no wish for another turn, and nobody drives before the road is clear.
	var twice := Clock.new()
	twice.call_()
	for i in 3:
		twice.step(2.0)
		twice.call_()
	check(twice.now == "walk" and not twice.called, "one press too many: " + twice.now)
	twice.held = true
	twice.step(500.0)
	check(twice.lamp() == "red" and twice.walk() == "wait", "it lets cars go while somebody is on the road")
	twice.held = false
	twice.step(0.1)
	check(twice.lamp() == "green", "and does not come back")
	var long := Clock.new()
	long.call_()
	long.step(1000.0)
	check(long.now == "green" and not long.called, "after a long frame it is in " + long.now)


# At amber whoever can stop does, everybody else is through before red.
func drivers() -> void:
	for wet in [0.0, 1.0]:
		for speed in [8.0, 20.0, 27.0]:
			for from in range(5, 200, 5):
				var c := Clock.new(Clock.times(speed, 20.0))
				c.call_()
				var gap := float(from)
				var v: float = speed
				var stops := false
				for i in 2400:
					c.step(1 / 60.0)
					stops = Clock.must_stop(c.lamp(), gap, v, wet, stops, c.left())
					if stops: v = maxf(0.0, v - minf(v * v / (2.0 * maxf(gap - 0.5, 0.05)), 8.0) / 60.0) if gap < v * v / 5.0 + 4.0 else v
					gap -= v / 60.0
					if gap <= 0.0: break
				var late := c.lamp() == "red"
				check(gap > 0.0 or not late, "%.0f m/s from %d m, wet %.0f: over the line at %s %.1f" % [speed, from, wet, c.now, c.since])
	check(not Clock.must_stop("red", -2.0, 10.0) and Clock.must_stop("red", 3.0, 0.0), "who is past the line goes on, and who stands stays")
	check(Clock.must_stop("amber", 9.0, 20.0, 0.0, true, 2.0) and not Clock.must_stop("amber", 9.0, 20.0, 0.0, false, 2.0), "somebody changes their mind")


func masts() -> void:
	for row in [WIDE, POST]:
		var mesh := Signals.build(row)
		var box := mesh.get_aabb()
		check(absf(box.position.y) < 0.002 and mesh.get_surface_count() == (2 if row.has("lamp") else 1), "it stands on the ground")
		var faces := Signals.faces(row)
		check(faces.size() == row.get("heads", []).size() + row.beside.size() + row.walk.size(), "a head is missing")
	# ES-7E: 45 feet reach to 23 ft 8 in, 25 feet to 22 ft 8 in, the lamp of 15 feet hangs at 34 ft 3 in, and nothing below 17 feet over the lanes.
	near(Signals.high_at(WIDE, 13.72), 7.21, 0.01, "the end of a long arm")
	near(Signals.high_at({"arm": 7.62}, 7.62), 6.91, 0.01, "the end of a short arm")
	near(Signals.build(WIDE).get_aabb().end.y, 10.44, 0.08, "the lamp")
	for face in Signals.faces(WIDE):
		if not face.people and face.at.origin.z < -4.0: check(face.at.origin.y - 0.66 > 5.18, "a lorry drives into the head at %.1f" % face.at.origin.y)
	var ahead: Vector3 = -Signals.faces(WIDE)[0].at.basis.z
	check(ahead.distance_to(Vector3.LEFT) < 0.001, "the heads look at who drives towards +X")
	check((-Signals.faces(WIDE)[3].at.basis.z).distance_to(Vector3.FORWARD) < 0.001, "people over the road see theirs")
	var node := Signals.new()
	root.add_child(node)
	node.setup([WIDE.merged({"at": Transform3D(Basis(), Vector3(3, 0, 0))}), WIDE.merged({"at": Transform3D(), "group": 1, "id": "coast"}), POST.merged({"at": Transform3D()})])
	check(node.lamps.size() == 2 and node.posts.size() == 3 and node._many.instance_count == 10 + 10 + 7, "lamps, posts and lenses")
	node.show_as("coast", "green")
	node.show_as("coast/1", "red", "hurry", true, 12.2)
	node.show_as("nowhere", "red")
	check(node.shown("coast") == ["green", "wait", true, -1] and node.shown("coast/1") == ["red", "hurry", true, 13] and node.shown("nowhere") == [], "what is shown")
	node.queue_free()


# Two streets that cross, one lane each way, with lights.
func town() -> void:
	for side in ["right", "left"]:
		var k := 1.0 if side == "right" else -1.0
		var lanes := []
		for arm in 4:
			var way := Vector3.FORWARD.rotated(Vector3.UP, PI / 2 * arm)
			var off := way.cross(Vector3.UP) * 1.6 * k
			lanes.append({"id": arm, "width": 3.2, "speed": 8.0, "name": "", "kind": "residential", "road": arm, "next": [4 + arm], "clear": 9.0, "swept": 9.0, "who": ["car"], "points": _points([off - way * 60.0, off - way * 6.0])})
		for arm in 4:
			var way := Vector3.FORWARD.rotated(Vector3.UP, PI / 2 * arm)
			var off := way.cross(Vector3.UP) * 1.6 * k
			lanes.append({"id": 4 + arm, "width": 3.2, "speed": 8.0, "name": "", "kind": "residential", "junction": 0, "turn": "straight", "from": arm, "phase": arm % 2, "cross": [4 + (arm + 1) % 4, 4 + (arm + 3) % 4], "rank": 1, "who": ["car"],
				"next": [8 + arm], "clear": 9.0, "swept": 9.0, "points": _points([off - way * 6.0, off + way * 6.0])})
		for arm in 4:
			var way := Vector3.FORWARD.rotated(Vector3.UP, PI / 2 * arm)
			var off := way.cross(Vector3.UP) * 1.6 * k
			lanes.append({"id": 8 + arm, "width": 3.2, "speed": 8.0, "name": "", "kind": "residential", "road": 4 + arm, "next": [], "clear": 9.0, "swept": 9.0, "who": ["car"], "points": _points([off + way * 6.0, off + way * 60.0])})
		var net := Network.new()
		net.setup({"side": side, "lanes": lanes})
		var rows := Signals.of_town(net)
		check(rows.size() == 4, "%d posts for four roads" % rows.size())
		for row in rows:
			var from: int = net.lanes[row.turn].from
			var way := net.way(from, net.length(from))
			check(row.at.basis.x.distance_to(way) < 0.01, "a post looks the wrong way")
			near((row.at.origin - net.point(from, net.length(from))).dot(way.cross(Vector3.UP)) * k, 2.3, 0.01, "it stands beside its lane")
		var node := Signals.new()
		root.add_child(node)
		node.setup(rows)
		var traffic := Traffic.new()
		traffic.setup(net, 3)
		var seen := {}
		for i in 800:
			traffic.step(0.05, [])
			node.follow(traffic)
			var lit := rows.map(func(row): return node.shown(row.id)[0])
			seen[lit[0]] = true
			check(lit.filter(func(l): return l != "red").size() in [0, 2], "both roads have " + str(lit))
			for row in rows: check((node.shown(row.id)[0] == "green") == traffic.green(row.turn), "the light and the drivers disagree")
		check(seen.size() == 3, "it shows only " + str(seen.keys()))
		node.queue_free()


func _points(line: Array) -> Array:
	var out := []
	for i in 13:
		var p: Vector3 = line[0].lerp(line[1], i / 12.0)
		out.append_array([p.x, p.y, p.z])
	return out


# A road that only warns: lamps that burn alone, and signs with a walker.
const WARNS := {"at": Transform3D(Basis(), Vector3(20, 0, 7)), "id": "warns", "arm": 9.14, "beacons": [8.7, 4.6], "warns": [6.6], "button": 90.0}


func warns() -> void:
	var faces := Signals.faces(WARNS)
	check(faces.size() == 3 and faces.filter(func(row): return row.has("one")).size() == 2, "%d faces" % faces.size())
	var node := Signals.new()
	root.add_child(node)
	node.setup([WARNS])
	var lenses: MultiMesh = node._many
	check(lenses.instance_count == 3, "%d lenses" % lenses.instance_count)
	node.show_as("warns", "amber")
	check(node.shown("warns")[0] == "amber", "it is not told to burn")
	# Without a screen Godot forgets what a lens is told.
	var seen := DisplayServer.get_name() != "headless"
	check(not seen or lenses.get_instance_custom_data(0).is_equal_approx(Color(1, 1, 0, 0)), "it does not burn")
	node.show_as("warns", "")
	check(not seen or lenses.get_instance_custom_data(1).is_equal_approx(Color(1, 0, 0, 0)) and lenses.get_instance_custom_data(2).r == 4.0, "it does not go out")
	node.free()


func screen() -> void:
	var args := OS.get_cmdline_user_args()
	var view := SubViewport.new()
	view.size = Vector2i(1500, 820)
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_4X
	root.add_child(view)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 60, 0)
	sun.shadow_enabled = true
	view.add_child(sun)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color("9fb6cc")
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color("b8c8d8")
	world.environment.ambient_light_energy = 0.6
	view.add_child(world)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(200, 200)
	view.add_child(ground)
	var node := Signals.new()
	view.add_child(node)
	var face := {"at": Transform3D(Basis(Vector3.UP, PI / 2), Vector3(-6, 0, 3)), "id": "face", "walk": [90.0], "by": "plain", "beside": []}
	node.setup([WIDE.merged({"at": Transform3D(Basis(Vector3.UP, 0), Vector3(0, 0, 7))}), POST.merged({"at": Transform3D(Basis(), Vector3(-3, 0, -9))}), WIDE.merged({"at": Transform3D(Basis(Vector3.UP, PI), Vector3(-14, 0, -7)), "id": "over"}, true), WARNS])
	node.show_as("coast", "red", "walk", false)
	node.show_as("lane", "amber")
	node.show_as("warns", "amber")
	node.show_as("over", "green", "hurry", true, 17.0)
	var camera := Camera3D.new()
	view.add_child(camera)
	var shots := [[Vector3(-26, 1.6, 3), Vector3(0, 4.0, 0), 50.0], [Vector3(9, 1.6, 1), Vector3(20, 5.0, 1.5), 45.0], [Vector3(-3.0, 1.7, 1.5), Vector3(0.2, 2.2, 7), 38.0], [Vector3(-11.0, 1.7, -2), Vector3(-14, 2.2, -7), 38.0]]
	var sheet := Image.create(1500, 1640, false, Image.FORMAT_RGB8)
	for k in shots.size():
		camera.fov = shots[k][2]
		camera.look_at_from_position(shots[k][0], shots[k][1])
		for i in 3: await process_frame
		await RenderingServer.frame_post_draw
		var picture := view.get_texture().get_image()
		picture.convert(Image.FORMAT_RGB8)
		picture.resize(750, 410, Image.INTERPOLATE_LANCZOS)
		sheet.blit_rect(picture, Rect2i(0, 0, 750, 410), Vector2i(750 * (k % 2), 410 * (k / 2)))
	sheet.crop(1500, 820)
	sheet.save_png(args[args.find("screen") + 1])
