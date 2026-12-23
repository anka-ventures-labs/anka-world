extends SceneTree
# Throws a dressed grenade or fires a dressed launcher through the whole chain: hand or trigger, flight, bounces, burst, blast, smoke
# and sound. What is done follows from the data sheet. With `throw` and no `feed` it is thrown by hand, once seen from the eye and
# once from beside it, and one that `sticks` goes on a wall and is set off. With both it is a launcher: a shot at a wall 40 m away,
# a reload, a second shot seen from the wall. Records it, sound included:
#   godot --path . --audio-driver Dummy --fixed-fps 30 --write-movie OUT.avi --script tests/anka_thrown_range.gd -- MODEL.gltf SHEET.json SOUND
# SOUND is the bang's name in assets/sounds/guns. The nodes used: `Pin` and `Lever` of a grenade, `Round`, `Muzzle`, `Eye`, `Ejection` and
# `Vent` of a launcher. Long smoke is played ten times as fast. Fails if places, times, shares, bounces, cases or the smoke do not add up.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Recoil := preload("res://addons/anka_world/weapons/recoil.gd")
const Cases := preload("res://addons/anka_world/weapons/cases.gd")
const Flash := preload("res://addons/anka_world/weapons/flash.gd")
const Thrown := preload("res://addons/anka_world/weapons/thrown.gd")
const Blast := preload("res://addons/anka_world/weapons/blast.gd")
const Burst := preload("res://addons/anka_world/weapons/burst.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Voices := preload("res://addons/anka_world/audio/voices.gd")
const DT := 1.0 / 30.0
const HEAD := Vector3(0, 1.6, 0)
const FAR := 40.0 # metres to the wall a launcher shoots at
const NEAR := 3.2 # and to the one something sticks to
const PEOPLE := 2 # their collision layer
const ROW := [0.15, 0.3, 0.5, 0.75, 0.95, 1.15] # where the bodies stand, as shares of the blast's radius. The last is out of it
const SPARE := 5
var sheet: Dictionary
var bang := ""
var model: Node3D
var camera := Camera3D.new()
var voices := Voices.new()
var thrown := Thrown.new()
var bursts: Array[Burst] = []
var row: Array[CollisionObject3D] = []
var coming := [] # sounds on their way to the ear: [time, name, level, place]
var time := 0.0
var count := {"flown": 0, "off": 0, "bounces": 0, "cases": 0, "stuck": 0}
var last := {} # how the last one went off: item, at, normal, time
var failed := false


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func solid(size: Vector3, at: Vector3, colour: Color) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	var mesh := BoxMesh.new()
	mesh.size = size
	body.add_child(shape)
	body.add_child(painted(mesh, colour))
	body.position = at
	root.add_child(body)


func painted(mesh: Mesh, colour: Color) -> MeshInstance3D:
	var seen := MeshInstance3D.new()
	seen.mesh = mesh
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 0.9
	seen.material_override = paint
	return seen


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if args.size() != 3 or doc.append_from_file(args[0], state) != OK:
		push_error("Give a model, a data sheet and the name of a sound.")
		quit(1)
		return
	sheet = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	bang = args[2]
	var launcher: bool = sheet.has("feed")
	build()
	var bank := Bank.open("res://assets/sounds/guns/sounds.json", "res://assets/sounds/guns/sounds.bin")
	for name in [bang, sheet.get("shot"), sheet.get("loop")]: check(name == null or bank.clips.has(name), "no recording %s" % name)
	root.add_child(voices)
	voices.setup(bank, 24)
	voices.listener = HEAD
	Bank.protect()
	model = doc.generate_scene(state) as Node3D
	root.add_child(model)
	smooth(model)
	camera.near = 0.02
	camera.fov = 45
	root.add_child(camera)
	camera.make_current()
	thrown.mask = 1 # the bodies are only there for the blast
	thrown.bounced.connect(func(_item, at, speed):
		count.bounces += 1
		if speed > 0.8: hear("grenade_bounce", lerpf(50.0, 66.0, minf(speed / 8.0, 1.0)), at))
	thrown.stuck.connect(func(_item, hit):
		count.stuck += 1
		hear("grenade_bounce", 52.0, hit.position))
	thrown.went_off.connect(go_off)
	thrown.lost.connect(func(_item): check(false, "it fell out of the world"))
	await physics_frame
	await physics_frame
	if launcher: await launch()
	else:
		await by_hand("eye")
		await by_hand("beside")
	print(count)
	check(count.off == 2 and count.flown == 2, "two went out and two went off")
	if failed:
		quit(1)
		return
	print("ANKA THROWN RANGE OK")
	quit()


func build() -> void:
	root.msaa_3d = Viewport.MSAA_4X
	solid(Vector3(120, 1, 120), Vector3(0, -0.5, -35), Color(0.36, 0.35, 0.33))
	for i in 14: # a line across the ground every 5 m, to see how far and how fast
		var line := BoxMesh.new()
		line.size = Vector3(30, 0.004, 0.06)
		var seen := painted(line, Color(0.62, 0.6, 0.55))
		seen.position.z = -5.0 * i
		root.add_child(seen)
	var paint := Color(0.42, 0.36, 0.28)
	if sheet.has("feed"): solid(Vector3(14, 7, 0.3), Vector3(0, 3.5, -FAR - 0.15), paint)
	elif sheet.throw.get("sticks", false): solid(Vector3(8, 4, 0.3), Vector3(0, 2, -NEAR - 0.15), paint)
	for share in ROW:
		var body := StaticBody3D.new()
		body.collision_layer = PEOPLE
		var shape := CollisionShape3D.new()
		shape.shape = CapsuleShape3D.new()
		shape.shape.radius = 0.25
		shape.shape.height = 1.8
		var mesh := CapsuleMesh.new()
		mesh.radius = 0.25
		mesh.height = 1.8
		body.add_child(shape)
		body.add_child(painted(mesh, Color(0.2, 0.28, 0.42)))
		body.visible = sheet.blast.radius > 0.0
		body.position.y = -50.0
		root.add_child(body)
		row.append(body)
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup()
	rig.sun_direction = Vector3(0.6, 0.5, 0.45).normalized()
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 40.0
	rig.update_light()
	rig.update_sky()
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)


# As in anka_weapons_range.gd: a file read while running has no smaller pictures.
func smooth(of: Node3D) -> void:
	for part: MeshInstance3D in of.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var surface := part.mesh.surface_get_material(i) as BaseMaterial3D
			surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			for slot in [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_NORMAL, BaseMaterial3D.TEXTURE_ROUGHNESS,
					BaseMaterial3D.TEXTURE_METALLIC, BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION]:
				var picture := surface.get_texture(slot)
				if not picture or picture.get_image().has_mipmaps(): continue
				var image := picture.get_image()
				image.generate_mipmaps(slot == BaseMaterial3D.TEXTURE_NORMAL)
				surface.set_texture(slot, ImageTexture.create_from_image(image))


# A sound takes its time over the distance.
func hear(name: String, level: float, at: Vector3) -> void:
	coming.append([time + at.distance_to(HEAD) / 343.0, name, level, at])


func show_part(name: String, on: bool) -> void:
	var part := model.find_child(name, true, false) as Node3D
	if part: part.visible = on


func space() -> PhysicsDirectSpaceState3D:
	return root.world_3d.direct_space_state


# One frame of everything that is in the air.
func turn_page(fast := 1.0) -> void:
	thrown.tick(DT, space())
	for burst in bursts.duplicate():
		if burst.has_meta("drawn"): burst.tick(DT * fast)
		else: burst.set_meta("drawn", true) # its first frame holds the flash
	for sound in coming.duplicate():
		if time < sound[0]: continue
		voices.play(sound[1], sound[2], sound[3])
		coming.erase(sound)
	await process_frame
	await physics_frame
	time += DT


func burst_at(settings: Dictionary, at: Vector3, normal: Vector3) -> Burst:
	var burst := Burst.new(settings, 5 + count.off)
	burst.keep = true
	burst.wind = Vector3(-0.1, 0, 0)
	root.add_child(burst)
	burst.go(at, normal)
	burst.set_process(false) # `turn_page` runs it, so that the clock of the range counts
	bursts.append(burst)
	return burst


func go_off(item: Dictionary, at: Vector3, normal: Vector3) -> void:
	count.off += 1
	last = {"item": item, "at": at, "normal": normal, "time": item.steps * Thrown.STEP}
	last.burst = burst_at(sheet.burst, at, normal)
	hear(bang, 93.0 if sheet.blast.radius > 0.0 else 72.0, at)
	feel(at)


# Bodies in half a ring round the place where it will go off, on this side of a wall, none behind another.
func stand(end: Vector3) -> void:
	for i in row.size():
		var way := Vector3(1, 0, 0).rotated(Vector3.UP, -lerpf(0.15, PI - 0.15, float(i * 5 % 6) / 5.0))
		var at: Vector3 = end + way * (ROW[i] * sheet.blast.radius + 0.25)
		if sheet.has("feed"): at.z = maxf(at.z, end.z + 0.35) # clear of the wall
		row[i].position = Vector3(at.x, 0.9, at.z)


func feel(at: Vector3) -> void:
	var blast: Dictionary = sheet.blast
	if blast.radius <= 0.0: return
	var felt := Blast.reach(space(), at, blast, PEOPLE)
	var shares := []
	for i in row.size():
		var mine := felt.filter(func(f): return f.collider == row[i])
		var share: float = mine[0].share if mine else 0.0
		shares.append(snappedf(share, 0.01))
		# By hand: from the nearest point of the upright capsule's box.
		var far := at.distance_to(at.clamp(row[i].position - Vector3(0.25, 0.9, 0.25), row[i].position + Vector3(0.25, 0.9, 0.25)))
		var want := clampf((blast.radius - far) / (blast.radius - blast.core), 0.0, 1.0)
		check(absf(share - want) < 0.1, "the body %.1f m away feels %.2f, not %.2f" % [far, share, want])
	print("blast felt at ", ROW.map(func(r): return "%.1f m" % (r * blast.radius)), ": ", shares, ", by the thrower: ",
		snappedf(Blast.fall(at.distance_to(HEAD), blast), 0.01))
	if blast.has("behind"):
		var there := Transform3D(Basis.IDENTITY, HEAD).looking_at(at)
		var away := there.rotated_local(Vector3.UP, PI)
		print("flash in the thrower's eye: %.2f, with the back to it %.2f" % [Blast.dazzle(space(), at, there, blast, [], 1), Blast.dazzle(space(), at, away, blast, [], 1)])


# The model's bounds in the world, from its corners and not from boxes round boxes.
func bounds() -> AABB:
	var box := AABB()
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if not part.is_visible_in_tree(): continue
		for i in part.mesh.get_surface_count():
			for corner in part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				var at := part.global_transform * (corner as Vector3)
				box = AABB(at, Vector3.ZERO) if box == AABB() else box.expand(at)
	return box


func by_hand(view: String) -> void:
	var throw: Dictionary = sheet.throw
	var sticks: bool = throw.get("sticks", false)
	var hold := Vector3(0.13, -0.1, -0.36)
	var away := Vector3(0.24, 0.05, 0.05)
	var free := Vector3(0.22, 0.08, -0.45)
	var turn := Basis(Vector3.UP, 0.5) * Basis(Vector3.RIGHT, 0.15)
	var from := Transform3D(turn, HEAD + free)
	var way := Vector3(-free.x, 0, -20).normalized()
	# Where it will end: the aiming line of a game must not lie.
	var life: float = throw.get("fuse", 4.0)
	var end := thrown.path(from, way, throw, life, space())[-1]
	stand(end)
	await physics_frame # so that the blast finds the bodies where they stand now
	await physics_frame
	show_part("Pin", true)
	show_part("Lever", true)
	model.visible = true
	last = {}
	var item := {}
	var begin := time
	var landed := -1.0
	var bounces: int = count.bounces
	var big := 0.0
	if sheet.burst.has("smoke"): big = pow(sheet.burst.smoke.volume * 3.0 / (2.0 * PI), 1.0 / 3.0)
	var wide := maxf(big, sheet.burst.get("dust", {}).get("wide", 0.0))
	var top := 0.0
	var thick := 0.0
	var hiss := 0.0
	var lay := false
	var loop: String = sheet.get("loop", "")
	while true:
		var t := time - begin
		if item.is_empty():
			var back := smoothstep(0.95, 1.25, t) - smoothstep(1.25, 1.4, t)
			var out := smoothstep(1.25, 1.4, t)
			model.global_transform = Transform3D(turn * Basis(Vector3.RIGHT, 0.6 * back), HEAD + hold.lerp(free, out).lerp(away, back))
			if t > 0.7: show_part("Pin", false)
			if t >= 1.4:
				show_part("Lever", false)
				item = thrown.throw(from, way, throw)
				count.flown += 1
		var fast := 1.0
		if last:
			if last.item.state != "gone": last.burst.global_position = last.item.at
			var smoke: Dictionary = sheet.burst.get("smoke", {})
			if smoke and smoke.pour > 5.0 and time - landed > 1.5: fast = 10.0
		await turn_page(fast)
		if item:
			if item.state == "stuck" and t > 3.2 and last.is_empty(): thrown.set_off(item)
			model.global_transform = item.place
			model.visible = item.state != "gone"
			if item.state in ["resting", "stuck"] and not lay:
				lay = true
				# On the ground or the wall it touches, neither in it nor above it.
				var box := bounds()
				var gap := box.position.y if item.state == "resting" else box.position.z + NEAR
				print("it lies %.1f mm off what it lies on, %s" % [gap * 1000.0, item.state])
				check(absf(gap) < 0.012, "it lies %.3f m off" % gap)
		if last and landed < 0.0:
			landed = time
			print("%s: went off %.3f s and %.2f m after the throw, %.0f mm from where the line said, %d bounces" % [view, last.time,
				Vector2(last.at.x, last.at.z).distance_to(Vector2(from.origin.x, from.origin.z)), last.at.distance_to(end) * 1000.0, count.bounces - bounces])
			check(last.at.distance_to(end) < 0.01, "it goes where the aiming line said")
			check(sticks or absf(last.time - life) < 0.01, "it goes off with its fuse")
			check(sticks or count.bounces > bounces, "it bounces")
			check(model.visible == throw.get("stays", false), "what went off is gone, what pours lies there")
			var pin := model.find_child("Pin", true, false) as Node3D
			check(pin == null or not pin.visible, "it flew with its pin")
		if last:
			var clock: float = last.burst.clock
			if last.burst.visible:
				for p in last.burst.puffs:
					if p.kind == 0 and p.alpha > 0.05: top = maxf(top, last.at.y + p.at.y + p.radius * 0.6)
				thick = maxf(thick, last.burst.veil(last.at + Vector3(-30, 1.2, 0), last.at + Vector3(30, 1.2, 0)))
			if loop and clock < sheet.burst.smoke.pour and time > hiss:
				hiss = time + 3.8
				voices.play(loop, 62.0, last.at)
			var full: bool = view == "beside" and fast > 1.0
			if time - landed > (3.5 if fast == 1.0 or not full else 1e3) or not last.burst.visible: break
		look(view, item, end, wide, life - (t - 1.4) if not sticks else (1.0 if last.is_empty() else 0.0))
	if sheet.burst.has("smoke") and view == "beside":
		var full: float = big * (1.0 if last.normal != Vector3.ZERO else pow(0.5, 1.0 / 3.0))
		print("smoke: %.1f m high, half a ball of its volume is %.1f, hides %.2f at the most" % [top, full, thick])
		check(top > full and top < full * 2.2, "the smoke is as high as its volume asks for: %.2f times" % (top / full))
		check(thick > sheet.burst.smoke.dense * 0.7, "the smoke hides what is behind it")
	for burst in bursts: burst.free()
	bursts.clear()
	if item.state != "gone": thrown.drop(item)


# From the eye, or close beside it until it is about to go off, and then from where all of the burst can be seen.
func look(view: String, item: Dictionary, end: Vector3, wide: float, left: float) -> void:
	if view == "eye" or item.is_empty():
		camera.look_at_from_position(HEAD, HEAD.lerp(end, 0.5) if item else HEAD + Vector3(0.05, -0.12, -1))
		return
	var at: Vector3 = item.place.origin
	if left > 0.12 and last.is_empty():
		camera.look_at_from_position(Vector3(at.x + 0.42, maxf(at.y + 0.2, 0.2), at.z + 0.32), at)
	else: camera.look_at_from_position(end + Vector3(wide * 1.3 + 2.0, wide * 0.25 + 1.6, wide * 1.7 + 3.0), end + Vector3(0, wide * 0.4, 0))


func launch() -> void:
	var throw: Dictionary = sheet.throw
	var eye := (model.find_child("Eye", true, false) as Node3D).position
	var muzzle := model.find_child("Muzzle", true, false) as Node3D
	var vent := model.find_child("Vent", true, false) as Node3D
	var port := model.find_child("Ejection", true, false) as Node3D
	var shown := model.find_child("Round", true, false) as Node3D
	var flash := Flash.new(sheet.get("flash", [0.16, 0.6])[0], sheet.get("flash", [0.16, 0.6])[1])
	muzzle.add_child(flash)
	var brass := Cases.new(sheet.get("case", [[0, 0.02], [0.05, 0.02]]))
	root.add_child(brass)
	if sheet.moves.has("eject"): brass.away = Vector3(sheet.moves.eject[0], sheet.moves.eject[1], sheet.moves.eject[2])
	brass.landed.connect(func(at, speed): if speed > 1.0: hear("case_fall", 62.0, at))
	var action := Action.new(sheet)
	var moves := Moves.new(model, sheet.moves)
	var kick := Recoil.new(sheet.get("hold", {"shoulder": 30.0, "aim": 14.0, "lever": 0.0}))
	var spare := [SPARE]
	action.spare.connect(func(n): spare[0] += n)
	action.ejected.connect(func(_live):
		count.cases += 1
		brass.throw(port.global_transform))
	# How far up to hold it, so that it comes down on the wall at the height of the eye.
	var bore := HEAD - Vector3(0, eye.y, 0)
	var up := 0.0
	for i in 8:
		var way := Vector3(0, sin(up), -cos(up))
		var line := thrown.path(Transform3D(Basis.IDENTITY, bore), way, throw)
		var j := 1
		while j < line.size() - 1 and line[j].z > -FAR: j += 1
		up += (HEAD.y - line[j - 1].lerp(line[j], (-FAR - line[j - 1].z) / (line[j].z - line[j - 1].z)).y) / FAR
	var ball := {"item": {}, "seen": null, "end": Vector3.ZERO, "from": Vector3.ZERO}
	action.fired.connect(func():
		flash.fire()
		hear(sheet.get("shot", bang), 88.0, muzzle.global_position)
		if sheet.has("load"): kick.kick(sheet.load, sheet.body.mass, sheet.body.length, 0.2)
		if vent and sheet.has("behind"): burst_at(sheet.behind, vent.global_transform * Vector3(0, 0, sheet.behind.get("away", 0.0)), Vector3.ZERO)
		var place := shown.global_transform if shown else muzzle.global_transform
		var way := -model.global_basis.z
		if shown:
			ball.seen = shown.duplicate()
			ball.seen.visible = true
		else:
			var mesh := CapsuleMesh.new()
			mesh.radius = throw.radius
			mesh.height = throw.radius * 5.0
			var body := painted(mesh, Color(0.3, 0.32, 0.22))
			body.rotation.x = PI / 2.0
			ball.seen = Node3D.new()
			ball.seen.add_child(body)
		root.add_child(ball.seen)
		ball.end = thrown.path(place, way, throw, 5.0, space())[-1]
		ball.from = place.origin
		ball.item = thrown.throw(place, way, throw)
		count.flown += 1)
	stand(Vector3(0, HEAD.y, -FAR))
	await physics_frame
	var reload: float = sheet.feed.reload_time
	# seconds, what the hand does, and from where it is seen
	var plan := [[0.8, "shoot", "eye"], [3.4, "reload", "side"], [3.9 + reload, "shoot", "side"], [4.15 + reload, "", "wall"], [8.0 + reload, "end", "wall"]]
	var long := maxf(absf(muzzle.position.z) / 0.43, sheet.body.length * 0.9)
	var step := 0
	var climb := 0.0
	var loaded := true
	while true:
		if time >= plan[step][0]:
			match plan[step][1]:
				"shoot":
					last = {}
					check(action.trigger(), "it fires")
					action.release()
				"reload": spare[0] = action.reload(spare[0])
				"end": break
			step += 1
		action.tick(DT)
		kick.tick(DT)
		moves.follow(action)
		climb = maxf(climb, kick.rise)
		# The one that flies is not in the tube as well.
		check(shown == null or not shown.visible or action.magazine > 0 or action.doing == "reload", "one round is not in two places")
		loaded = action.magazine > 0
		var aim := Basis(Vector3.UP, -kick.turn) * Basis(Vector3.RIGHT, up + kick.rise)
		model.global_transform = Transform3D(aim, HEAD - aim * eye + aim.z * kick.back)
		brass.tick(DT, space())
		await turn_page()
		if ball.item:
			ball.seen.global_transform = ball.item.place
			if ball.item.state == "gone": ball.seen.visible = false
			if last and last.item == ball.item:
				print("flew %.1f m in %.2f s, into the wall at %.2f m, %.0f mm from where the line said" % [last.item.travelled, last.time, last.at.y,
					last.at.distance_to(ball.end) * 1000.0])
				check(last.item.travelled > throw.get("impact", {}).get("arm", 0.0) and not last.item.dud, "it was armed")
				check(absf(last.at.z + FAR) < 0.1 and absf(last.at.y - HEAD.y) < 0.25 and absf(last.at.x) < 0.25, "it hits what was aimed at: %s" % last.at)
				check(last.at.distance_to(ball.end) < 0.01, "it goes where the aiming line said")
				check(last.normal.dot(Vector3.BACK) > 0.99, "the burst knows the wall")
				ball.item = {}
				ball.seen.queue_free()
		match plan[step][2]:
			"eye":
				camera.fov = 40
				camera.global_transform = Transform3D(Basis(Vector3.UP, -kick.turn * 0.6) * Basis(Vector3.RIGHT, kick.rise * 0.6), HEAD)
			"side":
				camera.fov = 42
				camera.look_at_from_position(HEAD + Vector3(1.0, 0.15, 0.1) * long, HEAD + Vector3(0.0, -0.1, -0.12) * long)
			"wall": camera.look_at_from_position(Vector3(8.5, 2.4, -FAR + 10.0), Vector3(0, 2.2, -FAR + 1.0))
	print("aimed %.2f degrees up, the muzzle rose %.2f, in the gun %d, spare %d" % [rad_to_deg(up), rad_to_deg(climb), action.count(), spare[0]])
	check(count.cases == (0 if sheet.feed.get("caseless", false) else 1), "one case came out in the one reload")
	check(action.count() + spare[0] == int(sheet.feed.rounds) + SPARE - count.flown, "no round is lost")
	check(not loaded and (shown == null or not shown.visible), "the tube is empty after the shot: `Round` needs an `empty` track with `hide`")
