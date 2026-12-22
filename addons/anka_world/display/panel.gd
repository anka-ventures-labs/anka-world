extends RefCounted
## Fills a dense panel with sharp pixels without drawing more of the world.
##
## A Retina screen has four real pixels for every point. A game that ignores
## them is stretched by the system and looks soft. This gives the window all
## of them, keeps the 3D picture at one pixel a point, and rebuilds the rest
## with an upscaler. Type and other 2D drawing get the full panel. On an
## ordinary screen nothing changes.
##
## Turn on display/window/dpi/allow_hidpi in the project, then once at start:
##   Panel.fit(get_window(), Vector2i(1280, 720))


## How to draw 3D on a screen with this many pixels a point.
static func plan(density: float, forward_plus: bool, metal_fx: bool) -> Dictionary:
	if density <= 1.0:
		return {"scale": 1.0, "mode": Viewport.SCALING_3D_MODE_BILINEAR}
	# MetalFX and FSR rebuild at most twice each way.
	var out := {"scale": clampf(1.0 / density, 0.5, 1.0), "mode": Viewport.SCALING_3D_MODE_BILINEAR}
	if metal_fx: out.mode = Viewport.SCALING_3D_MODE_METALFX_SPATIAL
	elif forward_plus: out.mode = Viewport.SCALING_3D_MODE_FSR
	return out


## A window of this many points, no larger than the screen has room for.
static func frame(points: Vector2i, density: float, room: Rect2i) -> Rect2i:
	var size := Vector2(points) * density
	size *= minf(1.0, minf(room.size.x / size.x, room.size.y / size.y))
	var whole := Vector2i(size.round())
	return Rect2i(room.position + (room.size - whole) / 2, whole)


static func fit(window: Window, points: Vector2i) -> void:
	if DisplayServer.get_name() == "headless": return
	var density := DisplayServer.screen_get_scale(window.current_screen)
	# A project window size counts pixels, so it opens small on such a panel.
	if density > 1.0 and window.mode == Window.MODE_WINDOWED:
		var place := frame(points, density, DisplayServer.screen_get_usable_rect(window.current_screen))
		window.size = place.size
		window.position = place.position
	_draw(window)
	# The window may be dragged to a screen of another density.
	window.dpi_changed.connect(_draw.bind(window))


static func _draw(window: Window) -> void:
	var device := RenderingServer.get_rendering_device()
	var how := plan(DisplayServer.screen_get_scale(window.current_screen),
		RenderingServer.get_current_rendering_method() == "forward_plus",
		device != null and device.has_feature(RenderingDevice.SUPPORTS_METALFX_SPATIAL))
	window.scaling_3d_mode = how.mode
	window.scaling_3d_scale = how.scale
