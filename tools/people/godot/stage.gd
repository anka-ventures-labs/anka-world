extends SceneTree
## Photographs people from the library, one contact sheet per entry:
## godot --path STAGE --script stage.gd -- LIBRARY VERSION SHOTS.json OUT_DIR
## A sheet: {who: look, does: action, times: [..], from: [..], at: [..], fov,
## size: [w, h], cols, prop: "cup"}. `turns` instead of `times` walks round.
## shut: 0 to 1 holds the eyelids there. face: how far each expression goes. swing: metres that long hair trails.
## light: "sun" (as is), "shade" (sky alone), "room" (one lamp, dim walls) or "studio" (white walls all
## round and a wide lamp before the face, as portraits are taken: for laying beside a photograph. So bright
## that skin comes out as light as its own picture).
## With `film` it is a film, made with godot --fixed-fps 30: a list of
## [second, method of the actor, arguments ...] for `seconds`. "@Chair" stands for
## the prop of that name, `things` puts props down, `follow` keeps the camera with
## the walker, `every` draws one frame in so many, for contact sheets. Frames go
## to OUT_DIR/NAME and, if ffmpeg is there, to NAME.mp4. `people` puts several
## into one picture: [{who, stands: [x, y, z], turn: degrees, film, things}, ..].
## With --headless nothing is drawn: NAME.json and NAME.bin take every bone of
## every frame, for seeclips.py film, which draws them plainly in seconds.

const People := preload("res://addons/anka_world/people/people.gd")
const Props := preload("res://addons/anka_world/people/props.gd")
var stage: SubViewport
var camera: Camera3D
var people: RefCounted
var sun: DirectionalLight3D
var lamp: OmniLight3D
var air: Environment


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	people = People.new(args[0], args[1])
	light()
	var sheets: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[2]))
	for name in sheets:
		if sheets[name].has("film") or sheets[name].has("people"): await film(sheets[name], args[3].path_join(name))
		else: await sheet(sheets[name], args[3].path_join(name + ".png"))
		print(name)
	quit()


func light() -> void:
	stage = SubViewport.new()
	stage.own_world_3d = true
	stage.msaa_3d = Viewport.MSAA_4X
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	air = env
	var sky := Sky.new()
	var dome := ProceduralSkyMaterial.new()
	dome.sky_top_color = Color(0.30, 0.47, 0.74)
	dome.sky_horizon_color = Color(0.72, 0.79, 0.86)
	dome.ground_horizon_color = Color(0.62, 0.60, 0.57)
	dome.ground_bottom_color = Color(0.36, 0.33, 0.30)
	sky.sky_material = dome
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ssao_enabled = true
	env.ssao_radius = 0.12
	env.ssao_intensity = 1.2
	env.ambient_light_energy = 0.9
	world.environment = env
	stage.add_child(world)
	lamp = OmniLight3D.new()
	lamp.position = Vector3(0.9, 2.3, 1.1)
	lamp.omni_range = 7.0
	lamp.light_energy = 1.6
	lamp.light_color = Color(1.0, 0.86, 0.68)
	lamp.shadow_enabled = true
	lamp.visible = false
	stage.add_child(lamp)
	sun = DirectionalLight3D.new()
	sun.light_color = Color(1, 0.95, 0.88)
	sun.light_energy = 1.7
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 8
	sun.shadow_bias = 0.02
	sun.shadow_normal_bias = 0.6
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(0.6, 0.8, 0.9), Vector3.ZERO)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30, 30)
	ground.mesh = plane
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.42, 0.39, 0.35)
	paint.roughness = 0.9
	ground.material_override = paint
	stage.add_child(ground)
	camera = Camera3D.new()
	camera.near = 0.02
	stage.add_child(camera)


func set_light(kind: String) -> void:
	sun.visible = kind in ["sun", "studio"]
	sun.light_energy = 0.95 if kind == "studio" else 1.7
	sun.light_color = Color.WHITE if kind == "studio" else Color(1, 0.95, 0.88)
	sun.light_angular_distance = 25.0 if kind == "studio" else 0.0
	sun.look_at_from_position(Vector3(0.15, 0.75, 1.0) if kind == "studio" else Vector3(0.6, 0.8, 0.9), Vector3.ZERO)
	var dome: ProceduralSkyMaterial = air.sky.sky_material
	if kind == "studio":
		for part in ["sky_top_color", "sky_horizon_color", "ground_horizon_color", "ground_bottom_color"]: dome.set(part, Color(0.70, 0.705, 0.71))
		dome.sun_angle_max = 0.0
	lamp.visible = kind == "room"
	air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR if kind == "room" else Environment.AMBIENT_SOURCE_SKY
	air.ambient_light_color = Color(1.0, 0.88, 0.74)
	air.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED if kind == "room" else Environment.REFLECTION_SOURCE_BG
	air.ambient_light_energy = {"sun": 0.9, "shade": 1.5, "room": 0.35, "studio": 2.3}[kind]


func sheet(s: Dictionary, path: String) -> void:
	set_light(s.get("light", "sun"))
	var size := Vector2i(s.get("size", [480, 800])[0], s.get("size", [480, 800])[1])
	stage.size = size
	camera.fov = s.get("fov", 30.0)
	var at := vector(s.get("at", [0, 0.88, 0]))
	var from := vector(s.get("from", [0, 1.1, 3.9]))
	var who: Node3D = people.person(dressed(s.who))
	stage.add_child(who)
	who.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var set_up := Node3D.new()
	stage.add_child(set_up)
	Props.scene(s.get("prop", ""), set_up, who)
	for id in s.get("play", []): who.express(id, 1.0)
	for id in s.get("face", {}): who.express(id, s.face[id])
	if s.has("does"): who.play(s.does, 0.0)
	if s.has("swing"):
		who.get_node("Hair").set_process(false)
		who.get_node("Hair")._show(vector(s.swing))
	if s.has("gaze"): who.look(vector(s.gaze))
	who.player.advance(0.0)
	for part in s.get("hide", []): who.find_child(part, true, false).hide()
	var frames: Array[Image] = []
	var steps: Array = s.get("times", s.get("turns", [0]))
	for step in steps:
		var turn: float = deg_to_rad(step) if s.has("turns") else 0.0
		camera.look_at_from_position(at + (from - at).rotated(Vector3.UP, turn), at)
		if s.has("times"):
			if s.has("act"): Props.act(s.act, set_up, who, step)
			elif s.has("sip"): who.sip_at(step)
			elif s.get("prop", "") == "car": Props.steer(set_up, step)
			elif s.has("leap"): who.leap(s.leap[steps.find(step)], step)
			else: who.player.seek(step, true)
		for i in int(s.get("wait", 8)):
			who._blink = 9.0          # nobody is photographed with their eyes shut
			who.snap()
			await process_frame
			for face in who._face if s.has("shut") else []:
				for name in ["blink_l", "blink_r"]: face.set_blend_shape_value(face.find_blend_shape_by_name(name), s.shut)
			RenderingServer.force_draw(false)
		frames.append(stage.get_texture().get_image())
	var cols: int = s.get("cols", frames.size())
	var rows := ceili(frames.size() / float(cols))
	var out := Image.create(size.x * cols, size.y * rows, false, frames[0].get_format())
	for i in frames.size(): out.blit_rect(frames[i], Rect2i(Vector2i.ZERO, size), Vector2i((i % cols) * size.x, (i / cols) * size.y))
	out.save_png(path)
	set_up.free()
	who.free()


func film(s: Dictionary, path: String) -> void:
	var size := Vector2i(s.get("size", [540, 720])[0], s.get("size", [540, 720])[1])
	stage.size = size
	camera.fov = s.get("fov", 30.0)
	var at := vector(s.get("at", [0, 0.88, 0]))
	var from := vector(s.get("from", [1.5, 1.2, 3.6]))
	var cast := []
	for part: Dictionary in s.get("people", [s]):
		var who: Node3D = people.person(dressed(part.who))
		stage.add_child(who)
		var set_up := Node3D.new()
		stage.add_child(set_up)
		who.position = vector(part.get("stands", [0, 0, 0]))
		who.rotation.y = deg_to_rad(part.get("turn", 0.0))
		set_up.transform = who.transform
		for id in String(part.get("prop", "")).split(" ", false): Props.scene(id, set_up, who)
		for id: String in part.get("things", {}):
			var thing: Node3D = Props.new().call(id)
			thing.position = vector(part.things[id])
			set_up.add_child(thing)
			if part.has("before"):            # begin where this clip begins
				who.global_transform = who.stand_point(thing, Transform3D.IDENTITY, part.before)
		if part.has("stairs"):            # [rise, run]: up from the foot of a flight, or down from its top
			var flight := Props.stairs(part.stairs[0], part.stairs[1])
			set_up.add_child(flight)
			flight.global_transform = Transform3D.IDENTITY
			who.floor_at = func(p: Vector3) -> float: return Props.tread(flight.global_transform.affine_inverse() * p, part.stairs[0], part.stairs[1])
		cast.append({"who": who, "set": set_up, "film": part.film.duplicate()})
		if part.has("stairs"): cast[-1].steep = part.stairs[0] / part.stairs[1]
	var fps := 30
	var every: int = s.get("every", 1)
	var blind := DisplayServer.get_name() == "headless"
	var poses := PackedFloat32Array()
	var solids := {}
	if blind:
		for one: Dictionary in cast:
			one.who._solver.modification_processed.connect(func():
				one.now = range(one.who.rig.get_bone_count()).map(func(b): return one.who.rig.get_bone_global_pose(b)))
	else: DirAccess.make_dir_recursive_absolute(path)
	camera.look_at_from_position(from, at)           # or the first frame still has the last film's view
	await process_frame
	for i in int(s.get("seconds", 6.0) * fps):
		for one: Dictionary in cast:
			while not one.film.is_empty() and one.film[0][0] <= float(i) / fps:
				var cue: Array = one.film.pop_front()
				one.who.callv(cue[1], cue.slice(2).map(func(a): return one.set.get_node(a.substr(1)) if a is String and a.begins_with("@") else ((Vector2(a[0], a[1]) if a.size() == 2 else vector(a)) if a is Array else a)))
			# A walk goes at its own pace, the way it goes.
			var gait: Dictionary = one.who.moves.get(one.who._action, {})
			if gait.has("stride") and one.who.seat == null and one.who.player.is_playing():
				one.who.position += one.who.basis * vector([gait.get("way", [0, 1])[0], 0, gait.get("way", [0, 1])[1]]) * one.who.speed_of(one.who._action) / fps
				if one.has("steep"): one.who.position.y += one.who.speed_of(one.who._action) / fps * one.steep * (-1.0 if one.who._action == "StairsDown" else 1.0)
		stage.render_target_update_mode = SubViewport.UPDATE_DISABLED
		await process_frame
		if blind:
			for one: Dictionary in cast:
				for spot: Transform3D in one.get("now", []):
					var t: Transform3D = one.who.rig.global_transform * spot
					var q := t.basis.orthonormalized().get_rotation_quaternion()
					poses.append_array([t.origin.x, t.origin.y, t.origin.z, q.x, q.y, q.z, q.w])
				for node: MeshInstance3D in one.set.find_children("*", "MeshInstance3D", true, false):
					var id := str(cast.find(one)) + String(one.set.get_path_to(node))
					if not solids.has(id):
						var faces := node.mesh.get_faces()
						solids[id] = {"faces": Array(faces).map(func(v): return [snappedf(v.x, 0.0001), snappedf(v.y, 0.0001), snappedf(v.z, 0.0001)]), "at": {}}
					var t := node.global_transform
					solids[id].at[i] = [t.basis.x.x, t.basis.x.y, t.basis.x.z, t.basis.y.x, t.basis.y.y, t.basis.y.z, t.basis.z.x, t.basis.z.y, t.basis.z.z, t.origin.x, t.origin.y, t.origin.z]
			continue
		if i % every != every / 2: continue
		stage.render_target_update_mode = SubViewport.UPDATE_ONCE
		var with: Vector3 = cast[0].who.position * Vector3(1, 0, 1) if s.get("follow", false) else Vector3.ZERO
		camera.look_at_from_position(from + with, at + with)
		RenderingServer.force_draw(false)
		stage.get_texture().get_image().save_jpg(path.path_join("%04d.jpg" % (i / every)), 0.92)
	if blind:
		FileAccess.open(path + ".json", FileAccess.WRITE).store_string(JSON.stringify({"people": cast.map(func(one): return one.who.about.name), "fps": fps, "size": s.get("size", [540, 720]),
			"at": s.get("at", [0, 0.88, 0]), "from": s.get("from", [1.5, 1.2, 3.6]), "follow": s.get("follow", false), "solids": solids}))
		FileAccess.open(path + ".bin", FileAccess.WRITE).store_buffer(poses.to_byte_array())
	elif every == 1: OS.execute("ffmpeg", ["-y", "-loglevel", "error", "-framerate", str(fps), "-i", path.path_join("%04d.jpg"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", path + ".mp4"])
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	for one in cast:
		one.set.free()
		one.who.free()


static func dressed(from: Dictionary) -> Dictionary:
	var look := from.duplicate(true)
	if look.has("hair_color"): look.hair_color = Color(look.hair_color)
	for key in look.get("dye", {}): look.dye[key] = Color(look.dye[key])
	return look


static func vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
