extends SceneTree
# Draws a finished car from given cameras. Run by look.py, not by hand:
#   godot --path ENGINE --script res://tools/vehicles/look.gd -- PLAN.json
# PLAN: {"asset": folder with body.glb.bin and sheet.json, "out": folder, "views": [{"id", "at", "ahead", "up", "fov", "size", "hour"}]}

const Bodywork := preload("res://addons/anka_world/vehicles/bodywork.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var asset: String = plan.asset
	var body := Bodywork.new()
	body.scan_folder = asset.path_join("scans")
	var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(asset.path_join("sheet.json")))
	var stage := SubViewport.new()
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	for file in ["body.glb.bin", "cabin.glb.bin"]:
		if not FileAccess.file_exists(asset.path_join(file)): continue
		var node := Bodywork.read(asset.path_join(file))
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
	var camera := Camera3D.new()
	camera.near = 0.03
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
		await RenderingServer.frame_post_draw
		stage.get_texture().get_image().save_png(String(plan.out).path_join(view.id + ".png"))
		print("LOOK ", view.id)
	quit()
