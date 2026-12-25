extends SceneTree
# Looks out of the places that tests/outlook.py made, from several eyes, on a real renderer. Needs a screen, or xvfb-run.
#   godot --path . --script tests/anka_outlook_views.gd -- WORK [OUT [times]]
# Counts pixels below the horizon through which the sky shows, pixels that flicker when the eye moves by 3 mm, and what changes when the whole
# room is moved and turned. With OUT it writes the pictures, to be looked at. A name of times is one of outlook.gd's, or "rig" for lighting/light_rig.gd.
const Outlook := preload("res://addons/anka_world/outlook/outlook.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const EYES := {
	"high": [[Vector3(4, 1.5, 0.5), 0.0, -14.0], [Vector3(4, 1.5, 0.5), 0.0, -58.0], [Vector3(-4, 1.5, 0.5), 0.0, -14.0], [Vector3(12, 1.5, 0.5), 0.0, -14.0],
			[Vector3(4, 1.5, 0.5), 62.0, -14.0], [Vector3(4, 1.5, 0.5), -58.0, -20.0], [Vector3(4, 1.5, 0.5), 0.0, 2.0]],
	"dense": [[Vector3(1, 1.5, -2), 0.0, -8.0], [Vector3(1, 1.5, -2), 40.0, -14.0], [Vector3(-7, 1.5, -2), 0.0, -8.0], [Vector3(9, 1.5, -2), 0.0, -8.0],
			[Vector3(1, 1.5, -2), -90.0, -8.0], [Vector3(1, 1.5, -2), 180.0, -14.0], [Vector3(1, 1.5, -2), -40.0, 4.0]],
	"tall": [[Vector3(1, 1.5, -2), 0.0, -14.0], [Vector3(9, 1.5, -2), 30.0, -14.0], [Vector3(-7, 1.5, -2), 0.0, -50.0], [Vector3(1, 1.5, -2), -60.0, -14.0]],
}
const SUN := Vector3(0.45, 0.65, 0.6)
var world := WorldEnvironment.new()
var eye := Camera3D.new()

func _initialize() -> void: run.call_deferred()

func shot() -> Image:
	for k in 3: await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	return image

# How many pixels of a thousand differ by more than `by` of 255 in any channel.
func differ(a: Image, b: Image, by: int) -> float:
	var p := a.get_data()
	var q := b.get_data()
	var n := 0
	for i in range(0, p.size(), 3):
		if absi(p[i] - q[i]) > by or absi(p[i + 1] - q[i + 1]) > by or absi(p[i + 2] - q[i + 2]) > by: n += 1
	return 3000.0 * n / p.size()

# Pixels more than a degree below the horizon that show some of a magenta sky.
func holes(image: Image) -> int:
	var data := image.get_data()
	var wide := image.get_width()
	var high := image.get_height()
	var tall := tan(deg_to_rad(eye.fov) / 2.0)
	var n := 0
	for y in high:
		for x in wide:
			var i := (y * wide + x) * 3
			if data[i] - data[i + 1] < 60 or data[i + 2] - data[i + 1] < 60: continue
			var ray := eye.global_basis * Vector3((2.0 * x / wide - 1.0) * tall * wide / high, (1.0 - 2.0 * y / high) * tall, -1.0)
			if ray.y / Vector2(ray.x, ray.z).length() < -0.0175: n += 1
	return n

func run() -> void:
	var args := OS.get_cmdline_user_args()
	root.size = Vector2i(960, 720)
	world.environment = Environment.new()
	root.add_child(world)
	eye.near = 0.05
	eye.far = 500.0
	eye.fov = 62.0
	root.add_child(eye)
	eye.make_current()
	var plain := world.environment
	var failed := false
	for place in EYES:
		var view := Outlook.new()
		root.add_child(view)
		if not view.open(args[0] + "/" + place):
			printerr(view.why)
			quit(1)
			return
		var worst := [0, 0.0, 0.0]
		view.set_time({"sunward": SUN.normalized()})
		for e in EYES[place]:
			plain.background_mode = Environment.BG_COLOR
			plain.background_color = Color.MAGENTA
			view.transform = Transform3D.IDENTITY
			view.stand()
			eye.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(e[2]), deg_to_rad(e[1]), 0)), e[0])
			var here := await shot()
			worst[0] = maxi(worst[0], holes(here))
			eye.position += Vector3(0.002, 0.001, 0.002)
			worst[1] = maxf(worst[1], differ(here, await shot(), 48))
			eye.position = e[0]
			# The same room elsewhere.
			view.transform = Transform3D(Basis(Vector3.UP, 1.2), Vector3(120, 30, -40))
			view.stand()
			eye.transform = view.transform * eye.transform
			view.set_time({"sunward": view.basis * SUN.normalized()})
			worst[2] = maxf(worst[2], differ(here, await shot(), 48))
			view.set_time({"sunward": SUN.normalized()})
		print("%s: %d pixels of sky below the horizon, %.2f in a thousand flicker, %.2f in a thousand differ in a room that was moved" % [place, worst[0], worst[1], worst[2]])
		if worst[0] > 0 or worst[1] > 2.0 or worst[2] > 4.0: failed = true
		view.transform = Transform3D.IDENTITY
		view.stand()
		for time in (args[2].split(",") if args.size() > 2 else PackedStringArray(["noon"]) if args.size() > 1 else PackedStringArray()):
			var rig: Node3D = null
			if time == "rig":
				rig = Rig.new()
				root.add_child(rig)
				rig.setup()
				rig.sun_direction = SUN.normalized()
				rig.update_light()
				rig.update_sky()
				world.environment = rig.environment
				view.follow(rig)
			else:
				view.set_time(time)
				view.set_time({"sunward": SUN.normalized()})
				var h: Vector3 = Outlook.TIMES[time].haze
				plain.background_color = Color(h.x, h.y, h.z).linear_to_srgb()
			for i in EYES[place].size():
				var e: Array = EYES[place][i]
				eye.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(e[2]), deg_to_rad(e[1]), 0)), e[0])
				(await shot()).save_png("%s/%s_%s_%d.png" % [args[1], place, time, i])
			world.environment = plain
			if rig: rig.free()
		view.free()
	print("ANKA OUTLOOK VIEWS " + ("FAILED" if failed else "OK"))
	quit(int(failed))
