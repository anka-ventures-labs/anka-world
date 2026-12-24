extends SceneTree
## Quits with work still queued: godot --headless --path . --script tests/leave.gd. Without Leave.drain() this never ends (add -- hang to see it), so run it with a time limit.

const Leave := preload("res://addons/anka_world/interface/leave.gd")


func _init() -> void:
	for i in 60: WorkerThreadPool.add_task(OS.delay_msec.bind(5))
	if not OS.get_cmdline_user_args().has("hang"): root.tree_exiting.connect(Leave.drain)
	print("ANKA LEAVE OK")
	quit.call_deferred()
