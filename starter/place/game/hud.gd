extends CanvasLayer
# What is written over the picture. Every key stands in `keys` once: what it does, its hint and its line in the guide come from there.

const Keys := preload("res://addons/anka_world/interface/keys.gd")
const Legend := preload("res://addons/anka_world/interface/legend.gd")
const Photo := preload("res://addons/anka_world/interface/photo.gd")
const Dial := preload("res://addons/anka_world/interface/dial.gd")
const Curtain := preload("res://addons/anka_world/interface/curtain.gd")
const Fleet := preload("res://addons/anka_world/streets/fleet.gd")

var keys := Keys.new([
	{"id": "move", "keys": [KEY_W, KEY_A, KEY_S, KEY_D], "says": "Move", "group": "Move", "hint": true},
	{"id": "run", "keys": [KEY_SHIFT], "says": "Run", "in": ["foot"], "group": "Move"},
	{"id": "brake", "keys": [KEY_SPACE], "says": "Handbrake", "in": ["car"], "group": "Move"},
	{"id": "enter", "keys": [KEY_F], "says": "Get in", "in": ["foot"], "group": "Car"},
	{"id": "leave", "keys": [KEY_F], "says": "Get out", "in": ["car"], "group": "Car", "hint": true},
	{"id": "self", "keys": [KEY_G], "says": "Self-drive", "in": ["car"], "group": "Car", "hint": true},
	{"id": "view", "keys": [KEY_V], "says": "View", "in": ["car"], "group": "Car", "hint": true},
	{"id": "rescue", "keys": [KEY_R], "says": "Back on the road", "in": ["car"], "group": "Car"},
	{"id": "time", "keys": [KEY_T], "says": "Next light", "group": "World"},
	{"id": "dial", "keys": [KEY_Y], "says": "Time and rain", "group": "World"},
	{"id": "radio", "keys": [KEY_M], "says": "Radio", "group": "World"},
	{"id": "photo", "keys": [KEY_P], "says": "Take a photo", "group": "Picture"},
	{"id": "hide", "keys": [KEY_U], "says": "Hide the words", "group": "Picture"},
	{"id": "guide", "keys": [KEY_H], "says": "All keys", "group": "Picture", "hint": true}])
var hint := Legend.new()
var guide := Legend.new()
var dial := Dial.new()
var photo := Photo.new()
var curtain := Curtain.new()
var notice := Label.new()
var credit := Label.new()
var game
var _left := 0.0


func setup(for_game) -> void:
	game = for_game
	add_child(curtain)
	add_child(photo)
	photo.saved.connect(func(_path): say("Saved in Pictures"))
	photo.failed.connect(func(_path): say("The photo could not be saved"))
	guide.columns = PackedFloat32Array([210, 210, 210, 210])
	guide.show_rows(keys.guide())
	guide.visible = false
	for node in [hint, guide, dial, notice, credit]: add_child(node)
	dial.setup(game.clock)
	dial.rain_changed.connect(func(amount): game.rain = amount)
	dial.visible = false
	for said in [notice, credit]:
		said.add_theme_font_size_override("font_size", 15 if said == notice else 12)
		said.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.6))
		said.add_theme_constant_override("outline_size", 4)
	# The map's licence asks for this wherever the town is shown.
	credit.text = thanks()
	if game.ride: game.ride.stuck.connect(func(): curtain.across(game.ride.rescue))


# The map's makers always. Beside the guide those of the cars, and whoever else asks for it: `credits` in data/place.json.
func thanks() -> String:
	var out := [game.town.credit() if game.town else ""]
	if guide.visible:
		out = game.place.get("credits", []) + out
		if game.life: out.push_front(game.life.credits())
		var cars := []
		if game.ride: cars += game.ride.fleet.folders()
		if game.parked: cars += game.parked.folders()
		out.push_front(Fleet.thanks(cars))
	return "\n".join(out.filter(func(line): return line != ""))


func say(words: String) -> void:
	notice.text = words
	_left = 3.0


func _unhandled_key_input(event: InputEvent) -> void:
	var id: String = keys.pressed(event, game.state())
	match id:
		"": return
		"photo": photo.take([self])
		"hide": hint.visible = not hint.visible
		"guide":
			guide.visible = not guide.visible
			credit.text = thanks()
		"dial":
			dial.visible = not dial.visible
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if dial.visible else Input.MOUSE_MODE_CAPTURED
		"radio":
			game.ears.radio.next()
			say(game.ears.radio.line() if game.ears.radio.pieces else "No music yet. See ears.gd")
		_: game.act(id)


func show_now(dt: float) -> void:
	_left = maxf(0.0, _left - dt)
	notice.visible = _left > 0.0
	var near: bool = game.ride and game.ride.near(game.walker.body)
	hint.show_rows(keys.hint(game.state(), [keys.cap("enter"), "Get in"] if near else []))
	dial.show_now(game.rain)
	var room := get_viewport().get_visible_rect().size
	hint.position = Vector2((room.x - hint.size.x) * 0.5, room.y - hint.size.y - 18)
	guide.position = (room - guide.size) * 0.5
	dial.position = Vector2(room.x - dial.size.x - 18, 18)
	notice.position = Vector2((room.x - notice.size.x) * 0.5, room.y * 0.16)
	# In the corner, or over the hint where the lines are long. Longer ones than the window is wide are broken.
	var wide := credit.get_theme_font("font").get_multiline_string_size(credit.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x + 6.0
	credit.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if wide > room.x - 20 else TextServer.AUTOWRAP_OFF
	credit.size = Vector2(minf(wide, room.x - 20), 0)
	var foot := room.y - 6
	if hint.visible and room.x - 10 - credit.size.x < hint.position.x + hint.size.x: foot = hint.position.y - 6
	credit.position = Vector2(room.x - 10 - credit.size.x, foot - credit.size.y)
