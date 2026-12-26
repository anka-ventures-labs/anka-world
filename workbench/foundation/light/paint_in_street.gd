extends SceneTree
# What the paint of a car sees of a street of plain boxes, with a probe and with the sky alone. OUT.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const PaintShader := preload("res://addons/anka_world/dressing/paint.gdshader")
func box(at: Vector3, size: Vector3, tone: Color) -> void:
	var n := MeshInstance3D.new()
	n.mesh = BoxMesh.new()
	n.mesh.size = size
	n.position = at
	n.material_override = StandardMaterial3D.new()
	n.material_override.albedo_color = tone
	root.add_child(n)
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({})
	rig.sun.shadow_enabled = true
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	box(Vector3(0, -0.05, 0), Vector3(200, 0.1, 200), Color(0.3, 0.3, 0.3))
	box(Vector3(9, 0, 0), Vector3(8, 0.3, 200), Color(0.55, 0.54, 0.5))
	# A white front with dark windows, and trunks before it.
	for i in range(-6, 7):
		box(Vector3(18, 8, i * 9.0), Vector3(4, 16, 9), Color(0.85, 0.85, 0.82) if i % 3 else Color(0.8, 0.3, 0.1))
		for y in [2.0, 6.5, 11.0]: box(Vector3(15.9, y, i * 9.0), Vector3(0.2, 3, 5), Color(0.03, 0.03, 0.04))
		box(Vector3(8, 3, i * 9.0 + 3), Vector3(0.4, 6, 0.4), Color(0.25, 0.18, 0.1))
		box(Vector3(8, 7, i * 9.0 + 3), Vector3(3, 2, 3), Color(0.1, 0.25, 0.05))
	var target := Capture.attach(root)
	target.size = Vector2i(960, 540)
	var camera := Camera3D.new()
	target.add_child(camera)
	camera.fov = 38
	camera.current = true
	rig.sun_direction = Vector3(0.45, 0.62, 0.64).normalized()
	rig.update_light()
	rig.update_sky()
	var sharp := Shader.new()
	var code: String = FileAccess.get_file_as_string("res://addons/anka_world/dressing/paint.gdshader").replace('#include "wet.gdshaderinc"', '#include "res://addons/anka_world/vehicles/wet.gdshaderinc"')
	sharp.code = code.replace("ROUGHNESS = rough;", "ROUGHNESS = .04;").replace("METALLIC = metal;", "METALLIC = 0.;").replace("CLEARCOAT = smoothstep(.1, .5, open);", "CLEARCOAT = 0.;")
	for how in ["sky", "probe", "probe-wide"]:
		var car := Car.new()
		root.add_child(car)
		car.open("res://assets/cars/vinfast_vf9", {"pigment": "#1b2b66", "probe": how.begins_with("probe"), "throws": false})
		car.put(0.0)
		if how.ends_with("sharp"):
			for key in car.body.finishes:
				var mat = car.body.finishes[key]
				if mat is ShaderMaterial and mat.shader == PaintShader: mat.shader = sharp
		# The side that faces the houses, from between them.
		camera.look_at_from_position(Vector3(7.0, 1.5, 4.5), Vector3(0, 0.8, 0))
		rig.toward = -camera.global_basis.z
		if how.begins_with("probe"):
			# car.gd makes one only for a car that somebody sits in.
			car.probe = preload("res://addons/anka_world/vehicles/surroundings.gd").new()
			car.add_child(car.probe)
			car.probe.setup(Vector3(2.0, 1.7, 5.1), Vector3(0, 0.85, 0))
			if how == "probe-wide": car.probe.size = Vector3(24, 6, 24)
		for i in 40:
			car.show_at(1 / 60.0, camera, {"daylight": 1.0})
			await Capture.draw(self)
			if i == 13: target.get_texture().get_image().save_png("%s/%s-14.png" % [out, how])
		target.get_texture().get_image().save_png("%s/%s.png" % [out, how])
		car.free()
	print("LAB DONE")
	quit()
