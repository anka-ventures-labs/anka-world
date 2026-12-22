extends SceneTree
# Every timed frame is drawn exactly once, also while the scene frees GPU
# resources, which makes the main loop draw too. Needs a graphics device.
#   godot --path . --audio-driver Dummy --script tests/anka_pace.gd
const Capture = preload("res://addons/anka_world/lab/capture.gd")
const Pace = preload("res://addons/anka_world/lab/pace.gd")
var held: ImageTexture
var draws := 0
var steps := 0


class Counter extends Node:
	var ticks := 0
	func _process(_delta: float) -> void:
		ticks += 1


func _initialize():
	run.call_deferred()


func churn() -> void:
	steps += 1
	held = ImageTexture.create_from_image(Image.create(64, 64, false, Image.FORMAT_RGBA8))


func run():
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await process_frame
	var target := Capture.attach(root)
	var camera := Camera3D.new()
	target.add_child(camera)
	var counter := Counter.new()
	target.add_child(counter)
	var order_errors := []
	RenderingServer.frame_post_draw.connect(func():
		draws += 1
		if draws != counter.ticks or draws != steps: order_errors.append([draws, counter.ticks, steps])
	)
	var ok := true
	for mode in ["still", "churn", "mixed"]:
		counter.ticks = 0
		draws = 0
		steps = 0
		var step := func():
			if mode == "churn" or (mode == "mixed" and steps % 6 == 0): churn()
			else: steps += 1
		var got: Dictionary = await Pace.measure(self, step, 30, 5)
		if draws != 36 or not order_errors.is_empty() or steps != 36:
			push_error("36 frames drew %d times, out of order %s" % [draws, order_errors])
			ok = false
		if not (got.mean > 0.0 and got.median <= got.p95 and got.p95 <= got.worst):
			push_error("Bad summary %s" % got)
			ok = false
		if mode == "churn" and got.shared == 0:
			push_error("The main loop never drew, so this proves nothing. Has Godot changed?")
			ok = false
		print("PACE ", mode, " draws ", draws, " ", got)
	draws = 0
	for i in 36:
		churn()
		await Capture.draw(self)
	print("PACE forced draws alone: 36 frames drew ", draws, " times")
	print("Pace OK" if ok else "Pace FAILED")
	quit(0 if ok else 1)
