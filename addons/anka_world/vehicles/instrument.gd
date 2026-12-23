extends SubViewport
## The screen in the middle of a dashboard: speed, gear, charge, the streets around and where to, and what is behind while reversing.
##
##   var screen := Instrument.new()
##   add_child(screen)
##   screen.setup(car, net)                 # a Motorcar whose sheet has cabin.display, and streets/network.gd or null
##   screen.show_state(dt, {"speed": 11.2, "gear": "D", "turn": -1, "at": car.global_transform, "to": point, "name": "Harbour", "hour": 9.5, "charge": 0.8, "itself": false})
##
## Drawn again only when something on it has changed, twelve times a second at the most. The rear picture is taken from `lens`, in car
## metres, and has no lines for the way: those belong to one car's own camera.

const Cabin := preload("cabin.gd")
const Surroundings := preload("surroundings.gd")
const BLUE := Color("2d82f2")
const EVERY := 0.08

var night := false
var lens := Vector3(0, 0.95, 2.3)
var page := Control.new()
var _net
var _now := {}
var _last := []
var _wait := 0.0
var _rear: SubViewport
var _camera: Camera3D
var _grid := {}
var _car


func setup(car, net = null) -> bool:
	if not car.sheet.get("cabin", {}).has("display"): return false
	_car = car
	_net = net
	var display: Dictionary = car.sheet.cabin.display
	size = Vector2i(800, roundi(800.0 * display.size[1] / display.size[0]))
	disable_3d = true
	render_target_update_mode = UPDATE_ONCE
	page.size = size
	page.draw.connect(_draw_page)
	add_child(page)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.albedo_texture = get_texture()
	var pane := MeshInstance3D.new()
	pane.mesh = Cabin.screen_mesh(display)
	pane.material_override = look
	pane.layers = Surroundings.INSIDE
	pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	car.shell.add_child(pane)
	if net:
		# Lanes by where they are, so that the map looks at a few.
		for id in net.lanes.size():
			if net.is_turn(id): continue
			for p in net.at[id]:
				var cell := Vector2i(floori(p.x / 100.0), floori(p.z / 100.0))
				if not _grid.has(cell): _grid[cell] = {}
				_grid[cell][id] = true
	return true


## How light its page is, 1 for white, for Motorcar.daylight().
func lightness() -> float: return 0.16 if night else 0.85


func show_state(dt: float, now: Dictionary) -> void:
	_now = now
	_wait -= dt
	if _wait > 0.0: return
	var at: Vector3 = now.at.origin
	var back: bool = now.gear == "R"
	var key := [roundi(absf(now.speed) * 3.6), now.gear, now.get("turn", 0), roundi(at.x / 1.5), roundi(at.z / 1.5), roundi(now.at.basis.get_euler().y * 30.0), now.get("name", ""), int(now.hour * 60.0), night, now.get("itself", false)]
	if key == _last and not back: return
	_last = key
	_wait = EVERY
	if back: _look_back(now.at)
	elif _rear: _rear.render_target_update_mode = SubViewport.UPDATE_DISABLED
	page.queue_redraw()
	render_target_update_mode = UPDATE_ONCE


func _look_back(at: Transform3D) -> void:
	if not _rear:
		_rear = SubViewport.new()
		_rear.size = Vector2i(520, 400)
		_rear.world_3d = _car.get_world_3d()
		_car.add_child(_rear)
		_camera = Camera3D.new()
		_camera.fov = 82.0
		_camera.near = 0.1
		_camera.far = 400.0
		_camera.cull_mask = 0xFFFFF & ~(Surroundings.INSIDE | Surroundings.LAYER)
		_rear.add_child(_camera)
	_camera.global_transform = at * Transform3D(Basis.from_euler(Vector3(-0.42, PI, 0)), lens)
	_rear.render_target_update_mode = SubViewport.UPDATE_ONCE


func _say(words: String, x: float, y: float, high: int, ink: Color) -> void:
	page.draw_string(ThemeDB.fallback_font, Vector2(x, y), words, HORIZONTAL_ALIGNMENT_LEFT, -1, high, ink)


func _draw_page() -> void:
	if _now.is_empty(): return
	var ink := Color("eef3f6") if night else Color("18242f")
	var soft := Color("a0afbd") if night else Color("596876")
	var paper := Color("202930") if night else Color("f4f7f8")
	var wide := float(size.x)
	var high := float(size.y)
	page.draw_rect(Rect2(0, 0, wide, high), paper)
	_say(str(roundi(absf(_now.speed) * 3.6)), 30, 128, 92, ink)
	_say("km/h", 36, 162, 22, soft)
	for i in 4: _say("PRND"[i], 30 + i * 34, 216, 28, BLUE if "PRND"[i] == _now.gear else soft)
	for side in [-1, 1]:
		if _now.get("turn", 0) != 2 and _now.get("turn", 0) != side: continue
		var tip := Vector2(104 + side * 78, 262)
		page.draw_colored_polygon(PackedVector2Array([tip, tip + Vector2(-side * 26, -18), tip + Vector2(-side * 26, 18)]), Color("25c26b"))
	if _now.has("charge"): _say("%d %%" % roundi(_now.charge * 100.0), 30, high - 26, 24, ink)
	var minutes := int(_now.hour * 60.0)
	_say("%02d:%02d" % [minutes / 60, minutes % 60], 128, high - 26, 24, ink)
	var frame := Rect2(232, 0, wide - 232, high)
	if _now.gear == "R" and _rear:
		page.draw_texture_rect(_rear.get_texture(), Rect2(frame.end.x, 0, -frame.size.x, high), false)
		return
	page.draw_rect(frame, Color("2b3638") if night else Color("dfe6dc"))
	if _net: _streets(frame)
	if _now.get("name", ""):
		page.draw_rect(Rect2(frame.position.x + 14, 14, 330, 44), paper)
		_say(_now.name, frame.position.x + 28, 44, 23, ink)
	if _now.get("itself", false): _say("AUTO", 128, 162, 22, BLUE)


# The way ahead is up. Two pixels to a metre.
func _streets(frame: Rect2) -> void:
	var at: Vector3 = _now.at.origin
	var turn: float = _now.at.basis.get_euler().y
	var middle := frame.position + frame.size * Vector2(0.5, 0.68)
	var put := func(p: Vector3) -> Vector2:
		var q := (p - at).rotated(Vector3.UP, -turn)
		return middle + Vector2(q.x, q.z) * 1.6
	var cell := Vector2i(floori(at.x / 100.0), floori(at.z / 100.0))
	var seen := {}
	for i in range(-2, 3):
		for j in range(-2, 3):
			for id in _grid.get(cell + Vector2i(i, j), {}): seen[id] = true
	for id in seen:
		var line := PackedVector2Array()
		for p in _net.at[id]: line.append(put.call(p))
		# Nothing outside its own frame.
		for k in line.size() - 1:
			var a := line[k]
			var b := line[k + 1]
			var cut := Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([a, b]), PackedVector2Array([frame.position, Vector2(frame.end.x, frame.position.y), frame.end, Vector2(frame.position.x, frame.end.y)]))
			for part in cut: page.draw_polyline(part, Color("55636a") if night else Color.WHITE, 7.0, true)
	if _now.has("to"):
		var to: Vector2 = put.call(_now.to)
		var inside := to.clamp(frame.position + Vector2(20, 70), frame.end - Vector2(20, 20))
		page.draw_circle(inside, 10.0, Color("d8433a"))
	page.draw_colored_polygon(PackedVector2Array([middle + Vector2(0, -17), middle + Vector2(12, 13), middle + Vector2(0, 6), middle + Vector2(-12, 13)]), BLUE)
