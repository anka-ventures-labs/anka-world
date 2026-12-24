extends SceneTree
# The floor of a room of several rectangles mirrors one box in the next without an edge between them, and what it mirrors
# stands where a real mirror would show it. An L-shaped flat, and a hall with three bays that stands turned and raised.
#   godot --path . --script tests/anka_roomlight_boxes.gd [-- PICTURE]
#   the same with --rendering-method gl_compatibility
const FLOOR := """shader_type spatial;
render_mode unshaded;
#include "res://addons/anka_world/roomlight/boxes.gdshaderinc"
uniform samplerCube seen0 : filter_linear;
uniform samplerCube seen1 : filter_linear;
uniform samplerCube seen2 : filter_linear;
uniform samplerCube seen3 : filter_linear;
uniform int count = 1;
uniform vec3 low[4];
uniform vec3 high[4];
uniform vec3 taken[4];
uniform mat4 into;
void fragment() {
	vec3 p = (into*INV_VIEW_MATRIX*vec4(VERTEX,1.)).xyz;
	vec3 d = mat3(into)*mat3(INV_VIEW_MATRIX)*reflect(-VIEW,NORMAL);
	float share = max(box_share(p,low[0],high[0]),.001);
	vec3 seen = texture(seen0,box_way(p,d,low[0],high[0],taken[0])).rgb*share;
	if (count>1) { float w = box_share(p,low[1],high[1]); seen += texture(seen1,box_way(p,d,low[1],high[1],taken[1])).rgb*w; share += w; }
	if (count>2) { float w = box_share(p,low[2],high[2]); seen += texture(seen2,box_way(p,d,low[2],high[2],taken[2])).rgb*w; share += w; }
	if (count>3) { float w = box_share(p,low[3],high[3]); seen += texture(seen3,box_way(p,d,low[3],high[3],taken[3])).rgb*w; share += w; }
	ALBEDO = seen/share;
}
"""
const WALL := 2.6
# x, z, width, depth of each rectangle, which others it mixes with, and its colour.
const FLAT := [[0., 0., 4., 3., [1], Color(.9, .2, .1)], [0., 3., 2., 3., [0], Color(.1, .3, .9)]]
const HALL := [[0., 0., 6., 3., [1, 2, 3], Color(.8, .8, .2)], [0., 3., 1.5, 2., [0], Color(.1, .7, .3)],
	[2., 3., 1.5, 2., [0], Color(.7, .1, .6)], [4., 3., 1.5, 2., [0], Color(.1, .3, .9)]]
var failed := false
var eye := Camera3D.new()
var picture: Image


func _initialize() -> void: run.call_deferred()


func check(ok: bool, what: String) -> void:
	if ok: return
	failed = true
	push_error(what)


func run() -> void:
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color.BLACK
	root.add_child(world)
	root.add_child(eye)
	eye.make_current()
	for room in [[FLAT, Transform3D.IDENTITY], [HALL, Transform3D(Basis(Vector3.UP, .6), Vector3(20, 3, -7))]]:
		var base := Node3D.new()
		base.transform = room[1]
		root.add_child(base)
		for r in room[0]: base.add_child(ground(r, room[0], room[1], -1.))
		# Over every joint of the room, across it and well to both sides.
		for r in room[0].slice(1):
			var middle := Vector3(r[0] + r[2] * .5, 0, r[1])
			var line := await along(room[1], middle - Vector3(0, 0, 1.2), middle + Vector3(0, 0, 1.2))
			var most := 0.
			for i in line.size() - 1: most = maxf(most, away(line[i], line[i + 1]))
			check(most < .03, "A step of %.3f across the joint at %s" % [most, middle])
			check(away(line[0], room[0][0][5]) < .02 and away(line[-1], r[5]) < .02, "Far from the joint each floor shows its own box")
		if room[0] == FLAT and OS.get_cmdline_user_args(): await save(room[1], OS.get_cmdline_user_args()[0])
		base.free()
		await mirror(room[0][0], room[1])
	if not failed: print("ANKA ROOM LIGHT BOXES OK, %s" % RenderingServer.get_current_rendering_method())
	quit(int(failed))


func away(a: Color, b: Color) -> float: return maxf(absf(a.r - b.r), maxf(absf(a.g - b.g), absf(a.b - b.b)))


# One rectangle of floor. With a `mark` its box is black but for a white band of 20 cm, that far along its wall at the greater x.
func ground(r: Array, all: Array, place: Transform3D, mark: float) -> MeshInstance3D:
	var out := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(r[2], r[3])
	out.mesh = plane
	out.position = Vector3(r[0] + r[2] * .5, 0, r[1] + r[3] * .5)
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = FLOOR
	var boxes: Array = [r] + (r[4].map(func(k): return all[k]) if mark < 0. else [])
	var low := PackedVector3Array()
	var high := PackedVector3Array()
	var taken := PackedVector3Array()
	for k in 4:
		var b: Array = boxes[mini(k, boxes.size() - 1)]
		low.append(Vector3(b[0], 0, b[1]))
		high.append(Vector3(b[0] + b[2], WALL, b[1] + b[3]))
		# Not in the middle, where a wrong origin would not show.
		taken.append(low[k].lerp(high[k], .4))
		m.set_shader_parameter("seen%d" % k, cube(b, taken[k], mark))
	m.set_shader_parameter("low", low)
	m.set_shader_parameter("high", high)
	m.set_shader_parameter("taken", taken)
	m.set_shader_parameter("count", boxes.size())
	m.set_shader_parameter("into", Projection(place.affine_inverse()))
	out.material_override = m
	return out


func cube(b: Array, from: Vector3, mark: float) -> Cubemap:
	var faces: Array[Image] = []
	for k in 6:
		var image := Image.create(256, 256, false, Image.FORMAT_RGB8)
		image.fill(b[5] if mark < 0. else Color.BLACK)
		if k == 0 and mark >= 0.:
			# Straight toward greater x, the picture's left is greater z.
			var far: float = b[0] + b[2] - from.x
			for x in 256:
				var z: float = from.z - (x + .5 - 128.) / 128. * far
				if absf(z - mark) < .1: image.fill_rect(Rect2i(x, 0, 1, 256), Color.WHITE)
		faces.append(image)
	var out := Cubemap.new()
	out.create_from_images(faces)
	return out


# Colours under a line on the floor, seen from above and a little aside.
func along(place: Transform3D, a: Vector3, b: Vector3) -> Array:
	eye.position = place * ((a + b) * .5 + Vector3(.3, 2., 0))
	eye.basis = place.basis * Basis.looking_at(Vector3(-.3, -2., 0), Vector3.FORWARD)
	await shot()
	var out := []
	for i in 241: out.append(at(place * a.lerp(b, i / 240.)))
	return out


func at(p: Vector3) -> Color:
	var c := picture.get_pixelv(Vector2i(eye.unproject_position(p)).clamp(Vector2i.ZERO, picture.get_size() - Vector2i.ONE))
	# Compatibility hands an unshaded colour through as it is.
	return c if RenderingServer.get_current_rendering_method() == "gl_compatibility" else c.srgb_to_linear()


# A band on the wall shows in the floor where the straight line to its mirror image meets the floor.
func mirror(r: Array, place: Transform3D) -> void:
	var floor_ := ground(r, [], place, r[1] + r[3] * .55)
	var base := Node3D.new()
	base.transform = place
	root.add_child(base)
	base.add_child(floor_)
	var from := Vector3(r[0] + r[2] - 2.2, 1.6, r[1] + r[3] * .3)
	eye.transform = place * Transform3D(Basis.looking_at(Vector3(1.4, -1.6, .4), Vector3.UP), from)
	await shot()
	for height in [.5, 1.]:
		for side in [[0., true], [-.06, true], [.06, true], [-.2, false], [.2, false]]:
			var below := Vector3(r[0] + r[2], -height, r[1] + r[3] * .55 + side[0])
			var c := at(place * from.lerp(below, from.y / (from.y + height)))
			check((c.r > .8) == side[1] and (c.r < .2) != side[1], "The band at %.1f m, %.2f m beside its middle: %.2f" % [height, side[0], c.r])
	base.free()


func save(place: Transform3D, path: String) -> void:
	eye.transform = place * Transform3D(Basis.looking_at(Vector3(-.3, -.8, 1), Vector3.UP), Vector3(1.8, 2.2, .2))
	await shot()
	picture.save_png(path)


func shot() -> void:
	for i in 3:
		await process_frame
		RenderingServer.force_draw(false)
	picture = root.get_texture().get_image()
