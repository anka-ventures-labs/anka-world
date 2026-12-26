extends SceneTree
# Every vehicle of the engine is made ready as a street does it, so many times over. TIMES.
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	await process_frame
	var folders := []
	for kind in ["cars", "bikes"]:
		for name in DirAccess.get_directories_at("res://assets/" + kind): folders.append("res://assets/%s/%s" % [kind, name])
	for time in int(OS.get_cmdline_user_args()[0]):
		var fleet := Fleet.new()
		root.add_child(fleet)
		fleet.near = 20.0
		fleet.dress(folders.map(func(f): return {"folder": f}))
		var a := Time.get_ticks_msec()
		if time % 2: fleet.prepare()
		else:
			for i in 3000:
				if not fleet._read_on() and fleet._tasks.is_empty(): break
				await process_frame
		print("start %d: %d kinds ready in %d ms" % [time, fleet._ready.values().filter(func(r): return r != null).size(), Time.get_ticks_msec() - a])
		fleet.free()
		await process_frame
	print("LAB DONE")
	quit()
