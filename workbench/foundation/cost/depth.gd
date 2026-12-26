extends SceneTree
# Processor time of all threads for one picture of the yard, with each part of rig.depth(). No words. Linux.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
func _initialize() -> void: run.call_deferred()
func vec(v: Array) -> Vector3: return Vector3(v[0], v[1], v[2])
func ticks() -> int:
	var row := FileAccess.open("/proc/self/stat", FileAccess.READ).get_line().get_slice(") ", 1).split(" ")
	return row[11].to_int() + row[12].to_int()
func run() -> void:
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"even_sky": true})
	rig.update_light()
	rig.update_sky()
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
	target.size = Vector2i(1280, 720)
	target.use_hdr_2d = true
	target.msaa_3d = Viewport.MSAA_4X
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.look_at_from_position(Vector3(10, 1.7, 12), Vector3(0, 1, 0))
	var e := rig.environment
	for round_ in 2:
		for how in [["none", 0, 0, 0], ["ssao", 1, 0, 0], ["ssil", 0, 1, 0], ["ssao ssil", 1, 1, 0], ["ssr 48", 0, 0, 1], ["all", 1, 1, 1]]:
			e.ssao_enabled = how[1] == 1
			e.ssil_enabled = how[2] == 1
			e.ssr_enabled = how[3] == 1
			e.ssr_max_steps = 48
			for i in 3: await Capture.draw(self)
			var a := ticks()
			for i in 10: await Capture.draw(self)
			print("COST %s %.0f ms  video %.1f MB" % [how[0], (ticks() - a) * 10.0 / 10.0, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0])
	quit()
