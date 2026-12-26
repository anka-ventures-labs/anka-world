extends SceneTree
# Shop windows alone, one for each trade, 6.1 m wide and 4.9 m high, by day and night. OUT [TRADE TRADE], with two trades the cost of drawing them.
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const LOOK := """shader_type spatial;
render_mode unshaded, cull_disabled;
#include "res://addons/anka_world/fronts/front.gdshaderinc"
uniform vec2 opening = vec2(6.0, 4.9);
uniform float seed = 0.3;
varying vec2 at;
varying vec3 world;
void vertex() { at = (VERTEX.xy + vec2(0.5)) * opening; world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 look = normalize(world - CAMERA_POSITION_WORLD);
	vec3 d = vec3(look.x, look.y, -look.z);
	float pixel = max(length(dFdx(world)), length(dFdy(world)));
	vec3 room = anka_shop(at, d, vec3(opening, 9.0), seed, anka_front_lit, 1.0, pixel);
	vec2 e = min(at, opening - at);
	bool bar = min(e.x, e.y) < 0.06 || abs(at.y - 3.3) < 0.04 || abs(at.x - 2.0) < 0.03 || abs(at.x - 4.0) < 0.03;
	ALBEDO = bar ? vec3(0.02) : room;
}"""
func _initialize() -> void: run.call_deferred()
func ticks() -> int:
	var row := FileAccess.open("/proc/self/stat", FileAccess.READ).get_line().get_slice(") ", 1).split(" ")
	return row[11].to_int() + row[12].to_int()
func run() -> void:
	var args := OS.get_cmdline_user_args()
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.5, 0.52, 0.55)
	world.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	root.add_child(world)
	var target := Capture.attach(root)
	target.size = Vector2i(1280, 720)
	target.msaa_3d = Viewport.MSAA_2X
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 60
	var shader := Shader.new()
	shader.code = LOOK
	var trades := ["cafe", "restaurant", "salon", "clinic", "grocer", "bakery", "clothes", "nobody"]
	if args.size() > 1:
		for i in 8: trades[i] = args[1] if i < 4 else args[2]
	var fronts := Fronts.new()
	root.add_child(fronts)
	for mat in [fronts._solid, fronts._clear, fronts._shell, fronts._deck]: mat.shader = preload("res://addons/anka_world/fronts/cell.gdshader")
	var looks: Array[ShaderMaterial] = []
	for i in trades.size():
		var look := ShaderMaterial.new()
		look.shader = shader
		look.set_shader_parameter("seed", fposmod(0.137 + i * 0.219, 1.0))
		looks.append(look)
		fronts._more.append(look)
	fronts.rooms(1.0)
	fronts.goods("res://assets/goods/shops")
	for i in trades.size():
		var node := MeshInstance3D.new()
		node.mesh = QuadMesh.new()
		node.scale = Vector3(6.0, 4.9, 1.0)
		node.position = Vector3((i % 4) * 6.4, 2.45, 0.0) if i < 4 else Vector3((i % 4) * 6.4, 2.45 + 100.0, 0.0)
		node.material_override = looks[i]
		root.add_child(node)
		var one := PackedInt32Array()
		one.resize(48)
		one.fill(fronts._trades.find(trades[i]))
		looks[i].set_shader_parameter("anka_front_trade", one)
		looks[i].set_shader_parameter("anka_front_word_rows", 1.0)
	print("video %.1f MB" % (RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0))
	for when in [] if args.size() > 1 else [["day", Vector3.ONE * 1.0, 0.0], ["night", Vector3.ONE * 0.01, 1.0]]:
		for look in looks:
			look.set_shader_parameter("anka_front_outside", when[1])
			look.set_shader_parameter("anka_front_lit", when[2])
		for up in [0.0, 100.0]:
			for spot in [["5m", Vector3(5.0, 1.3, 5.0), Vector3(6.4, 2.0, 0)], ["5m+1", Vector3(6.0, 1.3, 5.0), Vector3(7.4, 2.0, 0)], ["15m", Vector3(9.6, 1.3, 13.0), Vector3(9.6, 2.4, 0)]]:
				eye.look_at_from_position(spot[1] + Vector3(0, up, 0), spot[2] + Vector3(0, up, 0))
				for i in 2: await Capture.draw(self)
				var im := target.get_texture().get_image()
				im.convert(Image.FORMAT_RGB8)
				im.save_png("%s/%s_%d_%s.png" % [args[0], when[0], int(up > 0), spot[0]])
	for up in [0.0, 100.0, 1000.0]:
		eye.look_at_from_position(Vector3(9.6, 2.45 + up, 11.0), Vector3(9.6, 2.45 + up, 0))
		for i in 3: await Capture.draw(self)
		var a := ticks()
		for i in 20: await Capture.draw(self)
		print("COST %s %.1f ms" % [trades[0] if up == 0.0 else (trades[4] if up == 100.0 else "nothing"), (ticks() - a) * 10.0 / 20.0])
	quit()
