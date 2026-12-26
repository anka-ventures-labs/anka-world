extends RefCounted
# The ground, the targets and the light of range.gd. What a bullet can meet carries the name of its surface as `surface`.
const Blow := preload("res://addons/anka_world/blow.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Breakable := preload("res://addons/anka_world/breaking/breakable.gd")
# Metres away, metres wide, and metres to the right for each metre away: no bank of earth hides the next plate.
const STEEL := [[25, 0.2, -0.26], [50, 0.25, -0.13], [100, 0.3, -0.06], [200, 0.4, -0.015], [300, 0.45, 0.02], [400, 0.5, 0.05], [500, 0.6, 0.08],
		[600, 0.7, 0.11], [800, 0.9, 0.15]]

var world: Window
var plates: Array[Dictionary] = []
const BREAKS := 2 # layer of things that break
var things: Array[Node3D] = [] # that break
var posts: Array[StaticBody3D] = [] # to be struck by hand


func noise_look(a: Color, b: Color, metres: float, rough := 0.95) -> StandardMaterial3D:
	var noise := FastNoiseLite.new()
	noise.frequency = 0.02
	noise.fractal_octaves = 6
	noise.seed = hash(a)
	var ramp := Gradient.new()
	ramp.set_color(0, a)
	ramp.set_color(1, b)
	var picture := noise.get_seamless_image(512, 512)
	picture.convert(Image.FORMAT_RGB8)
	for y in 512:
		for x in 512: picture.set_pixel(x, y, ramp.sample(clampf((picture.get_pixel(x, y).r - 0.25) * 2.0, 0, 1)))
	picture.generate_mipmaps()
	var look := StandardMaterial3D.new()
	look.albedo_texture = ImageTexture.create_from_image(picture)
	look.uv1_triplanar = true
	look.uv1_world_triplanar = true
	look.uv1_scale = Vector3.ONE / metres
	look.roughness = rough
	look.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return look


func solid(size: Vector3, at: Vector3, surface: String, look: Material, turn := Basis.IDENTITY) -> StaticBody3D:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	var seen := MeshInstance3D.new()
	seen.mesh = BoxMesh.new()
	seen.mesh.size = size
	seen.material_override = look
	body.add_child(shape)
	body.add_child(seen)
	body.transform = Transform3D(turn, at)
	body.set_meta("surface", surface)
	world.add_child(body)
	return body


func plain(colour: Color, rough := 0.8, metal := 0.0) -> StandardMaterial3D:
	var look := StandardMaterial3D.new()
	look.albedo_color = colour
	look.roughness = rough
	look.metallic = metal
	return look


# What stands behind the last plate, 1000 to 1500 m away. Bullets land in it.
func hills(look: Material) -> void:
	var noise := FastNoiseLite.new()
	noise.frequency = 0.0035
	noise.fractal_octaves = 4
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_smooth_group(0)
	for j in 24:
		for i in 90:
			for c in [[0, 0], [1, 1], [1, 0], [0, 0], [0, 1], [1, 1]]:
				var x: float = (i + c[0] - 45.0) * 28.0
				var back: float = (j + c[1]) * 22.0
				var up := smoothstep(0.0, 420.0, back) * (70.0 + 90.0 * noise.get_noise_2d(x, back)) + 6.0 * noise.get_noise_2d(x * 5.0, back * 5.0) * smoothstep(0.0, 60.0, back)
				tool.add_vertex(Vector3(x, up - 0.4, -960.0 - back))
	tool.generate_normals()
	var body := StaticBody3D.new()
	var seen := MeshInstance3D.new()
	seen.mesh = tool.commit()
	seen.material_override = look
	var shape := CollisionShape3D.new()
	shape.shape = seen.mesh.create_trimesh_shape()
	body.add_child(seen)
	body.add_child(shape)
	body.set_meta("surface", "earth")
	world.add_child(body)


func light() -> void:
	world.msaa_3d = Viewport.MSAA_4X
	var rig := Rig.new()
	world.add_child(rig)
	rig.setup()
	rig.sun_direction = Vector3(0.62, 0.42, 0.35).normalized()
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 60.0
	rig.update_light()
	rig.update_sky()
	var air := WorldEnvironment.new()
	air.environment = rig.environment
	world.add_child(air)


func build(root: Window) -> void:
	world = root
	light()
	var field := noise_look(Color(0.19, 0.2, 0.09), Color(0.36, 0.33, 0.18), 9.0)
	var dirt := noise_look(Color(0.26, 0.19, 0.12), Color(0.42, 0.33, 0.23), 3.0)
	var stone := noise_look(Color(0.42, 0.41, 0.39), Color(0.58, 0.57, 0.54), 2.0)
	var wood := noise_look(Color(0.3, 0.2, 0.11), Color(0.48, 0.34, 0.2), 1.3)
	solid(Vector3(900, 1, 1500), Vector3(0, -0.5, -600), "grass", field)
	solid(Vector3(60, 0.1, 5), Vector3(0, -0.03, 0.5), "stone", stone)
	# Steel, each with a bank of earth behind it that catches what goes past.
	for i in STEEL.size():
		var far: float = STEEL[i][0]
		var wide: float = STEEL[i][1]
		var at := Vector3(far * STEEL[i][2], 0, -far)
		var up := 0.75 + wide
		solid(Vector3(wide * 7.0 + 2.0, 3.0 + far * 0.004, 1.5), at + Vector3(0, 0.6, -3.5), "earth", dirt, Basis(Vector3.RIGHT, 0.6))
		for s in [-1.0, 1.0]: solid(Vector3(0.07, up + 0.25, 0.07), at + Vector3(s * (wide * 0.5 + 0.16), (up + 0.25) / 2.0, 0), "wood", wood)
		solid(Vector3(wide + 0.45, 0.07, 0.07), at + Vector3(0, up + 0.25, 0), "wood", wood)
		var plate := solid(Vector3(wide, wide, 0.012), at + Vector3(0, up - wide * 0.5, 0), "steel", plain(Color(0.75, 0.2, 0.07), 0.6))
		plates.append({"body": plate, "top": at + Vector3(0, up + 0.12, 0), "down": 0.12 + wide * 0.5, "angle": 0.0, "speed": 0.0,
				"mass": wide * wide * 0.012 * 7850.0, "far": far})
		var hangs := Hangs.new()
		hangs.p = plates[-1]
		plates[-1].hangs = hangs # or nobody would keep it
		Blow.feel(plate, hangs)
		var sign := Label3D.new()
		sign.text = "%d" % far
		sign.pixel_size = 0.0022 * wide / 0.25
		sign.font_size = 96
		sign.modulate = Color(0.95, 0.9, 0.7)
		sign.position = at + Vector3(wide * 0.5 + 0.5 + wide * 0.6, up * 0.6, 0.1)
		world.add_child(sign)
	# What a bullet can meet, side by side, to the left.
	var glass := plain(Color(0.6, 0.75, 0.75, 0.22), 0.05)
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var water := plain(Color(0.05, 0.09, 0.09), 0.04)
	var kinds := [["stone", stone], ["metal", plain(Color(0.22, 0.27, 0.3), 0.45, 0.6)], ["wood", wood], ["plaster", plain(Color(0.83, 0.8, 0.73), 0.95)],
			["glass", glass], ["cloth_body", plain(Color(0.2, 0.22, 0.27), 1.0)]]
	for i in kinds.size():
		solid(Vector3(1.5, 2.0, 0.12), Vector3(-23.0 + i * 1.7, 1.0, -14.0), kinds[i][0], kinds[i][1])
	solid(Vector3(4.0, 0.2, 2.5), Vector3(-20.5, 0.02, -10.0), "earth", dirt)
	solid(Vector3(3.0, 0.2, 2.5), Vector3(-15.5, 0.05, -10.0), "water", water)
	solid(Vector3(16, 4, 1.5), Vector3(-19, 1.0, -19.0), "earth", dirt, Basis(Vector3.RIGHT, 0.5))
	hills(noise_look(Color(0.2, 0.22, 0.12), Color(0.27, 0.27, 0.16), 140.0))
	# To be struck by hand, to the right of the firing line: wood, a stuffed man, a bar of steel.
	for i in 3:
		var kind: String = ["wood", "cloth_body", "metal"][i]
		var look: Material = [wood, plain(Color(0.26, 0.22, 0.17), 1.0), plain(Color(0.3, 0.31, 0.32), 0.4, 0.9)][i]
		posts.append(solid([Vector3(0.24, 1.9, 0.24), Vector3(0.42, 1.75, 0.28), Vector3(0.12, 1.9, 0.12)][i], Vector3(5.0 + i * 3.0, 0.95, -2.0), kind, look))
	yard(wood)


# Things to break, to the right and farther out: crates, two windows, a wall of bricks, a slab, a board of plaster.
func yard(wood: Material) -> void:
	var raw := noise_look(Color(0.66, 0.52, 0.35), Color(0.8, 0.66, 0.47), 0.15)
	raw.uv1_world_triplanar = false
	for i in 9:
		var size := Vector3.ONE * (0.5 if i % 3 else 0.7)
		var parts: Array = Breakable.crate(size)
		add_thing(Breakable.new("wood", parts, 20 + i), Vector3(11.5 + (i % 5) * 1.15 + (i / 5) * 0.3, size.y * 0.5 + (i / 5) * 0.72, -24.0 - (i % 2) * 0.9), wood, raw, true)
	var pane := plain(Color(0.7, 0.85, 0.82, 0.2), 0.03)
	pane.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pane.cull_mode = BaseMaterial3D.CULL_DISABLED
	var edge := plain(Color(0.85, 1.0, 0.95, 0.95), 0.1)
	edge.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	edge.cull_mode = BaseMaterial3D.CULL_DISABLED
	edge.emission_enabled = true
	edge.emission = Color(0.5, 0.62, 0.58)
	for i in 2:
		var at := Vector3(12.0 + i * 1.9, 1.5, -9.0)
		for s in [-1.0, 1.0]:
			solid(Vector3(0.07, 2.2, 0.07), Vector3(at.x + s * 0.79, 1.1, at.z), "wood", wood)
			solid(Vector3(1.65, 0.07, 0.07), Vector3(at.x, at.y + s * 0.54, at.z), "wood", wood)
		var window := Breakable.new("glass", [{"size": Vector3(1.5, 1.0, 0.006), "place": Transform3D.IDENTITY}], 40 + i)
		window.fixed = func(p): return absf(p.x) > 0.745 or absf(p.y) > 0.495
		add_thing(window, at, pane, edge)
	var brick := noise_look(Color(0.42, 0.17, 0.11), Color(0.6, 0.29, 0.2), 0.6)
	var broken := noise_look(Color(0.55, 0.25, 0.16), Color(0.7, 0.36, 0.25), 0.1)
	broken.uv1_world_triplanar = false
	var wall := Breakable.new("brick", Breakable.bricks(Vector3(2.6, 2.0, 0.2)), 50)
	wall.gap = 0.01
	wall.fixed = func(p): return p.y < 0.01
	wall.mortar = plain(Color(0.55, 0.53, 0.49), 1.0)
	add_thing(wall, Vector3(17.5, 0, -11.0), brick, broken)
	var grey := noise_look(Color(0.5, 0.5, 0.48), Color(0.64, 0.63, 0.6), 0.8)
	var inner := noise_look(Color(0.42, 0.41, 0.39), Color(0.7, 0.68, 0.64), 0.08)
	inner.uv1_world_triplanar = false
	var slab := Breakable.new("concrete", [{"size": Vector3(1.2, 1.4, 0.15), "place": Transform3D(Basis.IDENTITY, Vector3(0, 0.7, 0))}], 60)
	slab.fixed = func(p): return p.y < 0.01
	add_thing(slab, Vector3(20.5, 0, -10.0), grey, inner)
	var board := Breakable.new("plaster", [{"size": Vector3(1.2, 2.0, 0.0125), "place": Transform3D(Basis.IDENTITY, Vector3(0, 1.0, 0))}], 70)
	board.fixed = func(p): return p.y < 0.01 or absf(p.x) > 0.595
	add_thing(board, Vector3(22.6, 0, -10.0), plain(Color(0.86, 0.85, 0.81), 0.95), plain(Color(0.93, 0.92, 0.9), 1.0))


func add_thing(thing: Node3D, at: Vector3, skin: Material, inside: Material, lies := false) -> void:
	thing.skin = skin
	thing.inside = inside
	thing.lies = lies
	# On a layer of its own: a wall has hundreds of shapes, and a blast that looks for people would see nothing else.
	thing.layer = BREAKS
	thing.mask = BREAKS | 1
	thing.position = at
	world.add_child(thing)
	things.append(thing)


# Steel that hangs swings by what it is given.
class Hangs:
	var p: Dictionary
	func struck(blow: Dictionary) -> Dictionary:
		p.speed += -blow.way.z * blow.push * (p.top.y - blow.at.y) / (p.mass * p.down * p.down * 1.3)
		return {}


func plate(on: Object) -> Dictionary:
	for p in plates:
		if p.body == on: return p
	return {}


func tick(dt: float) -> void:
	for p in plates:
		if absf(p.angle) + absf(p.speed) < 1e-4: continue
		for i in 4:
			p.speed += (-9.81 / p.down * sin(p.angle) - p.speed * 0.9) * dt / 4.0
			p.angle = clampf(p.angle + p.speed * dt / 4.0, -1.5, 1.5)
		var turn := Basis(Vector3.RIGHT, p.angle)
		p.body.transform = Transform3D(turn, p.top + turn * Vector3(0, -p.down, 0))
