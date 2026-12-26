extends SceneTree
# Every pixel has a value. One without (not a number, or infinite) is black or white itself, and glow makes a ball of light of it. Needs a renderer:
#
#   godot --path . --script tests/anka_finite_views.gd -- [WHAT ...]        water, sea, seam, cars or the folder of one vehicle; all but the last if nothing is said
#
# Slivers seen almost level are where it happens: the picture asks at a point beside them, which lies beyond the horizon and has no place. See finite.gdshaderinc.
#
# It has never caught the fault it was written after: the shore of a lake 900 m off, with the place unguarded, made a ball of light in Ocean Park at 960 x 600 and at no other size that was
# drawn, and neither sheets nor 1,400 slivers do it here. So it finds what is plainly wrong and is no proof that all is well: that was the picture of the place itself.
const Car := preload("res://addons/anka_world/vehicles/car.gd")
const SIZE := Vector2i(480, 270)
var view := SubViewport.new()
var eye := Camera3D.new()
var failed := false


func _initialize() -> void: run.call_deferred()


# Pixels without a value. Half floats have all five bits of the exponent set.
func odd() -> int:
	await process_frame
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	if image.get_format() != Image.FORMAT_RGBAH:
		image.convert(Image.FORMAT_RGBAH)
	var rows := image.get_data().to_int32_array()
	var out := 0
	for i in range(0, rows.size(), 2):
		var a := rows[i]
		if (a & 0x7C00) == 0x7C00 or (a & 0x7C000000) == 0x7C000000 or (rows[i + 1] & 0x7C00) == 0x7C00: out += 1
	return out


func told(name: String, frames: int, bad: int, worst: String) -> void:
	print("FINITE %s: %d pixels without a value in %d pictures%s" % [name, bad, frames, ", first " + worst if bad else ""])
	if bad: failed = true


# A surface without end to the eye, a little beneath it, from just over it, looking level, the head a little aslant.
func sheet(name: String, look: Material, turns := 60) -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(1800, 1500)
	plane.subdivide_width = 3
	var node := MeshInstance3D.new()
	node.mesh = plane
	node.material_override = look
	node.position.y = -0.1
	root.get_node("World").add_child(node)
	var bad := 0
	var worst := ""
	for i in turns:
		eye.position = Vector3(i * 3.7 - 100.0, 0.02 + 1.6 * fmod(i * 0.618, 1.0), i * 2.3)
		eye.rotation = Vector3(0.02 * sin(i * 1.7), i * TAU / turns, 0.09 * sin(i * 2.9))
		var n: int = await odd()
		if n and not bad: worst = "%s %s" % [eye.position, eye.rotation]
		bad += n
	told(name, turns, bad, worst)
	node.queue_free()


# What lies on the horizon as a shore does: strips a hand to two metres wide and a hundred long, cut into slivers, from 200 to 1,500 metres off, in three sizes of picture.
func strips(name: String, look: Material) -> void:
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	made.set_normal(Vector3.UP)
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	for i in 1400:
		var turn := dice.randf() * TAU
		var out := Vector3(cos(turn), 0, sin(turn)) * dice.randf_range(200.0, 1500.0)
		var way := Vector3(cos(turn + PI * 0.5 + dice.randf_range(-0.5, 0.5)), 0, sin(turn + PI * 0.5))
		var side := way.cross(Vector3.UP).normalized() * dice.randf_range(0.1, 2.0)
		var drop := Vector3.DOWN * dice.randf_range(0.0, 0.4)
		for k in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
			made.set_uv(Vector2(k[1], 0.3))
			made.add_vertex(out + way * 100.0 * k[0] + (side + drop) * k[1])
	var node := MeshInstance3D.new()
	node.mesh = made.commit()
	node.material_override = look
	root.get_node("World").add_child(node)
	var bad := 0
	var worst := ""
	for size in [Vector2i(480, 270), Vector2i(960, 600), Vector2i(1280, 720)]:
		view.size = size
		for i in 40:
			eye.position = Vector3(i * 0.7, 1.4 + 0.3 * sin(i * 1.3), i * -0.4)
			eye.rotation = Vector3(0.01 * sin(i * 1.7), i * TAU / 40, 0.09 * sin(i * 2.9))
			eye.fov = 33.0
			var n: int = await odd()
			if n and not bad: worst = "%s %s %s" % [size, eye.position, eye.rotation]
			bad += n
	view.size = SIZE
	eye.fov = 75.0
	told(name, 120, bad, worst)
	node.queue_free()


func vehicle(folder: String, turns := 24) -> void:
	var car := Car.new()
	root.get_node("World").add_child(car)
	car.open(folder, {"probe": false})
	car.put(0.0)
	var bad := 0
	var worst := ""
	for i in turns:
		var from := Vector3(0, 0.5 + 1.8 * fmod(i * 0.618, 1.0), 4.0 + 5.0 * fmod(i * 0.382, 1.0)).rotated(Vector3.UP, i * TAU / turns)
		eye.look_at_from_position(from, Vector3(0, 0.8, 0))
		car.show_at(0.0, eye, {"daylight": 1.0})
		var n: int = await odd()
		if n and not bad: worst = str(from)
		bad += n
	told(folder.get_file(), turns, bad, worst)
	car.queue_free()


func run() -> void:
	var world := Node3D.new()
	world.name = "World"
	root.add_child(view)
	view.own_world_3d = false
	view.size = SIZE
	view.msaa_3d = Viewport.MSAA_4X
	view.use_hdr_2d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(world)
	view.add_child(eye)
	eye.current = true
	eye.near = 0.05
	eye.far = 4000.0
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_SKY
	sky.environment.sky = Sky.new()
	sky.environment.sky.sky_material = ProceduralSkyMaterial.new()
	world.add_child(sky)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.6, 0.7, 0)
	world.add_child(sun)
	# Would it see one?
	var none := ShaderMaterial.new()
	none.shader = Shader.new()
	none.shader.code = "shader_type spatial; varying vec3 at; void vertex() { at = VERTEX; } void fragment() { ALBEDO = vec3(0.5); if (fract(at.x * 0.1) < 0.02) EMISSION = vec3(sqrt(min(at.y, 0.0) - 1.0)); }"
	await sheet("a surface that has none", none, 4)
	failed = not failed
	var what := OS.get_cmdline_user_args()
	if what.is_empty() or what.has("water"):
		var still := ShaderMaterial.new()
		still.shader = load("res://addons/anka_world/lagoon/still.gdshader")
		await sheet("still water", still)
		var strand := ShaderMaterial.new()
		strand.shader = load("res://addons/anka_world/lagoon/strand.gdshader")
		await sheet("a shore", strand)
		await strips("shores on the horizon", strand)
		await strips("water on the horizon", still)
	if what.is_empty() or what.has("sea"):
		var sea := ShaderMaterial.new()
		sea.shader = load("res://addons/anka_world/water/sea.gdshader")
		await sheet("the sea", sea)
	if what.is_empty() or what.has("seam"):
		var seam := ShaderMaterial.new()
		seam.shader = load("res://addons/anka_world/paving/seam.gdshader")
		await sheet("seams", seam)
		await strips("seams on the horizon", seam)
	if what.is_empty() or what.has("cars"):
		for shelf in ["cars", "bikes"]: for name in DirAccess.get_directories_at("res://assets/" + shelf): await vehicle("res://assets/%s/%s" % [shelf, name])
	for one in what: if one.begins_with("res://"): await vehicle(one)
	print("FINITE FAILED" if failed else "FINITE OK")
	quit(int(failed))
