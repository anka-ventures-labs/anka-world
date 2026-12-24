extends "res://tools/weapons/range.gd"
# Plays on the range through the keys and the mouse, and does what a player does wrong: clicks too early, lets go too late, switches while
# firing. Needs built models, so tests/weapon_ranges.py runs it and tests/run.sh does not.
#   godot --headless --path . --audio-driver Dummy --fixed-fps 60 --script tests/anka_range_keys.gd -- MODELS bolt_300wm --quick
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
	aim_at(ground.plates[8].body.global_position)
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
	# Grenades: two in the air, one kept in the hand while switching, and none out of an empty one.
	stance = 0
	pitch = 0.1
	take("grenade_frag")
	var thrown_before: int = count.fired
	for i in 2:
		mouse(MOUSE_BUTTON_LEFT, true)
		await wait(0.5)
		mouse(MOUSE_BUTTON_LEFT, false)
		await wait(0.9)
	mouse(MOUSE_BUTTON_LEFT, true)
	await wait(0.3)
	key(KEY_3)
	mouse(MOUSE_BUTTON_LEFT, false)
	check(count.fired == thrown_before + 2 and gun.kind == "blade", "one put away in the hand is not thrown: %d" % (count.fired - thrown_before))
	await wait(6.0)
	check(count.bangs == 2 and flying.is_empty() and thrown.items.is_empty(), "both went off and are gone: %d, %d" % [count.bangs, flying.size()])
	take("grenade_frag")
	gun.spare = 0
	mouse(MOUSE_BUTTON_LEFT, true)
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(0.2)
	check(count.fired == thrown_before + 2, "none left, none thrown")
	# Charges that stick stay until they are set off, also after a switch.
	take("charge")
	eye = Vector3(ground.posts[0].position.x, TALL[0], 1.0)
	aim_at(ground.posts[0].position)
	mouse(MOUSE_BUTTON_LEFT, true)
	await wait(0.4)
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(1.5)
	take("ak")
	await wait(0.5)
	check(flying.size() == 1 and count.bangs == 2, "it sticks and waits: %d" % flying.size())
	take("charge")
	mouse(MOUSE_BUTTON_RIGHT, true)
	mouse(MOUSE_BUTTON_RIGHT, false)
	await wait(0.2)
	check(count.bangs == 3 and flying.is_empty(), "and goes off when told")
	# A hand weapon: a row, a guard held while switching, a post that cannot be walked into.
	take("dao")
	eye = ground.posts[0].position + Vector3(0, 0.67, 0.9)
	yaw = 0.0
	pitch = 0.0
	var cuts: int = count.struck
	for i in 12:
		mouse(MOUSE_BUTTON_LEFT, true)
		mouse(MOUSE_BUTTON_LEFT, false)
		await wait(0.25)
	await wait(1.0)
	check(count.struck >= cuts + 3, "a row of blows: %d" % (count.struck - cuts))
	mouse(MOUSE_BUTTON_RIGHT, true)
	await wait(0.4)
	var dao := gun
	take("bat")
	mouse(MOUSE_BUTTON_RIGHT, false)
	take("dao")
	await wait(0.6)
	check(gun == dao and not dao.blade.guarding and dao.blade.doing == "", "the guard is not kept up by nobody: %s" % dao.blade.doing)
	eye = ground.posts[1].position + Vector3(0.01, 0.6, 0.02)
	await wait(0.1)
	check(Vector2(eye.x - ground.posts[1].position.x, eye.z - ground.posts[1].position.z).length() > 0.45, "nobody stands in a post")
	# A folding knife comes out open, folds and comes out again.
	take("switchblade")
	check(gun.moves.open == 1.0, "drawn folded")
	await wait(0.4)
	check(gun.moves.open == 0.0, "and open at once: %.2f" % gun.moves.open)
	key(KEY_X)
	await wait(0.8)
	check(gun.moves.open == 1.0, "folded away: %.2f" % gun.moves.open)
	mouse(MOUSE_BUTTON_LEFT, true)
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(0.4)
	check(gun.moves.open == 0.0, "whoever strikes with it opens it first: %.2f" % gun.moves.open)
	# A folded knife does not cut: a heavy blow opens it, and it is not folded in the middle of one.
	eye = ground.posts[0].position + Vector3(0, 0.67, 0.75)
	yaw = 0.0
	pitch = 0.0
	key(KEY_X)
	await wait(0.8)
	key(KEY_F)
	await wait(0.12)
	check(gun.moves.open < 0.1, "a heavy blow opens it too: %.2f" % gun.moves.open)
	key(KEY_X)
	await wait(0.3)
	check(gun.moves.open < 0.1, "nobody folds it while it strikes")
	await wait(1.5)
	# A blow that was put away does not go on when the weapon is drawn again.
	take("bat")
	await wait(0.3)
	key(KEY_F)
	await wait(0.1)
	take("ak")
	await wait(0.2)
	var before: int = count.struck
	take("bat")
	await wait(1.5)
	check(count.struck == before and gun.blade.doing == "", "drawn again it rests: %d" % (count.struck - before))
	# Getting everything ready beforehand, also for other sleeves, with keys pressed meanwhile.
	var everything := guns
	guns = ["bat", "pistol9", "dao"]
	all_ready = true
	key(KEY_G)
	key(KEY_E)
	mouse(MOUSE_BUTTON_LEFT, true)
	check(busy and gun.id == "bat" and gun.blade.doing == "", "nothing is played meanwhile")
	await wait(3.0)
	check(not busy and guns.all(func(id): return kept[id].gripped == arms), "all of them are ready")
	mouse(MOUSE_BUTTON_LEFT, false)
	# Sleeves changed while firing and aiming, let go while everything is made ready again.
	guns = ["ak", "bat"]
	take("ak")
	gun.action.mode = gun.sheet.feed.modes.find(0.0)
	await wait(0.2)
	mouse(MOUSE_BUTTON_RIGHT, true)
	mouse(MOUSE_BUTTON_LEFT, true)
	await wait(0.2)
	var out: int = count.fired
	key(KEY_G)
	mouse(MOUSE_BUTTON_LEFT, false)
	mouse(MOUSE_BUTTON_RIGHT, false)
	await wait(3.0)
	check(not busy and count.fired == out and not gun.aim.aiming, "nobody fires or aims after the sleeves: %d shots" % (count.fired - out))
	all_ready = false
	guns = everything
	take("grenade_frag")
	await wait(0.9)
	var gone: int = count.fired
	mouse(MOUSE_BUTTON_LEFT, true)
	await wait(0.2)
	key(KEY_G)
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(0.3)
	check(count.fired == gone, "nor throws")
	# A reload brings the gun down from the eye, so that one sees it, and up again after it.
	take("bolt_300wm")
	gun.spare = 50
	mouse(MOUSE_BUTTON_LEFT, true)
	mouse(MOUSE_BUTTON_LEFT, false)
	await wait(2.0)
	mouse(MOUSE_BUTTON_RIGHT, true)
	await wait(1.2)
	check(gun.scope.shown == 1.0, "through the scope")
	key(KEY_R)
	await wait(1.2)
	check(gun.action.doing == "reload" and not gun.scope.visible and hands.visible and gun.model.visible, "a reload is seen")
	await wait(3.5)
	check(gun.action.doing == "" and gun.scope.shown == 1.0, "and back at the eye")
	mouse(MOUSE_BUTTON_RIGHT, false)
	# The belt is there, and goes with its gun.
	take("lmg")
	await wait(0.2)
	check(gun.belt != null and gun.belt.places.size() > 3 and gun.belt.is_visible_in_tree(), "a belt")
	# Through everything there is, with every key on each.
	for id in guns:
		take(id)
		for code in [KEY_R, KEY_B, KEY_F, KEY_X, KEY_V, KEY_BRACKETRIGHT, KEY_UP, KEY_G, KEY_1, KEY_2, KEY_3]:
			if code < KEY_1 or code > KEY_3: key(code)
		mouse(MOUSE_BUTTON_LEFT, true)
		await process_frame
		mouse(MOUSE_BUTTON_LEFT, false)
	await wait(1.0)
	leave()
	mouse(MOUSE_BUTTON_LEFT, true) # a click in the frame that ends it
