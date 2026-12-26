extends SceneTree
# Pictures of the two invented quarters of tests/fronts.py, by day and by night, near and far. Needs a graphics device.
#   godot --path . --resolution 960x540 --script tests/anka_fronts_views.gd -- WORK OUT
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const VIEWS := {
	"a-near": ["a", Vector3(20, 1.6, 21), Vector3(45, 4, 9), 60.0], "a-shell": ["a", Vector3(20, 1.6, 21), Vector3(45, 4, 9), 0.0],
	"b-near": ["b", Vector3(-150, 1.6, 170), Vector3(-140, 26, 110), 110.0], "b-shell": ["b", Vector3(-150, 1.6, 170), Vector3(-140, 26, 110), 0.0]}


func _initialize():
	var args := OS.get_cmdline_user_args()
	var styles: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("fronts-styles.json")))
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup()
	rig.sun.shadow_enabled = true
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var camera := Camera3D.new()
	root.add_child(camera)
	for name in VIEWS:
		var view: Array = VIEWS[name]
		var fronts := Fronts.new()
		root.add_child(fronts)
		fronts.setup(styles, args[0].path_join("fronts-" + view[0]))
		fronts.near = view[3]
		camera.look_at_from_position(view[1], view[2])
		fronts.fill(view[1])
		for hour in [15.0, 21.0]:
			rig.sun_direction = Rig.Atmosphere.sun_direction(50.0, hour, 5.0)
			for i in 8:
				rig.update_light()
				rig.update_sky()
				fronts.light(rig.sky_light() + rig.sun_light() * 0.25, rig.sun_direction, 0.0 if hour < 18 else 0.6)
				await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(args[1].path_join("%s-%d.png" % [name, hour]))
		fronts.free()
	print("ANKA FRONTS VIEWS OK")
	quit()
