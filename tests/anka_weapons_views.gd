extends SceneTree
# Draws a dressed gun model under the repository's own sky, with its parts at rest and moved:
#   godot --path . --audio-driver Dummy --script tests/anka_weapons_views.gd -- MODEL.gltf OUT
# A data sheet after OUT moves the parts by its own `moves`. Needs a graphics device. Checks that the parts are there and in metres; the pictures are for eyes.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const VIEWS := {
	"side": [Vector3(1.75, 0.05, -0.33), Vector3(0, -0.03, -0.33)], "left": [Vector3(-0.55, 0.32, 0.25), Vector3(0, 0, -0.1)],
	"right": [Vector3(0.45, 0.22, 0.2), Vector3(0, 0, -0.08)], "front": [Vector3(0.3, 0.12, -1.05), Vector3(0, 0, -0.72)],
	"bolt": [Vector3(0.4, 0.2, 0.25), Vector3(0, 0, 0)], "close": [Vector3(-0.24, 0.1, -0.02), Vector3(0, 0, -0.1)],
}


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if args.size() < 2 or doc.append_from_file(args[0], state) != OK:
		push_error("Give a model and a folder for the pictures.")
		quit(1)
		return
	if DirAccess.make_dir_recursive_absolute(args[1]) != OK:
		push_error("Cannot create " + args[1])
		quit(1)
		return
	# Like anka_people_views, render offscreen even when the window is covered.
	var stage := SubViewport.new()
	stage.size = Vector2i(1600, 900)
	stage.own_world_3d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	stage.msaa_3d = Viewport.MSAA_4X
	root.add_child(stage)
	var gun := doc.generate_scene(state)
	stage.add_child(gun)
	var length := AABB()
	for part: MeshInstance3D in gun.find_children("*", "MeshInstance3D", true, false):
		length = length.merge(part.global_transform * part.get_aabb())
		for i in part.mesh.get_surface_count():
			var surface: Material = part.mesh.surface_get_material(i)
			surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			if surface.resource_name == "Glass":
				var lens := ShaderMaterial.new()
				lens.shader = preload("res://addons/anka_world/weapons/dot.gdshader")
				part.set_surface_override_material(i, lens)
	if length.size.z < 0.1 or length.size.z > 2.5 or length.size.z < length.size.x: push_error("Not a gun in metres, muzzle to -Z.")
	var size := length.size.z / 1.352 # the views were set on a rifle of this length
	var rig := Rig.new()
	stage.add_child(rig)
	rig.setup()
	rig.sun_direction = Vector3(-0.55, 0.62, 0.55).normalized()
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 5.0
	rig.update_light()
	rig.update_sky()
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	stage.add_child(world)
	var camera := Camera3D.new()
	camera.fov = 30
	camera.near = 0.01
	stage.add_child(camera)
	var moves := Moves.new(gun, {"lift": 50.0, "draw": 0.1, "drop": 0.2, "pull": 12.0} if args.size() < 3
		else JSON.parse_string(FileAccess.get_file_as_string(args[2])).moves)
	var previous: Image
	var eye := gun.find_child("Eye", true, false) as Node3D
	for view in VIEWS.keys() + (["eye"] if eye else []):
		if view == "eye":
			camera.fov = 45
			camera.look_at_from_position(eye.global_position, eye.global_position + Vector3.FORWARD)
		else: camera.look_at_from_position(VIEWS[view][0] * size, VIEWS[view][1] * size)
		moves.mode = 0
		moves.pose("bolt" if view == "bolt" else "", 0.42)
		for i in 6:
			await process_frame
			RenderingServer.force_draw(false)
		var image := stage.get_texture().get_image()
		if previous and image.get_data() == previous.get_data():
			push_error("Repeated frame at " + view)
			quit(1)
			return
		previous = image
		if image.save_png(args[1].path_join(view + ".png")) != OK:
			quit(1)
			return
	print("ANKA WEAPONS VIEWS OK")
	quit()
