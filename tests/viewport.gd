extends SceneTree
const Capture = preload("res://addons/anka_world/lab/capture.gd")
func _initialize():
	run.call_deferred()
func run():
	var vp:=Capture.attach(root)
	assert(vp.size==Vector2i(1280,720))
	assert(not RenderingServer.render_loop_enabled)
	assert(vp.render_target_update_mode==SubViewport.UPDATE_ALWAYS)
	assert(vp.get_world_3d()==root.find_world_3d())
	await Capture.draw(self)
	print("PASS viewport configuration")
	quit()
