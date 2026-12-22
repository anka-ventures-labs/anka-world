extends SceneTree
# The shared environment field on the GPU by itself: generated ground, boxes
# and crowns in two data-only places, read back and checked as numbers, then
# drawn. No Malibu data, scripts or saves. Needs a renderer and any project
# with res://addons/anka_world.
#   godot --path <project> --script anka_environment_views.gd -- <existing empty directory>
#
# Frames are forced one at a time into a viewport of the test's own, with
# the engine's render loop off, so the test also runs on a locked or
# sleeping Mac, which gives a window nothing to draw into.
#
# "plain" is level ground at the origin. "terrace" is the same furniture on
# a 20 degree slope with a retaining step, moved 5 km and 37 m up, with one
# coarser level. The same checks run in both, so nothing may depend on the
# origin, on level ground or on a level's size.
const DIR := "res://addons/anka_world/environment/"
const Field := preload("res://addons/anka_world/environment/field.gd")
const PLACES := [
	{"name": "plain", "origin": Vector3.ZERO, "slope": 0.0, "profile": {}},
	{
		"name": "terrace", "origin": Vector3(5000.0, 37.0, -2000.0), "slope": 0.364,
		"profile": {"levels": [{"extent": 128.0, "size": 512, "snap": 16.0}, {"extent": 768.0, "size": 256, "snap": 64.0}]},
	},
]
const SUN := Vector3(0.6, 0.64, 0.48)
const COPIES := 24

const GROUND := """
shader_type spatial;
#include "res://addons/anka_world/environment/field.gdshaderinc"
uniform vec3 tint : source_color = vec3(0.55, 0.5, 0.42);
uniform bool grounded = true;
uniform bool probe = false;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	ALBEDO = tint;
	ROUGHNESS = 0.95;
	if (grounded) {
		vec4 field = anka_field(world);
		vec2 shade = anka_field_occlusion(anka_field_sky(field, world.y), field.y);
		AO = shade.x;
		AO_LIGHT_AFFECT = shade.y;
		if (probe) { ALBEDO = vec3(0.0); EMISSION = vec3(field.x, field.y, 0.0) * 0.5; }
	}
}
"""
const LEAVES := """
shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled;
#include "res://addons/anka_world/environment/foliage.gdshaderinc"
uniform bool grounded = true;
varying vec3 world;
void vertex() { world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	ALBEDO = vec3(0.16, 0.24, 0.09);
	// Crossed cards carry the plant's own height in UV.y, tip at zero.
	vec2 light = grounded ? anka_foliage_light(world, 1.0 - UV.y, 0.3) : vec2(1.0);
	vec2 shade = anka_field_occlusion(light.x, light.y);
	AO = shade.x;
	AO_LIGHT_AFFECT = shade.y;
	BACKLIGHT = ALBEDO * 0.4;
}
"""

var failed := false
var out := ""
var lines := PackedStringArray()


func check(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		failed = true


func note(text: String) -> void:
	print(text)
	lines.append(text)


func _initialize():
	run.call_deferred()


var stage := SubViewport.new()


func frames(count: int) -> void:
	for i in count:
		# Canvas passes issue their draw commands in the idle step.
		await process_frame
		RenderingServer.force_draw(false)


# Milliseconds per forced frame, read back at the end so the GPU has
# finished what was timed.
func pace(count: int) -> float:
	await frames(6)
	stage.get_texture().get_image()
	var began := Time.get_ticks_usec()
	for i in count:
		RenderingServer.force_draw(false)
	stage.get_texture().get_image()
	return (Time.get_ticks_usec() - began) * 0.001 / count


class Place extends Node3D:
	var field: Node
	var origin: Vector3
	var slope: float
	var ground_material := ShaderMaterial.new()
	var leaf_material := ShaderMaterial.new()
	var solid := StandardMaterial3D.new()
	var crowns := PackedFloat32Array()

	var canopy := 0

	# Height of the ground at an offset from the place's origin. It climbs
	# along x, and the terrace steps up 2.5 m at x = -30.
	func height(x: float, _z: float) -> float:
		return origin.y + slope * x + (2.5 if slope > 0.0 and x < -30.0 else 0.0)

	func at(x: float, z: float, lift := 0.0) -> Vector3:
		return Vector3(origin.x + x, height(x, z) + lift, origin.z + z)

	func part(mesh: Mesh, xf: Transform3D, material: Material) -> MeshInstance3D:
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.transform = xf
		node.material_override = material
		add_child(node)
		return node

	func block(size: Vector3, x: float, z: float, lift: float, mode: int) -> void:
		var mesh := BoxMesh.new()
		mesh.size = size
		var xf := Transform3D(Basis.IDENTITY, at(x, z, lift + size.y * 0.5))
		part(mesh, xf, solid)
		field.add_occluder(mesh, xf, mode)

	func plant(x: float, z: float, under: float, top: float, radius: float) -> void:
		var base := at(x, z)
		crowns.append_array([base.x, base.y + under, base.z, base.y + top, radius])
		# Three crossed cards, the way such plants are usually drawn.
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		var points := PackedVector3Array()
		var uvs := PackedVector2Array()
		var normals := PackedVector3Array()
		for i in 3:
			var a := PI * i / 3.0
			var side := Vector3(cos(a), 0.0, sin(a)) * radius
			for corner in [[-1, 0], [1, 0], [1, 1], [-1, 0], [1, 1], [-1, 1]]:
				points.append(side * corner[0] + Vector3.UP * (under + (top - under) * corner[1]))
				uvs.append(Vector2(0.5 + 0.5 * corner[0], 1.0 - corner[1]))
				normals.append((side.normalized() * corner[0] * 0.7 + Vector3.UP * (0.4 + 0.5 * corner[1])).normalized())
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_NORMAL] = normals
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		part(mesh, Transform3D(Basis.IDENTITY, base), leaf_material)

	func build(profile: Dictionary) -> void:
		field = Field.new()
		add_child(field)
		field.setup(profile)
		var ground := Shader.new()
		ground.code = GROUND
		ground_material.shader = ground
		var leaves := Shader.new()
		leaves.code = LEAVES
		leaf_material.shader = leaves
		field.bind(ground_material)
		field.bind(leaf_material)
		solid.albedo_color = Color(0.78, 0.76, 0.72)
		# Ground: one strip of quads along x, with a doubled column at the
		# step so its riser is vertical.
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var indices := PackedInt32Array()
		var columns := []
		var x := -350.0
		while x <= -30.0:
			columns.append([x, 2.5 if slope > 0.0 else 0.0])
			x += 5.0
		x = -30.0
		while x <= 350.0:
			columns.append([x, 0.0])
			x += 5.0
		for column in columns:
			for z in [-350.0, 350.0]:
				points.append(Vector3(column[0], slope * column[0] + column[1], z))
				normals.append(Vector3(-slope, 1.0, 0.0).normalized())
		for i in columns.size() - 1:
			var a := i * 2
			indices.append_array([a, a + 2, a + 1, a + 2, a + 3, a + 1])
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_INDEX] = indices
		var sheet := ArrayMesh.new()
		sheet.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var xf := Transform3D(Basis.IDENTITY, origin)
		part(sheet, xf, ground_material)
		field.add_ground(sheet, xf)
		# A hollow building, taken as solid; a free-standing wall, a canopy
		# roof on nothing, and a wire, all measured from below.
		block(Vector3(10, 6, 8), 14, -12, 0.0, Field.SOLID)
		block(Vector3(12, 2, 0.4), -6, -14, -0.2, Field.OPEN)
		block(Vector3(8, 0.3, 6), -14, 8, 4.0, Field.OPEN)
		block(Vector3(40, 0.05, 0.05), 0, 20, 7.0, Field.OPEN)
		# A kerb-high slab: a step in the ground, not something standing.
		block(Vector3(6, 0.15, 6), -22, 16, -0.02, Field.OPEN)
		# Shrubs, a thicket and a tree whose crown starts 2.5 m up.
		plant(4, 6, 0, 1.4, 1.0)
		plant(12, 10, 0, 1.2, 0.9)
		for i in 9:
			plant(-4 + 1.3 * (i % 3), -3 + 1.3 * (i / 3), 0, 1.6, 0.9)
		plant(18, 4, 2.5, 6.5, 2.6)
		canopy = field.add_canopy(crowns)


func measure(place: Place, label: String) -> void:
	var field: Node = place.field
	var near: Image = field.read(0)
	var read := func(x: float, z: float) -> Color: return field.sample(near, 0, place.at(x, z))
	var open: Color = read.call(-22, -30)
	check(open.r > 0.96 and open.g > 0.99, "%s open ground %s" % [label, open])
	check(absf(open.a + field.levels[0].reference - place.height(-22, -30)) < 0.08, "%s ground height %s" % [label, open])
	# Sky closes toward the building and never reopens on the way in.
	var last := 0.0
	var row := PackedFloat32Array()
	for distance in [0.5, 1.0, 2.0, 4.0, 9.0]:
		var v: float = read.call(14.0, -8.0 + distance).r
		row.append(v)
		check(v >= last - 0.02, "%s wall falloff not monotonic at %s m" % [label, distance])
		last = v
	check(row[0] < 0.72 and row[4] > 0.9, "%s wall contact %s" % [label, row])
	var inside: float = read.call(14, -12).r
	check(inside <= field.profile.visibility_floor + 0.01, "%s inside the building %s" % [label, inside])
	# The roof on nothing shades less than the building and more than sky.
	var roofed: float = read.call(-14, 8).r
	check(roofed > inside + 0.15 and roofed < 0.85, "%s under the canopy roof %s" % [label, roofed])
	var wired: float = read.call(6, 20).r
	check(wired > 0.94, "%s under the wire %s" % [label, wired])
	var walled: float = read.call(-6, -13.2).r
	check(walled < 0.9, "%s beside the free wall %s" % [label, walled])
	# The low slab is ground: open on top, its height the ground's.
	var slab: Color = read.call(-22, 16)
	check(slab.r > 0.93 and slab.b < 0.05, "%s on the low slab %s" % [label, slab])
	check(absf(slab.a + field.levels[0].reference - place.height(-22, 16) - 0.13) < 0.08, "%s slab height %s" % [label, slab])
	# Shrub: dark beneath, a pool on the side away from the sun only.
	var shrub: Color = read.call(4, 6)
	check(shrub.r < 0.5 and shrub.b > 1.0, "%s under the shrub %s" % [label, shrub])
	var away := Vector2(-SUN.x, -SUN.z).normalized()
	var lee: float = read.call(4 + away.x * 1.5, 6 + away.y * 1.5).g
	var lit: float = read.call(4 - away.x * 1.5, 6 - away.y * 1.5).g
	check(lee < 0.75 and lit > 0.97, "%s shrub pool lee %s sunward %s" % [label, lee, lit])
	# A raised crown shades its trunk line less than a thicket shades its floor.
	var tree: Color = read.call(18, 4)
	var thicket: Color = read.call(-2.7, -1.7)
	check(tree.b > 5.5 and tree.r > thicket.r + 0.05, "%s tree %s thicket %s" % [label, tree, thicket])
	check(thicket.g < 0.5, "%s thicket shade %s" % [label, thicket])
	# The step shades its foot. The slope alone does not.
	if place.slope > 0.0:
		var foot: float = read.call(-29.6, 40).r
		var hill: float = read.call(40, 40).r
		check(foot < 0.85 and hill > 0.95, "%s step foot %s slope %s" % [label, foot, hill])
	# The far level agrees about open ground and about the building.
	var far: Image = field.read(1)
	var far_open: Color = field.sample(far, 1, place.at(-150, 160))
	var far_block: Color = field.sample(far, 1, place.at(14, -12))
	check(far_open.r > 0.96 and far_block.r < 0.5, "%s far level open %s building %s" % [label, far_open, far_block])
	note("%s wall %s inside %.3f roofed %.3f wire %.3f shrub %.3f lee %.3f lit %.3f tree %.3f thicket %.3f/%.3f"
			% [label, row, inside, roofed, wired, shrub.r, lee, lit, tree.r, thicket.r, thicket.g])


func run():
	var args := OS.get_cmdline_user_args()
	var cost := args.has("--cost")
	if args.is_empty() or not DirAccess.dir_exists_absolute(args[0]):
		push_error("Usage: -- <existing empty directory> [--cost]")
		quit(1)
		return
	out = args[0]
	var sun := DirectionalLight3D.new()
	root.add_child(sun)
	sun.look_at(-SUN)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 120.0
	sun.light_energy = 2.4
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_SKY
	sky.environment.sky = Sky.new()
	sky.environment.sky.sky_material = ProceduralSkyMaterial.new()
	sky.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	root.add_child(sky)
	stage.size = Vector2i(960, 540)
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	RenderingServer.render_loop_enabled = false
	var camera := Camera3D.new()
	stage.add_child(camera)
	camera.fov = 55.0
	camera.make_current()
	var results := []
	for spec in PLACES:
		var place := Place.new()
		place.origin = spec.origin
		place.slope = spec.slope
		root.add_child(place)
		place.build(spec.profile)
		var field: Node = place.field
		var focus: Vector3 = place.at(0, 0, 1.6)
		camera.position = place.at(26, 34, 7.5)
		camera.look_at(place.at(2, -2, 1.0))
		# A hidden window updates and draws nothing. No step may be lost.
		for i in 60:
			field.update(focus, SUN)
		check(field.settling(focus), spec.name + " settled without drawing")
		var waited := 0
		while field.settling(focus) and waited < 60:
			field.update(focus, SUN)
			await frames(1)
			waited += 1
		check(not field.settling(focus), spec.name + " did not settle")
		check(field.captures == 2, "%s drew %d captures" % [spec.name, field.captures])
		await frames(2)
		note("%s settled in %d frames" % [spec.name, waited])
		measure(place, spec.name)
		# Holding still costs nothing more.
		var before: int = field.captures + field.resolves
		for i in 12:
			field.update(focus, SUN)
			await frames(1)
		check(field.captures + field.resolves == before, spec.name + " redrew while still")
		# A step smaller than the snap keeps the picture. A larger one moves it
		# and the answers stay where the world is.
		field.update(focus + Vector3(3, 0, 2), SUN)
		check(not field.settling(focus + Vector3(3, 0, 2)) or field.levels[0].snap < 6.0, spec.name + " re-centred on a small step")
		var moved: Vector3 = focus + Vector3(field.levels[0].snap * 1.5, 0, -field.levels[0].snap)
		waited = 0
		while (field.settling(moved) or waited == 0) and waited < 60:
			field.update(moved, SUN)
			await frames(1)
			waited += 1
		await frames(2)
		check(field.levels[0].centre.distance_to(Vector2(moved.x, moved.z)) <= field.levels[0].snap, spec.name + " did not follow the focus")
		measure(place, spec.name + " re-centred")
		# The sun alone moves the pool and nothing else is redrawn.
		var drawn: int = field.captures
		var low := Vector3(-0.7, 0.5, -0.5).normalized()
		waited = 0
		while waited < 8:
			field.update(moved, low)
			await frames(1)
			waited += 1
		check(field.captures == drawn, spec.name + " recaptured for the sun")
		var image: Image = field.read(0)
		var away := Vector2(-low.x, -low.z).normalized()
		var swung: float = field.sample(image, 0, place.at(4 + away.x * 1.5, 6 + away.y * 1.5)).g
		var vacated: float = field.sample(image, 0, place.at(4 - away.x * 1.5, 6 - away.y * 1.5)).g
		check(swung < 0.8 and vacated > 0.97, "%s pool did not follow the sun: %s %s" % [spec.name, swung, vacated])
		while waited < 16:
			field.update(moved, SUN)
			await frames(1)
			waited += 1
		results.append(field.sample(field.read(0), 0, place.at(4, 6)).r)
		# Pictures: with the field, without it, and the field itself.
		for grounded in [true, false]:
			place.ground_material.set_shader_parameter("grounded", grounded)
			place.leaf_material.set_shader_parameter("grounded", grounded)
			await frames(4)
			stage.get_texture().get_image().save_png(out.path_join("%s-%s.png" % [spec.name, "field" if grounded else "plain"]))
		place.ground_material.set_shader_parameter("grounded", true)
		place.ground_material.set_shader_parameter("probe", true)
		await frames(4)
		stage.get_texture().get_image().save_png(out.path_join(spec.name + "-probe.png"))
		place.ground_material.set_shader_parameter("probe", false)
		var picture: Image = field.read(0)
		picture.convert(Image.FORMAT_RGB8)
		picture.save_png(out.path_join(spec.name + "-near.png"))
		# Removing the crowns clears their shade and leaves the building's.
		field.remove(place.canopy)
		waited = 0
		while (field.settling(moved) or waited == 0) and waited < 60:
			field.update(moved, SUN)
			await frames(1)
			waited += 1
		await frames(2)
		image = field.read(0)
		check(field.sample(image, 0, place.at(4, 6)).r > 0.95, spec.name + " kept shade after the crowns were removed")
		check(field.sample(image, 0, place.at(14, -7.5)).r < 0.72, spec.name + " lost the building with the crowns")
		# What each pass costs on this GPU. The Metal driver reports no GPU
		# timestamps, so redraw many copies of one pass every forced frame
		# and compare against the same frames without them (-- <dir> --cost).
		# A matched comparison, not a frame rate.
		if cost:
			var idle := await pace(90)
			for index in field.levels.size():
				var level = field.levels[index]
				var row := {}
				for pass_name in ["ground", "top", "under", "joined", "resolved"]:
					var view: SubViewport = level.resolved[1 - level.live] if pass_name == "resolved" else level.get(pass_name)
					# One pass hides in the noise. Draw many copies and divide.
					var copies: Array[SubViewport] = []
					for i in COPIES:
						var copy: SubViewport
						if view.disable_3d:
							copy = field._pass(level.size, view.get_child(0).material)
						else:
							copy = field._capture(level, view.get_child(0).cull_mask, view.get_child(0).get_meta("down"))
							copy.get_child(0).position = view.get_child(0).position
							level.cameras.pop_back()
						copy.render_target_update_mode = SubViewport.UPDATE_ALWAYS
						copies.append(copy)
					row[pass_name] = snappedf((await pace(60) - idle) / COPIES, 0.01)
					for copy in copies:
						copy.queue_free()
					await frames(2)
				note("%s level %d, %d texels at %.3f m, ms per pass (%d copies over %.2f idle): %s"
						% [spec.name, index, level.size, level.extent / level.size, COPIES, idle, row])
		place.queue_free()
		await frames(2)
	# The two places differ in origin, slope and level size, not in answer.
	check(absf(results[0] - results[1]) < 0.08, "Places disagree under the shrub: %s" % [results])
	FileAccess.open(out.path_join("field.log"), FileAccess.WRITE).store_string("\n".join(lines) + "\n")
	print("anka environment views ", "FAILED" if failed else "passed")
	quit(1 if failed else 0)
