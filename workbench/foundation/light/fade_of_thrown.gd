extends SceneTree
# Does light from the screen go without a step when its strength goes to nothing? No words.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
func _initialize() -> void: run.call_deferred()
func vec(v: Array) -> Vector3: return Vector3(v[0], v[1], v[2])
func run() -> void:
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"even_sky": true})
	rig.cover = 1.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	for b in JSON.parse_string(FileAccess.get_file_as_string("res://tests/yard.json")).boxes:
		var node := MeshInstance3D.new()
		node.mesh = BoxMesh.new()
		node.mesh.size = vec(b.size)
		node.position = vec(b.at)
		node.material_override = StandardMaterial3D.new()
		root.add_child(node)
	var target := Capture.attach(root)
	target.size = Vector2i(640, 360)
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.look_at_from_position(Vector3(10, 1.7, 12), Vector3(0, 1, 0))
	var e := rig.environment
	e.ssil_radius = 2.6
	var first: Image
	for strong in [-1.0, 0.003, 0.05, 0.3, 1.25]:
		e.ssil_enabled = strong >= 0.0
		if strong >= 0.0: e.ssil_intensity = strong
		for i in 10 if strong < 0.0 else 4:
			rig.update_light()
			rig.update_sky()
			await Capture.draw(self)
		var im := target.get_texture().get_image()
		im.convert(Image.FORMAT_RGB8)
		if first == null: first = im
		var most := 0.0
		var sum := 0.0
		for x in range(0, 640, 2):
			for y in range(0, 360, 2):
				var d: float = absf(im.get_pixel(x, y).get_luminance() - first.get_pixel(x, y).get_luminance()) * 255.0
				most = maxf(most, d)
				sum += d
		print("FADE %.3f: mean %.2f of 255, most %.0f" % [strong, sum / (320 * 180), most])
	quit()
