extends SceneTree
# Processor time for one picture and how soon a light set once is there, for the ways of gathering the sky. fast|even|even128|... Linux.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
func _initialize() -> void: run.call_deferred()
func ticks() -> int:
	var row := FileAccess.open("/proc/self/stat", FileAccess.READ).get_line().get_slice(") ", 1).split(" ")
	return row[11].to_int() + row[12].to_int()
func run() -> void:
	var mode: String = OS.get_cmdline_user_args()[0]
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"even_sky": mode.begins_with("even")})
	if mode == "even128": rig.environment.sky.radiance_size = Sky.RADIANCE_SIZE_128
	rig.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var target := Capture.attach(root)
	target.size = Vector2i(64, 64)
	target.use_hdr_2d = true
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 20
	var patch := MeshInstance3D.new()
	patch.mesh = QuadMesh.new()
	patch.material_override = StandardMaterial3D.new()
	root.add_child(patch)
	patch.look_at_from_position(Vector3(0, 3, 0), Vector3(0, 2, 0), Vector3.BACK)
	eye.look_at_from_position(Vector3(0, 5, 0), Vector3(0, 3, 0), Vector3.BACK)
	rig.cover = 1.0
	rig.update_light()
	rig.update_sky()
	var row := []
	for i in 12:
		await Capture.draw(self)
		row.append("%.3f" % target.get_texture().get_image().get_pixel(32, 32).g)
	print("ONCE ", " ".join(row))
	var a := ticks()
	for i in 80:
		rig.time += 0.03
		rig.update_sky()
		await Capture.draw(self)
	print("COST %s %.0f ms of all threads a picture" % [mode, (ticks() - a) * 10.0 / 80.0])
	quit()
