extends SceneTree
# The shore addon on the GPU by itself: the two sand squares baked and read
# back as numbers, a generated beach drawn with them from straight above,
# and what the sea leaves counted inside and outside the band of height it
# belongs to. Two data-only places. No Malibu data, scripts or saves. Needs
# a renderer and any project with res://addons/anka_world.
#   godot --path <project> --script anka_shore_views.gd -- <existing empty directory>
#
# Frames are forced one at a time into a viewport of the test's own, with
# the engine's render loop off, so the test also runs on a locked or
# sleeping Mac.
#
# "cove" is a gentle beach at the origin with the default profiles and still
# water at zero. "bank" is twice as steep, moved 3 km and 12 m up, with
# smaller squares, another seed, another wind and a shorter reach. The same
# checks run in both, so nothing may depend on the origin, the datum, the
# slope or a profile's size.
const Field := preload("res://addons/anka_world/environment/field.gd")
const Relief := preload("res://addons/anka_world/shore/sand_relief.gd")
const Strand := preload("res://addons/anka_world/shore/strand.gd")
const Flotsam := preload("res://addons/anka_world/shore/flotsam.gd")
const Debris := preload("res://addons/anka_world/vegetation/debris.gd")
const PLACES := [
	{
		"name": "cove", "origin": Vector3.ZERO, "slope": 0.1, "datum": 0.0, "wind": Vector2(1.0, 0.0),
		"field": {}, "relief": {}, "strand": {},
	},
	{
		"name": "bank", "origin": Vector3(-3000.0, 12.0, 7000.0), "slope": 0.2, "datum": 11.0, "wind": Vector2(-0.6, 0.8),
		"field": {"levels": [{"extent": 128.0, "size": 512, "snap": 16.0}], "floor": 0.0},
		"relief": {"tread_size": 512, "tread_tile": 6.4, "trails": 150, "tread_seed": 23, "ripple_size": 256, "ripple_tile": 1.6, "ripple_waves": 20},
		"strand": {"reach": 0.6},
	},
]
# Ground of the test's own: one tone, the sand's relief as its normal and
# its shade, and nothing else. `trodden` and `rippled` are set per picture.
const GROUND := """
shader_type spatial;
render_mode world_vertex_coords;
#include "res://addons/anka_world/shore/sand.gdshaderinc"
uniform float trodden = 0.0;
uniform float rippled = 0.0;
uniform vec2 wind = vec2(1.0, 0.0);
uniform vec3 sun = vec3(0.0, 1.0, 0.0);
varying vec3 place;
void vertex() { place = VERTEX; }
void fragment() {
	vec3 to_eye = normalize(CAMERA_POSITION_WORLD - place);
	AnkaSand sand = anka_sand(place.xz, trodden, rippled, wind, sun, to_eye, 1.0);
	vec3 n = normalize(vec3(-sand.slope.x, 1.0, -sand.slope.y));
	NORMAL = normalize(NORMAL + mat3(VIEW_MATRIX) * (n - vec3(0.0, 1.0, 0.0)));
	ALBEDO = vec3(0.62, 0.56, 0.47) * sand.shade * (1.0 - 0.07 * sand.crest);
	AO = sand.open;
	ROUGHNESS = 0.95;
}
"""
const SIDE := 24.0
const PIXELS := 768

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


# Spread of brightness in a picture, 0 to 1: how much relief shows.
func spread(image: Image) -> float:
	var small := image.duplicate()
	small.convert(Image.FORMAT_L8)
	var data: PackedByteArray = small.get_data()
	var sum := 0.0
	var squares := 0.0
	for b in data:
		sum += b
		squares += float(b) * b
	var mean := sum / data.size()
	return sqrt(maxf(squares / data.size() - mean * mean, 0.0)) / 255.0


# Share of pixels that differ between two pictures inside a strip of
# offsets along x from the place's origin, in metres as seen from above.
func changed(a: Image, b: Image, x0: float, x1: float) -> float:
	var count := 0
	var total := 0
	for y in range(PIXELS / 8, PIXELS * 7 / 8):
		for x in range(int((x0 / SIDE + 0.5) * PIXELS), int((x1 / SIDE + 0.5) * PIXELS)):
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			total += 1
			if absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b) > 0.06:
				count += 1
	return float(count) / maxi(total, 1)


# Mean difference between the first and last columns and rows of a square,
# over the mean difference between neighbours inside it. Near one when the
# square repeats without a seam.
func seam(texture: Texture2D) -> float:
	var image := texture.get_image()
	if image.has_mipmaps():
		image.clear_mipmaps()
	image.convert(Image.FORMAT_RGBAF)
	var n := image.get_width()
	var across := 0.0
	var inside := 0.0
	for i in n:
		across += absf(image.get_pixel(0, i).b - image.get_pixel(n - 1, i).b) + absf(image.get_pixel(i, 0).b - image.get_pixel(i, n - 1).b)
		inside += absf(image.get_pixel(n / 2, i).b - image.get_pixel(n / 2 - 1, i).b) + absf(image.get_pixel(i, n / 2).b - image.get_pixel(i, n / 2 - 1).b)
	return across / maxf(inside, 1.0e-9)


# The height channel of a square as a picture, stretched to its range.
func picture(texture: Texture2D) -> Image:
	var image := texture.get_image()
	if image.has_mipmaps():
		image.clear_mipmaps()
	image.convert(Image.FORMAT_RGBAF)
	var data := image.get_data().to_float32_array()
	var low := INF
	var high := -INF
	for i in data.size() / 4:
		low = minf(low, data[i * 4 + 2])
		high = maxf(high, data[i * 4 + 2])
	var out := PackedByteArray()
	out.resize(data.size() / 4)
	for i in out.size():
		out[i] = int(255.0 * (data[i * 4 + 2] - low) / maxf(high - low, 1.0e-6))
	return Image.create_from_data(image.get_width(), image.get_height(), false, Image.FORMAT_L8, out)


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
	var shader := Shader.new()
	shader.code = GROUND
	var slopes := {}
	for place in PLACES:
		var o: Vector3 = place.origin
		var slope: float = place.slope
		var datum: float = place.datum
		var tilt := Basis(Vector3.BACK, atan(slope))
		var c := cos(atan(slope))
		var site := Node3D.new()
		stage.add_child(site)
		var world := WorldEnvironment.new()
		world.environment = Environment.new()
		world.environment.background_mode = Environment.BG_COLOR
		world.environment.background_color = Color(0.5, 0.6, 0.7)
		world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		world.environment.ambient_light_color = Color.WHITE
		world.environment.ambient_light_energy = 0.5
		site.add_child(world)
		var sun := DirectionalLight3D.new()
		# A low sun from along the shore, so relief shows.
		sun.rotation = Vector3(-0.3, 0.5, 0.0)
		site.add_child(sun)
		var toward: Vector3 = sun.global_basis.z
		var camera := Camera3D.new()
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = SIDE
		camera.far = 200.0
		camera.position = o + Vector3(0.0, 25.0, 0.0)
		camera.rotation = Vector3(-PI / 2, 0.0, 0.0)
		site.add_child(camera)
		camera.make_current()

		var field := Field.new()
		site.add_child(field)
		field.setup(place.field)
		var relief := Relief.new()
		site.add_child(relief)
		relief.setup(place.relief)
		var strand := Strand.new()
		site.add_child(strand)
		var settings: Dictionary = place.strand.duplicate()
		settings["datum"] = datum
		strand.setup(settings)

		var sand := ShaderMaterial.new()
		sand.shader = shader
		sand.set_shader_parameter("wind", place.wind)
		sand.set_shader_parameter("sun", toward)
		relief.bind(sand)
		var ground := PlaneMesh.new()
		ground.size = Vector2(150.0, 150.0)
		ground.subdivide_width = 8
		ground.subdivide_depth = 8
		var node := MeshInstance3D.new()
		node.mesh = ground
		node.transform = Transform3D(tilt, o)
		node.material_override = sand
		site.add_child(node)
		field.add_ground(ground, node.transform)

		# The band, in metres of height above still water, and where it
		# falls along x on this slope. Height here is origin.y + slope * x.
		var rise := o.y - datum
		var band := Vector2(rise + 0.3, 0.12)
		var x_low := (band.x - band.y - rise) / slope
		var x_high := (band.x + band.y - rise) / slope
		# A stone in every cell of the band, so an empty cell is one the
		# band emptied. Pale, to show against the sand.
		var stones: ShaderMaterial = strand.add_layer({"id": "stones", "mesh": Debris.stone({"seed": 3, "detail": 1}),
			"spacing": 0.3, "radius": 20.0,
			"params": {"band": band, "wander": Vector2(0.0, 5.0), "density": 1.0, "patchiness": 0.0,
				"size": Vector2(0.2, 0.26), "size_bias": 1.0, "sink": 0.05,
				"tone_a": Vector3(3.0, 3.0, 3.0), "tone_b": Vector3(3.0, 3.0, 3.0)}})
		field.bind(stones)
		# The pieces flotsam.gd makes, in a higher band of their own, for the
		# picture: wrack, shells and driftwood combed along the contour.
		var tangle := strand.add_plate({"seed": 11})
		var scatter := strand.add_plate({"seed": 5, "size": 256, "strands": 34, "blades": 0, "bits": 120, "core": 0.3,
			"scatter": 0.42, "strand_length": Vector2(0.03, 0.11), "strand_width": 0.004, "bit_length": Vector2(0.01, 0.03),
			"bit_width": 0.006, "chips": 0.1})
		var pieces := [
			{"id": "wrack", "mesh": Flotsam.wrack({"seed": 4}), "plate": tangle, "spacing": 2.2, "radius": 20.0,
				"params": {"band": Vector2(rise + 0.75, 0.1), "wander": Vector2(0.06, 5.0), "density": 0.8, "patchiness": 0.3,
					"size": Vector2(1.0, 2.4), "comb": 0.85, "shape": Vector2(0.5, 0.4), "rough": Vector2(0.9, 0.5), "sway": 0.5}},
			{"id": "fines", "mesh": Flotsam.wrack({"seed": 6, "sheets": 1, "grid": 2, "pile": 0.0}), "plate": scatter, "spacing": 0.6, "radius": 12.0,
				"params": {"band": Vector2(rise + 0.75, 0.05), "wander": Vector2(0.06, 5.0), "density": 0.9, "patchiness": 0.4,
					"size": Vector2(0.5, 1.4), "comb": 0.5}},
			{"id": "shells", "mesh": Flotsam.shell({"seed": 3}), "spacing": 0.4, "radius": 12.0,
				"params": {"band": Vector2(rise + 0.62, 0.05), "wander": Vector2(0.03, 4.0), "density": 0.5, "patchiness": 0.5,
					"size": Vector2(0.05, 0.1), "sink": 0.12}},
			{"id": "driftwood", "mesh": Flotsam.driftwood({"seed": 5}), "spacing": 2.5, "radius": 20.0, "shadows": true,
				"params": {"band": Vector2(rise + 0.9, 0.06), "wander": Vector2(0.03, 9.0), "density": 0.8, "patchiness": 0.2,
					"size": Vector2(0.6, 1.6), "comb": 0.9, "sink": 0.25}},
		]
		for piece in pieces:
			field.bind(strand.add_layer(piece))

		var waited := 0
		while waited < 120 and (waited < 12 or field.settling(o) or relief.settling() or strand.settling()):
			field.update(o, toward, 1.0)
			relief.update()
			strand.update(camera.position)
			await frames(1)
			waited += 1
		check(waited < 120, "%s did not settle" % place.name)
		check(relief.baked, "%s: the squares were baked" % place.name)

		# The squares, as numbers.
		var tread := relief.measure(relief.tread)
		var ripple := relief.measure(relief.ripple)
		var range_m: float = relief.profile.height_range
		check(tread.format == Image.FORMAT_RGBAH and ripple.format == Image.FORMAT_RGBAH, "%s: squares are half float (%d, %d)" % [place.name, tread.format, ripple.format])
		check(relief.tread.get_image().has_mipmaps(), "%s: the tread square has mipmaps" % place.name)
		check(absf(tread.slope[0]) < 0.004 and absf(tread.slope[1]) < 0.004, "%s: a square that repeats has no mean slope (%s)" % [place.name, tread.slope])
		check(tread.relief > 0.04 and tread.relief < range_m, "%s: trodden relief %f m fits its range" % [place.name, tread.relief])
		check(tread.steepest > 0.25 and tread.steepest < 1.49, "%s: steepest trodden slope %f is kept" % [place.name, tread.steepest])
		check(tread.open < 0.8, "%s: bowls close off some sky (%f)" % [place.name, tread.open])
		check(ripple.relief > 0.003 and ripple.relief < 0.03, "%s: ripple relief %f m" % [place.name, ripple.relief])
		var tread_seam := seam(relief.tread)
		var ripple_seam := seam(relief.ripple)
		check(tread_seam < 3.0 and ripple_seam < 3.0, "%s: squares repeat without a seam (%f, %f)" % [place.name, tread_seam, ripple_seam])
		slopes[place.name] = tread.steepest
		picture(relief.tread).save_png(out.path_join(place.name + "-tread.png"))
		picture(relief.ripple).save_png(out.path_join(place.name + "-ripple.png"))

		# The pictures flat layers are cut from: some of each is a piece
		# and most is bare, and bare all round the rim.
		for at in strand.plates.size():
			var plate := strand.plates[at].get_image()
			plate.clear_mipmaps()
			plate.convert(Image.FORMAT_RGBA8)
			var n := plate.get_width()
			var cover := 0
			var rim := 0
			for y in n:
				for x in n:
					var here := plate.get_pixel(x, y).a > 0.5
					cover += 1 if here else 0
					rim += 1 if here and (x < 2 or y < 2 or x >= n - 2 or y >= n - 2) else 0
			var share := float(cover) / (n * n)
			check(share > 0.005 and share < 0.6, "%s: plate %d is %f covered" % [place.name, at, share])
			check(rim == 0, "%s: plate %d reaches its rim (%d texels)" % [place.name, at, rim])
			check(strand.plates[at].get_image().has_mipmaps(), "%s: plate %d has mipmaps" % [place.name, at])
			plate.save_png(out.path_join("%s-plate%d.png" % [place.name, at]))
			note("%s: plate %d is %d px, %.3f covered" % [place.name, at, n, share])

		# The ground, from above. Level when nothing asks for relief, and
		# when the squares are not bound.
		strand.visible = false
		var shot := func(trodden: float, rippled: float) -> Image:
			sand.set_shader_parameter("trodden", trodden)
			sand.set_shader_parameter("rippled", rippled)
			await frames(3)
			return stage.get_texture().get_image()
		var level: Image = await shot.call(0.0, 0.0)
		var walked: Image = await shot.call(1.0, 0.0)
		var blown: Image = await shot.call(0.0, 1.0)
		sand.set_shader_parameter("anka_sand_frame", Vector4.ZERO)
		var unbound: Image = await shot.call(1.0, 1.0)
		relief.bind(sand)
		var s_level := spread(level)
		var s_walked := spread(walked)
		var s_blown := spread(blown)
		var s_unbound := spread(unbound)
		check(s_level < 0.004 and s_unbound < 0.004, "%s: untouched (%f) and unbound (%f) sand is level" % [place.name, s_level, s_unbound])
		check(s_walked > 0.03, "%s: trodden sand shows relief (%f)" % [place.name, s_walked])
		check(s_blown > 0.004 and s_blown < s_walked, "%s: ripples show, and less than prints (%f)" % [place.name, s_blown])
		walked.save_png(out.path_join(place.name + "-trodden.png"))
		blown.save_png(out.path_join(place.name + "-rippled.png"))

		# What the sea left, from above: in its band and nowhere else.
		var bare: Image = await shot.call(0.35, 0.0)
		strand.visible = true
		for at in strand.layers.size():
			strand.layers[at].visible = at == 0
		await frames(3)
		var stony: Image = stage.get_texture().get_image()
		var inside := changed(bare, stony, x_low * c + 0.15, x_high * c - 0.15)
		var below := changed(bare, stony, -11.0, x_low * c - 0.5)
		var above := changed(bare, stony, x_high * c + 0.5, 11.0)
		check(inside > 0.3, "%s: the band holds its stones (%f)" % [place.name, inside])
		check(below < 0.002 and above < 0.002, "%s: stones below (%f) or above (%f) the band" % [place.name, below, above])
		for layer in strand.layers:
			layer.visible = true
		await frames(3)
		stage.get_texture().get_image().save_png(out.path_join(place.name + "-strand.png"))

		# The pieces, as a person standing on the beach sees them.
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = 55.0
		var eye := o + tilt * Vector3(0.75 / slope - 1.4, 0.0, 2.6) + Vector3(0.0, 1.5, 0.0)
		camera.position = eye
		camera.look_at(o + tilt * Vector3(0.78 / slope, 0.0, -0.6))
		strand.update(eye)
		field.update(eye, toward, 1.0)
		sand.set_shader_parameter("trodden", 0.6)
		sand.set_shader_parameter("rippled", 0.5)
		await frames(6)
		stage.get_texture().get_image().save_png(out.path_join(place.name + "-pieces.png"))

		var held := strand.counts()
		note("%s: settled in %d frames, squares %d and %d px, bake %.1f ms" % [place.name, waited, tread.size, ripple.size, relief.bake_ms])
		note("%s: trodden relief %.4f m, steepest %.3f, least open %.3f, seam %.2f; ripple relief %.4f m, seam %.2f" % [place.name, tread.relief, tread.steepest, tread.open, tread_seam, ripple.relief, ripple_seam])
		note("%s: brightness spread level %.4f, trodden %.4f, rippled %.4f, unbound %.4f" % [place.name, s_level, s_walked, s_blown, s_unbound])
		note("%s: stones changed %.3f of their band, %.4f below it, %.4f above it; %d layers, %d slots, %d slot triangles" % [place.name, inside, below, above, held.layers, held.slots, held.slot_triangles])
		site.queue_free()
		await frames(2)
	note("ANKA SHORE VIEWS FAILED" if failed else "ANKA SHORE VIEWS OK")
	FileAccess.open(out.path_join("lab.log"), FileAccess.WRITE).store_string("\n".join(lines) + "\n")
	quit(1 if failed else 0)
