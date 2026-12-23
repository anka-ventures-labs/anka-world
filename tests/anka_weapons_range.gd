extends SceneTree
# Fires a dressed gun through the whole chain on a small range: selector, action, moving parts, reload, flash, cases, recoil, bullets
# or pellets, holes and sound. Seen down the sight and then from the side. What is done follows from the data sheet: a gun that is not
# self-loading is worked by hand after each shot, automatic fire is held, a revolver or a double barrel is emptied. Records it, sound included:
#   godot --path . --audio-driver Dummy --fixed-fps 30 --write-movie OUT.avi --script tests/anka_weapons_range.gd -- MODEL.gltf SHEET.json SOUND
# SOUND is the shot's name in assets/sounds/guns. Fails if rounds, bullets, holes, cases and sounds do not add up.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Recoil := preload("res://addons/anka_world/weapons/recoil.gd")
const Flight := preload("res://addons/anka_world/weapons/flight.gd")
const Cases := preload("res://addons/anka_world/weapons/cases.gd")
const Flash := preload("res://addons/anka_world/weapons/flash.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Voices := preload("res://addons/anka_world/audio/voices.gd")
const DT := 1.0 / 30.0
# seconds, what the hand does, and from where it is seen
var plan := []
const SPARE := 60
var sheet: Dictionary
var count := {"fired": 0, "struck": 0, "cases": 0, "live": 0, "rings": 0}


func _initialize() -> void:
	run.call_deferred()


# Two single shots down the sight, automatic fire if it has any, the same from the side, then a reload.
func make_plan() -> void:
	var feed: Dictionary = sheet.feed
	var modes: Array = feed.get("modes", [1])
	var beat: float = 0.7 + (feed.bolt_time if not feed.get("self_loading", false) else 0.0) + feed.get("spin_up", 0.0)
	var time := 0.6
	var left := int(feed.rounds) + (0 if feed.get("chambers", false) else 1)
	for view in ["eye", "side"]:
		for i in 2 if modes.has(1.0) or modes.has(1) else 0:
			if left < (3 if view == "eye" else 1): break
			plan.append([time, "one", view])
			time += beat
			left -= 1
		if modes.has(0.0) and left > 6:
			var burst: float = feed.get("spin_up", 0.0) + minf(0.9, feed.bolt_time * (left - 2) / (2.0 if view == "eye" else 1.0))
			plan.append([time, "hold", view])
			plan.append([time + burst, "let go", view])
			left -= ceili(burst / feed.bolt_time)
			time += burst + 1.0
		if view == "side" and feed.get("chambers", false):
			while left > 0:
				plan.append([time, "one", view])
				time += beat
				left -= 1
	plan.append([time, "reload", "side"])
	time += minf(feed.reload_time * (3.0 if feed.get("tube", false) else 1.0) + feed.bolt_time + 0.4, 9.0)
	plan.append([time, "end", "side"])


func solid(size: Vector3, at: Vector3, colour: Color) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	var seen := MeshInstance3D.new()
	seen.mesh = BoxMesh.new()
	seen.mesh.size = size
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 0.9
	seen.material_override = paint
	body.add_child(shape)
	body.add_child(seen)
	body.position = at
	root.add_child(body)


# Where the gun's origin is when it is aimed.
func head_place(eye: Vector3) -> Vector3:
	return Vector3(0, 1.5, 0) - eye


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if args.size() != 3 or doc.append_from_file(args[0], state) != OK:
		push_error("Give a model, a data sheet and the name of a sound.")
		quit(1)
		return
	sheet = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	make_plan()
	var far := minf(25.0, sheet.load.get("reach", INF) * 0.6) # metres to the target
	root.msaa_3d = Viewport.MSAA_4X
	solid(Vector3(60, 1, 60), Vector3(0, -0.5, -25), Color(0.36, 0.35, 0.33))
	solid(Vector3(12, 6, 0.3), Vector3(0, 3, -far - 2.0), Color(0.42, 0.36, 0.28))
	solid(Vector3(1.2, 1.2, 0.05), Vector3(0, 1.5, -far), Color(0.78, 0.75, 0.68))
	solid(Vector3(0.25, 0.25, 0.01), Vector3(0, 1.5, 0.035 - far), Color(0.08, 0.08, 0.08))
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup()
	rig.sun_direction = Vector3(0.6, 0.5, 0.45).normalized()
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 12.0
	rig.update_light()
	rig.update_sky()
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)

	var gun := doc.generate_scene(state) as Node3D
	root.add_child(gun)
	for part: MeshInstance3D in gun.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var surface := part.mesh.surface_get_material(i) as BaseMaterial3D
			surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			for slot in [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_NORMAL, BaseMaterial3D.TEXTURE_ROUGHNESS,
					BaseMaterial3D.TEXTURE_METALLIC, BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION]:
				var picture := surface.get_texture(slot)
				if not picture or picture.get_image().has_mipmaps(): continue
				var image := picture.get_image() # an imported game has these already, a file read while running does not
				image.generate_mipmaps(slot == BaseMaterial3D.TEXTURE_NORMAL)
				surface.set_texture(slot, ImageTexture.create_from_image(image))
			if surface.resource_name != "Glass": continue
			var lens := ShaderMaterial.new()
			lens.shader = preload("res://addons/anka_world/weapons/dot.gdshader")
			part.set_surface_override_material(i, lens)
	var eye := (gun.find_child("Eye", true, false) as Node3D).position
	var muzzle := gun.find_child("SuppressedMuzzle" if sheet.load.get("gas", 1.75) == 0.0 else "Muzzle", true, false) as Node3D
	if not muzzle: muzzle = gun.find_child("Muzzle", true, false) as Node3D
	var port := gun.find_child("Ejection", true, false) as Node3D
	var bare := gun.find_child("Suppressor", true, false) as Node3D
	if bare and sheet.load.get("gas", 1.75) != 0.0: bare.hide()
	var all := AABB()
	for part: MeshInstance3D in gun.find_children("*", "MeshInstance3D", true, false):
		if part.is_visible_in_tree(): all = part.transform * part.get_aabb() if all.size == Vector3.ZERO else all.merge(part.transform * part.get_aabb())
	var middle := head_place(eye) + all.get_center()
	var long := maxf(all.size.z, 0.3)
	var flash := Flash.new(sheet.get("flash", [0.16, 0.6])[0], sheet.get("flash", [0.16, 0.6])[1])
	muzzle.add_child(flash)
	var brass := Cases.new(sheet.get("case", [[0, 0.005], [0.02, 0.005]]), 60, 1, sheet.get("hull", {}))
	root.add_child(brass)
	if sheet.moves.has("eject"): brass.away = Vector3(sheet.moves.eject[0], sheet.moves.eject[1], sheet.moves.eject[2])
	var bank := Bank.open("res://assets/sounds/guns/sounds.json", "res://assets/sounds/guns/sounds.bin")
	var voices := Voices.new()
	root.add_child(voices)
	voices.setup(bank, 24)
	Bank.protect()
	var camera := Camera3D.new()
	camera.near = 0.02
	root.add_child(camera)
	camera.make_current()

	var action := Action.new(sheet)
	var spare := [SPARE]
	var moves := Moves.new(gun, sheet.moves)
	var kick := Recoil.new(sheet.hold)
	var flight := Flight.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var head := Vector3(0, 1.5, 0)
	voices.listener = head
	var up := flight.zero(sheet.load, far, sheet.body.sight)
	var held := false
	var worked := -1.0
	var by_hand: bool = not sheet.feed.get("self_loading", false) and not sheet.feed.get("chambers", false)
	action.fired.connect(func():
		count.fired += 1
		flash.fire()
		voices.play(args[2], 88.0, head + Vector3(0, 0, -1))
		var way := (-gun.global_basis.z).rotated(gun.global_basis.x, up)
		flight.volley(gun.global_transform * Vector3(0, 0, eye.z), way, sheet.load, sheet.body.group, rng)
		kick.kick(sheet.load, sheet.body.mass, sheet.body.length, rng.randf_range(-0.6, 0.6)))
	action.ejected.connect(func(live):
		if live: count.live += 1
		else: count.cases += 1
		brass.throw(port.global_transform))
	action.spare.connect(func(n): spare[0] += n)
	brass.landed.connect(func(at, speed):
		if speed < 1.0: return
		count.rings += 1
		voices.play("case_fall", 62.0, at))
	flight.struck.connect(func(_shot, hit):
		count.struck += 1
		var hole := MeshInstance3D.new()
		hole.mesh = QuadMesh.new()
		hole.mesh.size = Vector2.ONE * 0.014
		var dark := StandardMaterial3D.new()
		dark.albedo_color = Color(0.5, 0.5, 0.5) if absf(hit.position.x) < 0.125 and absf(hit.position.y - 1.5) < 0.125 else Color.BLACK
		dark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		hole.material_override = dark
		hole.position = hit.position + hit.normal * 0.002
		root.add_child(hole))
	await physics_frame
	await physics_frame
	var step := 0
	var time := 0.0
	while true:
		if time >= plan[step][0]:
			match plan[step][1]:
				"one":
					action.mode = maxi(sheet.feed.get("modes", [1.0]).find(1.0), 0)
					action.trigger()
					action.release()
					if by_hand: worked = time + 0.25 # a hand takes a moment to get there
				"hold":
					action.mode = sheet.feed.modes.find(0.0)
					held = true
					action.trigger()
				"let go":
					held = false
					action.release()
				"reload": spare[0] = action.reload(SPARE)
				"end": break
			step += 1
		if worked >= 0.0 and time >= worked:
			action.work()
			worked = -1.0
		action.tick(DT)
		kick.tick(DT)
		moves.follow(action, held)
		var aim := Basis(Vector3.UP, -kick.turn) * Basis(Vector3.RIGHT, kick.rise)
		gun.global_transform = Transform3D(aim, head - aim * eye + aim.z * kick.back)
		flight.tick(DT, root.world_3d.direct_space_state)
		brass.tick(DT, root.world_3d.direct_space_state)
		if plan[step][2] == "eye":
			camera.fov = 40
			camera.global_transform = Transform3D(Basis(Vector3.UP, -kick.turn * 0.6) * Basis(Vector3.RIGHT, kick.rise * 0.6), head)
		else:
			camera.fov = 42
			camera.look_at_from_position(middle + Vector3(1.15, 0.28, 0.5) * long, middle + Vector3(0.0, -0.08, -0.1) * long)
		await process_frame
		time += DT
	print(count, " in the gun ", action.count(), ", coming ", action.coming, ", spare ", spare[0])
	var fired: int = count.fired
	var each: int = sheet.load.get("pellets", 1)
	var cases: int = 0 if sheet.feed.get("caseless", false) else fired
	var whole: int = int(sheet.feed.rounds) + SPARE
	if fired < mini(4, int(sheet.feed.rounds)) or count.struck != fired * each or count.cases != cases or count.live != 0 \
			or action.count() + spare[0] != whole - fired:
		push_error("The range does not add up.")
		quit(1)
		return
	print("ANKA WEAPONS RANGE OK")
	quit()
