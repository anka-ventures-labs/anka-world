extends SceneTree
# A bounce volume against the physics it stands for, on a real renderer.
#   godot --path PROJECT --audio-driver Dummy --script anka_room_views.gd [-- OUT]
#
# A canopy stands over open paving in a black world with one sun. The only
# light that can reach its underside has bounced off the paving, so the
# soffit should show albedo x E x (form factor of the sunlit paving). The
# same is asked of a second canopy, larger, lower, turned and 4 km away.
# Then a closed box under a bright sky must stay dark inside.
const Room := preload("res://addons/anka_world/environment/room.gd")
const Grounding := preload("res://addons/anka_world/environment/grounding.gd")
const PLACES := [
	{"name": "canopy", "frame": Transform3D.IDENTITY, "roof": 5.0, "height": 3.0, "ground": 20.0},
	{"name": "shed", "frame": Transform3D(Basis(Vector3.UP, 0.7), Vector3(-4000.0, 30.0, 700.0)), "roof": 8.0, "height": 2.4, "ground": 24.0},
]
# Dark enough that light bouncing a second time hardly counts.
const SOFFIT := 0.3
const SUN := 5.0
var failed := false
var out := ""
var shaders := {}

func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true

func _initialize(): run.call_deferred()

func frames(count: int) -> void:
	for i in count:
		await process_frame
		RenderingServer.force_draw(false)

func settle(room: Room, eye: Vector3, toward: Vector3, sun: Vector3, sky: Vector3) -> void:
	for i in 200:
		room.update(eye, 0.0, toward, sun, sky)
		if not room.settling(): break
		await frames(1)
	check(not room.settling(), "The volume did not settle")
	await frames(3)

func paint(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c.linear_to_srgb()
	m.roughness = 1.0
	m.metallic_specular = 0.0
	return m

# Share of the sun's flux on level ground that the middle of the soffit
# receives, by adding up the paving the roof does not shade.
func form(place: Dictionary, sun: Vector3) -> float:
	var n := 240
	var g: float = place.ground
	var h: float = place.height
	var r: float = place.roof * 0.5
	var sum := 0.0
	for i in n:
		for j in n:
			var x := g * ((i + 0.5) / n - 0.5)
			var z := g * ((j + 0.5) / n - 0.5)
			var up := sun * (h / sun.y)
			if absf(x + up.x) < r and absf(z + up.z) < r: continue
			var r2 := x * x + z * z + h * h
			sum += h * h / (r2 * r2)
	return sum * g * g / (n * n) / PI

func stage_for(sky: Color) -> SubViewport:
	var stage := SubViewport.new()
	stage.size = Vector2i(640, 360)
	stage.own_world_3d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = sky
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var world := WorldEnvironment.new()
	world.environment = env
	stage.add_child(world)
	return stage

func block(stage: Node, room: Room, frame: Transform3D, centre: Vector3, size: Vector3, colour: Color) -> void:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	node.mesh = mesh
	node.transform = frame * Transform3D(Basis.IDENTITY, centre)
	var material := Grounding.convert(paint(colour), shaders)
	room.bind(material)
	node.material_override = material
	stage.add_child(node)
	room.add_mesh(mesh, node.transform, colour)

func soffit(place: Dictionary, paving: Color, shot := "") -> Color:
	var stage := stage_for(Color.BLACK)
	var frame: Transform3D = place.frame
	var room := Room.new()
	stage.add_child(room)
	var r: float = place.roof * 0.5
	room.setup(frame, {"bounce": {"boxes": [{"low": [-r, 0.0, -r], "high": [r, place.height, r], "spacing": 0.6}],
			"margin": [place.ground, 3.0, place.ground], "ground": [0.0, 0.0, 0.0]}})
	block(stage, room, frame, Vector3(0.0, -0.25, 0.0), Vector3(place.ground, 0.5, place.ground), paving)
	block(stage, room, frame, Vector3(0.0, place.height + 0.2, 0.0), Vector3(place.roof, 0.4, place.roof), Color(SOFFIT, SOFFIT, SOFFIT))
	check(room.build(), "build")
	var sun := DirectionalLight3D.new()
	sun.light_energy = SUN
	sun.shadow_enabled = true
	stage.add_child(sun)
	var toward := frame.basis * direction()
	sun.look_at_from_position(Vector3.ZERO, -toward)
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.look_at_from_position(frame * Vector3(0.0, 0.6, 6.0), frame * Vector3(0.0, place.height, 0.0))
	camera.make_current()
	await settle(room, camera.global_position, toward, Vector3.ONE * SUN, Vector3.ZERO)
	var picture := stage.get_texture().get_image()
	if shot != "" and out != "": picture.save_png(out.path_join(shot + ".png"))
	var at := Vector2i(camera.unproject_position(frame * Vector3(0.0, place.height, 0.0)))
	var seen := picture.get_pixelv(at).srgb_to_linear()
	stage.free()
	return seen

func direction() -> Vector3:
	return Vector3(0.6, 0.75, 0.28).normalized()

func run():
	var args := OS.get_cmdline_user_args()
	if args.size() > 0 and DirAccess.dir_exists_absolute(args[0]): out = args[0]
	if not Room.Bounce.available():
		push_error("Needs a rendering device")
		quit(1)
		return
	for place in PLACES:
		var due := SOFFIT * SUN * direction().y * form(place, direction())
		var pale: Color = await soffit(place, Color(0.4, 0.4, 0.4), place.name)
		var dark: Color = await soffit(place, Color(0.1, 0.1, 0.1))
		var clay: Color = await soffit(place, Color(0.4, 0.2, 0.1), place.name + "-clay")
		print("%s  pale %.4f of %.4f (%.2f)  dark %.4f of %.4f (%.2f)  clay %.4f %.4f %.4f" % [place.name,
				pale.r, due * 0.4, pale.r / (due * 0.4), dark.r, due * 0.1, dark.r / (due * 0.1), clay.r, clay.g, clay.b])
		check(absf(pale.r / (due * 0.4) - 1.0) < 0.15, place.name + ": soffit is far from its form factor")
		check(pale.r / dark.r > 3.7 and pale.r / dark.r < 5.0, place.name + ": bounce does not follow the paving's albedo")
		check(absf(clay.g / clay.r - 0.5) < 0.06 and absf(clay.b / clay.r - 0.25) < 0.06, place.name + ": bounce lost the paving's colour")

	var stage := stage_for(Color(1.0, 1.0, 1.0))
	var shut := Room.new()
	stage.add_child(shut)
	shut.setup(Transform3D.IDENTITY, {"bounce": {"boxes": [{"low": [-2.7, 0.0, -2.7], "high": [2.7, 3.0, 2.7], "spacing": 0.6}]}})
	for part in [[Vector3(0, -0.15, 0), Vector3(6, 0.3, 6)], [Vector3(0, 3.15, 0), Vector3(6, 0.3, 6)],
			[Vector3(-2.85, 1.5, 0), Vector3(0.3, 3, 6)], [Vector3(2.85, 1.5, 0), Vector3(0.3, 3, 6)],
			[Vector3(0, 1.5, -2.85), Vector3(6, 3, 0.3)], [Vector3(0, 1.5, 2.85), Vector3(6, 3, 0.3)]]:
		block(stage, shut, Transform3D.IDENTITY, part[0], part[1], Color(0.7, 0.7, 0.7))
	check(shut.build(), "build")
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.look_at_from_position(Vector3(0.0, 1.5, 2.0), Vector3(0.0, 1.2, -2.0))
	camera.make_current()
	await settle(shut, camera.position, Vector3.UP, Vector3.ZERO, Vector3.ONE)
	var middle := stage.get_texture().get_image().get_pixel(320, 180).srgb_to_linear()
	print("sealed %.4f" % middle.r)
	check(middle.r < 0.002, "Sky leaks into a sealed room")
	# Undrawn updates queue nothing for the GPU.
	var idle := shut.bounce.solved
	for i in 200:
		shut.update(camera.position, 0.0, Vector3.UP.rotated(Vector3.RIGHT, i * 0.02), Vector3.ONE, Vector3.ONE)
	check(shut.bounce.solved == idle, "Solved without drawing")
	await frames(1)
	# A moving sun must make progress even with a very fine relight step.
	shut.bounce.profile.sun_step = 0.0001
	for i in 48:
		shut.update(camera.position, 0.0, Vector3.UP.rotated(Vector3.RIGHT, i * 0.002), Vector3.ONE, Vector3.ONE)
		await frames(1)
	check(shut.bounce.solved >= 3, "Moving sun starved the solver")
	# Leave during a slow solve. On return at night, one cut frame must
	# suffice to hurry the entire replacement and never publish the old one.
	var count := shut.bounce.solved
	check(shut.settling(), "Expected a daylight solve in progress")
	shut.update(camera.position + Vector3.RIGHT * 500.0, 1.0, Vector3.DOWN, Vector3.ZERO, Vector3.ZERO)
	for i in 7:
		shut.update(camera.position, 1.0, Vector3.DOWN, Vector3.ZERO, Vector3.ZERO, i == 0)
		check(not shut.settling() or not shut.bounce.active(), "Stale daylight on return")
		await frames(1)
	check(not shut.settling() and shut.bounce.active() and shut.bounce.solved == count + 1, "Night relight on cut")
	for i in 7:
		shut.update(camera.position, 1.0, Vector3.DOWN, Vector3.ZERO, Vector3.ONE * 0.0002, i == 0)
		await frames(1)
	check(not shut.settling() and shut.bounce.solved == count + 2, "One-frame cut lost its rush budget")
	shut.update(camera.position, 0.0, Vector3.UP, Vector3.ONE, Vector3.ONE)
	check(not shut.bounce.active() and shut.settling(), "Clock jump without a camera cut")
	stage.free()
	if failed:
		quit(1)
		return
	print("ANKA ROOM VIEWS OK")
	quit()
