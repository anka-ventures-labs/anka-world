extends SceneTree
## What a place costs to draw, view by view and part by part: draws and triangles, those for shadow maps counted as well.
##
##   godot --path game --script /WHERE/atum/tools/play/cost.gd -- [--only drive-day,lane-day] [--cheap]
##
## Each part is hidden once and the difference is its cost. The numbers come from the renderer and hold for any graphics card. How long a frame takes they do
## not say: that is lab/pace.gd, on the machine in question. At the end stands what the game holds in memory, against a budget of 3,000 MB (`--budget 2000`): a small computer with 8 GB shares
## them between the system, the processor and the graphics. Without `data/pictures` run tools/play/pack.gd first. The software renderer takes some 2 GB more for itself, which no card does.
## Written for the starter's main.gd, with its `town`, `finish` and `life`.

const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Memory := preload("res://addons/anka_world/lab/memory.gd")


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var only := args[args.find("--only") + 1].split(",") if args.has("--only") else PackedStringArray()
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	await process_frame
	var target := Capture.attach(root)
	target.size = Vector2i(640, 360)
	# Meshes lose detail by their size on the screen, and this one is half as high.
	target.mesh_lod_threshold = 0.5
	game.camera.get_parent().remove_child(game.camera)
	target.add_child(game.camera)
	game.camera.current = true
	var said := []
	for view in JSON.parse_string(FileAccess.get_file_as_string("res://data/views.json")):
		if only and not only.has(view.id): continue
		var at: Vector3 = game.vector(view.at)
		game.clock.hour = view.hour
		game.camera.look_at_from_position(at, game.vector(view.look))
		for node in [game.town, game.finish, game.life]:
			if node: node.fill(at)
		game.light(true)
		if game.life: game.life.show_at(1 / 60.0, game.camera, {"daylight": game.rig.day})
		var all := await _count(target)
		var row := {"view": view.id, "all": all}
		for part in _parts(game):
			for node in part[1]: node.visible = false
			row[part[0]] = all - await _count(target)
			for node in part[1]: node.visible = true
		said.append(row)
		var line := "%-14s" % view.id
		for key in row:
			if key != "view": line += "  %s %d+%d draws %.2f+%.2f M" % [key, row[key].x, row[key].z, row[key].y / 1e6, row[key].w / 1e6]
		print(line)
	for part in _parts(game):
		for node in part[1]: node.visible = false
	var screen: float = await Memory.screen(target, Vector2i(2560, 1440), self, Capture.draw)
	print(Memory.table(game, screen, float(args[args.find("--budget") + 1]) if args.has("--budget") else 3000.0))
	print("COST DONE")
	preload("res://addons/anka_world/interface/leave.gd").drain()
	quit()


func _parts(game) -> Array:
	var out := []
	if game.town: out.append(["ground", [game.town]])
	if game.finish:
		var own := [game.finish.fronts, game.finish.grove, game.finish.near, game.finish.lamps, game.finish.lawn]
		for k in own.size(): out.append([["fronts", "plants", "small", "lamps", "lawn"][k], [own[k]]])
		out.append(["poles", game.finish.get_children().filter(func(c): return c is Node3D and not c in own)])
	if game.life: out.append_array([["vehicles", [game.life.fleet]], ["people", [game.life.crowd]]])
	return out


# Seen: draws and triangles. For shadows: draws and triangles.
func _count(target: Viewport) -> Vector4:
	for i in 2: await Capture.draw(self)
	var info := func(type: int, what: int) -> int: return RenderingServer.viewport_get_render_info(target.get_viewport_rid(), type, what)
	return Vector4(info.call(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), info.call(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),
		info.call(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), info.call(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME))
