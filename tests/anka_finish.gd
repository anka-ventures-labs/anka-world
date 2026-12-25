extends SceneTree
# A finished town as the game sees it: every kind of ground has its surface, trees and lamps stand and stop whoever walks, light follows the hour, and
# an undressed town says that it is bare. Out of the two invented quarters that tests/finish.py dressed.

const Finish := preload("res://addons/anka_world/finish/finish.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Boards := preload("res://addons/anka_world/fronts/boards.gd")
const Paving := preload("res://addons/anka_world/paving/paving.gd")
const Parked := preload("res://addons/anka_world/streets/parked.gd")
const Gather := preload("res://addons/anka_world/roadside/gather.gd")
const Trade := preload("res://addons/anka_world/roadside/trade.gd")
const Life := preload("res://addons/anka_world/streets/life.gd")
const Seams := preload("res://addons/anka_world/paving/seams.gd")
const Grounds := preload("res://addons/anka_world/roadside/grounds.gd")
const Wet := preload("res://addons/anka_world/weather/wet.gd")
var ok := true


func check(good: bool, what: String) -> void:
	if good: return
	ok = false
	push_error(what)


func _initialize() -> void:
	run.call_deferred()


func small_things() -> void:
	# A colour that was measured stays the mean of the ground however strong its grain is.
	var noisy := Image.create(256, 256, false, Image.FORMAT_RGB8)
	var dice := RandomNumberGenerator.new()
	dice.seed = 4
	for i in 65536: noisy.set_pixel(i % 256, i / 256, Color(0.5, 0.5, clampf(dice.randfn(0.5, 0.15), 0.0, 1.0)))
	var even := Paving._even(noisy, 1.0)
	var sum := 0.0
	for i in 65536: 
		var l := noisy.get_pixel(i % 256, i / 256).b * 2.0
		sum += even * pow(l if l < 1.3 else 1.3 + 0.55 * (1.0 - exp(-(l - 1.3) / 0.55)), 2.2)
	check(even < 0.95 and absf(sum / 65536.0 - 1.0) < 0.06, "Grain changes the colour of the ground: %.3f" % (sum / 65536.0))
	# Paving laid from the wall to the kerb covers pavement and path, and nothing else gives way to it.
	var laid := Paving.new()
	var scan := "asphalt"
	var row := {"scan": scan, "metres": 2.0, "low": [0.4, 0.4, 0.4], "high": [0.6, 0.6, 0.6]}
	check(laid.open("res://assets/finish/common", {"road": row, "pavement": row, "path": row.merged({"grain": 1.0, "drift": {"tint": [1.5, 1.05, 0.95], "metres": 11}}), "slabs": row.merged({"over": true, "joint": [0.4, 0.8, 0.01, 0.0], "kerbside": [5.0, 0.4, 0.4]})}), "no paving")
	check(Array(laid._shared.grain).slice(0, 5).map(func(v): return v.w) == [0.0, -1.0, -1.0, 1.0, 0.0] and laid._shared.beside[3] == Vector4(5.0, 0.4, 0.4, 0.0) and laid._shared.beside.size() == Paving.MOST, "who gives way to a forecourt")
	check(laid._shared.drift[2] == Vector4(1.5, 1.05, 0.95, 11.0) and laid._shared.drift[0] == Vector4.ZERO and laid._shared.drift.size() == Paving.MOST, "Which row drifts, and how")
	# How much of it a lawn has from place to place is a map that a place may write. Ground and blades are told the same, or neither.
	var share := ImageTexture.create_from_image(Image.create_empty(4, 4, false, Image.FORMAT_R8))
	for told in [{}, {"drifts": share}]:
		var ground := Paving.new()
		ground.open("res://assets/finish/common", {"grass": row}, told.merged({"town": Vector4(-4, -4, 8, 8)}))
		var whole := Finish.new()
		whole.paving = ground
		whole.book = {"maps": {"town": [-4, -4, 8, 8]}}
		var blades := preload("res://addons/anka_world/planting/lawn.gd").new()
		blades.setup(share, Vector4(0, 0, 8, 8), {"drift": Vector4(1.5, 1, 1, 9)}.merged(whole.drifting()))
		check(ground.material("grass").get_shader_parameter("drifts") == told.get("drifts") and blades.material.get_shader_parameter("drifts") == told.get("drifts"), "Ground and blades know another drift")
		check(told.is_empty() or blades.material.get_shader_parameter("drifts_town") == Vector4(-4, -4, 8, 8), "The blades look in the wrong place")
		for node in [whole, blades]: node.free()
	# Two cracks are two ribbons, as long as they are, and lie face up.
	var holder := Node3D.new()
	Seams.lay(holder, PackedFloat32Array([0, 1, 0, 0.05, 3, 1, 1, 0, 0.05, 1, 2, 1, 0.2, 0.05, 1, 5, 1, 5, 0.01, 2, 5, 1, 6, 0.01, 0]))
	var mesh: ArrayMesh = holder.get_child(0).mesh if holder.get_child_count() == 1 else null
	check(mesh != null and mesh.get_faces().size() == 18, "Two cracks of two and one pieces make six triangles")
	if mesh:
		var f := mesh.get_faces()
		for i in range(0, f.size(), 3): check((f[i + 2] - f[i]).cross(f[i + 1] - f[i]).y > 0.0, "A crack looks down")
	holder.free()
	# Blanks in an entry are filled the same way every time, and what it says itself stays.
	var one := Boards.filled({"say": "CAFE", "look": "split"}, 3, ["anton", "lobster"])
	check(one == Boards.filled({"say": "CAFE", "look": "split"}, 3, ["anton", "lobster"]) and one.look == "split" and one.has("font") and one.has("tones"), "Boards: %s" % one)
	var faces := Boards.fonts("res://assets/finish/common/fonts")
	check(faces.size() >= 8, "%d fonts" % faces.size())
	for name in faces: check(faces[name].get_string_size("PHỞ Ộ Ử ß é", HORIZONTAL_ALIGNMENT_LEFT, -1, 40).x > 60.0 and faces[name].has_char("P".unicode_at(0)) and faces[name].fallbacks.any(func(f): return f.has_char("Ở".unicode_at(0))) , name + " cannot write Vietnamese")


	things()


func things() -> void:
	# As large as they are in a street, standing on it, and light enough for hundreds.
	for row in [["stool", Trade.stool(), 0.25, 0.35], ["chair", Trade.chair(), 0.8, 1.0], ["table", Trade.table(), 0.6, 0.75], ["cart", Trade.cart(), 2.1, 2.4], ["stand", Trade.stand(), 0.6, 1.1], ["crates", Trade.crates(), 0.7, 0.95],
			["easel", Trade.easel(), 0.9, 1.1], ["gate", Trade.gate(), 2.0, 2.4], ["downpipe", Trade.downpipe(), 0.98, 1.02], ["step", Trade.step(), 0.98, 1.02], ["creeper", Trade.creeper(), 3.0, 4.6]]:
		var box: AABB = row[1].get_aabb()
		check(box.end.y > row[2] and box.end.y < row[3] and box.position.y > -0.05, "%s is %.2f m high and starts at %.2f" % [row[0], box.end.y, box.position.y])
		check(row[1].get_faces().size() / 3 < 3500, "%s has %d triangles" % [row[0], row[1].get_faces().size() / 3])
	# Melted squares hold every thing once, in its own colour, near the eye and nowhere else.
	var near := Gather.new()
	root.add_child(near)
	near.look = ShaderMaterial.new()
	var stool := Trade.stool()
	var one: int = stool.get_faces().size() / 3
	var at: Array[Transform3D] = []
	for x in [1.0, 5.0, 40.0, 400.0]: at.append(Transform3D(Basis.IDENTITY, Vector3(x, 0, 3)))
	near.add(stool, at, true, PackedColorArray([Color.RED, Color.BLUE, Color.RED, Color.RED]))
	near.add(Trade.step(), [Transform3D(Basis.from_scale(Vector3(2, 0.2, 1)), Vector3(3, 1, 5))] as Array[Transform3D], false)
	near.fill(Vector3.ZERO)
	var count := 0
	var red := 0
	for node: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
		var arrays := node.mesh.surface_get_arrays(0)
		if node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			var box: AABB = node.mesh.get_aabb()
			check(absf(box.size.x - 2.0) < 0.01 and absf(box.end.y - 1.2) < 0.01, "A step lies wrong: %s" % box)
			continue
		count += arrays[Mesh.ARRAY_INDEX].size() / 3
		for c in arrays[Mesh.ARRAY_COLOR]: red += int(c.r > 0.9 and c.b < 0.1)
	check(count == one * 3 and red > 0, "%d triangles of three stools of %d" % [count, one])
	# Far enough from all of them, and still in sight, nobody throws a shadow, and back again they do.
	var throwing := func() -> int: return near.find_children("*", "MeshInstance3D", true, false).filter(func(node): return node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON).size()
	var first: int = throwing.call()
	near._cast(Vector3(0, 0, -45))
	check(first == 2 and throwing.call() == 0, "%d squares throw shadows near, %d from 45 m" % [first, throwing.call()])
	near._cast(Vector3.ZERO)
	check(throwing.call() == first, "Shadows do not come back")
	near.follow(Vector3(400, 0, 0))
	for i in 2000:
		if near._task < 0 and near._here.size() == 1: break
		OS.delay_msec(2)
		near.follow(Vector3(400, 0, 0))
	check(near._here.has(Vector2i(12, 0)), "The square at 400 m did not come")
	near.free()


# Its edge stops whoever comes, and each gate lets one through, as far as the door.
func school(finish: Node3D, footing: RefCounted) -> void:
	var asked := 0
	for w in finish.grounds.book.walls:
		var a := Vector3(w[0], w[5] + 0.5, w[1])
		var b := Vector3(w[2], w[5] + 0.5, w[3])
		var aside := (b - a).normalized().cross(Vector3.UP) * 0.8
		for k in maxi(1, int(a.distance_to(b))):
			var p := a.lerp(b, (k + 0.5) / maxi(1, int(a.distance_to(b))))
			asked += 1
			if footing.hit(p - aside, p + aside, 0.2) < 0: check(false, "One walks through the edge at %s" % p)
	for row in finish.grounds.book.gates:
		var pose := Transform3D(Basis(Vector3.UP, row.turn), Vector3(row.at[0], row.at[1], row.at[2]))
		check(finish.life(null).clear.any(func(c): return c[0].distance_to(pose * Vector3(0, -row.at[1], 4.5)) < 0.1 and c[1] > row.wide * 0.5), "Somebody may park before the gate at %s" % [row.at])
		check(footing.opens(pose * Vector3(0, 0, 1.0), pose * Vector3(0, 0, -1.5), 0.25, 0.2), "The gate at %s is shut" % [row.at])
		check(not footing.opens(pose * Vector3(row.wide * 0.5 + row.post * 0.5, 0, 1.2), pose * Vector3(row.wide * 0.5 + row.post * 0.5, 0, -1.2), 0.2, 0.2), "One walks through its pier")
	check(asked > 100 and finish.grounds.find_children("court*", "MeshInstance3D", false, false).size() >= 1, "%d metres of edge" % asked)
	for node: MeshInstance3D in finish.grounds.find_children("court*", "MeshInstance3D", false, false):
		var f := node.mesh.get_faces()
		for i in range(0, f.size(), 3): check((f[i + 2] - f[i]).cross(f[i + 1] - f[i]).y > -1e-4, "A court looks down")
	# Slid to one side, a gate leaves its middle free, and so does one with leaves.
	for leaf in ["lattice", "bars"]:
		var box: AABB = Grounds.gate({"gate": {"leaf": leaf}}, {"wide": 8.0, "post": 0.9, "main": true}).get_aabb()
		check(absf(box.size.x - 9.92) < 0.05 and box.end.z < 0.6, "A gate opens onto the street: %s" % box)


func run() -> void:
	var work := OS.get_cmdline_user_args()[0]
	small_things()
	for name in ["town_left", "town_high"]:
		var town := Town.new()
		root.add_child(town)
		var finish := Finish.new()
		root.add_child(finish)
		finish.cheap = name == "town_high"
		check(not finish.open(work.path_join("nowhere"), "res://assets/finish"), "A finish out of nothing")
		if not finish.open(work.path_join("finish_" + name), "res://assets/finish"):
			check(false, "No finish for " + name)
			break
		finish.dress(town)
		check(town.open(work.path_join(name)), "No town")
		finish.furnish(town.footing)
		town.fill(Vector3.ZERO)
		finish.fill(Vector3.ZERO)
		check(town.bare().is_empty(), "%s: still bare: %s" % [name, town.bare()])
		check(finish.grove.counts().plants > 20 and finish.fronts.counted.near_triangles > 0, name + ": no trees, or no fronts")
		check("stand-in" in finish.stand_ins(), "It does not say that it is made of stand-ins")
		# A trunk stops whoever walks into it. So does a lamp.
		var things: Dictionary = finish._things
		for kind in ["lamp", "tub"]:
			# Nobody sets tubs before the houses of a school.
			check(things.has(kind) or name == "town_high", "%s: no %s" % [name, kind])
			for row in things.get(kind, []).slice(0, 5):
				var at := Vector3(row[0], row[1], row[2])
				check(town.footing._stands(at - Vector3(1, 0, 0), at, 0.25), "%s: one walks through a %s" % [name, kind])
		if name == "town_high": school(finish, town.footing)
		else: check(finish.grounds == null or finish.grounds.book.is_empty(), "A school out of nothing")
		# A shader of a place asks what lies where by name, and not in a map that the streets are paved by.
		var asks := ShaderMaterial.new()
		asks.shader = Shader.new()
		asks.shader.code = "shader_type spatial;\n#include \"res://addons/anka_world/paving/lies.gdshaderinc\"\nvarying vec3 at;\nvoid vertex() { at = VERTEX; }\nvoid fragment() { if (anka_lies(at.xz) == ANKA_WATER) discard; }"
		check(asks.shader.get_shader_uniform_list().size() == 2 and finish.tell_lies(asks), name + ": nobody says what lies where")
		var lies: Image = (asks.get_shader_parameter("anka_lies_map") as ImageTexture).get_image()
		var frame: Vector4 = asks.get_shader_parameter("anka_lies_frame")
		var roads := 0
		for s in 8:
			var p: Vector3 = town.network().point(0, 2.0 + s)
			roads += int(roundi(lies.get_pixel(int((p.x - frame.x) / frame.z * lies.get_width()), int((p.z - frame.y) / frame.w * lies.get_height())).r * 255.0) == Paving.LIES.find("road"))
		# The pond of 20 by 20 m, where feet know it to be wet, and nowhere else.
		var pond := 0
		var dry := 0
		for i in lies.get_width():
			for j in lies.get_height():
				if roundi(lies.get_pixel(i, j).r * 255.0) != Paving.LIES.find("water"): continue
				pond += 1
				if town.footing.kind(frame.x + (i + 0.5) / lies.get_width() * frame.z, frame.y + (j + 0.5) / lies.get_height() * frame.w) != town.footing.WET: dry += 1
		check(absi(pond - 400) < 45 and dry < 20, "%s: a pond of %d square metres, %d of them dry" % [name, pond, dry])
		# What the ground sends back is the mean of what lies there, and not of what the pack has.
		var sum := Vector3.ZERO
		var squares := 0
		for i in lies.get_width():
			for j in lies.get_height():
				var row = finish.how.ground.rows.get(Paving.LIES[roundi(lies.get_pixel(i, j).r * 255.0)])
				if row == null: continue
				sum += (Paving.linear(row.low) + Paving.linear(row.high)) * 0.5
				squares += 1
		check(finish.land().distance_to(sum / squares) < 0.01, "%s: the ground sends back %s, and by the metre %s" % [name, finish.land(), sum / squares])
		check(roads >= 7 and lies.get_format() == Image.FORMAT_R8, "%s: road in %d of 8 places in a lane" % [name, roads])
		# Lamps by night, rooms too, leaves lit through by day.
		var rig := Rig.new()
		root.add_child(rig)
		rig.setup({})
		finish.sky(rig)
		var glow := []
		for sun in [Vector3(0.3, 0.9, 0.1).normalized(), Vector3(0.3, -0.5, 0.1).normalized()]:
			rig.sun_direction = sun
			rig.update_light()
			finish.light(rig, 12.0 if sun.y > 0.0 else 20.0)
			glow.append([finish.lamps.night, finish.ware.get_shader_parameter("lit"), finish.grove.materials()[0].get_shader_parameter("daylight").length()])
		var open := []
		for hour in [3.0, 11.0]:
			finish.light(rig, hour)
			open.append(finish.fronts._solid.get_shader_parameter("anka_front_open"))
		check(open[0] == 0.0 and open[1] > 0.5, "Shutters do not know the hour: %s" % [open])
		check(glow[0][0] == 0.0 and glow[1][0] == 1.0 and glow[1][1] > 1.0 and glow[0][2] > glow[1][2] * 5.0, "Light does not follow the hour: %s" % [glow])
		var wet := Wet.new()
		finish.weather(wet)
		wet.step(1.0, 0.8, true)
		finish.weather(wet)
		check(finish.paving.materials()[0].get_shader_parameter("wet") == 0.8 and finish.fronts._shell.get_shader_parameter("anka_front_wet") == 0.8, "Rain does not wet the street")
		check(finish.paving.materials()[0].get_shader_parameter("anka_field_far") != null, "The ground knows no sky")
		# People, scooters and cars come alive, stand clear of each other, and say who made them.
		if name == "town_left":
			var life := Life.new()
			root.add_child(life)
			var what: Dictionary = finish.life(null, "res://assets", "res://assets/cars/model_y")
			check(what.bikes.size() == DirAccess.get_directories_at("res://assets/bikes").size() and what.bikes and what.cars.size() > 3 and not what.cars.has("res://assets/cars/model_y"), "Who is there: %s" % [what.cars])
			what.cars = what.cars.filter(func(c): return c.ends_with("vf3") or c.ends_with("e34"))
			what.how = what.how.merged({"vehicles": 12, "walkers": 12}, true)
			# Cars that a photograph shows belong to the same owner as the rows by the hour, which leave their places free.
			var probe := Life.new()
			root.add_child(probe)
			probe.setup(town, what)
			probe.fill(Vector3.ZERO, 0.0)
			var place: Transform3D = probe.parked.cars[0].at if probe.parked.cars else Transform3D(Basis(), town.network().point(0, 12.0) + Vector3(2.6, 0, 0))
			probe.free()
			what.stood = [{"at": [place.origin.x, place.origin.z], "yaw": place.basis.get_euler().y, "car": "vinfast_vf3", "paint": "#123456"}, {"at": [0, 0], "yaw": 0.0, "car": "none such"}]
			check(life.setup(town, what), "Nobody comes alive")
			life.fill(Vector3.ZERO, 4.0)
			life.hour(12.0)
			var shown := life.fleet.standing.filter(func(row): return row.at.origin.distance_to(place.origin) < 2.0)
			check(life.stood.size() == 1 and shown.size() == 1 and shown[0].get("paint") == "#123456" and town.footing.blocks.has("life beside 0"), "A measured car is drawn or stands in the way %d times" % shown.size())
			check(life.traffic.net.lanes.any(func(row): return row.has("beside")), "The traffic does not know who stands at the kerb")
			for i in 200: life.think(0.05, Vector3.ZERO)
			check(life.strollers.people.size() > 5 and life.traffic.vehicles.size() > 4 and life.fleet.standing.size() > 0, "%d walk, %d drive, %d stand" % [life.strollers.people.size(), life.traffic.vehicles.size(), life.fleet.standing.size()])
			var moved := life.strollers.people.filter(func(p): return p.speed > 0.3).size()
			check(moved > 2, "Only %d of them walk" % moved)
			check("Rocketbox" in life.credits(), "Nobody is thanked for the people")
			life.free()
			# The same town without anything to put there stays as it was.
			var empty := Life.new()
			root.add_child(empty)
			check(empty.setup(town, {"camera": null}), "A town without assets breaks it")
			empty.fill(Vector3.ZERO, 1.0)
			empty.think(0.1, Vector3.ZERO)
			empty.free()
		for node in [finish, town, rig]: node.free()
	# Cars that keep to the road have all wheels on it, and stay away where there is no room.
	for name in ["town_laid", "town_right"]:
		var town := Town.new()
		root.add_child(town)
		town.open(work.path_join(name))
		var parked := Parked.new()
		parked.on_road = true
		parked.setup(town.network(), town.footing, 7, {"residential": 0.9}, [{"length": 4.3, "width": 1.8, "share": 1.0, "model": 0}])
		parked.follow(Vector3.ZERO, true)
		check(parked.cars.size() > 3 if name == "town_laid" else parked.cars.is_empty(), "%s: %d cars at the kerb" % [name, parked.cars.size()])
		for car in parked.cars: check(absf(car.at.basis.x.y) < 0.05, "A car climbs the kerb")
		# By day some are out, the same ones each time, and nobody drives off before one's eyes.
		if name == "town_laid":
			var night := parked.cars.size()
			parked.full = 0.5
			parked.unseen = func(_at): return false
			parked.follow(Vector3.ZERO, true)
			check(parked.cars.size() == night, "A car vanished while somebody looked")
			parked.unseen = func(_at): return true
			parked.follow(Vector3.ZERO, true)
			var day := parked.cars.map(func(c): return c.id)
			parked.follow(Vector3.ZERO, true)
			check(day.size() < night and day.size() > 0 and day == parked.cars.map(func(c): return c.id), "%d of %d cars by day" % [day.size(), night])
		# Far houses throw the shadows of boxes: one quad for each wall, inside it, and the strips throw none.
		var fronts: Node3D = load("res://addons/anka_world/fronts/fronts.gd").new()
		root.add_child(fronts)
		fronts.shade = 40.0
		fronts.boxes(town.footing.outlines)
		var quads := 0
		for node in fronts.get_children():
			if node is MeshInstance3D and node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY: quads += node.mesh.surface_get_array_index_len(0) / 6
		check(quads == town.footing.outlines.size() / 5 and quads > 20, "%d quads for %d walls" % [quads, town.footing.outlines.size() / 5])
		fronts.free()
		town.free()
	# Without one the town says so.
	var plain := Town.new()
	root.add_child(plain)
	plain.materials = {"road": StandardMaterial3D.new()}
	plain.open(work.path_join("town_left"))
	plain.fill(Vector3.ZERO)
	check(plain.bare().has("road") and plain.bare().has("pavement") and plain.bare().has("wall"), "A bare town passes for finished: %s" % [plain.bare()])
	plain.free()
	await process_frame
	print("ANKA FINISH OK" if ok else "ANKA FINISH FAILED")
	quit(0 if ok else 1)
