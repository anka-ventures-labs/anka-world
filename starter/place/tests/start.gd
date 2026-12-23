extends SceneTree
# The starter scene: the sun comes from the place, and what is drawn also stops the walker.


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var scene: Node3D = load("res://main.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	var ok := true
	for name in scene.place.blocks:
		var b: Dictionary = scene.place.blocks[name]
		var middle := Vector3(b.at[0], 0, b.at[2])
		scene.walker.place(middle + Vector3(b.size[0] * 0.5 + 1.0, 0, 0))
		for i in 240: scene.walker.step(1.0 / 60, Vector2(0, 1), PI / 2, 1.35)
		var gap: float = scene.walker.body.x - middle.x - b.size[0] * 0.5
		if gap < 0.15 or gap > 0.4:
			ok = false
			push_error("%s was left at %.2f m" % [name, gap])
	scene.hour = 12.0
	scene.light()
	var noon: float = scene.rig.sun_direction.y
	scene.hour = 0.0
	scene.light()
	if noon < 0.2 or scene.rig.sun_direction.y > -0.2:
		ok = false
		push_error("The sun does not follow the clock")
	if ok: print("START OK")
	quit(0 if ok else 1)
