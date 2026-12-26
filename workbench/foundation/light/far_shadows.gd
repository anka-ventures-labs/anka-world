extends SceneTree
# What a light copy throws beside what the whole vehicle throws, by low sun, from near to 200 m. OUT [light|own].
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")
const Crowd := preload("res://addons/anka_world/people/crowd.gd")
var out := ""


func _initialize() -> void: run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0]
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup(JSON.parse_string(FileAccess.get_file_as_string("res://data/air.json")) if FileAccess.file_exists("res://data/air.json") else {})
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 400.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var floor_ := MeshInstance3D.new()
	floor_.mesh = PlaneMesh.new()
	floor_.mesh.size = Vector2(400, 400)
	floor_.material_override = StandardMaterial3D.new()
	floor_.material_override.albedo_color = Color(0.36, 0.36, 0.35)
	floor_.material_override.roughness = 0.9
	root.add_child(floor_)
	var crowd := Crowd.new()
	root.add_child(crowd)
	crowd.open("res://assets/people")
	var clips: Array = crowd.people[0].clips.keys()
	var models := [
		{"folder": "res://assets/cars/vinfast_vf6", "paints": ["#dfe1e2"]},
		{"folder": "res://assets/bikes/vinfast_evo200", "paints": ["#dfe1e2"], "riders": {"cast": crowd.people.size(), "two": 0.0, "helmets": ["#e8e8e8"], "clips": clips}},
		{"folder": "res://assets/cars/vinfast_vinbus", "paints": ["#3f8f4a"]}]
	var fleet := Fleet.new()
	fleet.near = 26.0
	fleet.most = 8
	root.add_child(fleet)
	fleet.dress(models)
	var target := Capture.attach(root)
	target.size = Vector2i(800, 450)
	target.msaa_3d = Viewport.MSAA_4X
	var camera := Camera3D.new()
	camera.fov = 50
	target.add_child(camera)
	camera.current = true
	camera.position = Vector3(0, 1.6, 3)
	rig.sun_direction = Vector3(1.0, 0, 0.35).normalized() * sqrt(1.0 - 0.22 * 0.22) + Vector3.UP * 0.22
	rig.update_light()
	rig.update_sky()
	fleet.near = 10.0
	camera.current = true
	for away in [15.0, 40.0, 60.0, 80.0, 120.0, 200.0]:
		# A car, a scooter with its rider and a bus on the road, and a parked car and scooter behind them.
		var rows := []
		for k in 5:
			var turn := Basis(Vector3.UP, 0.75)
			rows.append({"id": "one%d" % k, "model": [0, 1, 2, 0, 1][k], "at": Transform3D(turn, Vector3([-6.5, -2.0, 6.0, -10.5, -3.6][k], 0, [0, 0, -6, -5, -5][k])), "v": 0.0, "awake": k < 3, "empty": k == 4})
		camera.position = Vector3(0, 1.5 + away * 0.07, away)
		camera.fov = rad_to_deg(2.0 * atan(5.4 / away))
		camera.look_at(Vector3(-1, 0.9, 0))
		rig.toward = -camera.global_basis.z
		for mode in ["before", "now"]:
			fleet.plain_shade = 45.0 if mode == "now" else 1e6; fleet.shade = 1e6
			fleet.light_shadows = true
			for f in 4:
				fleet.show_rows(rows, 0.0, 0.016, camera, {"daylight": 1.0})
				crowd.show_people(camera.position, fleet.riders)
				if f == 0:
					pass
				await Capture.draw(self)
			target.get_texture().get_image().save_png("%s/%03d-%s.png" % [out, int(away), mode])
			print(away, " ", mode, " whole ", fleet.cars.size(), " thrown ", fleet.distant.models.values().map(func(m): return m.thrown.size()))
	print("LAB DONE")
	preload("res://addons/anka_world/threads.gd").settle()
	quit()
