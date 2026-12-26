extends SceneTree
# The road under and beside vehicles, with and without them, as raw light, for dark_traced.py. OUT VEHICLE,... such as cars/vinfast_vf7,bikes/honda_vision.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Car := preload("res://addons/anka_world/vehicles/car.gd")
func _initialize() -> void: run.call_deferred()
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"even_sky": true, "land": Vector3(0.12, 0.12, 0.12), "twilight": 2, "tonemap_mode": Environment.TONE_MAPPER_LINEAR, "bounce_energy": Vector2(0.14, 0.2)})
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 60.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var road := MeshInstance3D.new()
	road.mesh = PlaneMesh.new()
	road.mesh.size = Vector2(300, 300)
	road.material_override = StandardMaterial3D.new()
	road.material_override.albedo_color = Color(0.12, 0.12, 0.12).linear_to_srgb()
	road.material_override.roughness = 1.0
	road.material_override.metallic_specular = 0.0
	root.add_child(road)
	var house := MeshInstance3D.new()
	house.mesh = BoxMesh.new()
	house.mesh.size = Vector3(60, 14, 8)
	house.position = Vector3(12, 7, 0)
	house.rotation.y = PI / 2
	root.add_child(house)
	var lamps := []
	for z in [-9.0, 9.0]:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(-4.5, 7.0, z)
		lamp.omni_range = 22.0
		lamp.light_energy = 1.6
		lamp.light_color = Color(1.0, 0.8, 0.55)
		root.add_child(lamp)
		lamps.append(lamp)
	var target := Capture.attach(root)
	target.size = Vector2i(640, 360)
	target.use_hdr_2d = true
	target.msaa_3d = Viewport.MSAA_4X
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 60
	var mask := StandardMaterial3D.new()
	mask.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mask.albedo_color = Color(500, 0, 500)
	var tell := FileAccess.open(args[0] + "/views.json", FileAccess.WRITE)
	var book := []
	for name in args[1].split(","):
		var car := Car.new()
		root.add_child(car)
		car.open("res://assets/" + name, {"probe": false})
		if car.has_method("put") and not "bikes" in name: car.put(0.0)
		var long: float = car.sheet.size[0]
		for case in ["cloud", "sun", "shade", "night"]:
			house.visible = case == "shade"
			for lamp in lamps: lamp.visible = case == "night"
			rig.cover = 1.0 if case == "cloud" else 0.0
			var high := deg_to_rad(-20.0 if case == "night" else 48.0)
			rig.sun_direction = Vector3(cos(high) * 0.9, sin(high), cos(high) * 0.436).normalized()
			for depth in ["full", "light"]:
				rig.depth(depth)
				for view in [["chase", Vector3(0, 2.52, 6.27 + (long - 4.6) * 0.8), Vector3(0, 1.25, 0)], ["side", Vector3(-5.5 - (long - 4.6) * 0.5, 2.0, 0.6), Vector3(0, 0.3, 0)], ["walker", Vector3(-2.6, 1.65, long * 0.5 + 2.2), Vector3(0, 0.2, long * 0.25)]]:
					eye.look_at_from_position(view[1], view[2])
					for pass_ in ["with", "without", "mask"]:
						if pass_ != "with" and depth == "light" and pass_ == "mask": continue
						car.visible = pass_ != "without"
						if pass_ == "mask":
							for node: GeometryInstance3D in car.find_children("*", "GeometryInstance3D", true, false):
								node.set_meta("was", node.material_override)
								node.material_override = mask
							car.under.visible = false
						for i in 14 if pass_ == "with" and view[0] == "chase" else 4:
							rig.update_light()
							rig.update_sky()
							await Capture.draw(self)
						var im := target.get_texture().get_image()
						var path := "%s_%s_%s_%s_%s" % [name.get_file(), case, depth, view[0], pass_]
						if pass_ == "with":
							var seen := im.duplicate()
							seen.convert(Image.FORMAT_RGBH)
							pass
							seen.convert(Image.FORMAT_RGB8)
							seen.save_png(args[0] + "/" + path + ".png")
						im.convert(Image.FORMAT_RGBF)
						FileAccess.open(args[0] + "/" + path + ".raw", FileAccess.WRITE).store_buffer(im.get_data())
						if pass_ == "mask":
							for node: GeometryInstance3D in car.find_children("*", "GeometryInstance3D", true, false): node.material_override = node.get_meta("was")
							car.under.visible = true
						car.visible = true
					var x := eye.global_transform
					book.append({"name": name.get_file(), "case": case, "depth": depth, "view": view[0], "at": [x.origin.x, x.origin.y, x.origin.z], "x": [x.basis.x.x, x.basis.x.y, x.basis.x.z], "y": [x.basis.y.x, x.basis.y.y, x.basis.y.z], "z": [x.basis.z.x, x.basis.z.y, x.basis.z.z]})
		car.free()
		print("DONE ", name)
	tell.store_string(JSON.stringify(book))
	print("LAB DONE")
	quit()
