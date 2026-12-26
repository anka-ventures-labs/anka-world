extends SceneTree
# The finder of flashes: godot --headless --script tests/anka_flashes.gd
const Flashes := preload("res://addons/anka_world/lab/flashes.gd")


func _initialize():
	var bad := 0
	# Leaves that flicker and a cloud that comes: nothing. A disc of light in one moment: one. A lamp that stays on: none.
	for case in [["leaves", 0], ["disc", 1], ["lamp", 0], ["two", 2]]:
		var flashes := Flashes.new()
		for t in 12:
			var picture := Image.create(960, 540, false, Image.FORMAT_RGB8)
			picture.fill(Color(0.3 + 0.01 * t, 0.35 + 0.01 * t, 0.2))
			for i in 400: picture.set_pixel((i * 7919 + t * 131) % 960, (i * 104729 + t * 17) % 540, Color.WHITE)
			if case[0] == "disc" and t == 5 or case[0] == "lamp" and t >= 5 or case[0] == "two" and t in [3, 8]:
				picture.fill_rect(Rect2i(500, 200, 40, 40), Color(0.6, 0.75, 0.4))
			flashes.add(picture)
		if flashes.count != case[1] or flashes.moments != 12:
			print("WRONG ", case[0], ": ", flashes.count, " flashes, worst ", flashes.worst)
			bad += 1
	print("anka flashes ok" if not bad else "FAILED")
	quit(bad)
