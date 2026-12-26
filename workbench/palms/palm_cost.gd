extends SceneTree
## Triangles and draws of a few views, with the old and the new simple form of the feather palms.
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const W := "BENCH/work/"
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var game = load("res://main.tscn").instantiate()
	root.add_child(game); game.set_process(false)
	await process_frame
	var target := Capture.attach(root)
	target.size = Vector2i(640, 360); target.mesh_lod_threshold = 0.5
	game.camera.get_parent().remove_child(game.camera); target.add_child(game.camera); game.camera.current = true
	var grove = game.parts.finish.finish.grove
	print("COST profile near %s mid %s shade %s mid_shadows %s" % [grove.profile.near, grove.profile.mid, grove.profile.shade, grove.profile.mid_shadows])
	for view in JSON.parse_string(FileAccess.get_file_as_string(W + "palm_views.json")):
		game.show_view(view); game.light()
		for i in 8: await Capture.draw(self)
		var palms := []
		var there := {}
		for kind in ["coconut", "royal"]:
			if not grove._kinds.has(kind): continue
			var k: Dictionary = grove._kinds[kind]
			palms += k.forms + k.shades
			for v in k.variants.size():
				for i in 2: there["%s %s" % [kind, ["near", "middle"][i]]] = there.get("%s %s" % [kind, ["near", "middle"][i]], 0) + _n(k.forms[v * 2 + i])
				there[kind + " shade"] = there.get(kind + " shade", 0) + _n(k.shades[v])
		var new := await _count(target)
		var swapped := []
		for kind in ["coconut", "royal"]:
			if not grove._kinds.has(kind): continue
			var k: Dictionary = grove._kinds[kind]
			for v in k.variants.size():
				var doc := GLTFDocument.new(); var state := GLTFState.new()
				doc.append_from_buffer(FileAccess.get_file_as_bytes(W + "oldpalms/%s_%d.glb.bin" % [kind, v]), "", state)
				var scene := doc.generate_scene(state)
				var mesh: ArrayMesh = (scene.find_child("mid") as MeshInstance3D).mesh
				for node in [k.forms[v * 2 + 1], k.shades[v]]:
					var own: ArrayMesh = node.multimesh.mesh
					var mine: ArrayMesh = mesh.duplicate()
					for s in mine.get_surface_count(): mine.surface_set_material(s, own.surface_get_material(s))
					swapped.append([node, own]); node.multimesh.mesh = mine
				scene.free()
		var old := await _count(target)
		for one in swapped: one[0].multimesh.mesh = one[1]
		for node in palms: node.visible = false
		var none := await _count(target)
		for node in palms: node.visible = true
		print("COST %s  new %s  old %s  without palms %s  %s" % [view.id, _say(new), _say(old), _say(none), there])
		print("COST %s  share of palms: new %.1f %%, old %.1f %%" % [view.id, 100 * (1 - (none.y + none.w) / (new.y + new.w)), 100 * (1 - (none.y + none.w) / (old.y + old.w))])
	print("COST DONE")
	preload("res://addons/anka_world/threads.gd").settle()
	quit()
func _n(node: MultiMeshInstance3D) -> int: return node.multimesh.instance_count if node.multimesh.visible_instance_count < 0 else node.multimesh.visible_instance_count
func _say(v: Vector4) -> String: return "%d+%d draws %.2f+%.2f M" % [v.x, v.z, v.y / 1e6, v.w / 1e6]
func _count(target: Viewport) -> Vector4:
	for i in 2: await Capture.draw(self)
	var info := func(type: int, what: int) -> int: return RenderingServer.viewport_get_render_info(target.get_viewport_rid(), type, what)
	return Vector4(info.call(0, 2), info.call(0, 1), info.call(1, 2), info.call(1, 1))
