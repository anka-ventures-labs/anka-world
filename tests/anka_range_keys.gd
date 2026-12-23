extends "res://tools/weapons/range.gd"
# Plays on the range through the keys and the mouse, and does what a player does wrong: clicks too early, lets go too late, switches while
# firing. Needs built models, so tests/weapon_ranges.py runs it and tests/run.sh does not.
#   godot --headless --path . --audio-driver Dummy --fixed-fps 60 --script tests/anka_range_keys.gd -- MODELS bolt_300wm
var bad := false


func check(ok: bool, label: String) -> void:
	if ok: return
	bad = true
	push_error(label)


func key(code: Key, down := true) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = down
	on_input(event)


func mouse(button: MouseButton, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = down
	on_input(event)


func wait(seconds: float) -> void:
	for i in roundi(seconds * 60.0): await process_frame


func start() -> void:
	await super()
	caught = true
	await play()
	if not bad: print("ANKA RANGE OK")
	leave()
	quit(int(bad))


func play() -> void:
	var bolt := gun
	check(bolt.id == "bolt_300wm" and guns.has("ak"), "needs bolt_300wm and ak")
	stance = 2
	await wait(0.5)
	# One shot, a second click while the bolt moves, let go late: nothing live flies out.
	mouse(MOUSE_BUTTON_LEFT, true)
	await wait(0.5)
	check(bolt.action.chamber == Action.Chamber.CASE, "the case stays in while the button is down")
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(0.5)
	mouse(MOUSE_BUTTON_LEFT, true)
	await wait(1.5)
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(2.0)
	check(count.fired == 1 and bolt.action.count() == 4, "one shot, one round less: %d, %d" % [count.fired, bolt.action.count()])
	# Fire held while switching: neither gun goes on by itself, and the other loses nothing.
	take("ak")
	gun.action.mode = gun.sheet.feed.modes.find(0.0)
	mouse(MOUSE_BUTTON_LEFT, true)
	await wait(0.3)
	var ak := gun
	take("bolt_300wm")
	var shots: int = count.fired
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(1.0)
	check(count.fired == shots and bolt.action.count() == 4, "a gun just taken loses no round: %d" % bolt.action.count())
	take("ak")
	await wait(1.0)
	check(count.fired == shots and ak.action.owed == 0, "a gun put away while firing does not go on: %d shots" % (count.fired - shots))
	# Aimed while switching: it is not at the eye when it comes back.
	mouse(MOUSE_BUTTON_RIGHT, true)
	await wait(0.6)
	take("bolt_300wm")
	mouse(MOUSE_BUTTON_RIGHT, false)
	take("ak")
	await wait(0.6)
	check(not ak.aim.aiming and ak.aim.ready == 0.0, "comes back at the hip")
	# Every key, each in the middle of a reload too.
	for code in [KEY_R, KEY_R, KEY_B, KEY_C, KEY_V, KEY_BRACKETLEFT, KEY_BRACKETRIGHT, KEY_T, KEY_M, KEY_M, KEY_H, KEY_UP, KEY_E, KEY_R, KEY_Q]:
		key(code)
		await wait(0.1)
	# What V measures is what lies under the cross, also while it wanders.
	take("bolt_300wm")
	stance = 0
	aim_at(plates[8])
	mouse(MOUSE_BUTTON_RIGHT, true)
	await wait(1.0)
	var off := 0
	for i in 60:
		await process_frame
		var way := -camera.global_basis.z
		var ray := PhysicsRayQueryParameters3D.create(camera.global_position, camera.global_position + way * 1500.0)
		var hit := root.world_3d.direct_space_state.intersect_ray(ray)
		if hit and absf(camera.global_position.distance_to(hit.position) - distance()) > 1.0: off += 1
	check(off == 0, "%d of 60 looks measure another place than the cross" % off)
	# Empty: it clicks, and reloads when told.
	mouse(MOUSE_BUTTON_RIGHT, false)
	for i in 7:
		mouse(MOUSE_BUTTON_LEFT, true)
		await wait(0.1)
		mouse(MOUSE_BUTTON_LEFT, false)
		await wait(1.6)
	check(gun.action.count() == 0, "shot empty: %d" % gun.action.count())
	key(KEY_R)
	await wait(4.5)
	check(gun.action.count() == 5 and gun.action.chamber == Action.Chamber.LIVE, "and loaded: %d" % gun.action.count())
	leave()
	mouse(MOUSE_BUTTON_LEFT, true) # a click in the frame that ends it
