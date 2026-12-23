extends Node3D
# The smallest place that runs: light from its latitude, a ground, walls and somebody to walk.
# With a town from atum/tools/streets in data/town it stands in the real streets instead.
#   -- --capture FOLDER   draws data/views.json into FOLDER and leaves

const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Ground := preload("res://addons/anka_world/walking/ground.gd")
const Walker := preload("res://addons/anka_world/walking/walker.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Panel_ := preload("res://addons/anka_world/display/panel.gd")
const Frame := preload("res://addons/anka_world/lab/frame.gd")
const Capture := preload("res://addons/anka_world/lab/capture.gd")
const WALK := 1.35      # metres a second, a usual walking speed
const TOWN := "res://data/town"

var place: Dictionary
var hour := 12.0
var yaw := 0.0
var pitch := 0.0
var rig := Rig.new()
var walker := Walker.new()
var camera := Camera3D.new()
var town: Town


func _ready() -> void:
	place = JSON.parse_string(FileAccess.get_file_as_string("res://data/place.json"))
	hour = place.hour
	add_child(rig)
	rig.setup({"atmosphere": {"aerosol_depth": place.aerosol_depth.value}})
	rig.sun.shadow_enabled = true
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	add_child(world)
	build()
	camera.fov = 62.0
	camera.far = 4000.0
	add_child(camera)
	light()
	var args := OS.get_cmdline_user_args()
	if args.has("--capture"):
		capture.call_deferred(args[args.find("--capture") + 1])
		return
	Panel_.fit(get_window(), Vector2i(1280, 720))
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func build() -> void:
	# One definition draws a thing and stops the walker.
	var ground := Ground.new()
	if FileAccess.file_exists(TOWN + "/town.json"):
		town = Town.new()
		add_child(town)
		town.open(TOWN)
		ground = town.footing
		# Real streets need no stand-ins.
		place.floors = place.floors.filter(func(f): return f.from != "stand-in")
		for name in place.blocks.keys():
			if place.blocks[name].from == "stand-in": place.blocks.erase(name)
		name_the_map()
	ground.floors = place.floors
	for f in place.floors:
		box(Vector3((f.min_x + f.max_x) * 0.5, f.y - 0.1, (f.min_z + f.max_z) * 0.5),
			Vector3(f.max_x - f.min_x, 0.2, f.max_z - f.min_z), Color(0.32, 0.31, 0.29))
	for name in place.blocks:
		var b: Dictionary = place.blocks[name]
		ground.blocks[name] = {"at": vector(b.at), "size": vector(b.size)}
		box(vector(b.at), vector(b.size), Color(0.62, 0.55, 0.42))
	walker.setup(ground)
	var start := vector(place.start.at)
	if town and is_nan(ground.floor_height_at(start)):
		var net := town.network()
		var near := net.nearest(start, Vector3.ZERO, INF)
		start = net.point(near.lane, near.s)
	walker.place(start)
	yaw = place.start.yaw
	if town: town.fill(start)


# Its licence asks for this wherever the town is shown.
func name_the_map() -> void:
	var said := Label.new()
	said.text = town.credit()
	said.add_theme_font_size_override("font_size", 12)
	said.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 8)
	var layer := CanvasLayer.new()
	layer.add_child(said)
	add_child(layer)


static func vector(v: Array) -> Vector3:
	return Vector3(v[0], v[1], v[2])


func box(at: Vector3, size: Vector3, colour: Color) -> void:
	var node := MeshInstance3D.new()
	node.mesh = BoxMesh.new()
	node.mesh.size = size
	node.position = at
	node.material_override = StandardMaterial3D.new()
	node.material_override.albedo_color = colour
	add_child(node)


func light() -> void:
	rig.sun_direction = Rig.Atmosphere.sun_direction(place.latitude.value, hour, place.declination.value)
	rig.update_light()
	rig.update_sky()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= event.relative.x * 0.0025
		pitch = clampf(pitch - event.relative.y * 0.0025, -1.4, 1.4)
	elif event is InputEventMouseButton: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event.is_action_pressed("ui_cancel"): Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _process(dt: float) -> void:
	if not RenderingServer.render_loop_enabled: return
	var wish := Vector2(int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A)),
		int(Input.is_physical_key_pressed(KEY_W)) - int(Input.is_physical_key_pressed(KEY_S)))
	walker.step(dt, wish, yaw, WALK)
	if town: town.follow(walker.body)
	camera.position = walker.eye(yaw)
	camera.rotation = Vector3(pitch, yaw, 0)


func capture(folder: String) -> void:
	if DisplayServer.get_name() == "headless" or not DirAccess.dir_exists_absolute(folder):
		push_error("Capture needs a graphics device and a folder that exists")
		get_tree().quit(1)
		return
	var target := Capture.attach(get_window())
	remove_child(camera)
	target.add_child(camera)
	camera.current = true
	var records := {}
	for view in JSON.parse_string(FileAccess.get_file_as_string("res://data/views.json")):
		hour = view.hour
		camera.look_at_from_position(vector(view.at), vector(view.look))
		if town: town.fill(camera.position)
		# The sky's light on surfaces and the shadows need a few frames after a jump in time.
		for i in 12:
			light()
			await Capture.draw(get_tree())
		var image := target.get_texture().get_image()
		image.convert(Image.FORMAT_RGB8)
		image.save_png(folder.path_join(view.id + ".png"))
		records[view.id] = {"hour": view.hour, "lab": Frame.camera_record(camera, image)}
	FileAccess.open(folder.path_join("metrics.json"), FileAccess.WRITE).store_string(JSON.stringify(records, "  "))
	print("%d views in %s" % [records.size(), folder])
	get_tree().quit()
