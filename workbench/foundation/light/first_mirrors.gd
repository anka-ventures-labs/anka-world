extends SceneTree
# What a car mirrors in each single picture after the start and after a leap into night: brightest and mean. OUT shared|own.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Surroundings := preload("res://addons/anka_world/vehicles/surroundings.gd")
var target: SubViewport
var rig
var probe
var shared := false
var car
func _initialize() -> void: run.call_deferred()
func light(hour: float) -> void:
	rig.sun_direction = Vector3(cos(deg_to_rad(hour)), sin(deg_to_rad(hour)), 0.3).normalized()
	rig.update_light()
	rig.update_sky()
func one(cut := false) -> Array:
	if shared:
		probe.offer(car.position + Vector3.UP * 1.7)
		probe.about(Vector3(5, 1.6, 4), rig.day, cut)
	elif probe: probe.sync(rig.day, cut)
	await Capture.draw(self)
	var im := target.get_texture().get_image()
	im.convert(Image.FORMAT_RGBF)
	var most := 0.0
	var sum := Vector3.ZERO
	var n := 0
	for x in range(130, 190, 2):
		for y in range(82, 112, 2):
			var c := im.get_pixel(x, y)
			most = maxf(most, maxf(c.r, maxf(c.g, c.b)))
			sum += Vector3(c.r, c.g, c.b)
			n += 1
	return [most, sum / n, im]
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	shared = OS.get_cmdline_user_args()[1] == "shared"
	rig = Rig.new()
	root.add_child(rig)
	rig.setup({})
	rig.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	rig.environment.glow_enabled = false
	light(50)
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var box := func(at: Vector3, size: Vector3, tone: Color) -> void:
		var node := MeshInstance3D.new()
		node.mesh = BoxMesh.new()
		node.mesh.size = size
		node.material_override = StandardMaterial3D.new()
		node.material_override.albedo_color = tone
		node.position = at
		root.add_child(node)
	box.call(Vector3(0, -0.5, 0), Vector3(200, 1, 200), Color(0.35, 0.35, 0.35))
	box.call(Vector3(0, 6, 9), Vector3(60, 12, 1), Color(0.85, 0.3, 0.1))
	box.call(Vector3(0, 6, -9), Vector3(60, 12, 1), Color(0.1, 0.6, 0.2))
	target = Capture.attach(root)
	target.size = Vector2i(320, 180)
	target.use_hdr_2d = true
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 50
	eye.look_at_from_position(Vector3(5, 1.6, 4), Vector3(0, 0.7, 0))
	# A probe that has photographed something blinding and goes: its picture stays in the memory of the card, which the next probe gets.
	var glare := Surroundings.new()
	root.add_child(glare)
	glare.share()
	var lamp := MeshInstance3D.new()
	lamp.mesh = BoxMesh.new()
	lamp.mesh.size = Vector3(12, 12, 12)
	lamp.position = Vector3(0, 30, 0)
	lamp.material_override = StandardMaterial3D.new()
	lamp.material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	lamp.material_override.albedo_color = Color(500, 380, 450)
	lamp.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
	root.add_child(lamp)
	eye.position.y += 0.001
	glare.position = lamp.position
	var here := eye.transform
	eye.position = lamp.position + Vector3(0, 0, 3)
	for k in 24:
		glare.about(lamp.position, 1.0, k == 0)
		await Capture.draw(self)
	eye.transform = here
	glare.free()
	lamp.free()
	for k in 3: await Capture.draw(self)
	car = Car.new()
	root.add_child(car)
	var folder := "res://assets/cars/" + DirAccess.get_directories_at("res://assets/cars")[0]
	car.open(folder, {"inside": not shared, "probe": not shared})
	if shared:
		probe = Surroundings.new()
		probe.share()
		root.add_child(probe)
	else: probe = car.probe
	print("PROBE ", OS.get_cmdline_user_args()[1], " ", probe, " ", folder)
	var show := func(name: String, i: int, got: Array) -> void:
		print("%s %2d brightest %8.2f mean %6.3f %6.3f %6.3f mask %x" % [name, i, got[0], got[1].x, got[1].y, got[1].z, probe.reflection_mask if probe else 0])
		var im: Image = got[2]
		im.convert(Image.FORMAT_RGB8)
		im.save_png("%s/%s_%02d.png" % [out, name, i])
	for i in 34: show.call("start", i + 1, await one())
	light(-12)
	for i in 34: show.call("night", i + 1, await one(i == 0))
	print("LAB DONE")
	quit()
