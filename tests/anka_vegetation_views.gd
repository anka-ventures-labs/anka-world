extends SceneTree
# The vegetation addon on the GPU by itself: generated ground, a slab, a
# wall and a wire in two data-only places, the cover mask read back and
# checked as numbers, then cover and kits drawn from straight above and
# counted where they may and may not stand. No Malibu data, scripts or
# saves. Needs a renderer and any project with res://addons/anka_world.
#   godot --path <project> --script anka_vegetation_views.gd -- <existing empty directory>
#
# Frames are forced one at a time into a viewport of the test's own, with
# the engine's render loop off, so the test also runs on a locked or
# sleeping Mac.
#
# "plain" is level ground at the origin with the default profiles. "terrace"
# is the same furniture on a 20 degree slope, moved 5 km and 37 m up, with
# the small profiles. The same checks run in both, so nothing may depend on
# the origin, on level ground or on a profile's size.
const DIR := "res://addons/anka_world/vegetation/"
const Field := preload("res://addons/anka_world/environment/field.gd")
const Kit := preload("res://addons/anka_world/vegetation/kit.gd")
const Stand := preload("res://addons/anka_world/vegetation/stand.gd")
const Cover := preload("res://addons/anka_world/vegetation/cover.gd")
const Debris := preload("res://addons/anka_world/vegetation/debris.gd")
const PLACES := [
	{"name": "plain", "origin": Vector3.ZERO, "slope": 0.0, "field": {}, "stand": {}, "cover": {}},
	{
		"name": "terrace", "origin": Vector3(5000.0, 37.0, -2000.0), "slope": 0.364,
		"field": {"levels": [{"extent": 128.0, "size": 512, "snap": 16.0}], "floor": 0.0},
		"stand": {"radius": 30.0, "band": 8.0, "cell": 16.0},
		"cover": {"extent": 80.0, "size": 512, "snap": 20.0, "floor": 0.0},
	},
]
const RECIPE := {
	"plate": [0.0, 0.0, 1.0, 1.0], "seed": 4,
	"sprigs": [{"root": [0.5, 0.99], "tip": [0.5, 0.02], "width": 0.98}],
	"layers": [
		{"sprigs": [0], "count": 3, "pitch": [84, 90], "start": [0.0, 0.05], "lift": [0.0, 0.0], "size": [0.9, 1.0], "width": 2.0, "taper": 1.0},
		{"sprigs": [0], "count": 7, "pitch": [55, 78], "start": [0.2, 0.5], "lift": [0.0, 0.0], "size": [0.5, 0.8], "width": 2.0, "roll": 40, "taper": 1.0},
	],
}
const SIDE := 40.0
const PIXELS := 512

var failed := false
var lines := PackedStringArray()
var stage := SubViewport.new()


func check(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		failed = true


func note(text: String) -> void:
	print(text)
	lines.append(text)


func _initialize():
	run.call_deferred()


func frames(count: int) -> void:
	for i in count:
		await process_frame
		RenderingServer.force_draw(false)


# A plate of the test's own: strokes fanning up from the foot.
func plate() -> ImageTexture:
	var image := Image.create(256, 256, false, Image.FORMAT_RGBA8)
	image.fill(Color(0.3, 0.5, 0.2, 0.0))
	for stroke in 60:
		var a := PI * (0.12 + 0.76 * stroke / 59.0)
		for step in 230:
			var reach := step * (0.75 + 0.25 * sin(stroke * 2.4))
			var x := int(128.0 + cos(a) * reach * 0.55)
			var y := int(252.0 - sin(a) * reach)
			for w in range(-3, 4):
				if x + w >= 0 and x + w < 256 and y >= 0 and y < 256:
					image.set_pixel(x + w, y, Color(0.5, 0.75, 0.3, 1.0))
	return ImageTexture.create_from_image(image)


# Share of pixels that differ between two pictures inside a rectangle of
# offsets from the place's origin, x then z, in metres.
func changed(a: Image, b: Image, x0: float, x1: float, z0: float, z1: float) -> float:
	var count := 0
	var total := 0
	for y in range(int((z0 / SIDE + 0.5) * PIXELS), int((z1 / SIDE + 0.5) * PIXELS)):
		for x in range(int((x0 / SIDE + 0.5) * PIXELS), int((x1 / SIDE + 0.5) * PIXELS)):
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			total += 1
			if absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b) > 0.06:
				count += 1
	return float(count) / maxi(total, 1)


func run():
	var args := OS.get_cmdline_user_args()
	if args.is_empty() or not DirAccess.dir_exists_absolute(args[0]):
		push_error("Usage: -- <existing directory>")
		quit(1)
		return
	var out: String = args[0]
	stage.size = Vector2i(PIXELS, PIXELS)
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_DISABLED
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	RenderingServer.render_loop_enabled = false
	var atlas := plate()
	for place in PLACES:
		var o: Vector3 = place.origin
		var slope: float = place.slope
		var tilt := Basis(Vector3.BACK, atan(slope))
		var site := Node3D.new()
		stage.add_child(site)
		var world := WorldEnvironment.new()
		world.environment = Environment.new()
		world.environment.background_mode = Environment.BG_COLOR
		world.environment.background_color = Color(0.5, 0.6, 0.7)
		world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		world.environment.ambient_light_color = Color.WHITE
		world.environment.ambient_light_energy = 0.6
		site.add_child(world)
		var sun := DirectionalLight3D.new()
		sun.rotation = Vector3(-1.1, 0.5, 0.0)
		site.add_child(sun)
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = SIDE
		camera.far = 200.0
		# Low enough to be inside the smaller ring: a cell is culled by its
		# distance from the camera.
		camera.position = o + Vector3(0.0, 25.0, 0.0)
		camera.rotation = Vector3(-PI / 2, 0.0, 0.0)
		site.add_child(camera)
		camera.make_current()

		var field := Field.new()
		site.add_child(field)
		field.setup(place.field)
		var cover := Cover.new()
		site.add_child(cover)
		cover.setup(place.cover)
		var stand := Stand.new()
		site.add_child(stand)
		stand.setup(place.stand)

		# Furniture. Everything that lies on the ground tilts with it.
		var soil := StandardMaterial3D.new()
		soil.albedo_color = Color(0.2, 0.16, 0.12)
		var stone := StandardMaterial3D.new()
		stone.albedo_color = Color(0.45, 0.45, 0.48)
		var parts := []
		var ground := PlaneMesh.new()
		ground.size = Vector2(150.0, 150.0)
		parts.append([ground, Transform3D(tilt, o), soil, "ground"])
		var slab := BoxMesh.new()
		slab.size = Vector3(8.0, 0.2, 8.0)
		parts.append([slab, Transform3D(tilt, o + tilt * Vector3(-12.0, 0.0, 0.0)), stone, "open"])
		var wall := BoxMesh.new()
		wall.size = Vector3(0.5, 0.6, 10.0)
		parts.append([wall, Transform3D(tilt, o + tilt * Vector3(10.0, 0.3, 0.0)), stone, "solid"])
		var wire := BoxMesh.new()
		wire.size = Vector3(12.0, 0.1, 0.1)
		parts.append([wire, Transform3D(tilt, o + tilt * Vector3(0.0, 5.0, -14.0)), stone, "open"])
		for part in parts:
			var node := MeshInstance3D.new()
			node.mesh = part[0]
			node.transform = part[1]
			node.material_override = part[2]
			site.add_child(node)
			match part[3]:
				"ground":
					field.add_ground(part[0], part[1])
					cover.add_ground(part[0], part[1])
				"solid":
					field.add_occluder(part[0], part[1], Field.SOLID)
					cover.add_blocker(part[0], part[1], Cover.SOLID)
				_:
					field.add_occluder(part[0], part[1])
					cover.add_blocker(part[0], part[1])

		# A stone in every cell, so an empty place is one the mask emptied.
		var stones: ShaderMaterial = cover.add_layer({"id": "stones", "mesh": Debris.stone({"seed": 3, "detail": 1}), "spacing": 0.5, "radius": 30.0,
			"params": {"density": 1.0, "patchiness": 0.0, "size": Vector2(0.28, 0.36), "size_bias": 1.0, "sink": 0.05,
				"tone_a": Vector3(3.0, 3.0, 3.0), "tone_b": Vector3(3.0, 3.0, 3.0)}})
		field.bind(stones)
		var leaves := ShaderMaterial.new()
		leaves.shader = load(DIR + "plant.gdshader")
		leaves.set_shader_parameter("atlas", atlas)
		field.bind(leaves)
		stand.add_kit(&"mound", [Kit.build(RECIPE)], leaves)
		cover.bind(leaves)
		# One plant in the open and one whose kit would reach across the wall
		# 0.45 m from its stem.
		var records := PackedFloat32Array()
		for at in [Vector3(-2.0, 0.0, 6.0), Vector3(9.3, 0.0, 0.0)]:
			var p: Vector3 = o + tilt * at
			records.append_array([p.x, p.y, p.z, 1.3, 2.2, 0.7, 1.0, 1.0, 1.0, 0.0])
		stand.add_plants(&"mound", records)

		for i in 60:
			field.update(o, Vector3(0.4, 0.8, 0.3), 1.0)
			cover.update(o)
		check(cover.settling(o), "%s mask settled without drawing" % place.name)
		var waited := 0
		while waited < 120 and (waited < 12 or field.settling(o) or cover.settling(o) or stand.settling()):
			field.update(o, Vector3(0.4, 0.8, 0.3), 1.0)
			cover.update(o)
			stand.update(o)
			await frames(1)
			waited += 1
		check(waited < 120, "%s did not settle" % place.name)

		# The mask, as numbers.
		var mask := cover.read()
		var open_ground := cover.sample(mask, o + tilt * Vector3(-2.0, 0.0, 6.0))
		var on_slab := cover.sample(mask, o + tilt * Vector3(-12.0, 0.0, 0.0))
		var in_wall := cover.sample(mask, o + tilt * Vector3(10.0, 0.0, 0.0))
		var under_wire := cover.sample(mask, o + tilt * Vector3(3.0, 0.0, -14.0))
		var beside_slab := cover.sample(mask, o + tilt * Vector3(-6.5, 0.0, 0.0))
		check(open_ground.r > 0.9 and beside_slab.r > 0.9, "%s: open ground is plantable (%s)" % [place.name, open_ground])
		check(on_slab.r < 0.1 and minf(on_slab.g, on_slab.b) < 0.5, "%s: a slab blocks and is not a structure (%s)" % [place.name, on_slab])
		check(in_wall.r < 0.1 and in_wall.g > 0.9 and in_wall.b > 0.9, "%s: a wall blocks as a structure (%s)" % [place.name, in_wall])
		check(under_wire.r > 0.9, "%s: ground under a wire stays plantable (%s)" % [place.name, under_wire])
		mask.save_png(out.path_join(place.name + "-mask.png"))

		# Cover, from above: everywhere on open ground, nowhere on the slab
		# or the wall.
		var shot := func(show_cover: bool, show_stand: bool) -> Image:
			cover.visible = show_cover
			stand.visible = show_stand
			await frames(3)
			return stage.get_texture().get_image()
		var bare: Image = await shot.call(false, false)
		var covered: Image = await shot.call(true, false)
		# Seen from above, a tilted place is narrower along x and what stands
		# on it leans back by its height.
		var c := cos(atan(slope))
		var lean := sin(atan(slope))
		var in_open := changed(bare, covered, -6.0 * c, 6.0 * c, 2.0, 10.0)
		var over_slab := changed(bare, covered, -15.3 * c, -8.7 * c - 0.2 * lean, -3.3, 3.3)
		var over_wall := changed(bare, covered, 9.85 * c - 0.6 * lean, 10.15 * c - 0.6 * lean, -4.5, 4.5)
		var by_wire := changed(bare, covered, -5.0 * c, 5.0 * c, -15.0, -13.0)
		check(in_open > 0.15 and by_wire > 0.1, "%s: cover stands on open ground (%f) and under the wire (%f)" % [place.name, in_open, by_wire])
		check(over_slab < 0.002 and over_wall < 0.002, "%s: cover on the slab (%f) or the wall (%f)" % [place.name, over_slab, over_wall])

		# Kits, from above: the plant by the wall stays on its own side, and
		# crosses it when told not to give way.
		var kits: Image = await shot.call(false, true)
		var near_side := changed(bare, kits, 9.3 * c - 1.8, 9.3 * c - 0.2, -1.2, 1.2)
		var far_side := changed(bare, kits, 10.25 * c + 0.05, 10.25 * c + 2.0, -2.5, 2.5)
		var free_plant := changed(bare, kits, -2.0 * c - 1.5, -2.0 * c + 1.5, 4.5, 7.5)
		leaves.set_shader_parameter("give_way", Vector2.ZERO)
		var through: Image = await shot.call(false, true)
		var far_control := changed(bare, through, 10.25 * c + 0.05, 10.25 * c + 2.0, -2.5, 2.5)
		leaves.set_shader_parameter("give_way", Vector2(1.0, 0.8))
		check(near_side > 0.2 and free_plant > 0.2, "%s: plants are drawn (%f by the wall, %f in the open)" % [place.name, near_side, free_plant])
		check(far_side < 0.004, "%s: a plant reaches through the wall (%f)" % [place.name, far_side])
		check(far_control > 0.03, "%s: the control plant should cross the wall (%f)" % [place.name, far_control])
		var both: Image = await shot.call(true, true)
		both.save_png(out.path_join(place.name + ".png"))
		note("%s: settled in %d frames, %d mask captures, %d slots, %d plants in %d draws" % [place.name, waited, cover.captures, cover.slots, stand.plants, stand.draws])
		note("%s: cover changed %.3f of open ground, %.3f by the wire, %.4f of the slab, %.4f of the wall" % [place.name, in_open, by_wire, over_slab, over_wall])
		note("%s: kit changed %.3f beside the wall, %.4f beyond it, %.3f beyond it when not giving way" % [place.name, near_side, far_side, far_control])
		site.queue_free()
		await frames(2)
	note("ANKA VEGETATION VIEWS FAILED" if failed else "ANKA VEGETATION VIEWS OK")
	FileAccess.open(out.path_join("lab.log"), FileAccess.WRITE).store_string("\n".join(lines) + "\n")
	quit(1 if failed else 0)
