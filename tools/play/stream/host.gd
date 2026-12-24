extends SceneTree
# Plays a project's main scene for somebody who sits elsewhere: its picture goes to the video encoder, its sound to the relay, and keys, mouse and
# fingers come back. Started by serve.mjs, which says what the arguments are. Nothing of the place has to know about it. Without a graphics card the
# picture is black, which is enough for a test.
const SAME := ["msaa_3d", "screen_space_aa", "use_taa", "use_debanding", "mesh_lod_threshold", "positional_shadow_atlas_size", "scaling_3d_mode", "scaling_3d_scale"]
const LOOK := [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]
var target: SubViewport
var video := StreamPeerTCP.new()
var relay := StreamPeerTCP.new()
var capture := AudioEffectCapture.new()
var sender := Thread.new()
var ready_ := Semaphore.new()
var lock := Mutex.new()
var picture := PackedByteArray()
var closing := false
var said := ""
var held := {}
# Whether the place has caught the mouse, as places seen through somebody's eyes do.
var holds := false
var buttons := 0
var at := Vector2()
var took := 0.0
var frames := 0
var dropped := 0


func _initialize() -> void:
	run.call_deferred()


func value(name: String, other: int) -> int:
	var args := OS.get_cmdline_user_args()
	return int(args[args.find(name) + 1]) if args.has(name) else other


func meet(peer: StreamPeerTCP, port: int) -> bool:
	for i in 100:
		if peer.get_status() == StreamPeerTCP.STATUS_NONE: peer.connect_to_host("127.0.0.1", port)
		peer.poll()
		if peer.get_status() == StreamPeerTCP.STATUS_CONNECTED:
			peer.set_no_delay(true)
			return true
		if peer.get_status() == StreamPeerTCP.STATUS_ERROR: peer.disconnect_from_host()
		OS.delay_msec(50)
	return false


func run() -> void:
	if not meet(video, value("--stream-video", 0)) or not meet(relay, value("--stream-relay", 0)):
		push_error("Nobody takes the picture")
		quit(1)
		return
	# Somebody may be working at this computer.
	root.unfocusable = true
	Engine.max_fps = value("--stream-fps", 30)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	target = SubViewport.new()
	target.size = Vector2i(value("--stream-width", 1280), value("--stream-height", 720))
	target.world_3d = root.find_world_3d()
	target.handle_input_locally = true
	target.audio_listener_enable_3d = true
	target.audio_listener_enable_2d = true
	# Drawn when asked, not when a window wants it: the screen here may be locked or covered. And once each time: while a picture is on its way back, the
	# engine draws by itself, loop or no loop, and drew the whole place again for nobody. A view that is drawn once is left out then.
	target.render_target_update_mode = SubViewport.UPDATE_ONCE
	RenderingServer.render_loop_enabled = false
	root.add_child(target)
	root.disable_3d = true
	capture.buffer_length = 0.5
	AudioServer.add_bus_effect(0, capture)
	sender.start(send)
	target.add_child(load(ProjectSettings.get_setting("application/run/main_scene")).instantiate())
	# The place has set its window up by now.
	for name in SAME: target.set(name, root.get(name))
	var share := value("--stream-share", 100)
	if share < 100:
		target.scaling_3d_mode = Viewport.SCALING_3D_MODE_METALFX_SPATIAL if OS.get_name() == "macOS" else Viewport.SCALING_3D_MODE_FSR
		target.scaling_3d_scale = share / 100.0
	tell({"ready": true, "rate": AudioServer.get_mix_rate()})
	var device := RenderingServer.get_rendering_device()
	var black := PackedByteArray()
	if device == null: black.resize(target.size.x * target.size.y * 4)
	var began := Time.get_ticks_msec()
	# Seconds that shaders have not been told of yet, and the length of the last frame. The engine's own draws tell theirs.
	var owed := 0.0
	var last := 0.0
	var drawn := Engine.get_frames_drawn()
	while not closing:
		await process_frame
		var from := Time.get_ticks_usec()
		if Engine.get_frames_drawn() != drawn: owed -= last
		drawn = Engine.get_frames_drawn()
		last = root.get_process_delta_time()
		owed += last
		target.render_target_update_mode = SubViewport.UPDATE_ONCE
		RenderingServer.force_draw(false, maxf(owed, 0.0))
		owed = minf(owed, 0.0)
		# Comes two frames later, as it is. Waiting for it and converting it costs more than drawing it.
		if device: device.texture_get_data_async(RenderingServer.texture_get_rd_texture(target.get_texture().get_rid()), 0, take)
		else: take(black)
		took += (Time.get_ticks_usec() - from) / 1000.0
		frames += 1
		sound()
		hear()
		var caught := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
		if caught != holds:
			holds = caught
			tell({"mouse": caught})
		if Time.get_ticks_msec() - began > 5000:
			tell({"fps": frames * 1000.0 / (Time.get_ticks_msec() - began), "ms": took / frames, "dropped": dropped})
			began = Time.get_ticks_msec()
			took = 0.0
			frames = 0
			dropped = 0
	# As if its window were closed, so that it can save.
	root.propagate_notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
	quit()


# Also when the game ended by itself. The relay lets go of the picture once this has let go of the relay, so the sender does not wait for ever.
func _finalize() -> void:
	closing = true
	relay.disconnect_from_host()
	ready_.post()
	if sender.is_started(): sender.wait_to_finish()


func take(data: PackedByteArray) -> void:
	lock.lock()
	if not picture.is_empty(): dropped += 1
	picture = data
	lock.unlock()
	ready_.post()


# Beside the game: the encoder may take a while over a picture. Only the newest one waits.
func send() -> void:
	while true:
		ready_.wait()
		if closing: return
		lock.lock()
		var data := picture
		picture = PackedByteArray()
		lock.unlock()
		if not data.is_empty() and video.put_data(data) != OK:
			closing = true
			return


# One line of JSON each way. Sound goes as a line that says how many bytes follow it.
func tell(what: Dictionary, data := PackedByteArray()) -> void:
	if relay.put_data((JSON.stringify(what) + "\n").to_utf8_buffer() + data) != OK: closing = true


func sound() -> void:
	var waiting := capture.get_frames_available()
	if waiting < 256: return
	var data := capture.get_buffer(waiting).to_byte_array()
	tell({"sound": data.size()}, data)


func hear() -> void:
	relay.poll()
	if relay.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		closing = true
		return
	var size := relay.get_available_bytes()
	if size == 0: return
	said += relay.get_data(size)[1].get_string_from_ascii()
	var lines := said.split("\n")
	said = lines[-1]
	for i in lines.size() - 1:
		var what = JSON.parse_string(lines[i])
		if what is Dictionary: act(what)


func act(what: Dictionary) -> void:
	if what.has("key"): key(OS.find_keycode_from_string(str(what.key)), bool(what.get("down", false)))
	elif what.has("look"): mouse(Vector2(what.look[0], what.look[1]) * Vector2(target.size), int(what.look[2]))
	elif what.has("move"): moved(Vector2(what.move[0], what.move[1]) * Vector2(target.size))
	elif what.has("wheel"):
		for down in [true, false]: button(MOUSE_BUTTON_WHEEL_UP if what.wheel < 0 else MOUSE_BUTTON_WHEEL_DOWN, down)
	elif what.has("quit"): closing = true
	elif what.has("release"):
		for code in held.keys(): key(code, false)
		mouse(at, 0)


func key(code: Key, down: bool) -> void:
	if code == KEY_NONE or held.has(code) == down: return
	if down: held[code] = true
	else: held.erase(code)
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = down
	event.shift_pressed = held.has(KEY_SHIFT)
	event.ctrl_pressed = held.has(KEY_CTRL)
	event.alt_pressed = held.has(KEY_ALT)
	give(event)


func button(index: MouseButton, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = index
	event.pressed = down
	event.button_mask = buttons
	event.position = at
	event.global_position = at
	give(event)


# Where the pointer is, and which buttons are down: 1 left, 2 right.
func mouse(to: Vector2, down: int) -> void:
	var from := at
	at = to
	for index: MouseButton in LOOK:
		var bit: int = 1 << (index - 1)
		if (down & bit) != (buttons & bit):
			buttons ^= bit
			# A finger that lands elsewhere has not dragged the view there.
			from = to
			button(index, bool(down & bit))
	moved(to - from)


func moved(by: Vector2) -> void:
	if by == Vector2.ZERO: return
	var event := InputEventMouseMotion.new()
	event.position = at
	event.global_position = at
	event.relative = by
	event.button_mask = buttons
	give(event)


# The scene gets the event, and Input knows what is held. The window here has nothing in it that listens.
func give(event: InputEvent) -> void:
	Input.parse_input_event(event)
	target.push_input(event, true)
