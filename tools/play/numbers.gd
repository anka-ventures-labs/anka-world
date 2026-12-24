extends SceneTree
## How fast a place runs on this computer, view by view, into numbers.txt beside its game folder: `sh tools/try.sh numbers`, or
##
##   godot --path game --resolution 1920x1080 --script /WHERE/atum/tools/play/numbers.gd -- [--level middle --middle] [--only ID,ID] [--views FILE] [--settle 90] [--seconds 2]
##
## Stands in each view of data/drive.json, lets the place settle for some frames, then counts without waiting for the screen, while everything goes on as in play. `--level` is only what the table
## calls it. Whatever else runs on the computer counts as well, so close it. The program must be in front, and a laptop on its charger.
## The place needs what the starter's main.gd has: `saves`, and `show_view(view)`, after which the game goes on from there. A view that it answers with false is left out and named.


func _initialize() -> void: run.call_deferred()


## The views of a list, which may be a bare one or lie under `views`.
static func rows(args: PackedStringArray) -> Array:
	var list = JSON.parse_string(FileAccess.get_file_as_string(said(args, "--views", "res://data/drive.json")))
	if list is Dictionary: list = list.get("views")
	if not list is Array: return []
	var only := said(args, "--only", "")
	return list.filter(func(v): return only == "" or v.id in only.split(","))


static func said(args: PackedStringArray, word: String, other: String) -> String:
	var i := args.find(word)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else other


## The game as somebody plays it, with a save of its own, or null.
static func open(tree: SceneTree, saves: String) -> Node:
	var main = load("res://main.tscn").instantiate()
	if not main.has_method("show_view") or not "saves" in main:
		push_error("main.gd needs `saves` and `show_view(view)`, as the starter has them")
		main.free()
		return null
	main.saves = saves
	tree.root.add_child(main)
	return main


## Nothing moves while it leaps. False if the place cannot show that view.
static func stand(main: Node, view: Dictionary) -> bool:
	main.set_process(false)
	var there = main.show_view(view)
	main.set_process(true)
	return there != false


static func cost(view: Viewport) -> String:
	var got := func(sort: int, what: int) -> int: return RenderingServer.viewport_get_render_info(view.get_viewport_rid(), sort, what)
	return "%.1f + %.1f million triangles   %d + %d draws   %.1f GB on the card" % [got.call(0, 1) / 1e6, got.call(1, 1) / 1e6, got.call(0, 2), got.call(1, 2), Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e9]


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var views := rows(args)
	if views.is_empty():
		push_error("No views to stand in: data/drive.json")
		quit(1)
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var main := open(self, "user://numbers")
	if not main:
		quit(1)
		return
	await process_frame
	var screen := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(screen, true)
	var out := PackedStringArray(["%s   %s   %s, %d x %d, %s" % [Time.get_datetime_string_from_system(), said(args, "--level", "full"), RenderingServer.get_video_adapter_name(), root.size.x, root.size.y, OS.get_processor_name()],
		"%-22s %8s %10s %9s   %s" % ["view", "a second", "95 in 100", "card", "what is drawn, picture + shadows"]])
	print("\n".join(out))
	for view in views:
		if not stand(main, view):
			out.append("%-22s left out: this place cannot show it" % view.get("says", view.id))
			print(out[-1])
			continue
		for i in int(said(args, "--settle", "90")): await process_frame
		var times := PackedFloat32Array()
		var card := 0.0
		var from := Time.get_ticks_usec()
		var was := from
		while was - from < float(said(args, "--seconds", "2")) * 1e6 or times.size() < 5:
			await process_frame
			var now := Time.get_ticks_usec()
			times.append((now - was) / 1000.0)
			card += RenderingServer.viewport_get_measured_render_time_gpu(screen)
			was = now
		times.sort()
		out.append("%-22s %8.0f %7.0f ms %6.0f ms   %s" % [view.get("says", view.id), times.size() * 1e6 / (was - from), times[int(times.size() * 0.95)], card / times.size(), cost(root)])
		print(out[-1])
	var path := ProjectSettings.globalize_path("res://").path_join("../numbers.txt").simplify_path()
	var file := FileAccess.open(path, FileAccess.READ_WRITE if FileAccess.file_exists(path) else FileAccess.WRITE)
	file.seek_end()
	file.store_string("\n".join(out) + "\n\n")
	file.close()
	print("NUMBERS DONE ", path)
	# Godot may never close while a task still waits for its turn.
	preload("res://addons/anka_world/threads.gd").settle()
	quit()
