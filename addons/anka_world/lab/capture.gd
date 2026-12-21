extends RefCounted
## For isolated capture processes only. Owns the rendering loop until exit.
## A real graphics device is required even without window presentation.

static func attach(window: Window) -> SubViewport:
	var target := SubViewport.new()
	target.size = Vector2i(1280,720)
	target.world_3d = window.find_world_3d()
	target.msaa_3d = window.msaa_3d
	target.screen_space_aa = window.screen_space_aa
	target.use_taa = window.use_taa
	target.scaling_3d_mode = window.scaling_3d_mode
	target.scaling_3d_scale = window.scaling_3d_scale
	target.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	RenderingServer.render_loop_enabled = false
	window.add_child(target)
	return target

static func draw(tree: SceneTree) -> void:
	# Sky tables and other canvas passes need to submit commands first.
	await tree.process_frame
	RenderingServer.force_draw(false)
