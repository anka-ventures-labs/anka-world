extends SceneTree
# A finished town as the game sees it: every kind of ground has its surface, trees and lamps stand and stop whoever walks, light follows the hour, and
# an undressed town says that it is bare. Out of the two invented quarters that tests/finish.py dressed.

const Finish := preload("res://addons/anka_world/finish/finish.gd")
const Town := preload("res://addons/anka_world/streets/town.gd")
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
const Wet := preload("res://addons/anka_world/weather/wet.gd")
var ok := true


func check(good: bool, what: String) -> void:
	if good: return
	ok = false
	push_error(what)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var work := OS.get_cmdline_user_args()[0]
	for name in ["town_left", "town_high"]:
		var town := Town.new()
		root.add_child(town)
		var finish := Finish.new()
		root.add_child(finish)
		finish.cheap = name == "town_high"
		check(not finish.open(work.path_join("nowhere"), "res://assets/finish"), "A finish out of nothing")
		if not finish.open(work.path_join("finish_" + name), "res://assets/finish"):
			check(false, "No finish for " + name)
			break
		finish.dress(town)
		check(town.open(work.path_join(name)), "No town")
		finish.furnish(town.footing)
		town.fill(Vector3.ZERO)
		finish.fill(Vector3.ZERO)
		check(town.bare().is_empty(), "%s: still bare: %s" % [name, town.bare()])
		check(finish.grove.counts().plants > 20 and finish.fronts.counted.near_triangles > 0, name + ": no trees, or no fronts")
		check("stand-in" in finish.stand_ins(), "It does not say that it is made of stand-ins")
		# A trunk stops whoever walks into it. So does a lamp.
		var things: Dictionary = finish._things
		for kind in ["lamp", "tub"]:
			for row in things[kind].slice(0, 5):
				var at := Vector3(row[0], row[1], row[2])
				check(town.footing._stands(at - Vector3(1, 0, 0), at, 0.25), "%s: one walks through a %s" % [name, kind])
		# Lamps by night, rooms too, leaves lit through by day.
		var rig := Rig.new()
		root.add_child(rig)
		rig.setup({})
		finish.sky(rig)
		var glow := []
		for sun in [Vector3(0.3, 0.9, 0.1).normalized(), Vector3(0.3, -0.5, 0.1).normalized()]:
			rig.sun_direction = sun
			rig.update_light()
			finish.light(rig, 12.0 if sun.y > 0.0 else 20.0)
			glow.append([finish.lamps.night, finish.ware.get_shader_parameter("lit"), finish.grove.materials()[0].get_shader_parameter("daylight").length()])
		check(glow[0][0] == 0.0 and glow[1][0] == 1.0 and glow[1][1] > 1.0 and glow[0][2] > glow[1][2] * 5.0, "Light does not follow the hour: %s" % [glow])
		var wet := Wet.new()
		finish.weather(wet)
		wet.step(1.0, 0.8, true)
		finish.weather(wet)
		check(finish.paving.materials()[0].get_shader_parameter("wet") == 0.8 and finish.fronts._shell.get_shader_parameter("anka_front_wet") == 0.8, "Rain does not wet the street")
		check(finish.paving.materials()[0].get_shader_parameter("anka_field_far") != null, "The ground knows no sky")
		for node in [finish, town, rig]: node.free()
	# Without one the town says so.
	var plain := Town.new()
	root.add_child(plain)
	plain.materials = {"road": StandardMaterial3D.new()}
	plain.open(work.path_join("town_left"))
	plain.fill(Vector3.ZERO)
	check(plain.bare().has("road") and plain.bare().has("pavement") and plain.bare().has("wall"), "A bare town passes for finished: %s" % [plain.bare()])
	plain.free()
	await process_frame
	print("ANKA FINISH OK" if ok else "ANKA FINISH FAILED")
	quit(0 if ok else 1)
