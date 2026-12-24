extends SceneTree
# Draws a finished car from given cameras. Run by look.py, not by hand:
#   godot --path ENGINE --script res://tools/vehicles/look.gd -- PLAN.json
# PLAN: {"asset": folder with body.glb.bin and sheet.json, "out": folder, "views": [{"id", "at", "ahead", "up", "fov", "size", "hour"}], "street": false for an empty plain}
# The paint mirrors a street that the camera does not see. Judge a body there: ripples in a door bend the houses, and on an empty plain they do not show.

const Car := preload("res://addons/anka_world/vehicles/car.gd")
const Bodywork := preload("res://addons/anka_world/vehicles/bodywork.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Surroundings := preload("res://addons/anka_world/vehicles/surroundings.gd")
const STREET := 1 << 11     # seen by the paint, not by the camera


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var asset: String = plan.asset
	var body := Bodywork.new()
	body.scan_folder = Car.Folder.file(asset, "scans")
	body.picture_folder = asset
	var sheet := Car.sheet_of(asset)
	var stage := SubViewport.new()
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	for file in ["body.glb.bin", "cabin.glb.bin"]:
		var path := Car.Folder.file(asset, file)
		if file != "body.glb.bin" and not FileAccess.file_exists(path): continue
		var node := Car.keep(asset).instantiate() if file == "body.glb.bin" else Bodywork.read(path)
		body.setup(node, sheet)
		stage.add_child(node)
	var rig := Rig.new()
	stage.add_child(rig)
	rig.setup({})
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 30.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	stage.add_child(world)
	var floor_ := MeshInstance3D.new()
	floor_.mesh = PlaneMesh.new()
	floor_.mesh.size = Vector2(200, 200)
	floor_.material_override = StandardMaterial3D.new()
	floor_.material_override.albedo_color = Color(0.3, 0.3, 0.3)
	floor_.material_override.roughness = 0.9
	stage.add_child(floor_)
	var around: ReflectionProbe
	if plan.get("street", true): around = street(stage, sheet)
	var camera := Camera3D.new()
	camera.near = 0.03
	camera.cull_mask = 0xFFFFF & ~STREET
	stage.add_child(camera)
	for view in plan.views:
		stage.size = Vector2i(int(view.size[0]), int(view.size[1]))
		var at := Vector3(view.at[0], view.at[1], view.at[2])
		camera.look_at_from_position(at, at + Vector3(view.ahead[0], view.ahead[1], view.ahead[2]), Vector3(view.up[0], view.up[1], view.up[2]))
		camera.fov = view.fov
		rig.sun_direction = Rig.Atmosphere.sun_direction(35.0, view.get("hour", 10.0), 5.0)
		for i in 5:
			rig.update_light()
			rig.update_sky()
			await process_frame
		if around:
			around.sync(rig.sun.light_energy, true)
			for i in 12: await process_frame
		await RenderingServer.frame_post_draw
		stage.get_texture().get_image().save_png(String(plan.out).path_join(view.id + ".png"))
		print("LOOK ", view.id)
	quit()


## Houses and trees on both sides for the paint and the glass to mirror. On an empty plain every car looks matt: there is nothing in its gloss.
func street(stage: Node, sheet: Dictionary) -> ReflectionProbe:
	var random := RandomNumberGenerator.new()
	random.seed = 7
	for side in [-1.0, 1.0]:
		var z := -60.0
		while z < 60.0:
			var wide := random.randf_range(5.0, 9.0)
			var high := random.randf_range(7.0, 15.0)
			var pale := random.randf_range(0.25, 0.6)
			block(stage, BoxMesh.new(), Vector3(6, high, wide - 0.2), Vector3(side * 15.0, high * 0.5, z + wide * 0.5), Color(pale, pale * 0.95, pale * 0.85))
			for storey in int(high / 3.2):
				block(stage, BoxMesh.new(), Vector3(0.2, 1.6, wide * 0.6), Vector3(side * 11.95, 1.7 + storey * 3.2, z + wide * 0.5), Color(0.03, 0.035, 0.04))
			z += wide
		for i in 14:
			var at := Vector3(side * 8.5, 0, -56.0 + i * 8.5)
			block(stage, BoxMesh.new(), Vector3(0.3, 4, 0.3), at + Vector3(0, 2, 0), Color(0.12, 0.09, 0.06))
			for k in 6: block(stage, SphereMesh.new(), Vector3.ONE * random.randf_range(1.8, 3.0), at + Vector3(random.randf_range(-1.2, 1.2), random.randf_range(4.0, 6.2), random.randf_range(-1.4, 1.4)), Color(0.05, 0.1, 0.03))
	for node in stage.find_children("*", "MeshInstance3D", true, false):
		if node.layers == 1 and not node.mesh is PlaneMesh: node.layers = Surroundings.LAYER
	var probe := Surroundings.new()
	stage.add_child(probe)
	var size: Array = sheet.get("size", [4.8, 1.9, 1.5])
	probe.setup(Vector3(size[1] + 0.3, size[2], size[0]), Vector3(0, size[2] * 0.5, 0))
	return probe


func block(stage: Node, mesh: Mesh, size: Vector3, at: Vector3, colour: Color) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.scale = size
	node.position = at
	node.layers = STREET
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.material_override = StandardMaterial3D.new()
	node.material_override.albedo_color = colour
	node.material_override.roughness = 0.9
	stage.add_child(node)
