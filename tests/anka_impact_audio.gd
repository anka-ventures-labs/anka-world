extends SceneTree
## godot --headless --script tests/anka_impact_audio.gd
const CarSound := preload("res://addons/anka_world/audio/car_sound.gd")
const Impacts := preload("res://addons/anka_world/audio/impact_kit/impacts.gd")

class Driver:
	signal crashed(what: Dictionary)

class OldVoices:
	var count := 0
	func play(_name, _loud, _from, _bus, _vary):
		count += 1
		return null

var failed := 0


func check(ok: bool, label: String) -> void:
	if not ok:
		push_error(label)
		failed += 1


func active(kit: Impacts) -> Array:
	return kit._voices.filter(func(v): return v.playing)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var sound = CarSound.new()
	var car := Node3D.new()
	root.add_child(car)
	root.add_child(sound)
	car.global_position = Vector3(20, 33, 400)
	var legacy := OldVoices.new()
	sound._car = car
	sound._voices = legacy
	sound.knock(7.0)
	check(legacy.count == 1 and sound.get_child_count() == 0, "Impacts must be opt-in")
	if not sound.has_method("enable_impacts"):
		push_error("CarSound has no opt-in crash kit")
		quit(1)
		return
	var first := Driver.new()
	var driver := Driver.new()
	var start := Time.get_ticks_usec()
	var kit: Impacts = sound.enable_impacts(first)
	print("Impact audio setup %.2f ms" % ((Time.get_ticks_usec() - start) / 1000.0))
	check(kit._samples.size() == 9 and kit._voices.size() == 20, "Incomplete audio kit")
	for clip in kit._samples.values():
		check(clip.mix_rate == 48000 and not clip.stereo and clip.get_length() > .3, "Invalid sound layer")
	check(kit == sound.enable_impacts(driver) and kit == sound.enable_impacts(driver), "Repeated setup duplicates kit")
	sound.knock(10)
	check(legacy.count == 1, "Reused the door sound for the same blow")
	var at := Vector3(20, .5, 397)
	var hit := {"at":at, "closing":13.0, "energy":58000.0, "normal":Vector3.BACK, "way":Vector3.FORWARD}
	first.crashed.emit(hit)
	driver.crashed.emit(hit.merged({"closing":.2}, true))
	check(active(kit).is_empty(), "Old driver or parking nudge produced a major collision")
	driver.crashed.emit(hit)
	check(active(kit).size() == 3 and hit.at == at, "Expected three layers without altering the hit")
	for voice in active(kit):
		check(voice.global_position.is_equal_approx(at + Vector3.UP * 33), "Crash height lost on a hill")
		check(voice.bus == &"Outdoors", "Cabin filter bypassed")
	sound.stop()
	check(active(kit).is_empty(), "Stop did not silence the impact tails")
	var there := Vector3(9, 1, 2)
	kit.fracture(there, "brick", 14000.0, 0)
	check(active(kit).is_empty(), "No pieces, no rubble")
	kit.fracture(there, "brick", 14000.0, 10)
	kit.fracture(there, "glass", 2000.0, 5)
	kit.blast(there)
	check(active(kit).size() == 3, "A glass wall and a brick wall must both be heard")
	for i in 57: kit.sound("panel", there)
	check(active(kit).size() == kit.LIMIT and kit.get_child_count() == kit.LIMIT, "Voice pool exceeded")
	sound.free()
	car.free()
	if failed == 0: print("ANKA IMPACT AUDIO OK")
	quit(mini(failed, 1))
