extends SceneTree
# What holds the memory of a game, by kind and one by one, after each view. In a place. VIEW,....
const Memory := preload("res://addons/anka_world/lab/memory.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
var last := {}
func rss() -> float:
	for l in FileAccess.open("/proc/self/status", FileAccess.READ).get_as_text().split("\n") if FileAccess.file_exists("/proc/self/status") else []:
		if l.begins_with("VmRSS"): return float(l.get_slice(":", 1).strip_edges().get_slice(" ", 0)) / 1024.0
	var f := FileAccess.open("/proc/self/statm", FileAccess.READ)
	return float(f.get_line().get_slice(" ", 1)) * 4096.0 / 1048576.0 if f else 0.0
func say(what: String) -> void:
	var n: Dictionary = Memory.now()
	n.rss = rss()
	print("%-26s tex %6.0f  buf %6.0f  video %6.0f  main %6.0f  rss %6.0f" % [what, n.textures, n.buffers, n.video, n.main, n.rss])
	last = n
func tables(most: int) -> void:
	var rows: Array = Memory.worn(root)
	var by := {}
	for r in rows:
		var path: PackedStringArray = r.who.split("/")
		var key: String = r.kind + " " + "/".join(path.slice(0, 3))
		by[key] = by.get(key, 0) + r.bytes
	var keys := by.keys()
	keys.sort_custom(func(a, b): return by[a] > by[b])
	var sum := {}
	for r in rows: sum[r.kind] = sum.get(r.kind, 0) + r.bytes
	print("   sums MB: ", sum.keys().map(func(k): return "%s %.0f" % [k, sum[k] / 1048576.0]))
	for k in keys.slice(0, 24): print("   %7.1f MB  %s" % [by[k] / 1048576.0, k])
	print("   -- one by one")
	for r in rows.slice(0, most): print("   ", Memory.said(r))
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var args := OS.get_cmdline_user_args()
	say("empty")
	var g = load("res://main.tscn").instantiate()
	if "saves" in g: g.saves = OS.get_cache_dir() + "/none/x"
	root.add_child(g)
	g.set_process(false)
	await process_frame
	say("game stands")
	var drawn := DisplayServer.get_name() != "headless"
	var target
	if drawn:
		target = Capture.attach(root)
		target.size = Vector2i(320, 180)
		g.camera.get_parent().remove_child(g.camera)
		target.add_child(g.camera)
		g.camera.current = true
	for v in JSON.parse_string(FileAccess.get_file_as_string("res://data/views.json")):
		if not args[0].split(",").has(v.id): continue
		if g.has_method("show_view"):
			g.show_view(v)
			for p in g.parts.values(): if p.has_method("step"): p.step(1 / 60.0, g.camera.global_position)
		else:
			g.clock.hour = v.hour
			g.camera.look_at_from_position(g.vector(v.at), g.vector(v.look))
			for n in [g.town, g.finish, g.life]: if n: n.fill(g.camera.position)
			g.light(true)
			if g.life: g.life.show_at(1 / 60.0, g.camera, {"daylight": g.rig.day})
		if drawn: for i in 2: await Capture.draw(self)
		say(v.id)
		tables(12)
	# What goes with each part.
	var parts := []
	if "parts" in g:
		for n in g.parts: parts.append([n, g.parts[n]])
		parts.append(["town", g.town])
	else: parts = [["life", g.life], ["finish", g.finish], ["ride", g.ride], ["town", g.town]]
	print("MEM DONE")
	quit()
