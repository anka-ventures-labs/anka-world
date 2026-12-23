extends PanelContainer
## A small panel for the time of day and the rain.
##
##   dial.setup(clock)                          # lighting/clock.gd
##   dial.rain_changed.connect(func(amount): rain = amount)
##   dial.show_now(rain)                        # every frame while it is open. Costs nothing while it is hidden

signal rain_changed(amount: float)

## What it says, in the player's language.
var words := {"time": "Time", "clear": "Clear", "rain": "Rain", "hold": "Hold time"}
var clock
var _time := HSlider.new()
var _rain := HSlider.new()
var _hold := CheckButton.new()
var _said := Label.new()


func setup(for_clock) -> void:
	clock = for_clock
	var look := StyleBoxFlat.new()
	look.bg_color = Color(0.03, 0.06, 0.075, 0.9)
	look.set_corner_radius_all(12)
	look.content_margin_left = 18
	look.content_margin_right = 18
	look.content_margin_top = 12
	look.content_margin_bottom = 10
	add_theme_stylebox_override("panel", look)
	custom_minimum_size.x = 340
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", 7)
	add_child(stack)
	stack.add_child(_said)
	for slider: HSlider in [_time, _rain]:
		slider.max_value = 1439 if slider == _time else 100
		# Keys belong to the game.
		slider.focus_mode = Control.FOCUS_NONE
		slider.custom_minimum_size.y = 22
		stack.add_child(slider)
		if slider == _rain: continue
		var ends := HBoxContainer.new()
		for key in ["clear", "rain"]:
			var end := Label.new()
			end.text = words[key]
			end.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			if key == "rain": end.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			ends.add_child(end)
		stack.add_child(ends)
	_hold.text = words.hold
	_hold.focus_mode = Control.FOCUS_NONE
	stack.add_child(_hold)
	# Whoever sets the time wants to look at it.
	_time.value_changed.connect(func(v): clock.hour = v / 60.0; clock.held = true; show_now(_rain.value / 100.0))
	_rain.value_changed.connect(func(v): rain_changed.emit(v / 100.0))
	_hold.toggled.connect(func(on): clock.held = on)


func show_now(rain: float) -> void:
	if not visible or not clock: return
	_time.set_value_no_signal(roundi(clock.hour * 60.0) % 1440)
	_rain.set_value_no_signal(rain * 100.0)
	_hold.set_pressed_no_signal(clock.held)
	var text := "%s   %s" % [words.time, clock.words()]
	if _said.text != text: _said.text = text
