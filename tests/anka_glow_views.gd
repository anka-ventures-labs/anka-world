extends SceneTree
# What the lamps of fronts/glow.gd stand for: the very windows that the graphics card draws lit, and about as bright. A camera looks straight at every pane of the
# two quarters of tests/fronts.py, as homes, as shops and with storeys that are dark from end to end, by night, half of the rooms lit. Needs a screen:
#   python3 tests/fronts.py WORK && godot --path . --script tests/anka_glow_views.gd -- WORK
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")
const Glow := preload("res://addons/anka_world/fronts/glow.gd")
const MOST := 150
var wrong := 0
var strange := 0
var asked := 0


func _initialize():
	run.call_deferred()


func run():
	var work: String = OS.get_cmdline_user_args()[0]
	var stage := SubViewport.new()
	stage.size = Vector2i(96, 96)
	stage.use_hdr_2d = true
	stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(stage)
	var camera := Camera3D.new()
	camera.fov = 30
	stage.add_child(camera)
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_COLOR
	air.environment.background_color = Color.BLACK
	stage.add_child(air)
	for part in ["a", "b"]:
		for way in ["homes", "shops", "dark storeys"]:
			var shop: bool = way == "shops"
			var styles: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work.path_join("fronts-styles.json")))
			for name in ["sash", "pane", "bay"]:
				if shop: styles.kinds[name].room = 9.0
			for palette in styles.palettes.values():
				if palette.has("glass"): palette.glass = ["#ffffff", 0.1]
			var fronts := Fronts.new()
			stage.add_child(fronts)
			fronts.setup(styles, work.path_join("fronts-" + part))
			fronts.light(Vector3.ZERO, Vector3.UP, 0.5)
			if way == "dark storeys": fronts.rooms(1.0, Vector3(0.72, 0.24, 0.04), 0.5, 1.0, true)
			var glow := Glow.new()
			stage.add_child(glow)
			glow.setup(fronts)
			# Only how the panes look is asked, not what they throw.
			glow.strength = 0.0
			glow.high = 40.0
			glow.least = 0.5
			var seen := 0
			var lit := 0
			var shown := []
			var told := []
			for row in fronts.index.sections:
				if seen >= MOST: break
				var middle := Vector3((row.low[0] + row.high[0]) / 2.0, row.low[1], (row.low[2] + row.high[2]) / 2.0)
				fronts.fill(middle)
				glow.follow(middle, true)
				if not glow._shown.has(row.id): continue
				var lamps: Array = glow._shown[row.id].lamps
				for k in range(0, lamps.size(), maxi(lamps.size() / 50, 1)):
					var pane: Dictionary = lamps[k][0]
					camera.position = pane.at + pane.out * 2.2
					camera.look_at(pane.at)
					for i in 3: await process_frame
					var picture := stage.get_texture().get_image()
					var sum := 0.0
					for x in range(8, 88, 4):
						for y in range(8, 88, 4): sum += picture.get_pixel(x, y).get_luminance()
					sum /= 400.0
					var on: bool = lamps[k][1].visible
					if (sum > 0.005) != on:
						strange += 1
						print("%s, %s: a pane at %s shows %.3f and its lamp is %s" % [part, way, pane.at, sum, "on" if on else "off"])
					if on:
						var tone := glow.shine(pane)
						shown.append(sum)
						told.append(Color(tone.x, tone.y, tone.z).get_luminance())
					seen += 1
					asked += 1
					lit += int(on)
			var share: float = shown.reduce(func(a, b): return a + b, 0.0) / maxf(told.reduce(func(a, b): return a + b, 0.0), 1e-6)
			print("%s, %s: %d panes, %d lit, they show %.2f of what the lamps are given" % [part, way, seen, lit, share])
			if seen < 12 or lit < 3 or lit == seen or share < 0.8 or share > 1.25:
				wrong += 1
				push_error("not enough was seen, or the lamps are not as bright as the panes")
			fronts.queue_free()
			glow.queue_free()
			await process_frame
	# Compilers round the dice in their own ways, so that a few on the edge fall otherwise.
	if strange > asked * 0.03:
		wrong += 1
		push_error("%d of %d panes are lit and their lamps are not, or the other way round" % [strange, asked])
	if wrong == 0: print("ANKA GLOW VIEWS OK, %d of %d otherwise" % [strange, asked])
	quit(mini(wrong, 1))
