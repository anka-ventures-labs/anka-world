extends SceneTree
# Opens the room that tests/roomlight.py lit. Every face must find its own light at its own UV2.
#   godot --headless --path . --script tests/anka_roomlight.gd -- WORK

func _init() -> void:
	var work: String = OS.get_cmdline_user_args()[0]
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work + "/roomlight.json"))
	var light := Image.load_from_file(work + "/roomlight/light0.png")
	var tint := Image.load_from_file(work + "/roomlight/tint0.png")
	var tier: Dictionary = data.tiers.web
	var good: bool = light.get_size() == Vector2i(tier.size, tier.size) and tint.get_size() * 2 == light.get_size()
	var used := 0
	for face in data.faces:
		var uv := Vector2.ZERO
		for i in range(0, face.uv2.size(), 2): uv += Vector2(face.uv2[i], face.uv2[i + 1])
		uv /= face.uv2.size() / 2.0
		var code := read(light, uv)
		var got := [code.r * code.r * tier.scales[0][0], code.g * code.g * tier.scales[0][1], code.b * code.b * tier.scales[0][2]]
		for k in 3: good = good and absf(got[k] - face.middle[3 + k]) < 0.004 * tier.scales[0][k]
		var tone := read(tint, uv)
		good = good and absf(tone.g - face.middle[1]) < 0.01
		used += int(got[0] > 0.05)
	good = good and used > 5
	for name in ["lit.gdshader"]:
		var shader: Shader = load("res://addons/anka_world/roomlight/" + name)
		var asked := shader.get_shader_uniform_list().map(func(u): return u.name)
		for want in ["light_page", "tint_page", "light_scale", "sky_light", "lamp_light", "tint"]: good = good and want in asked
	var floor_ := Shader.new()
	floor_.code = preload("anka_roomlight_boxes.gd").FLOOR
	good = good and floor_.get_shader_uniform_list().size() == 9
	if good: print("ANKA ROOM LIGHT OK")
	else: push_error("The pages do not read as they were baked")
	quit(int(not good))

# Between texel centres, as a sampler reads.
func read(image: Image, uv: Vector2) -> Color:
	var at := uv * Vector2(image.get_size()) - Vector2(0.5, 0.5)
	var low := Vector2i(at.floor())
	var f := at - at.floor()
	var c := func(x: int, y: int) -> Color: return image.get_pixel(low.x + x, low.y + y)
	return c.call(0, 0).lerp(c.call(1, 0), f.x).lerp(c.call(0, 1).lerp(c.call(1, 1), f.x), f.y)
