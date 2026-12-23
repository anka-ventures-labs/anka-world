extends Node2D
## What the screen of the player's car shows: speed, gear, indicators, the streets around it and the way it drives itself, the time and the music, and in
## reverse what is behind.
##
##   dash.setup(ride)                                            # streets/ride.gd. It goes into ride.car.screen by itself
##   dash.show_now({"hour": clock.hour, "music": radio.line()})  # every frame. Draws only when something has changed
##   ride.show_at(dt, camera, {"page": dash.page()})             # so that the picture lights the cabin

const Surroundings := preload("../vehicles/surroundings.gd")
const LIT := Color("25c26b")
const ACCENT := Color("2d82f2")

## Metres a second in one unit of speed, and its name.
var unit := 1.0 / 3.6
var unit_name := "km/h"
var gears := ["P", "R", "N", "D"]
## Metres from the car to the top of the map.
var reach := 170.0
## In reverse the picture of a camera at its tail. It has no lines for the way: those belong to one car's own.
var rear := true
var _behind: SubViewport
var _tail: Camera3D
var _looks := 0
var _ride
var _now := {}
var _said := []
var _dark := false
# Every lane once, thinned out, with the box around it.
var _lines: Array[PackedVector2Array] = []
var _boxes: Array[Rect2] = []


func setup(ride) -> void:
	_ride = ride
	visible = ride.car.screen != null
	# A car without a screen keeps it, and nothing is drawn.
	(ride.car.screen if visible else ride).add_child(self)
	if not visible: return
	for id in ride.traffic.net.at.size():
		var line := PackedVector2Array()
		for p: Vector3 in ride.traffic.net.at[id]: line.append(Vector2(p.x, p.z))
		var box := Rect2(line[0], Vector2.ZERO)
		for p in line: box = box.expand(p)
		_lines.append(line)
		_boxes.append(box)


func gear() -> String:
	return gears["PRND".find(_ride.gear())]


## `now`: `hour`, `music`, `dark` if the rig knows better than the clock, `to` a point to mark and `name` what it is called.
func show_now(now := {}) -> void:
	if not _ride or not visible or not is_inside_tree(): return
	_now = now
	var hour: float = now.get("hour", 12.0)
	_dark = now.get("dark", hour < 6.0 or hour >= 18.5)
	var at: Vector3 = _ride.car.position
	var back: bool = rear and gear() == gears[1]
	if back: _look_back()
	elif _behind: _behind.render_target_update_mode = SubViewport.UPDATE_DISABLED
	var key := [roundi(absf(_ride.driver.speed()) / unit), gear(), _ride.blink(), _ride.car.lights.ticking, _ride.driver.driving_itself(), int(hour * 60), now.get("music", ""), _dark, now.get("name", ""),
		roundi(at.x * 0.5), roundi(at.z * 0.5), roundi(_ride.car.rotation.y * 40.0)]
	if key == _said and not back: return
	_said = key
	queue_redraw()
	_ride.car.screen.render_target_update_mode = SubViewport.UPDATE_ONCE


func _look_back() -> void:
	if not _behind:
		_behind = SubViewport.new()
		_behind.size = Vector2i(_ride.car.screen.size) - Vector2i(270, 58)
		_behind.world_3d = _ride.get_world_3d()
		_ride.car.add_child(_behind)
		_tail = Camera3D.new()
		_tail.fov = 82.0
		_tail.near = 0.1
		_tail.far = 400.0
		_tail.cull_mask = 0xFFFFF & ~(Surroundings.INSIDE | Surroundings.LAYER)
		_behind.add_child(_tail)
	var end: float = _ride.car.ends(_ride.car.sheet).y
	_tail.global_transform = _ride.car.global_transform * Transform3D(Basis.from_euler(Vector3(-0.42, PI, 0)), Vector3(0, 0.95, end + 0.02))
	_behind.render_target_update_mode = SubViewport.UPDATE_ONCE
	_looks += 1


## How light the picture is, 1 for white.
func page() -> float: return 0.16 if _dark else 0.85


func _text(words: String, x: float, y: float, size: int, colour: Color, wide := -1.0, to := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	draw_string(ThemeDB.fallback_font, Vector2(x, y), words, to, wide, size, colour)


func _draw() -> void:
	if not _ride: return
	var room := Vector2(_ride.car.screen.size)
	var foot := room.y - 58.0
	var ink := Color("eef3f6") if _dark else Color("18242f")
	var quiet := Color("a0afbd") if _dark else Color("596876")
	var frame := Rect2(270, 0, room.x - 270, foot)
	# As in a mirror, once there is a picture.
	if _looks > 1 and gear() == gears[1]:
		draw_set_transform(Vector2(frame.end.x, 0), 0.0, Vector2(-1, 1))
		draw_texture_rect(_behind.get_texture(), Rect2(Vector2.ZERO, frame.size), false)
		draw_set_transform(Vector2.ZERO)
	else: _map(frame)
	draw_rect(Rect2(0, 0, 270, room.y), Color("202930") if _dark else Color("f4f7f8"))
	for i in gears.size(): _text(gears[i], 24 + i * 28, 38, 20, ACCENT if gears[i] == gear() else quiet)
	_text("%d" % roundi(absf(_ride.driver.speed()) / unit), 0, 150, 92, ink, 270, HORIZONTAL_ALIGNMENT_CENTER)
	_text(unit_name, 0, 182, 20, quiet, 270, HORIZONTAL_ALIGNMENT_CENTER)
	for side in [-1, 1]:
		if _ride.blink() not in [2, side] or not _ride.car.lights.ticking: continue
		var tip := Vector2(135 + side * 112, 116)
		draw_colored_polygon(PackedVector2Array([tip, tip + Vector2(-side * 22, -18), tip + Vector2(-side * 22, 18)]), LIT)
	# The car between the lines of its lane, blue while it drives itself.
	var line := ACCENT if _ride.driver.driving_itself() else quiet
	for i in [-1, 1]: draw_line(Vector2(135 + i * 38, 226), Vector2(135 + i * 92, foot - 8), line, 4, true)
	draw_rect(Rect2(111, foot - 110, 48, 78), ink)
	draw_rect(Rect2(117, foot - 92, 36, 26), quiet)
	var bar := Color("131b24")
	draw_rect(Rect2(0, foot, room.x, room.y - foot), bar)
	var music: String = _now.get("music", "")
	if music: _text(music, 24, foot + 37, 22, Color("bbcbd8"), room.x - 170, HORIZONTAL_ALIGNMENT_LEFT)
	var minutes := int(_now.get("hour", 12.0) * 60)
	_text("%02d:%02d" % [minutes / 60 % 24, minutes % 60], room.x - 110, foot + 38, 24, Color.WHITE)


# The way ahead is up.
func _map(on: Rect2) -> void:
	draw_rect(on, Color("313e40") if _dark else Color("dae5d8"))
	var here := Vector2(_ride.car.position.x, _ride.car.position.z)
	var size := on.size.y * 0.68 / reach
	var middle := on.position + Vector2(on.size.x * 0.5, on.size.y * 0.72)
	var turn := Transform2D(_ride.car.rotation.y, Vector2.ONE * size, 0.0, middle) * Transform2D(0.0, -here)
	var seen := Rect2(here, Vector2.ZERO).grow(on.size.length() / size * 0.75)
	var near := []
	for i in _lines.size():
		if _boxes[i].grow(1.0).intersects(seen): near.append(turn * _lines[i])
	for look in [[13.0, Color("55656a") if _dark else Color("b9c4c0")], [9.0, Color("7d8c90") if _dark else Color.WHITE]]:
		for line in near:
			draw_polyline(line, look[1], look[0], true)
			for end in [line[0], line[-1]]: draw_circle(end, look[0] * 0.5, look[1])
	var goal: Vector3 = _ride.driver.goal if _ride.driver.driving_itself() else _now.get("to", Vector3.INF)
	if goal.is_finite():
		var there := (turn * Vector2(goal.x, goal.z)).clamp(on.position + Vector2.ONE * 16, on.end - Vector2.ONE * 16)
		draw_circle(there, 11, Color.WHITE)
		draw_circle(there, 7, Color("d8453b"))
	if _now.get("name", ""):
		var wide := ThemeDB.fallback_font.get_string_size(_now.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
		draw_rect(Rect2(on.position + Vector2(12, 12), Vector2(wide + 24, 38)), Color("202930") if _dark else Color("f4f7f8"))
		_text(_now.name, on.position.x + 24, 39, 22, Color("eef3f6") if _dark else Color("18242f"))
	draw_circle(middle, 15, Color.WHITE)
	draw_colored_polygon(PackedVector2Array([middle + Vector2(0, -10), middle + Vector2(8, 8), middle + Vector2(0, 4), middle + Vector2(-8, 8)]), ACCENT)
