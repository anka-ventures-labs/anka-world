extends SceneTree
## How much light 18 spots of a yard get under a closed sky, drawn, against traced light: tests/yard.json. Needs a graphics device, real or in software:
##   godot --path . --script tests/anka_depth_views.gd
## Field shade as tools/finish writes it down for a town, and what lighting/light_rig.gd depth() finds on the screen, may not darken the same corner twice.

const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Field := preload("res://addons/anka_world/environment/field.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const LOOK := """shader_type spatial;
#include "res://addons/anka_world/environment/field.gdshaderinc"
uniform bool known = false;
uniform float white = 0.5;
varying vec3 at;
varying vec3 out_;
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; out_ = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }
void fragment() {
	ALBEDO = vec3(white);
	SPECULAR = 0.0;
	ROUGHNESS = 1.0;
	// field.gd knows the sky alone. For towns that stand still, tools/finish adds four tenths of the rest, which their walls throw back.
	if (known) {
		float sees = anka_field_surface(at, vec3(0.0, 1.0, 0.0)).x;
		AO = out_.y > 0.5 ? mix(sees, 1.0, 0.4) : min(mix(anka_field_surface(at, out_).x, 1.0, 0.4) / 0.7, 1.0);
	}
	AO_LIGHT_AFFECT = 0.0;
}"""
var failed := false


func _initialize() -> void: run.call_deferred()


func vector(v: Array) -> Vector3: return Vector3(v[0], v[1], v[2])


func run() -> void:
	if DisplayServer.get_name() == "headless":
		print("anka depth views need a graphics device")
		quit(1)
		return
	var yard: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/yard.json"))
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup({"land": Vector3(0.2, 0.2, 0.2), "even_sky": true, "tonemap_mode": Environment.TONE_MAPPER_LINEAR})
	rig.sun_direction = Vector3(0.5, 0.8, 0.33).normalized()
	rig.cover = 1.0
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
	var field := Field.new()
	root.add_child(field)
	field.setup({})
	var shader := Shader.new()
	shader.code = LOOK
	var looks: Array[ShaderMaterial] = []
	for k in yard.boxes.size():
		var node := MeshInstance3D.new()
		node.mesh = BoxMesh.new()
		node.mesh.size = vector(yard.boxes[k].size)
		node.position = vector(yard.boxes[k].at)
		var look := ShaderMaterial.new()
		look.shader = shader
		look.set_shader_parameter("white", yard.boxes[k].white)
		node.material_override = look
		looks.append(look)
		root.add_child(node)
		# No field knows a car, which may drive away: boxes 4 to 8.
		if k == 0: field.add_ground(node.mesh, node.transform)
		elif k in [1, 2, 9]: field.add_occluder(node.mesh, node.transform, Field.SOLID)
		elif k in [3, 10]: field.add_occluder(node.mesh, node.transform)
		field.bind(look)
	var target := Capture.attach(root)
	target.size = Vector2i(960, 540)
	target.use_hdr_2d = true
	var eye := Camera3D.new()
	target.add_child(eye)
	eye.current = true
	eye.fov = 60
	for i in 90:
		rig.update_light()
		rig.update_sky()
		field.update(Vector3.ZERO, rig.sun_direction, 0.0)
		if i > 12 and not field.settling(Vector3.ZERO): break
		await Capture.draw(self)
	var off := {}
	for case in [["nothing", false, "none"], ["field", true, "none"], ["field and full", true, "full"]]:
		for look in looks: look.set_shader_parameter("known", case[1])
		rig.depth(case[2])
		var got := {}
		for name in yard.spots:
			var spot: Dictionary = yard.spots[name]
			var at := vector(spot.at)
			eye.look_at_from_position(vector(spot.eye), at)
			for i in 3: await Capture.draw(self)
			var image := target.get_texture().get_image()
			var sum := 0.0
			for x in range(478, 483):
				for y in range(268, 273): sum += image.get_pixel(x, y).get_luminance() / 25.0
			var white := 1.0
			for b in yard.boxes:
				if AABB(vector(b.at) - vector(b.size) * 0.5, vector(b.size)).grow(0.002).has_point(at): white = b.white
			got[name] = sum / white
		var sum := 0.0
		for name in yard.spots:
			var share: float = got[name] / got["open ground"]
			sum += absf(share - yard.spots[name].light)
			print("%-15s %-32s %.2f, traced %.2f" % [case[0], name, share, yard.spots[name].light])
		off[case[0]] = sum / (yard.spots.size() - 1)
	print("mean difference: ", off)
	if off["field and full"] > 0.13 or off["field and full"] > off.field * 0.6 or off.field > off.nothing:
		push_error("The yard is not lit as traced light says")
		failed = true
	print("anka depth views ", "failed" if failed else "ok")
	quit(1 if failed else 0)
