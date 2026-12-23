extends SceneTree
# Swings a dressed hand weapon at a post and records it with its sounds: every light swing in a row, a heavy one, the guard; first
# from the eye, then from the side.
#   godot --path . --audio-driver Dummy --fixed-fps 30 --write-movie OUT.avi --script tests/anka_blades_range.gd -- MODEL.gltf SHEET.json
# Fails if a swing misses the post, strikes it twice, or the model's `Tip` is not where the sheet says.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Blade := preload("res://addons/anka_world/weapons/blade.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const Voices := preload("res://addons/anka_world/audio/voices.gd")
const DT := 1.0 / 30.0
var swings := 0
var hits := 0


func _initialize() -> void:
	run.call_deferred()


func solid(size: Vector3, at: Vector3, colour: Color) -> StaticBody3D:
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
	return body


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if args.size() != 2 or doc.append_from_file(args[0], state) != OK:
		push_error("Give a model and a data sheet.")
		quit(1)
		return
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var sets: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://addons/anka_world/weapons/swings.json"))
	root.msaa_3d = Viewport.MSAA_4X
	solid(Vector3(20, 1, 20), Vector3(0, -0.5, 0), Color(0.36, 0.35, 0.33))
	var head := Vector3(0, 1.62, 0)
	# As near as this weapon needs it.
	var near := clampf(0.35 + sheet.blade.tip * 0.8, 0.5, 1.7)
	var post := solid(Vector3(0.24, 1.9, 0.24), Vector3(0, 0.95, -near - 0.12), Color(0.45, 0.34, 0.22))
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
	var models: Array[Node3D] = [doc.generate_scene(state)]
	if sheet.set == "twin": models.append(models[0].duplicate())
	for model in models:
		model.position.y = -10.0 # out of sight until the first pose
		root.add_child(model)
		for scabbard in model.find_children("Scabbard", "", true, false): scabbard.hide() # it lies over the blade
		for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			for i in part.mesh.get_surface_count():
				part.mesh.surface_get_material(i).texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		if sheet.has("moves"): Moves.new(model, sheet.moves).pose("", 0.0)
	var tip := models[0].find_child("Tip", true, false) as Node3D
	if not tip or absf(tip.position.z + sheet.blade.tip) > 0.02:
		push_error("The model's Tip is not where the sheet says.")
		quit(1)
		return
	var bank := Bank.open("res://assets/sounds/guns/sounds.json", "res://assets/sounds/guns/sounds.bin")
	var voices := Voices.new()
	root.add_child(voices)
	voices.setup(bank)
	voices.listener = head
	var camera := Camera3D.new()
	camera.near = 0.02
	root.add_child(camera)
	camera.make_current()
	var blade := Blade.new(sheet, sets)
	var sound: Dictionary = sheet.get("sounds", {})
	blade.began.connect(func(_kind, _index): swings += 1)
	blade.swung.connect(func(_speed, _hand): voices.play(sound.get("air", ""), 66.0))
	blade.struck.connect(func(hit):
		if hit.collider != post: return
		hits += 1
		voices.play(sound.get("hit", ""), 78.0, hit.position))
	await physics_frame
	await physics_frame
	var row: int = sets[sheet.set].light.size() if sets[sheet.set].has("light") else 3
	for view in ["eye", "side"]:
		var time := 0.0
		var asked := 0
		while time < 6.5:
			if time > 0.6 and asked < row and (blade.doing == "" or blade.phase() > 0.6):
				if blade.attack(): asked += 1
			if time > 4.0 and asked == row and blade.doing == "":
				blade.attack("heavy")
				asked += 1
			blade.guard(time > 5.6 and time < 6.3)
			blade.tick(DT, Transform3D(Basis.IDENTITY, head), root.world_3d.direct_space_state, 0xFFFFFFFF, [] as Array[RID])
			for i in models.size(): models[i].global_transform = Transform3D(Basis.IDENTITY, head) * blade.pose(i)
			if view == "eye":
				camera.fov = 70
				camera.global_transform = Transform3D(Basis.IDENTITY, head)
			else:
				camera.fov = 20.0 + 20.0 * near # a knife fills it as a pole does
				camera.look_at_from_position(head + Vector3(0.9 + near * 1.6, 0.1, 0.6), Vector3(0, 1.4, -near * 0.6))
			await process_frame
			time += DT
	print("swings %d, hits %d" % [swings, hits])
	if swings < 2 * (row + 1) or hits != swings:
		push_error("Not every swing struck the post once.")
		quit(1)
		return
	print("ANKA BLADES RANGE OK")
	quit()
