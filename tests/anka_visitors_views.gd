extends SceneTree
# People who stand about, on a real renderer: godot --path . --audio-driver Dummy --script tests/anka_visitors_views.gd [-- SHADER]
# Between two recorded frames everybody has to be between them. A hand once swung 22 cm aside there and back, twelve times a second.
const Standing := preload("res://addons/anka_world/people/standing.gd")
const SHELF := "res://assets/people/lookout"
const SIDE := 800
const HIGH := 2.2      # metres in the picture


func _initialize(): run.call_deferred()


func run() -> void:
	var stage := SubViewport.new()
	stage.size = Vector2i(SIDE, SIDE)
	stage.transparent_bg = true
	stage.own_world_3d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = HIGH
	camera.position = Vector3(0, 1.0, -5)
	camera.rotation.y = PI
	stage.add_child(camera)
	var bad := 0
	var other := OS.get_cmdline_user_args()
	for name in DirAccess.get_directories_at(SHELF):
		var one := Standing.new()
		stage.add_child(one)
		one.open(SHELF.path_join(name))
		if other:
			var old := Shader.new()
			old.code = FileAccess.get_file_as_string(other[0])
			one.material_override.shader = old
		var worst := 0
		var at := 0.0
		# Where the turns differ most from one frame to the next, by the picture of motions itself.
		for f in _quick(one, 6):
			var seen := []
			for g in [f, f + 0.5, f + 1.0]:
				one.set_instance_shader_parameter("row", g)
				for i in 2: await RenderingServer.frame_post_draw
				var mask := BitMap.new()
				mask.create_from_image_alpha(stage.get_texture().get_image(), 0.3)
				seen.append(mask)
			var all := Rect2i(0, 0, SIDE, SIDE)
			for y in range(0, SIDE, 2):
				for x in range(0, SIDE, 2):
					if seen[2].get_bit(x, y): seen[0].set_bit(x, y, true)
			# Three centimetres of room.
			seen[0].grow_mask(roundi(0.03 / HIGH * SIDE), all)
			var out := 0
			for y in range(0, SIDE, 2):
				for x in range(0, SIDE, 2): out += int(seen[1].get_bit(x, y) and not seen[0].get_bit(x, y))
			if out > worst:
				worst = out
				at = f
		print("%s: %d points astray, at %.1f" % [name, worst, at])
		if worst > 12: bad += 1
		one.free()
	print("ANKA VISITORS VIEWS OK" if bad == 0 else "FAIL: %d people leave their way between two frames" % bad)
	quit(1 if bad else 0)


# The frames after which bones turn most.
func _quick(one, many: int) -> Array:
	var image: Image = one.material_override.get_shader_parameter("motion").get_image()
	var turns := []
	for name in one.sheet.motions:
		var m: Dictionary = one.sheet.motions[name]
		for f in range(int(m.first), int(m.first + m.frames) - 1):
			var most := 0.0
			for b in one.sheet.bones.size():
				var p := image.get_pixel(b * 2, f)
				var q := image.get_pixel(b * 2, f + 1)
				most = maxf(most, 1.0 - absf(p.r * q.r + p.g * q.g + p.b * q.b + p.a * q.a))
			turns.append([most, f])
	turns.sort_custom(func(a, b): return a[0] > b[0])
	return turns.slice(0, many).map(func(row): return float(row[1]))
