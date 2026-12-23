extends SceneTree
# Draws a dressed weapon from every side into two sheets of pictures:
#   godot --path . --audio-driver Dummy --script tools/weapons/inspect.gd -- MODEL.gltf OUT [SHEET.json]
# OUT_close.png  near views in flat, hard light, for lettering, holes and healed marks. Rows: left, right, above and below
# OUT_look.png   under the repository's sky: both sides, both quarters, from the `Eye`, and with the sheet's parts moved
# Prints each node with its place and bounds, in metres. Works with Mesa's software Vulkan under xvfb-run.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const TILE := Vector2i(640, 400)
var stage := SubViewport.new()
var camera := Camera3D.new()
var failed := false


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if args.size() < 2 or doc.append_from_file(args[0], state) != OK:
		push_error("Give a model and the beginning of the pictures' names.")
		quit(1)
		return
	if args.size() > 2 and not JSON.parse_string(FileAccess.get_file_as_string(args[2])) is Dictionary:
		push_error("No data sheet at " + args[2])
		quit(1)
		return
	if DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(args[1]).get_base_dir()) != OK:
		push_error("Cannot make the folder for " + args[1])
		quit(1)
		return
	stage.size = TILE
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var model := doc.generate_scene(state) as Node3D
	stage.add_child(model)
	camera.near = 0.005
	stage.add_child(camera)
	var all := AABB()
	for node: Node3D in model.find_children("*", "Node3D", true, false):
		var box := AABB()
		if node is MeshInstance3D:
			box = node.global_transform * node.get_aabb()
			all = box if all.size == Vector3.ZERO else all.merge(box)
			for i in node.mesh.get_surface_count(): dress(node, i)
		print("%-16s at %s  from %s to %s" % [node.name, node.position.snappedf(0.0001), box.position.snappedf(0.001), box.end.snappedf(0.001)])
	print("whole: %s to %s, %s m" % [all.position.snappedf(0.0001), all.end.snappedf(0.0001), all.size.snappedf(0.0001)])
	await close(args[1], all)
	await look(args[1], all, model, args[2] if args.size() > 2 else "")
	if failed:
		quit(1)
		return
	print("INSPECTED")
	quit()


func dress(part: MeshInstance3D, i: int) -> void:
	var surface := part.mesh.surface_get_material(i) as BaseMaterial3D
	surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if surface.resource_name == "Glass":
		var lens := ShaderMaterial.new()
		lens.shader = preload("res://addons/anka_world/weapons/dot.gdshader")
		part.set_surface_override_material(i, lens)


func shoot(from: Vector3, to: Vector3, up := Vector3.UP) -> Image:
	camera.look_at_from_position(from, to, up)
	for i in 3: await process_frame
	return stage.get_texture().get_image()


func save(rows: Array, path: String) -> void:
	var wide := 0
	for row in rows: wide = maxi(wide, row.size())
	var sheet := Image.create(wide * TILE.x, rows.size() * TILE.y, false, Image.FORMAT_RGB8)
	for y in rows.size():
		for x in rows[y].size():
			rows[y][x].convert(Image.FORMAT_RGB8)
			sheet.blit_rect(rows[y][x], Rect2i(Vector2i.ZERO, TILE), Vector2i(x, y) * TILE)
	if sheet.save_png(path) != OK:
		push_error("Cannot write " + path)
		failed = true


func close(out: String, all: AABB) -> void:
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.6, 0.6, 0.6)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color.WHITE
	world.environment.ambient_light_energy = 1.2
	stage.add_child(world)
	var lamp := DirectionalLight3D.new()
	lamp.light_energy = 2.5 # more burns out what faces up, and lettering with it
	stage.add_child(lamp)
	camera.fov = 30
	var tiles := clampi(ceili(all.size.z / maxf(all.size.y, all.size.x) / 1.4), 2, 4)
	var wide := all.size.z / tiles
	var middle := all.get_center()
	var rows := []
	for way: Vector3 in [Vector3.LEFT, Vector3.RIGHT, Vector3.UP, Vector3.DOWN]:
		var row := []
		var tall := all.size.y if way.y == 0.0 else all.size.x
		var far := maxf(wide * 1.08 / (2.0 * tan(deg_to_rad(15.0)) * TILE.x / TILE.y), tall * 1.08 / (2.0 * tan(deg_to_rad(15.0))))
		far += (all.size.x if way.y == 0.0 else all.size.y) / 2.0
		for i in tiles:
			# The muzzle on the left from the left side, on the right from the right.
			var z: float = all.position.z + (i + 0.5) * wide if way != Vector3.RIGHT else all.end.z - (i + 0.5) * wide
			var at := Vector3(middle.x, middle.y, z)
			lamp.look_at_from_position(at + way * far + Vector3(0.5, 0.9, 0.7) * far * 0.6, at)
			row.append(await shoot(at + way * far, at, Vector3.UP if way.y == 0.0 else Vector3.RIGHT))
		rows.append(row)
	save(rows, out + "_close.png")
	world.free()
	lamp.free()


func look(out: String, all: AABB, model: Node3D, sheet_path: String) -> void:
	var rig := Rig.new()
	stage.add_child(rig)
	rig.setup()
	rig.sun_direction = Vector3(-0.55, 0.62, 0.55).normalized()
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 5.0
	rig.update_light()
	rig.update_sky()
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	stage.add_child(world)
	var c := all.get_center()
	var far := maxf(all.size.z, all.size.y * 1.6) * 1.35
	var rows := [[], []]
	rows[0].append(await shoot(c + Vector3(-far, far * 0.1, 0), c))
	rows[0].append(await shoot(c + Vector3(-0.55, 0.3, 0.6) * far * 0.85, c))
	rows[0].append(await shoot(c + Vector3(0.5, 0.35, -0.65) * far * 0.85, c))
	rows[1].append(await shoot(c + Vector3(far, far * 0.1, 0), c))
	var sheet := {}
	if sheet_path: sheet = JSON.parse_string(FileAccess.get_file_as_string(sheet_path))
	if sheet.has("moves"):
		var moves := Moves.new(model, sheet.moves)
		moves.mode = 0
		for state in [["bolt", sheet.get("feed", {}).get("throw", 0.4)], ["reload", 0.45]]:
			moves.pose(state[0], state[1], sheet.get("feed", {}).get("throw", 0.4), state[0] == "bolt")
			rows[1].append(await shoot(c + Vector3(0.7, 0.25, 0.45) * far * 0.8, c))
		moves.pose("", 0.0)
	var eye := model.find_child("Eye", true, false) as Node3D
	if eye:
		camera.fov = 40
		rows[0].append(await shoot(eye.global_position, eye.global_position + Vector3.FORWARD))
	save(rows, out + "_look.png")
