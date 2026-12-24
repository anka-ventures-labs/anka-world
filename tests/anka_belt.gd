extends SceneTree
# The belt of a belt-fed gun in two unlike cases: a light one of 200 that comes up from the left and hangs when its end is out, and a heavy
# slow one of 12 without points that comes in from the right, on a gun that is turned, leaning and high up. Headless. Both are invented.
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Belt := preload("res://addons/anka_world/weapons/belt.gd")
const RATES := [1.0 / 24.0, 1.0 / 60.0, 1.0 / 144.0, 0.15, 3.0] # the last ones are a machine that stutters and a single long stall
const LIGHT := {
	"feed": {"rounds": 200, "bolt_time": 0.08, "reload_time": 6.0, "self_loading": true, "modes": [0, 1, 3]},
	"case": [[0, 0.0048], [0.036, 0.0046], [0.045, 0.0032]],
	"belt": {"pitch": 0.0125, "path": [[0, 0.016, -0.07], [-0.03, 0.015, -0.07], [-0.055, -0.005, -0.07], [-0.06, -0.04, -0.07], [-0.05, -0.08, -0.07]],
		"free": [1, 3], "hang": [[0, 0.016, -0.07], [-0.03, 0.015, -0.07], [-0.045, 0, -0.07], [-0.05, -0.05, -0.07], [-0.05, -0.1, -0.07]],
		"bullet": [[0.044, 0.0029], [0.05, 0.0025], [0.057, 0.0004]], "tip": {"from": 0.053, "colour": [0.1, 0.3, 0.1]},
		"link": {"from": 0.01, "wide": 0.018, "at": [0.04, 0, -0.07], "away": [1.0, 0, 0]}, "leave": [0.1, 0.2], "enter": [0.6, 0.75]}}
const HEAVY := {
	"feed": {"rounds": 12, "bolt_time": 0.13, "reload_time": 2.0, "self_loading": true, "modes": [0, 1, 3]},
	"case": [[0, 0.01], [0.07, 0.0095], [0.1, 0.0068]],
	"belt": {"pitch": 0.027, "path": [[0, 0, 0.1], [0.06, 0.01, 0.1], [0.12, -0.05, 0.1], [0.13, -0.2, 0.1]], "shake": 0.004,
		"link": {"from": 0.02, "wide": 0.04, "at": [-0.05, 0, 0.1]}}}
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func near(a: float, b: float, by: float, label: String) -> void:
	check(absf(a - b) <= by, "%s: %.6f, not %.6f" % [label, a, b])


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	Engine.physics_ticks_per_second = 1000
	var turned := Transform3D(Basis(Vector3.UP, 2.1) * Basis(Vector3.RIGHT, 0.5), Vector3(300, 1500, -80))
	for case in [[LIGHT, Transform3D.IDENTITY, "light"], [HEAVY, turned, "heavy"]]:
		looks(case[0], case[2])
		same_at_any_rate(case[0], case[2])
		one_place_a_shot(case[0], case[2])
		runs_out(case[0], case[2])
		changed(case[0], case[2])
		settles(case[0], case[2])
		await falls(case[0], case[1], case[2])
	hangs()
	others()
	if not failed: print("ANKA BELT OK")
	quit(int(failed))


func step(gun: RefCounted, belt: MultiMeshInstance3D, seconds: float, dt := 0.01) -> void:
	for i in maxi(roundi(seconds / dt), 1):
		gun.tick(minf(dt, seconds))
		belt.tick(minf(dt, seconds))


# A round is as long as it should be, its point is in front, its case and its link face outward.
func looks(sheet: Dictionary, label: String) -> void:
	var mesh := Belt.round_mesh(sheet.case, sheet.belt)
	var bullet: Array = sheet.belt.get("bullet", [])
	var long: float = bullet[-1][0] if bullet else sheet.case[-1][0]
	near(mesh.get_aabb().position.z, sheet.case[-1][0] / 2.0 - long, 1e-5, label + ": where its point is")
	near(mesh.get_aabb().end.z, sheet.case[-1][0] / 2.0, 1e-5, label + ": where its base is")
	check(mesh.get_surface_count() == (4 if bullet else 2), label + ": brass, copper, paint and steel, as far as it has them")
	var link := Belt.link_mesh(sheet.case, sheet.belt)
	near(link.get_aabb().size.x, sheet.belt.pitch + 2.0 * (sheet.case[0][1] + 0.0004), 2e-4, label + ": the link reaches round two rounds")
	near(link.get_aabb().size.z, sheet.belt.link.wide, 1e-5, label + ": how wide it is")
	near(link.get_aabb().end.z, sheet.case[-1][0] / 2.0 - sheet.belt.link.from, 1e-5, label + ": how far from the base")
	var data := link.surface_get_arrays(0)
	for i in range(0, data[Mesh.ARRAY_VERTEX].size(), 3):
		var a: Vector3 = data[Mesh.ARRAY_VERTEX][i]
		var way: Vector3 = (data[Mesh.ARRAY_VERTEX][i + 2] - a).cross(data[Mesh.ARRAY_VERTEX][i + 1] - a)
		check(way.dot(data[Mesh.ARRAY_NORMAL][i]) > 0.0, label + ": the link's front is outside")


# In the first stroke, in the middle of automatic fire and later, and a burst of three that is over: the same belt after 24, 60 and 144 frames a second.
func same_at_any_rate(sheet: Dictionary, label: String) -> void:
	for case in [[0.05, 0], [0.35, 0], [0.83, 0], [0.31, 2]]:
		var part: float = case[0]
		var first: Array[Transform3D] = []
		var fed := 0
		for dt: float in RATES:
			var gun := Action.new(sheet)
			var belt := Belt.new(gun, sheet)
			gun.mode = case[1]
			gun.trigger()
			var left := part
			while left > 1e-9:
				var now := minf(dt, left)
				gun.tick(now)
				belt.tick(now)
				left -= now
			var here: Array[Transform3D] = belt.places.duplicate()
			if first.is_empty():
				first = here
				fed = gun.shots
			check(here.size() == first.size() and gun.shots == fed, "%s after %.2f s: %d rounds at %.0f a second, %d at 24" % [label, part, here.size(), 1.0 / dt, first.size()])
			for i in mini(here.size(), first.size()):
				check(here[i].origin.distance_to(first[i].origin) < 2e-5 and here[i].basis.is_equal_approx(first[i].basis),
						"%s after %.2f s at %.0f a second: round %d is %.3f mm off" % [label, part, 1.0 / dt, i, here[i].origin.distance_to(first[i].origin) * 1000.0])
			belt.free()


# One shot moves all by one place, without a jump, and nothing but the belt's own length lies between two rounds.
func one_place_a_shot(sheet: Dictionary, label: String) -> void:
	var gun := Action.new(sheet)
	gun.mode = 1
	var belt := Belt.new(gun, sheet)
	var pitch: float = sheet.belt.pitch
	var before: Array[Transform3D] = belt.places.duplicate()
	check(before.size() == mini(gun.magazine, floori(belt.length() / pitch) + 1), "%s: all places are taken, %d" % [label, before.size()])
	check(before[0].origin.distance_to(Belt._point(sheet.belt.path[0])) < 1e-6, label + ": the next one lies ready")
	near(before[0].basis.x.dot((Belt._point(sheet.belt.path[1]) - Belt._point(sheet.belt.path[0])).normalized()), 1.0, 0.03, label + ": and the belt goes on towards the box")
	for i in before.size() - 1:
		near(before[i].origin.distance_to(before[i + 1].origin), pitch, 0.04 * pitch, "%s: from round %d to the next" % [label, i])
		check(before[i].basis.x.dot((before[i + 1].origin - before[i].origin).normalized()) > 0.999, "%s: the link of round %d points to the next" % [label, i])
		check(before[i].basis.is_conformal() and before[i].basis.determinant() > 0.99 and before[i].basis.z.z > 0.99, "%s: round %d points ahead" % [label, i])
	gun.trigger()
	gun.release()
	var last := before
	var worst := 0.0
	var fed := [0]
	gun.fed.connect(func(): fed[0] += 1)
	for i in roundi(sheet.feed.bolt_time / 0.001) + 20:
		var had: int = fed[0]
		gun.tick(0.001)
		belt.tick(0.001)
		var now: Array[Transform3D] = belt.places.duplicate()
		# What was the second round is the first from the moment the first is gone.
		var by: int = fed[0] - had
		for k in mini(now.size(), last.size() - by): worst = maxf(worst, now[k].origin.distance_to(last[k + by].origin))
		last = now
	check(fed[0] == 1 and gun.shots == 1, label + ": one shot, one round")
	check(worst < pitch * 0.06 + 0.001, "%s: it went %.2f mm in a millisecond" % [label, worst * 1000.0])
	step(gun, belt, 2.0)
	var after: Array[Transform3D] = belt.places.duplicate()
	for i in mini(after.size(), before.size()): check(after[i].origin.distance_to(before[i].origin) < 1e-6, "%s: place %d is taken by the next" % [label, i])
	# Half way through the stroke they are half way there.
	gun.trigger()
	gun.release()
	gun.tick(sheet.feed.bolt_time * 0.45)
	belt.tick(1e-6)
	near(belt.places.duplicate()[1].origin.distance_to(before[1].origin), pitch / 2.0, 0.05 * pitch, label + ": half a place in the middle of the stroke")
	belt.free()


# To the last round: as many as there are, and never one more or less than the gun has.
func runs_out(sheet: Dictionary, label: String) -> void:
	var gun := Action.new(sheet)
	var belt := Belt.new(gun, sheet)
	var full := belt.places.size()
	gun.magazine = mini(gun.magazine, 9)
	gun.trigger()
	var fewest: int = full
	for i in 400:
		gun.tick(0.01)
		belt.tick(0.01)
		check(belt.places.size() <= gun.magazine and belt.places.size() >= mini(gun.magazine, full) - 1, "%s: %d are drawn of %d" % [label, belt.places.size(), gun.magazine])
		check(belt.places.size() <= fewest, label + ": it only gets shorter")
		fewest = belt.places.size()
	check(gun.count() == 0 and belt.places.size() == 0 and belt.multimesh.visible_instance_count == 0, label + ": nothing is left")
	belt.free()


# The box is changed: the old belt goes, nothing is there for a while, the new one comes. Half full, with three left, empty, and at the wrong moment.
func changed(sheet: Dictionary, label: String) -> void:
	for left: int in [mini(60, sheet.feed.rounds - 2), 3, 0]:
		for dt: float in RATES:
			var gun := Action.new(sheet, left, false)
			var belt := Belt.new(gun, sheet)
			var full: int = floori(belt.length() / sheet.belt.pitch) + 1
			check(belt.places.size() == mini(left, full), "%s: %d of %d" % [label, belt.places.size(), left])
			gun.reload(500)
			belt.tick(0.0)
			check(belt.places.size() == mini(left, full), "%s with %d: still there when the hand goes to it, %d" % [label, left, belt.places.size()])
			var leave: Array = sheet.belt.get("leave", [0.1, 0.2])
			var enter: Array = sheet.belt.get("enter", [0.65, 0.8])
			var seen := belt.places.size()
			var time := 0.0
			var gone := false
			var halves := 0
			while gun.doing != "" and time < 20.0:
				gun.tick(dt)
				belt.tick(dt)
				time += dt
				if gun.doing != "reload": continue
				if gun.phase() < enter[0]:
					check(belt.places.size() <= seen, label + ": the old one only goes")
				if gun.phase() > leave[1] and gun.phase() < enter[0]:
					gone = true
					check(belt.places.size() == 0, "%s with %d: %d rounds without a box" % [label, left, belt.places.size()])
				if gun.phase() > enter[0] and belt.places.size() > 0 and belt.places.size() < mini(full, gun.coming): halves += 1
				if gun.phase() > enter[1]: check(belt.places.size() == mini(full, gun.coming), label + ": the new one is in before the end")
				seen = belt.places.size()
			check(gone or dt > 1.0, label + ": there was a time without")
			check(halves > 2 or dt > 0.05, label + ": the new one is drawn out bit by bit")
			step(gun, belt, 2.0, minf(dt, 1.0))
			check(belt.places.size() == mini(full, gun.magazine) and gun.doing == "", "%s with %d: %d at the end of %d" % [label, left, belt.places.size(), gun.magazine])
			belt.free()
	# Pulled, reloaded, pulled again: what the gun does not do the belt does not do either. A loaded game shows what it holds.
	var gun := Action.new(sheet)
	var belt := Belt.new(gun, sheet)
	gun.trigger()
	gun.reload(500)
	gun.trigger()
	step(gun, belt, 0.02)
	gun.release()
	step(gun, belt, 2.0)
	check(belt.places.size() == mini(floori(belt.length() / sheet.belt.pitch) + 1, gun.magazine), label + ": hands that hurry")
	var kept: Dictionary = gun.saved()
	kept.magazine = 2
	gun.restore(kept)
	belt.tick(0.01)
	check(belt.places.size() == 2, label + ": a loaded game")
	belt.free()


# It shakes with the shots, never far, and comes to rest exactly where it was. Then it does nothing at all.
func settles(sheet: Dictionary, label: String) -> void:
	var gun := Action.new(sheet)
	var belt := Belt.new(gun, sheet)
	var most := 0.0
	var all := 0.0
	gun.trigger()
	for i in 60:
		gun.tick(0.01)
		belt.tick(0.01)
		most = maxf(most, belt.shake.length())
		all += belt.shake.length()
	var each: float = sheet.belt.get("shake", 0.002)
	check(most > each * 0.4 and most < each * 3.0, "%s: it shakes by %.2f mm" % [label, most * 1000.0])
	check(all / 60.0 > each * 0.15, label + ": all the time")
	gun.release()
	step(gun, belt, 3.0)
	check(belt.shake == Vector2.ZERO, label + ": and comes to rest")
	belt.places[0] = Transform3D.IDENTITY
	belt.tick(0.01)
	check(belt.places[0] == Transform3D.IDENTITY, label + ": at rest nothing is done")
	belt.free()


# A link for each round that went in. It starts at its place on the gun, however that is held, and falls to the ground.
func falls(sheet: Dictionary, place: Transform3D, label: String) -> void:
	var ground := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(30, 1, 30)
	ground.add_child(shape)
	root.add_child(ground)
	ground.global_position = place.origin + Vector3.DOWN * 1.9
	var model := Node3D.new()
	root.add_child(model)
	model.global_transform = place
	var gun := Action.new(sheet)
	var belt := Belt.new(gun, sheet)
	model.add_child(belt)
	root.add_child(belt.links)
	await physics_frame
	await physics_frame
	var space := root.world_3d.direct_space_state
	var fed := [0]
	var rings := [0]
	gun.fed.connect(func(): fed[0] += 1)
	belt.links.landed.connect(func(_at, _speed): rings[0] += 1)
	gun.trigger()
	gun.release()
	gun.mode = 1
	gun.trigger()
	while fed[0] == 0:
		gun.tick(0.01)
		belt.tick(0.0, space)
	near(belt.links.places[0].origin.distance_to(place * Belt._point(sheet.belt.link.at)), 0.0, 1e-3, label + ": where the first link leaves")
	var way: Vector3 = belt.links.away
	belt.tick(0.02, space)
	check((belt.links.places[0].origin - place * Belt._point(sheet.belt.link.at)).dot(place.basis * way) > 0.0, label + ": and to which side")
	gun.mode = 0
	gun.trigger()
	for i in 60:
		gun.tick(0.01)
		belt.tick(0.01, space)
	gun.release()
	for i in 400:
		gun.tick(0.01)
		belt.tick(0.01, space)
	check(fed[0] > 3 and belt.links.multimesh.visible_instance_count == fed[0], "%s: %d links for %d rounds" % [label, belt.links.multimesh.visible_instance_count, fed[0]])
	check(rings[0] >= fed[0] and belt.links.flying() == 0, label + ": all came down")
	for i in fed[0]: near(belt.links.places[i].origin.y, place.origin.y - 1.4, 0.03, label + ": and lie on the ground")
	# A gun that is put away drops nothing.
	model.hide()
	var were: int = belt.links.multimesh.visible_instance_count
	gun.trigger()
	gun.release()
	step(gun, belt, 0.3)
	check(belt.links.multimesh.visible_instance_count == were, label + ": put away")
	var links: Node = belt.links
	belt.links.free()
	check(not is_instance_valid(links), "gone")
	model.free()
	ground.free()


# The end of the belt lets go of the box and hangs. Bit by bit, and not before it is out.
func hangs() -> void:
	var gun := Action.new(LIGHT)
	var belt := Belt.new(gun, LIGHT)
	var x := []
	for rounds in [30, 13, 7, 5, 4, 3]:
		gun.magazine = rounds
		belt.tick(1.0)
		var at: Vector3 = belt.places[-1 if rounds < 8 else 5].origin
		x.append(absf(at.x - Belt._at(belt._path, 0.0125 * (mini(rounds, 6) - 1 if rounds >= 8 else rounds - 1)).x))
	check(x[0] == 0.0 and x[1] < 1e-7, "whole, it lies in its path")
	check(x[2] > 0.002 and x[3] > 0.002, "short, it hangs: %s" % [x])
	belt.free()


# Belts put nowhere leave nothing behind.
func others() -> void:
	var gun := Action.new(LIGHT)
	var belt := Belt.new(gun, LIGHT)
	var links: Node = belt.links
	belt.free()
	check(not is_instance_valid(links), "its links go with it")
	gun.trigger()
	for i in 20: gun.tick(0.01) # and the gun does not mind
