extends SceneTree
# A shooting range to play on, with every gun that was built. What a shot feels like can only be judged here.
#
#   godot --path . --script tools/weapons/range.gd -- MODELS [first gun]
#   godot --path . --script tools/weapons/range.gd --audio-driver Dummy --fixed-fps 60 --write-movie OUT.avi -- MODELS bolt_300wm --film
#
# MODELS is the folder that tools/weapons/build.py filled. The keys are shown on the screen. `--film` shoots by itself and ends; it
# fails if the shots do not land. Steel hangs from 25 to 800 m, and nine kinds of ground and wall stand near by.
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Action := preload("res://addons/anka_world/weapons/action.gd")
const Aim := preload("res://addons/anka_world/weapons/aim.gd")
const Moves := preload("res://addons/anka_world/weapons/moves.gd")
const Flight := preload("res://addons/anka_world/weapons/flight.gd")
const Cases := preload("res://addons/anka_world/weapons/cases.gd")
const Flash := preload("res://addons/anka_world/weapons/flash.gd")
const Scope := preload("res://addons/anka_world/weapons/scope.gd")
const Wake := preload("res://addons/anka_world/weapons/wake.gd")
const Impact := preload("res://addons/anka_world/weapons/impact.gd")
const Report := preload("res://addons/anka_world/weapons/report.gd")
const Bank := preload("res://addons/anka_world/audio/bank.gd")
const SHEETS := "res://addons/anka_world/weapons/sheets/"
const WIDE := 72.0
const TALL := [1.62, 1.1, 0.42] # metres of the eye: standing, kneeling, lying
# Metres away, metres wide, and metres to the right for each metre away: no bank of earth hides the next plate.
const STEEL := [[25, 0.2, -0.26], [50, 0.25, -0.13], [100, 0.3, -0.06], [200, 0.4, -0.015], [300, 0.45, 0.02], [400, 0.5, 0.05], [500, 0.6, 0.08],
		[600, 0.7, 0.11], [800, 0.9, 0.15]]
const HELP := """Mouse look, W A S D walk, Shift run
Right button: aim      Left button: fire. A bolt is worked when you let go
Shift while aiming: hold the breath      C: stand, kneel, lie
Wheel: power of the scope      Up, Down, Left, Right: turrets      V: dial the distance under the cross
R reload   B selector   Q E other gun   [ ] weaker or stronger kick   T wind   M slow motion   H this   Esc end"""

class Gun:
	var id: String
	var sheet: Dictionary
	var model: Node3D
	var action: RefCounted
	var aim: RefCounted
	var moves: RefCounted
	var flash: Node3D
	var brass: Node3D
	var scope: ColorRect
	var port: Node3D
	var zero := 0.0
	var spare := 200
	var moved := Transform3D.IDENTITY

var folder := ""
var guns: Array[String] = []
var gun: Gun
var kept := {}
var eye := Vector3(0, TALL[0], 0)
var yaw := 0.0
var pitch := 0.0
var turned := Vector2.ZERO
var stance := 0
var held := false
var by_hand := -1.0
var camera := Camera3D.new()
var layer := CanvasLayer.new()
var words := Label.new()
var help := Label.new()
var flight := Flight.new()
var wake := Wake.new()
var impact: Node
var report: Node
var plates: Array[Dictionary] = []
var rng := RandomNumberGenerator.new()
var last := ""
var slow := false
var filming := false
var clock := 0.0
var waits: Array = [] # [seconds, what to do]
var count := {"fired": 0, "struck": 0, "steel": 0}
var ended := false
var caught := false # the mouse


func _initialize() -> void:
	start.call_deferred()


func start() -> void:
	var args := OS.get_cmdline_user_args()
	filming = args.has("--film")
	if args.is_empty() or not DirAccess.dir_exists_absolute(args[0]): return fail("Give the folder with the built models.")
	folder = args[0]
	for file in DirAccess.get_files_at(folder):
		var id := file.get_basename()
		if file.get_extension() != "gltf" or not FileAccess.file_exists(SHEETS + id + ".json"): continue
		var sheet: Dictionary = read(id)
		if sheet.has("feed") and sheet.get("load", {}).has("bc"): guns.append(id)
	if guns.is_empty(): return fail("No gun in there that has a sheet.")
	build_world()
	var first: String = args[1] if args.size() > 1 and guns.has(args[1]) else guns[0]
	take(first)
	if filming: plan()
	else: catch()
	root.window_input.connect(on_input)
	process_frame.connect(frame)


func fail(why: String) -> void:
	push_error(why)
	quit(1)


func read(id: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(SHEETS + id + ".json"))


# --- the place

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
	root.add_child(body)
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
	root.add_child(body)


func build_world() -> void:
	root.msaa_3d = Viewport.MSAA_4X
	rng.seed = 5
	var rig := Rig.new()
	root.add_child(rig)
	rig.setup()
	rig.sun_direction = Vector3(0.62, 0.42, 0.35).normalized()
	rig.sun.shadow_enabled = true
	rig.sun.directional_shadow_max_distance = 60.0
	rig.update_light()
	rig.update_sky()
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	root.add_child(world)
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
		var sign := Label3D.new()
		sign.text = "%d" % far
		sign.pixel_size = 0.0022 * wide / 0.25
		sign.font_size = 96
		sign.modulate = Color(0.95, 0.9, 0.7)
		sign.position = at + Vector3(wide * 0.5 + 0.5 + wide * 0.6, up * 0.6, 0.1)
		root.add_child(sign)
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
	camera.near = 0.02
	camera.far = 4000.0
	root.add_child(camera)
	camera.make_current()
	root.add_child(wake)
	root.add_child(layer)
	for label in [words, help]:
		label.add_theme_font_size_override("font_size", 17)
		label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
		label.add_theme_constant_override("outline_size", 5)
		label.position = Vector2(18, 12 if label == help else 150)
	help.text = HELP
	help.visible = not filming
	Impact.prepare()
	impact = Impact.new()
	root.add_child(impact)
	impact.set_process(false)
	report = Report.new()
	root.add_child(report)
	report.setup(Bank.open("res://assets/sounds/guns/sounds.json", "res://assets/sounds/guns/sounds.bin"))
	report.set_process(false) # slow motion slows the sound too
	report.air = flight.air
	report.room = 0.15
	flight.struck.connect(on_struck)


# --- the gun

func take(id: String) -> void:
	if gun:
		# Lets go of everything first: a gun put away while firing would go on by itself.
		gun.action.release()
		gun.aim.aiming = false
		gun.aim.steady = false
		gun.model.hide()
		if gun.scope: gun.scope.hide()
	if not kept.has(id):
		var g := Gun.new()
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(folder.path_join(id + ".gltf"), state) != OK: return fail("Cannot read " + id)
		g.id = id
		g.sheet = read(id)
		g.model = doc.generate_scene(state)
		root.add_child(g.model)
		dress(g.model)
		g.action = Action.new(g.sheet)
		g.aim = Aim.new(g.sheet, g.model)
		g.moves = Moves.new(g.model, g.sheet.get("moves", {}))
		var quiet: bool = g.sheet.load.get("gas", 1.75) == 0.0
		var muzzle := g.model.find_child("SuppressedMuzzle" if quiet else "Muzzle", true, false) as Node3D
		if not muzzle: muzzle = g.model.find_child("Muzzle", true, false) as Node3D
		var can := g.model.find_child("Suppressor", true, false) as Node3D
		if can and not quiet: can.hide()
		g.flash = Flash.new(g.sheet.get("flash", [0.16, 0.6])[0], g.sheet.get("flash", [0.16, 0.6])[1])
		muzzle.add_child(g.flash)
		g.port = g.model.find_child("Ejection", true, false) as Node3D
		g.brass = Cases.new(g.sheet.get("case", [[0, 0.005], [0.02, 0.005]]), 60, 1, g.sheet.get("hull", {}))
		root.add_child(g.brass)
		if g.sheet.get("moves", {}).has("eject"): g.brass.away = Vector3(g.sheet.moves.eject[0], g.sheet.moves.eject[1], g.sheet.moves.eject[2])
		if g.sheet.has("scope"):
			g.scope = Scope.new(g.sheet.scope)
			layer.add_child(g.scope)
			g.scope.clicked.connect(func(_t, _m): report.near("scope_click"))
		g.zero = flight.zero(g.sheet.load, g.sheet.body.zero, g.sheet.body.sight)
		g.action.fired.connect(on_fired)
		g.action.ejected.connect(func(_live): if g.port: g.brass.throw(g.port.global_transform))
		g.action.spare.connect(func(n): g.spare += n)
		g.brass.landed.connect(func(at, speed): if speed > 1.0: report.at("case_fall", at))
		report.prepare(g.sheet)
		g.aim.held.connect(func(): report.near("breath_in"))
		g.aim.let_go.connect(func(_spent): report.near("breath_out"))
		g.action.fed.connect(func(): if not g.sheet.feed.get("self_loading", false): report.near("bolt_close"))
		g.action.loaded.connect(func(_n): report.near("magazine_in"))
		kept[id] = g
	gun = kept[id]
	gun.model.show()
	gun.aim.ready = 0.0
	held = false
	by_hand = -1.0
	for label in [words, help]:
		if label.get_parent(): layer.remove_child(label)
		layer.add_child(label) # over the eyepiece


func dress(model: Node3D) -> void:
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var surface := part.mesh.surface_get_material(i) as BaseMaterial3D
			surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			for slot in [BaseMaterial3D.TEXTURE_ALBEDO, BaseMaterial3D.TEXTURE_NORMAL, BaseMaterial3D.TEXTURE_ROUGHNESS,
					BaseMaterial3D.TEXTURE_METALLIC, BaseMaterial3D.TEXTURE_AMBIENT_OCCLUSION]:
				var picture := surface.get_texture(slot)
				if not picture or picture.get_image().has_mipmaps(): continue
				var image := picture.get_image()
				image.generate_mipmaps(slot == BaseMaterial3D.TEXTURE_NORMAL)
				surface.set_texture(slot, ImageTexture.create_from_image(image))
			if surface.resource_name != "Glass": continue
			var lens := ShaderMaterial.new()
			lens.shader = preload("res://addons/anka_world/weapons/dot.gdshader")
			part.set_surface_override_material(i, lens)


func head() -> Transform3D:
	return Transform3D(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch), eye)


func on_fired() -> void:
	count.fired += 1
	var place: Transform3D = head() * gun.aim.gun()
	var way: Vector3 = gun.scope.bore(place.basis, gun.zero) if gun.scope else (-place.basis.z).rotated(place.basis.x, gun.zero)
	var from: Vector3 = place * (gun.aim.points.Eye - Vector3(0, gun.sheet.body.sight, 0))
	flight.ear = null
	var shots := flight.volley(from, way, gun.sheet.load, gun.sheet.body.group, rng)
	if shots.size() == 1 and gun.scope: wake.follow(shots[0])
	report.shot(gun.sheet, from, way, true)
	gun.flash.fire()
	gun.aim.fire(rng.randf_range(-0.6, 0.6))


func on_struck(_shot: Dictionary, hit: Dictionary) -> void:
	count.struck += 1
	var surface: String = hit.collider.get_meta("surface", "stone")
	impact.strike(hit.position, hit.normal, hit.direction, hit.energy, surface, hit.collider)
	report.strike(surface, hit.position, hit.energy)
	last = "%s at %.0f m after %.2f s" % [surface, hit.distance, hit.time]
	for p in plates:
		if p.body != hit.collider: continue
		count.steel += 1
		last = "STEEL at %d m after %.2f s, %.0f cm from the middle" % [p.far, hit.time, 100.0 * hit.position.distance_to(p.body.global_position)]
		# The push of the bullet about the hinge. The plate keeps none of the lead.
		var arm: float = p.top.y - hit.position.y
		p.speed += 2.0 * hit.energy / maxf(hit.speed, 1.0) * -hit.direction.z * arm / (p.mass * p.down * p.down * 1.3)


func swing(dt: float) -> void:
	for p in plates:
		if absf(p.angle) + absf(p.speed) < 1e-4: continue
		for i in 4:
			p.speed += (-9.81 / p.down * sin(p.angle) - p.speed * 0.9) * dt / 4.0
			p.angle = clampf(p.angle + p.speed * dt / 4.0, -1.5, 1.5)
		var turn := Basis(Vector3.RIGHT, p.angle)
		p.body.transform = Transform3D(turn, p.top + turn * Vector3(0, -p.down, 0))


# --- what the player does

func fire(on: bool) -> void:
	held = on
	if on: gun.action.trigger()
	else:
		gun.action.release()
		if gun.action.chamber == Action.Chamber.CASE and not gun.sheet.feed.get("self_loading", false): by_hand = 0.22


func catch() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	caught = true


func on_input(event: InputEvent) -> void:
	if filming or ended: return
	if event is InputEventMouseMotion and caught:
		# As fast on the picture whatever the power.
		turned += Vector2(event.relative.x, -event.relative.y) * 0.0022 * tan(deg_to_rad(camera.fov) / 2.0) / tan(deg_to_rad(WIDE) / 2.0)
	elif event is InputEventMouseButton:
		if not caught:
			catch()
			return
		match event.button_index:
			MOUSE_BUTTON_LEFT: fire(event.pressed)
			MOUSE_BUTTON_RIGHT: gun.aim.aiming = event.pressed
			MOUSE_BUTTON_WHEEL_UP: if gun.scope and event.pressed: gun.scope.zoom(1)
			MOUSE_BUTTON_WHEEL_DOWN: if gun.scope and event.pressed: gun.scope.zoom(-1)
	elif event is InputEventKey and event.pressed:
		if gun.scope:
			match event.keycode:
				KEY_UP: gun.scope.dial(1)
				KEY_DOWN: gun.scope.dial(-1)
				KEY_RIGHT: gun.scope.dial(0, 1)
				KEY_LEFT: gun.scope.dial(0, -1)
		if event.echo: return
		match event.keycode:
			KEY_R:
				var busy: bool = gun.action.doing == "reload"
				gun.spare = gun.action.reload(gun.spare)
				if gun.action.doing == "reload" and not busy: report.near("magazine_out")
			KEY_B: gun.action.mode = (gun.action.mode + 1) % gun.sheet.feed.get("modes", [1]).size()
			KEY_C: stance = (stance + 1) % 3
			KEY_E: take(guns[(guns.find(gun.id) + 1) % guns.size()])
			KEY_Q: take(guns[posmod(guns.find(gun.id) - 1, guns.size())])
			KEY_V: range_it()
			KEY_BRACKETLEFT: gun.aim.feel = maxf(gun.aim.feel - 0.2, 0.0)
			KEY_BRACKETRIGHT: gun.aim.feel += 0.2
			KEY_T: flight.wind = Vector3.ZERO if flight.wind.x else Vector3(4, 0, 0)
			KEY_M: slow = not slow
			KEY_H: help.visible = not help.visible
			KEY_ESCAPE: leave()


# How far it is to what lies under the middle.
func distance() -> float:
	var h := camera.global_transform # and not the head: the cross wanders
	var ray := PhysicsRayQueryParameters3D.create(h.origin, h.origin - h.basis.z * 1500.0)
	var hit := root.world_3d.direct_space_state.intersect_ray(ray)
	return h.origin.distance_to(hit.position) if hit else 0.0


func range_it() -> void:
	var far := distance()
	if not gun.scope or far < 10.0: return
	var want: Vector2i = Scope.clicks_for(flight, gun.sheet, far, flight.wind.x, gun.scope.click)
	gun.scope.dial(want.x - roundi(gun.scope.up / gun.scope.click), want.y - roundi(gun.scope.right / gun.scope.click))


# --- every frame

func frame() -> void:
	if ended: return
	var dt := minf(root.get_process_delta_time(), 0.1) * (0.2 if slow else 1.0)
	clock += dt
	while waits.size() and clock >= waits[0][0]: waits.pop_front()[1].call()
	if ended: return
	var walk := Vector2.ZERO
	var run := false
	if not filming:
		walk = Vector2(float(Input.is_key_pressed(KEY_D)) - float(Input.is_key_pressed(KEY_A)), float(Input.is_key_pressed(KEY_W)) - float(Input.is_key_pressed(KEY_S)))
		var shift := Input.is_key_pressed(KEY_SHIFT)
		run = shift and not gun.aim.aiming and stance == 0
		gun.aim.steady = shift and gun.aim.aiming
	var speed: float = [4.5 if run else 1.5, 1.0, 0.4][stance] * walk.limit_length().length()
	var step := Basis(Vector3.UP, yaw) * Vector3(walk.x, 0, -walk.y).limit_length() * speed * dt
	eye.x = clampf(eye.x + step.x, -28.0, 28.0)
	eye.z = clampf(eye.z + step.z, -9.0, 3.0)
	eye.y = lerpf(eye.y, TALL[stance], 1.0 - exp(-dt * 9.0))
	yaw -= turned.x
	pitch = clampf(pitch + turned.y, -1.4, 1.4)
	var a := gun.action
	if by_hand >= 0.0:
		by_hand -= dt
		if by_hand < 0.0 and a.work():
			report.near("bolt_open")
			gun.aim.nudge(Vector2(0.35, -0.25)) # the hand on the bolt moves the gun
	a.tick(dt)
	gun.aim.speed = speed
	gun.aim.stance = stance
	gun.aim.tick(dt, turned)
	turned = Vector2.ZERO
	var by: Vector2 = gun.aim.moved()
	yaw -= by.x
	pitch += by.y
	gun.moves.follow(a, held)
	var h := head()
	gun.model.global_transform = h * gun.aim.gun()
	var share := 0.0
	if gun.scope:
		gun.scope.look(camera, gun.aim, WIDE, dt)
		share = gun.scope.shown
	else: camera.fov = gun.aim.field(WIDE, 50.0)
	gun.model.visible = share < 0.5
	camera.global_transform = h * gun.aim.through(share)
	var space := root.world_3d.direct_space_state
	flight.tick(dt, space)
	for g: Gun in kept.values(): g.brass.tick(dt, space)
	wake.tick(dt, camera, flight.wind)
	report.listen(camera.global_transform)
	report.tick(dt)
	impact.tick(dt)
	swing(dt)
	if not filming: tell()


func tell() -> void:
	var a := gun.action
	var modes: Array = gun.sheet.feed.get("modes", [1])
	var text := "%s   %d + %d   %s   %s" % [gun.id, a.count(), gun.spare, {0: "automatic", 1: "single"}.get(int(modes[a.mode]), "burst"), ["standing", "kneeling", "lying"][stance]]
	text += "\n%.0f m under the cross   wind %.0f m/s   kick %.1f   breath %d%%" % [distance(), flight.wind.x, gun.aim.feel, gun.aim.air * 100.0]
	if gun.scope: text += "\n%.0fx   up %.1f   right %.1f mil" % [gun.scope.power, gun.scope.up, gun.scope.right]
	words.text = text + "\n" + last
	words.position.y = 150.0 if help.visible else 12.0


# --- by itself

func aim_at(p: Dictionary) -> void:
	var to: Vector3 = p.body.global_position - eye
	yaw = atan2(-to.x, -to.z)
	pitch = asin(to.normalized().y)


func plan() -> void:
	stance = 2
	eye.y = TALL[2]
	var scoped := gun.scope != null
	var goals := [6, 4] if scoped else ([1, 0] if gun.sheet.feed.rounds > 1 and not gun.sheet.load.has("pellets") else [0, 0])
	var t := 0.5
	for i in goals.size():
		var p: Dictionary = plates[goals[i]]
		waits.append([t, func():
			aim_at(p)
			gun.aim.aiming = true])
		if scoped: waits.append([t + 0.8, func():
			range_it()
			gun.scope.zoom(3)])
		waits.append([t + 0.9, func(): gun.aim.steady = true])
		waits.append([t + 2.3, func(): fire(true)])
		waits.append([t + 3.6, func(): fire(false)])
		waits.append([t + 5.0, func(): gun.aim.steady = false])
		t += 5.4
	waits.append([t + 0.6, func(): end()])


# Lets go of what holds each other, so that nothing is reported as left behind.
func leave() -> void:
	if ended and not gun: return
	ended = true
	waits.clear()
	for g: Gun in kept.values():
		for s in [g.action.fired, g.action.ejected, g.action.spare, g.action.fed, g.action.loaded, g.aim.held, g.aim.let_go, g.brass.landed]:
			for c in s.get_connections(): s.disconnect(c.callable)
	flight.struck.disconnect(on_struck)
	for child in root.get_children(): child.queue_free()
	kept.clear()
	gun = null
	quit()


func end() -> void:
	ended = true
	print(count, " ", last)
	var near: float = gun.sheet.load.get("reach", INF) # some only reach a few metres
	if filming and (count.steel < (2 if gun.sheet.feed.rounds > 1 and not gun.sheet.load.has("pellets") else 1) if near > 60.0 else count.struck < 1):
		push_error("The steel was missed.")
		quit(1)
		return
	print("ANKA RANGE OK")
	leave()
