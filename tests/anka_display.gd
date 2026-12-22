extends SceneTree
# Panel plans for ordinary and dense screens, with and without an upscaler.
# With a display it also fits a real window and reads back what it got.
const Panel_ := preload("res://addons/anka_world/display/panel.gd")
var failed := false


func check(ok: bool, what: String) -> void:
	if not ok:
		failed = true
		push_error(what)


func _initialize() -> void:
	for metal in [false, true]:
		var plain := Panel_.plan(1.0, true, metal)
		check(plain.scale == 1.0 and plain.mode == Viewport.SCALING_3D_MODE_BILINEAR, "An ordinary screen is upscaled")
	check(Panel_.plan(2.0, true, true) == {"scale": 0.5, "mode": Viewport.SCALING_3D_MODE_METALFX_SPATIAL}, "Retina without MetalFX")
	check(Panel_.plan(2.0, true, false).mode == Viewport.SCALING_3D_MODE_FSR, "No upscaler off Metal")
	check(Panel_.plan(2.0, false, false).mode == Viewport.SCALING_3D_MODE_BILINEAR, "FSR on Compatibility")
	check(absf(Panel_.plan(1.5, true, false).scale - 2.0 / 3.0) < 1e-6, "A 150% screen draws the wrong share")
	check(Panel_.plan(3.0, true, true).scale == 0.5, "Asks more than twofold of an upscaler")
	# A 13 inch MacBook Air, an ordinary monitor to its left, a small laptop.
	var air := Rect2i(0, 74, 2560, 1500)
	check(Panel_.frame(Vector2i(1280, 720), 2.0, air) == Rect2i(0, 104, 2560, 1440), "Window on a Retina panel")
	check(Panel_.frame(Vector2i(1280, 720), 1.0, Rect2i(-1920, 30, 1920, 965)) == Rect2i(-1600, 152, 1280, 720), "Window on another screen")
	var small := Panel_.frame(Vector2i(1280, 720), 2.0, Rect2i(0, 0, 2304, 1200))
	check(small.size.x <= 2304 and small.size.y <= 1200 and absf(small.size.aspect() - 16.0 / 9.0) < 0.01, "The window leaves the screen")
	check(Panel_.frame(Vector2i(1280, 480), 2.0, Rect2i(0, 0, 1, 2)).size == Vector2i.ONE, "Tiny window collapsed")
	if DisplayServer.get_name() == "headless":
		var before := root.size
		Panel_.fit(root, Vector2i(640, 360))
		check(root.size == before, "Changed a headless window")
	else:
		await process_frame
		var before := root.size
		Panel_.fit(root, Vector2i(640, 360))
		var connections := root.dpi_changed.get_connections().size()
		Panel_.fit(root, Vector2i(640, 360))
		check(root.dpi_changed.get_connections().size() == connections, "Duplicate DPI listener")
		for i in 5: await process_frame
		var density := DisplayServer.screen_get_scale(root.current_screen)
		if DisplayServer.get_name() == "macOS": density = DisplayServer.screen_get_max_scale()
		check(root.size == before if density <= 1.0 else absf(root.size.x / density - 640.0) <= 1.0, "The window is %s at density %s" % [root.size, density])
		check(absf(root.scaling_3d_scale * minf(density, 2.0) - 1.0) < 1e-6, "3D is not one pixel a point")
		check((root.screen_space_aa != Viewport.SCREEN_SPACE_AA_DISABLED) == (density > 1.0), "The upscaler gets raw stair steps, or an ordinary screen changed")
		print("ANKA DISPLAY window ", root.size, " density ", density, " 3D ", root.scaling_3d_scale, " mode ", root.scaling_3d_mode)
	if not failed: print("ANKA DISPLAY OK")
	quit(1 if failed else 0)
