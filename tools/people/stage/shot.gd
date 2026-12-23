extends SceneTree
# godot --path stage --script shot.gd -- CHAR_DIR OUT shots.json
const Person := preload("res://addons/anka_world/people/person.gd")
const Body := preload("res://addons/anka_world/people/body.gd")
var stage: SubViewport
var camera: Camera3D

func _initialize(): run.call_deferred()

func tex(path: String) -> Texture2D:
	if not FileAccess.file_exists(path): return null
	var image := Image.load_from_file(path)
	image.generate_mipmaps(path.contains("normal"))
	return ImageTexture.create_from_image(image)

func glb(path: String) -> Node3D:
	var doc := GLTFDocument.new(); var state := GLTFState.new()
	var e := doc.append_from_file(path, state, GLTFDocument.IMPORT_FLAG_GENERATE_TANGENT_ARRAYS)
	assert(e == OK, path)
	return doc.generate_scene(state, 30, false, false)

func cloth(dir: String, name: String, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = tex(dir + "/%s_albedo.png" % name)
	m.normal_enabled = true; m.normal_texture = tex(dir + "/%s_normal.png" % name)
	m.roughness = rough; m.metallic_specular = 0.35; m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

func person(dir: String) -> Node3D:
	var root := glb(dir + "/person.glb")
	stage.add_child(root)
	var parts := {}; var nodes := {}
	for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false): nodes[String(n.name)] = n
	var rig: Skeleton3D = root.find_children("*", "Skeleton3D", true, false)[0]
	var skin: Skin = nodes.head.skin
	for id in nodes:
		if String(id).begins_with("hair") or id == "lash": continue
		parts[id] = {mesh = nodes[id].mesh, solid = not (id == "hair" or id.begins_with("lash") or id.begins_with("brow"))}
	var t := Time.get_ticks_msec()
	var baked := Person.bake(parts, Person.bone_names(skin, rig), {up = Vector3.UP, ahead = Vector3.BACK, metre = 1.0}, ["r_eye", "l_eye"], [])
	print("bake ms ", Time.get_ticks_msec() - t, " iris ", baked.iris)
	for id in nodes:
		var n: MeshInstance3D = nodes[id]
		var m: Material
		if id == "head" or id == "body":
			m = Person.material(false, {albedo = tex(dir + "/%s_albedo.png" % id), normal = tex(dir + "/%s_normal.png" % id), surface = tex(dir + "/%s_surface.png" % id)}); m.set_shader_parameter("tuck", 0.0)
		elif id.begins_with("eye"): m = Person.material(false, {albedo = tex(dir + "/eye_albedo.png")}, Vector4(0.5, 0.5, 1.0 / 0.027, 0.0059)); m.set_shader_parameter("tuck", 0.0)
		elif id == "hairbase": m = Person.material(false, {albedo = tex(dir + "/hairbase_albedo.png"), flow = tex(dir + "/hairbase_flow.png"), surface = tex(dir + "/hair_surface.png")}); m.set_shader_parameter("tuck", 0.0)
		elif id == "hair" or id == "lash": m = Person.material(true, {albedo = tex(dir + "/%s_albedo.png" % id), flow = tex(dir + "/%s_flow.png" % id), surface = tex(dir + "/hair_surface.png")})
		else: m = cloth(dir, id.get_slice("_", 0), {"top": .85, "legs": .82, "shoe": .7}.get(id.get_slice("_", 0), .8))
		if m is ShaderMaterial and parts.has(id): n.mesh = Person.shaded(n.mesh, baked.parts[id])
		n.material_override = m
	return root

func run() -> void:
	var args := OS.get_cmdline_user_args()
	var shots: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[2]))
	stage = SubViewport.new(); stage.own_world_3d = true; stage.msaa_3d = Viewport.MSAA_4X
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS; root.add_child(stage)
	var world := WorldEnvironment.new(); var env := Environment.new(); world.environment = env
	var sky := Sky.new(); var ps := ProceduralSkyMaterial.new(); ps.sky_top_color = Color(.30, .47, .74); ps.sky_horizon_color = Color(.72, .79, .86); ps.ground_horizon_color = Color(.62, .60, .57); ps.ground_bottom_color = Color(.36, .33, .30); ps.sky_energy_multiplier = 1.0
	sky.sky_material = ps; env.sky = sky; env.background_mode = Environment.BG_SKY; env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = shots.get("exposure", 1.0); env.ssao_enabled = true; env.ssao_radius = .12; env.ssao_intensity = 1.2; env.ambient_light_energy = shots.get("ambient", .9)
	stage.add_child(world)
	var sun := DirectionalLight3D.new(); sun.light_color = Color(1, .95, .88); sun.light_energy = shots.get("sun", 1.7); sun.shadow_enabled = true; sun.directional_shadow_max_distance = 6; sun.light_angular_distance = .5; sun.shadow_bias = .02; sun.shadow_normal_bias = .6
	stage.add_child(sun); var s: Array = shots.get("sun_from", [.6, .8, .9]); sun.look_at_from_position(Vector3(s[0], s[1], s[2]), Vector3.ZERO)
	var floor_ := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(30, 30); floor_.mesh = pm; var fm := StandardMaterial3D.new(); fm.albedo_color = Color(.42, .39, .35); fm.roughness = .9; floor_.material_override = fm; stage.add_child(floor_)
	camera = Camera3D.new(); camera.near = .02; stage.add_child(camera)
	var who := person(args[0]); who.name = "who"
	var player: AnimationPlayer = who.find_children("*", "AnimationPlayer", true, false).pop_front()
	if ResourceLoader.exists("res://extra.gd"): load("res://extra.gd").new().add(self, stage, who, shots)
	for name in shots.shots:
		var c: Dictionary = shots.shots[name]; stage.size = Vector2i(c.size[0], c.size[1]); camera.fov = c.get("fov", 30.0)
		camera.look_at_from_position(Vector3(c.from[0], c.from[1], c.from[2]), Vector3(c.at[0], c.at[1], c.at[2]))
		if player and c.has("clip"): player.play(c.clip); player.seek(c.time, true); player.pause()
		for i in 10: await process_frame; RenderingServer.force_draw(false)
		stage.get_texture().get_image().save_png(args[1] + "/" + name + ".png")
	quit()
