extends RefCounted
## Frame time for a study viewport, uncapped, without a presented window.
## Call capture.gd attach() first and turn vsync off.
##
## Forced draws alone give wrong answers. With the render loop off, Godot
## 4.7 still draws a whole extra frame whenever GPU resources wait to be
## freed, so a change that frees something each frame, such as a refreshed
## mirror, looks far slower or faster than it is. This draws each frame
## exactly once, whichever side does it.
##
## Compare means. Views that refresh in turn give a mix of short and long
## frames, and a median reports one of them.

## Start at process_frame. The synchronous step runs before nodes process.
## Only the main loop and this function may draw during the study. Returns
## milliseconds: mean, median, p95 and worst, and how many frames the main
## loop drew.
static func measure(tree: SceneTree, step := Callable(), frames := 60, settle := 8) -> Dictionary:
	assert(frames > 0 and settle >= 0)
	assert(not RenderingServer.render_loop_enabled, "Attach a capture viewport first")
	var state := {"drawn": false}
	var mark := func(): state.drawn = true
	RenderingServer.frame_post_draw.connect(mark)
	var times: Array[float] = []
	var shared := 0
	var last := 0
	for i in settle + frames + 1:
		if step.is_valid(): step.call()
		await tree.process_frame
		if state.drawn: shared += int(i > settle)
		else: RenderingServer.force_draw(false)
		state.drawn = false
		var now := Time.get_ticks_usec()
		if i > settle: times.append((now - last) / 1000.0)
		last = now
	RenderingServer.frame_post_draw.disconnect(mark)
	var result := _summary(times)
	result["shared"] = shared
	return result


# Sort in place. Median averages the central pair, p95 uses nearest rank.
static func _summary(times: Array[float]) -> Dictionary:
	var frames := times.size()
	var total := 0.0
	for t in times: total += t
	times.sort()
	return {
		"mean": total / frames,
		"median": (times[(frames - 1) / 2] + times[frames / 2]) * 0.5,
		"p95": times[ceili(frames * 0.95) - 1], "worst": times[-1],
	}
