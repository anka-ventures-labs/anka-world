extends SceneTree
const Capture = preload("res://addons/anka_world/lab/capture.gd")
const Pace = preload("res://addons/anka_world/lab/pace.gd")
func _initialize():
	run.call_deferred()
func run():
	var vp:=Capture.attach(root)
	assert(vp.size==Vector2i(1280,720))
	assert(not RenderingServer.render_loop_enabled)
	assert(vp.render_target_update_mode==SubViewport.UPDATE_ALWAYS)
	assert(vp.get_world_3d()==root.find_world_3d())
	var samples: Array[float] = []
	for i in 30: samples.append(30.0 - i)
	var summary := Pace._summary(samples)
	assert(summary.mean == 15.5 and summary.median == 15.5)
	assert(summary.p95 == 29.0 and summary.worst == 30.0)
	assert(Pace._summary([3.0]).median == 3.0)
	await Capture.draw(self)
	print("PASS viewport configuration")
	quit()
