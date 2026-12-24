extends SceneTree
# Opens the views that tests/outlook.py made and lights them, without a screen. tests/anka_outlook_views.gd looks at them on a real renderer.
#   godot --headless --path . --script tests/anka_outlook.gd -- WORK
const Outlook := preload("res://addons/anka_world/outlook/outlook.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
var wrong := PackedStringArray()

func _initialize() -> void: run.call_deferred()

func expect(good: bool, what: String) -> void:
	if not good: wrong.append(what)

func run() -> void:
	var work: String = OS.get_cmdline_user_args()[0] + "/outlook/"
	var view := Outlook.new()
	root.add_child(view)
	expect(not view.open(work + "nowhere") and view.why.contains("nowhere.json"), "a view that is not there says so")
	for place in ["high", "dense"]:
		expect(view.open(work + place), view.why)
		var parts := view.get_children()
		expect(parts.map(func(p): return String(p.name)) == ["far", "ground", "near", "plain", "shade"], "%s has the parts %s" % [place, parts])
		expect(view.materials.size() == 4, "four materials of one place, not %d" % view.materials.size())
		var near: AABB = parts[2].mesh.get_aabb()
		var ground: AABB = parts[1].mesh.get_aabb()
		var anchor := Vector3(view.about.anchor[0], view.about.anchor[1], view.about.anchor[2])
		# All that stands or lies ends before the skyline, and stands on the ground.
		expect(near.has_point(anchor) and near.size.x < 300.0 and absf(near.position.y - anchor.y + view.about.drop) < 0.01, "%s reaches %s" % [place, near])
		expect(ground.size.x < 520.0 and absf(ground.position.y - near.position.y) < 0.01, "the ground of %s reaches %s" % [place, ground])
		# The ground is painted in the order it was made in: here the last piece is the last patch of the plan.
		var arrays: Array = parts[1].mesh.surface_get_arrays(0)
		var last: Vector3 = arrays[Mesh.ARRAY_VERTEX][arrays[Mesh.ARRAY_INDEX][-1]] - anchor
		expect(Rect2(-131, -111, 52, 52).has_point(Vector2(last.x, last.z)) if place == "high" else last.length() < 70.0, "the last piece of the ground lies at %s" % last)
		for p in parts:
			expect(p.gi_mode == GeometryInstance3D.GI_MODE_DISABLED, "nothing outside lights a room by itself")
			expect(p.cast_shadow == (GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if p.name == "shade" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF), "%s throws the wrong shadows" % p.name)
		for look in view.materials:
			var known := look.shader.get_shader_uniform_list().map(func(u): return u.name)
			for key in {"ground": ["atlas", "grade", "anchor", "drop", "haze"], "near": ["atlas", "grade", "around", "above", "direct", "sunward", "haze", "night", "anchor", "close", "room", "drop", "air", "encoded"],
					"far": ["atlas", "grade", "haze", "veil", "anchor", "follow", "encoded"], "plain": ["haze", "encoded"]}[look.resource_name]:
				expect(key in known, "%s has no %s" % [look.resource_name, key])
		var far: ShaderMaterial = view.materials[0]
		var stands: ShaderMaterial = view.materials[2]
		expect(view.materials[3].render_priority < far.render_priority and far.render_priority < view.materials[1].render_priority and view.materials[1].render_priority < 0, "haze, skyline, ground, then every pane")
		expect(absf(far.get_shader_parameter("follow") - (1.0 - 420.0 / 4000.0)) < 1e-6, "the skyline follows the eye")
		# Moved with its room.
		view.transform = Transform3D(Basis(Vector3.UP, 0.7), Vector3(5, 0, 9))
		view.stand()
		expect(stands.get_shader_parameter("anchor").distance_to(view.transform * anchor) < 1e-4, "the anchor moves with the room")
		view.transform = Transform3D.IDENTITY
		view.stand()
		# Hours by name, by numbers and by the rig.
		expect(view.set_time("night") and stands.get_shader_parameter("night") == 1.0, "windows glow at night")
		expect(not view.set_time("teatime") and view.why.contains("noon"), "an hour that nobody knows")
		expect(view.set_time({"night": 0.5}) and stands.get_shader_parameter("grade") == Outlook.TIMES.night.grade, "a Dictionary changes what it names")
		var rig: Node3D = Rig.new()
		root.add_child(rig)
		rig.setup()
		var before := INF
		for height in [60.0, 8.0, -20.0]:
			rig.sun_direction = Vector3(0.0, sin(deg_to_rad(height)), cos(deg_to_rad(height)))
			rig.update_light()
			view.follow(rig)
			var white: Vector3 = stands.get_shader_parameter("grade") * Outlook.HELD * (stands.get_shader_parameter("around") + stands.get_shader_parameter("above") \
					+ stands.get_shader_parameter("direct") * maxf(rig.sun_direction.y, 0.0))
			var due: Vector3 = rig.sky_light() + rig.sun_light() * maxf(rig.sun_direction.y, 0.0)
			expect(white.distance_to(due) < 0.01 * due.length(), "a white roof under a sun at %d degrees shows %s, not %s" % [height, white, due])
			expect(white.length() < before and stands.get_shader_parameter("haze").length() < 2.0 * Rig.Atmosphere.luminance(due) + 1.0, "it gets darker")
			before = white.length()
		expect(stands.get_shader_parameter("night") > 0.9, "night by the rig")
		view.set_time("noon")
		expect(stands.get_shader_parameter("direct") == Outlook.SHARES.direct, "a named hour undoes the rig")
		rig.free()
	view.free()
	for line in wrong: printerr("outlook: " + line)
	if wrong.is_empty(): print("ANKA OUTLOOK OK")
	quit(int(not wrong.is_empty()))
