extends "res://tools/weapons/range.gd"
## godot --headless --script tests/anka_eruption.gd
## Range presentation only. No model folder or firing needed.
var failures := 0

func check(ok: bool, reason: String) -> void:
	if not ok:
		push_error(reason)
		failures += 1

func start() -> void:
	for node in [camera, layer, words, help, wake, lands, trail, hands, line, white]:
		root.add_child(node)
	var at := Vector3(0,.4,-6.)
	var hot := {"fireball": {"size": 2., "time": .22}}
	var fog := {"smoke": {"volume": 20., "pour": .16, "last": 2., "rise": .6, "dense": .85}}
	var sheet := hot.merged(fog)
	show_burst(sheet, at, Vector3.UP, true)
	check(eruptions.is_empty() and bursts[0].settings.has("fireball"), "An ordinary burst changed")
	impact_fx = true
	show_burst(sheet, at, Vector3.UP, true)
	show_burst(fog, at, Vector3.UP, true)
	show_burst(hot, at, Vector3.ZERO)
	check(eruptions.size() == 1, "Only a blast with a fireball should get the extra layer")
	check(not bursts[1].settings.has("fireball") and sheet.has("fireball"), "Duplicate flame or mutated sheet")
	for i in 12: step_bursts(1./60.)
	var hides: float = bursts[1].veil(at - Vector3.RIGHT*5., at + Vector3.RIGHT*5.)
	check(hides > .05, "Smoke stopped contributing to visibility")
	for i in 360: step_bursts(1./60.)
	check(bursts.is_empty() and eruptions.is_empty(), "Spent effects left in the range")
	var fx := Eruption.new()
	root.add_child(fx)
	fx.go(at)
	fx.tick(.13)
	check(fx._batch.visible_instance_count > 0 and fx._light.visible, "No rolling flame or light")
	fx.crash(at, Vector3.FORWARD*8., .8)
	fx.tick(.12)
	check(not fx._light.visible and fx._fragments.get_surface_count() > 0, "Reusing a blast for a crash left light or no chips")
	for i in 360: fx.tick(1./60.)
	check(fx.finished and not fx.visible, "Finished crash still draws")
	if not failures: print("ANKA ERUPTION OK")
	quit(mini(failures, 1))
