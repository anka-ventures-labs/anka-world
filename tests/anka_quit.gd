extends SceneTree
## A game quits although work of low priority still waits for its turn, as it does on a busy machine after a group is done.  -- land | thicket | none
## Without addons/anka_world/threads.gd Godot 4.7.2 never comes to an end here: "none" shows that it still does not, and that this is worth its while.


func _initialize() -> void:
	var who := OS.get_cmdline_user_args()[0]
	if who != "none": root.add_child(load("res://addons/anka_world/" + {"land": "landscape/land.gd", "thicket": "planting/thicket.gd"}[who]).new())
	# More than may run side by side, on any machine of ours.
	for i in OS.get_processor_count() * 2: WorkerThreadPool.add_task(OS.delay_msec.bind(40))
	print("ANKA QUIT OK")
	quit()
