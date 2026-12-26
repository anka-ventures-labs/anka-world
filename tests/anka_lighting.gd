extends SceneTree
# The shared lighting addon by itself. No Malibu data, scripts, saves or
# renderer: run headless in any project that has res://addons/anka_world.
# Two data-only regions exercise the same rig: a clear subtropical coast at
# the equinox and a hazy subarctic winter.
const DIR := "res://addons/anka_world/lighting/"
const REGIONS := [
	{
		"name": "coast", "latitude": 34.0, "declination": 0.0,
		"profile": {"atmosphere": {"aerosol_depth": 0.085}, "adaptation": 0.5},
	},
	{
		"name": "north", "latitude": 64.0, "declination": -20.0,
		"profile": {
			"atmosphere": {"aerosol_depth": 0.25, "mie_anisotropy": 0.76},
			"adaptation": 0.3, "sun_gain": 2.4,
			"moon_direction": Vector3(0.3, 0.6, -0.2),
		},
	},
]
var failed := false


func check(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		failed = true


func _initialize():
	run.call_deferred()


func warmth(c: Vector3) -> float:
	return c.x / maxf(c.z, 1e-9)


func brightness(rows) -> float:
	var sum := 0.0
	for row in rows: sum += row.x + row.y + row.z
	return sum


func run():
	# Nothing in the addon may reach outside it.
	var sources := 0
	for file in DirAccess.get_files_at(DIR):
		if not file.get_extension() in ["gd", "gdshader", "gdshaderinc"]:
			continue
		sources += 1
		var text := FileAccess.get_file_as_string(DIR + file)
		var cursor := text.find("res://")
		while cursor >= 0:
			check(text.substr(cursor).begins_with(DIR), file + " reaches outside the addon")
			cursor = text.find("res://", cursor + 1)
		for word in ["pacific", "malibu", "pac1", "user://", "javascript"]:
			check(not text.to_lower().contains(word), file + " mentions " + word)
	check(sources >= 5, "Only %d sources were read" % sources)

	var Atmosphere = load(DIR + "atmosphere.gd")
	var Rig = load(DIR + "light_rig.gd")

	# Solar geometry. Declination zero is the path the game has always used.
	for hour in [0.0, 6.0, 9.5, 12.0, 17.5, 21.0]:
		var h: float = (hour - 12.0) * PI / 12.0
		var lat := deg_to_rad(34.012294)
		var legacy := Vector3(-sin(h), cos(lat) * cos(h), sin(lat) * cos(h))
		var d: Vector3 = Atmosphere.sun_direction(34.012294, hour)
		check(d.is_equal_approx(legacy) and is_equal_approx(d.length(), 1.0), "Equinox sun at %s" % hour)
	var solstice: Vector3 = Atmosphere.sun_direction(34.0, 12.0, 23.44)
	check(is_equal_approx(rad_to_deg(asin(solstice.y)), 90.0 - 34.0 + 23.44), "Solstice noon elevation")
	check(Atmosphere.sun_direction(34.0, 8.0).x > 0.0 and Atmosphere.sun_direction(34.0, 16.0).x < 0.0, "Sun rises east")

	# Clear air. Compare colours and ratios, not absolute radiance.
	var air = Atmosphere.new({})
	var previous := Vector3.ONE * 2.0
	for elevation in [90.0, 60.0, 30.0, 10.0, 5.0, 2.0, 0.5]:
		var t: Vector3 = air.direct(sin(deg_to_rad(elevation)))
		check(t.x < previous.x and t.y < previous.y and t.z < previous.z, "Sun dims toward the horizon at %s" % elevation)
		check(t.x > t.y and t.y > t.z, "Sun reddens at %s" % elevation)
		previous = t
	check(air.direct(sin(deg_to_rad(-1.0))) == Vector3.ZERO, "Sun below the horizon")
	var high := Vector3(0.0, sin(deg_to_rad(60.0)), cos(deg_to_rad(60.0)))
	var zenith: Vector3 = air.radiance(Vector3.UP, high)
	check(zenith.z > 1.5 * zenith.x, "Blue zenith at midday")
	var share: float = Atmosphere.luminance(air.skylight(high)) / (Atmosphere.luminance(air.direct(high.y)) * high.y)
	check(share > 0.08 and share < 0.3, "Sky to sun ratio %s is outside a clear day" % share)
	var low := Vector3(0.0, sin(deg_to_rad(1.0)), cos(deg_to_rad(1.0)))
	var toward: Vector3 = air.radiance(Vector3(0.0, 0.035, 1.0).normalized(), low)
	var away: Vector3 = air.radiance(Vector3(0.0, 0.035, -1.0).normalized(), low)
	check(toward.x > 2.0 * toward.z, "Warm horizon under a low sun")
	check(Atmosphere.luminance(toward) > 4.0 * Atmosphere.luminance(away), "Glow gathers around a low sun")
	check(warmth(toward) > 2.0 * warmth(away), "Cooler sky opposite a low sun")
	var dusk := Vector3(0.0, sin(deg_to_rad(-4.0)), cos(deg_to_rad(-4.0)))
	var afterglow: Vector3 = air.radiance(Vector3(0.0, 0.035, 1.0).normalized(), dusk)
	var blue_hour: Vector3 = air.radiance(Vector3.UP, dusk)
	check(blue_hour.z > 2.0 * blue_hour.x and afterglow.x > afterglow.z, "Blue hour over a warm afterglow")
	check(Atmosphere.luminance(blue_hour) < 0.05 * Atmosphere.luminance(zenith), "Twilight is dark")
	var deep := Vector3(0.0, sin(deg_to_rad(-18.0)), cos(deg_to_rad(-18.0)))
	check(Atmosphere.luminance(air.radiance(Vector3.UP, deep)) < 1e-6, "Astronomical night")
	var sight: Vector3 = air.ground_extinction()
	var unhazed: Vector3 = air.direct(low.y)
	air.haze.x = 0.3
	check(air.ground_extinction().y > sight.y + 0.29, "Haze shortens the view")
	check(Atmosphere.luminance(air.direct(low.y)) < 0.5 * Atmosphere.luminance(unhazed), "Haze dims a low sun")
	var thick = Atmosphere.new({"aerosol_depth": 0.3})
	var clean = Atmosphere.new({"aerosol_depth": 0.03})
	check(Atmosphere.luminance(thick.direct(high.y)) < Atmosphere.luminance(clean.direct(high.y)), "Aerosol dims the sun")
	check(Atmosphere.luminance(thick.skylight(high)) > Atmosphere.luminance(clean.skylight(high)), "Aerosol brightens the sky")

	# A hazy winter morning against photons counted one by one, tests/sky_photons.py: at right angles to the sun and away from it.
	var smog = Atmosphere.new({"aerosol_depth": 0.45, "aerosol_angstrom": 1.34, "aerosol_albedo": 0.85, "mie_anisotropy": 0.65, "mie_height": 0.8, "scattering": 2})
	check(air.again.is_empty() and air.mie_extinction == Vector3.ONE * (0.1 / 1.2), "Nothing changes for whoever does not ask")
	var morning := Vector3(0.0, sin(deg_to_rad(32.0)), cos(deg_to_rad(32.0)))
	var counted := [
		[0.117, Vector3(0.155, 0.146, 0.141), Vector3(0.101, 0.107, 0.105)], [0.317, Vector3(0.12, 0.137, 0.172), Vector3(0.078, 0.105, 0.131)],
		[0.517, Vector3(0.093, 0.118, 0.158), Vector3(0.058, 0.084, 0.124)], [0.817, Vector3(0.072, 0.095, 0.135), Vector3(0.046, 0.066, 0.104)],
		[0.983, Vector3(0.07, 0.093, 0.128), Vector3(0.056, 0.077, 0.113)]]
	var mean := Vector3.ZERO
	for row in counted:
		for i in 2:
			var turn: float = [PI * 0.5, deg_to_rad(172.0)][i]
			var out := sqrt(1.0 - row[0] * row[0])
			var share_: Vector3 = smog.radiance(Vector3(sin(turn) * out, row[0], cos(turn) * out), morning) / row[1 + i]
			mean += share_ / 10.0
			check(share_[share_.min_axis_index()] > 0.82 and share_[share_.max_axis_index()] < 1.15, "Hazy sky at %s: %s of what was counted" % [row[0], share_])
	check(mean[mean.min_axis_index()] > 0.92 and mean[mean.max_axis_index()] < 1.05, "Hazy sky, on the whole %s" % mean)
	var sunk: Vector3 = smog.direct(morning.y) * morning.y
	check((sunk - Vector3(0.252, 0.175, 0.102)).length() < 0.015, "Sun through haze %s" % sunk)
	check(smog.ground_extinction().z > smog.ground_extinction().x * 1.7, "Blue is lost first")

	var noon_energy := {}
	for region in REGIONS:
		var rig = Rig.new()
		root.add_child(rig)
		rig.setup(region.profile)
		var label: String = region.name
		check(rig.profile.version == 1 and rig.profile.sun_disc == Rig.DEFAULTS.sun_disc, label + " profile defaults")
		var follower := ShaderMaterial.new()
		rig.bind(follower)
		# What nobody else holds any more goes, with its pictures.
		var spare := ShaderMaterial.new()
		rig.bind(spare)
		var trace: WeakRef = weakref(spare)
		spare = null
		check(trace.get_ref() == null, label + " a material that is taken away stays in memory")
		var deck := ImageTexture.create_from_image(Image.create(4, 2, false, Image.FORMAT_RGB8))
		var high_deck := ImageTexture.create_from_image(Image.create(4, 4, false, Image.FORMAT_RGB8))
		rig.set_clouds(deck, high_deck)
		check(follower.get_shader_parameter("anka_high_map") == high_deck, label + " high deck")
		check(follower.get_shader_parameter("anka_cloud_map") == deck
				and rig.sky_material.get_shader_parameter("anka_cloud_map") == deck, label + " cloud deck")
		check(follower.get_shader_parameter("anka_sky_lut") == rig.lut.get_texture(), label + " shared table")
		var peak := -1.0
		var peak_gain := 0.0
		var last_energy := -1.0
		var last_gain := 0.0
		var jump := 0.0
		var night_seen := false
		var day_seen := false
		var land := {}
		for step in 97:
			var hour := step * 0.25
			var dir: Vector3 = Atmosphere.sun_direction(region.latitude, hour, region.declination)
			rig.sun_direction = dir
			rig.update_light()
			rig.update_sky()
			land[hour] = Atmosphere.luminance(rig.sky_material.get_shader_parameter("anka_ground_radiance"))
			var env: Environment = rig.environment
			check(rig.sun.visible == (rig.sun_energy > 0.001), label + " sun visibility at %s" % hour)
			check(not rig.sun.visible or dir.y > -0.006, label + " sun shines from below the horizon at %s" % hour)
			check(env.ambient_light_energy > 0.0 and env.ambient_light_energy <= 1.0, label + " ambient at %s" % hour)
			check(rig.gain >= rig.profile.gain_range.x and rig.gain <= rig.profile.gain_range.y, label + " gain range")
			# The sun's glancing rays must never point the shadow map sideways.
			check(-rig.sun.global_basis.z.y < -0.1 or not rig.sun.is_inside_tree(), label + " shadow direction at %s" % hour)
			if last_energy >= 0.0:
				jump = maxf(jump, absf(rig.sun_energy - last_energy))
				if dir.y > 0.02 and step <= 48:
					check(rig.gain <= last_gain + 1e-6, label + " exposure closes as the sun climbs at %s" % hour)
			last_energy = rig.sun_energy
			last_gain = rig.gain
			if dir.y > peak:
				peak = dir.y
				peak_gain = rig.gain
				noon_energy[label] = rig.sun_energy
			if dir.y < -0.35:
				night_seen = true
				check(rig.day == 0.0 and not rig.sun.visible, label + " night at %s" % hour)
				check(env.ambient_light_color.b > env.ambient_light_color.r, label + " moonlit fill")
			if dir.y > 0.06:
				day_seen = true
				check(rig.day == 1.0 and env.ambient_light_color.r > env.ambient_light_color.b, label + " daylight at %s" % hour)
				var tint: Color = rig.sun.light_color
				check(tint.r >= tint.g and tint.g >= tint.b, label + " sun colour at %s" % hour)
		check(night_seen and day_seen, label + " has both day and night")
		# The land under the horizon is lit by what lights everything else.
		check(land[0.0] > 0.0 and land[0.0] < 0.05 * land[12.0], label + " land goes dark at night: %s of %s" % [land[0.0], land[12.0]])
		check(jump < 0.75 * float(rig.profile.sun_gain), label + " sun pops by %s between quarter hours" % jump)
		if label == "north":
			check(rad_to_deg(asin(peak)) < 7.0 and peak_gain > 1.5, "A low winter sun opens the exposure")
		else:
			check(peak_gain < 1.15, "Midday needs no extra exposure on the coast")

		# Weather and sky refresh at a fixed afternoon.
		var afternoon: Vector3 = Atmosphere.sun_direction(region.latitude, 12.5, region.declination)
		rig.sun_direction = afternoon
		rig.cover = 0.0
		rig.update_light()
		var clear_gain: float = rig.gain
		var clear_energy: float = rig.sun_energy
		rig.update_sky()
		var drawn: int = rig.lut_updates
		rig.time += 30.0
		rig.update_sky()
		check(rig.lut_updates == drawn, label + " redraws the table for cloud drift alone")
		check(follower.get_shader_parameter("anka_sun_dir") == afternoon
				and follower.get_shader_parameter("anka_cloud_sun") == rig.sky_material.get_shader_parameter("anka_cloud_sun")
				and follower.get_shader_parameter("anka_high_sun") == rig.sky_material.get_shader_parameter("anka_high_sun"),
				label + " follower out of step")
		rig.sun_direction = Atmosphere.sun_direction(region.latitude, 13.5, region.declination)
		rig.update_light()
		rig.update_sky()
		check(rig.lut_updates == drawn + 1, label + " table follows the sun")
		rig.sun_direction = afternoon
		rig.sun_access = 0.25
		rig.update_light()
		check(is_equal_approx(rig.sun_energy, clear_energy * 0.25), label + " terrain shadow")
		rig.sun_access = 1.0
		rig.haze = 1.0
		rig.update_light()
		check(rig.sun_energy < clear_energy, label + " haze dims the sun")
		rig.update_sky()
		check(rig.lut_updates == drawn + 2, label + " table follows the haze")
		check(RenderingServer.frame_post_draw.is_connected(rig._look_again), label + " a light that is set once is drawn with its own table")
		rig.haze = 0.0
		rig.cover = 1.0
		rig.update_light()
		rig.update_sky()
		check(not rig.sun.visible and rig.day == 1.0, label + " overcast is not night")
		check(is_equal_approx(rig.gain, clear_gain * rig.profile.overcast_gain), label + " overcast exposure")
		var fill: Color = rig.environment.ambient_light_color.srgb_to_linear()
		var fair: Color = (rig.profile.bounce_day as Color).srgb_to_linear()
		check(fill.get_luminance() < fair.get_luminance() and fill.b / fill.r > fair.b / fair.r, label + " no sun comes back off the ground under cloud")
		check(rig.overcast_light.y > 0.0 and rig.sky_material.get_shader_parameter("anka_overcast") == 1.0
				and rig.sky_material.get_shader_parameter("anka_cloud_amount") == 0.0, label + " cloud deck")
		check(rig.sky_material.get_shader_parameter("anka_sun_radiance") == Vector3.ZERO, label + " sun through full cloud")
		# How bright a closed sky is shown is a word of the place. By sun and by night it says nothing.
		var usual: float = rig.profile.overcast_gain
		var seen := {}
		for more in [1.0, 2.0]:
			rig.profile.overcast_gain = usual * more
			for when in [["sun", afternoon, 0.0], ["cloud", afternoon, 1.0], ["night", Vector3(0.4, -0.8, 0.2).normalized(), 1.0]]:
				rig._solved = Vector3.INF
				rig.sun_direction = when[1]
				rig.cover = when[2]
				rig.update_light()
				seen[[when[0], more]] = [rig.sky_light().length(), rig.sun_energy, rig.environment.ambient_light_color.srgb_to_linear().get_luminance() * rig.environment.ambient_light_energy, rig.environment.tonemap_exposure]
		rig.profile.overcast_gain = usual
		rig._solved = Vector3.INF
		rig.sun_direction = afternoon
		for when in ["sun", "night"]:
			for i in 4: check(absf(seen[[when, 1.0]][i] - seen[[when, 2.0]][i]) <= 0.002 * maxf(seen[[when, 1.0]][i], 1e-3), "%s: overcast_gain changes the %s, %s and %s" % [label, when, seen[[when, 1.0]], seen[[when, 2.0]]])
		check(absf(seen[["cloud", 2.0]][0] / seen[["cloud", 1.0]][0] - 2.0) < 0.05, "%s: twice the gain is not twice as bright under cloud: %s, %s" % [label, seen[["cloud", 1.0]], seen[["cloud", 2.0]]])
		# The light of the sky gathered evenly, for a place that says so: no uniform fill under cloud, and by sun and by night the same as ever.
		_even(rig, afternoon, label)
		# A deck high above the ground keeps the sun after it has set below.
		rig.cover = 0.0
		var gone := Vector3(cos(deg_to_rad(-2.0)), sin(deg_to_rad(-2.0)), 0.0)
		rig.sun_direction = gone
		rig.update_light()
		rig.update_sky()
		var low_sun = rig.sky_material.get_shader_parameter("anka_cloud_sun")
		var high_sun = rig.sky_material.get_shader_parameter("anka_high_sun")
		check(brightness(high_sun) > brightness(low_sun) and brightness(high_sun) > 0.0, label + " high cloud stays lit after sunset")
		# Metering on the glow closes the exposure, never opens it.
		# At -2 degrees the range already caps some regions, so look at 1 too.
		var closed := false
		for degrees in [1.0, -2.0]:
			var dusk_sun := Vector3(cos(deg_to_rad(degrees)), sin(deg_to_rad(degrees)), 0.0)
			var gains := []
			for amount in [0.0, 1.0]:
				# A rig solves again only when its sun or weather moves.
				rig.profile.glow_meter = amount
				rig.sun_direction = Vector3(0.6, 0.8, 0.0)
				rig.update_light()
				rig.sun_direction = dusk_sun
				rig.update_light()
				gains.append(rig.gain)
			check(gains[1] <= gains[0] + 1e-6, label + " glow meter opens the exposure")
			closed = closed or gains[1] < gains[0] * 0.95
		check(closed, label + " glow meter does nothing")
		rig.queue_free()
	check(noon_energy.coast > noon_energy.north, "Regions share one result")
	await process_frame
	print("anka lighting ", "failed" if failed else "ok")
	quit(1 if failed else 0)


func _even(rig, afternoon: Vector3, label: String) -> void:
	var fills := {}
	for even in [false, true]:
		rig.profile.even_sky = even
		for when in [["sun", afternoon, 0.0], ["cloud", afternoon, 1.0], ["night", Vector3(0.4, -0.8, 0.2).normalized(), 0.0]]:
			rig._solved = Vector3.INF
			rig.sun_direction = when[1]
			rig.cover = when[2]
			rig.update_light()
			fills[[when[0], even]] = Vector2(rig.environment.ambient_light_energy, rig.environment.ambient_light_sky_contribution)
	rig.profile.even_sky = false
	rig._solved = Vector3.INF
	rig.sun_direction = afternoon
	check(fills[["sun", true]] == fills[["sun", false]] and fills[["night", true]] == fills[["night", false]] and fills[["cloud", true]].is_equal_approx(Vector2.ONE), "%s: fill by an even sky: %s" % [label, fills])
	check(rig.environment.sky.process_mode == Sky.PROCESS_MODE_REALTIME, label + " the sky is gathered in another way unasked")
	rig.cover = 0.0
	rig.update_light()
	# Shade and light found on the screen: nobody has them unasked, and in a car, which has light of its own, they rest.
	var e: Environment = rig.environment
	check(not e.ssil_enabled and not e.ssao_enabled, label + " has shade from the screen unasked")
	for row in [["full", true, false], ["both", true, true], ["light", false, false], ["middle", true, false]]:
		rig.depth(row[0])
		check(e.ssil_enabled == row[1] and e.ssao_enabled == row[2], "%s: depth %s" % [label, row[0]])
	rig.aboard(true)
	check(not e.ssil_enabled, label + " light from the screen in a car")
	rig.depth("full")
	check(not e.ssil_enabled, label + " light from the screen in a car, asked for there")
	rig.aboard(false)
	check(e.ssil_enabled, label + " no light from the screen once one gets out")
	# It goes with the day, without a step, and is off in the dark.
	var before: float = e.ssil_intensity
	var gone := false
	var steps := 0.0
	for i in 601:
		var high := deg_to_rad(12.0 - i * 0.04)
		rig.sun_direction = Vector3(cos(high), sin(high), 0.0)
		rig._solved = Vector3.INF
		rig.update_light()
		var now: float = e.ssil_intensity if e.ssil_enabled else 0.0
		steps = maxf(steps, absf(now - before) if i else 0.0)
		check(now <= before + 1e-6, label + " more light from the screen as it gets darker")
		gone = gone or now == 0.0
		before = now
	check(gone and before == 0.0 and steps < 0.12, "%s light from the screen by night %s, largest step %s" % [label, before, steps])
	rig.sun_direction = afternoon
	rig._solved = Vector3.INF
	rig.update_light()
	check(e.ssil_enabled, label + " no light from the screen the next day")
	rig.depth("none")
	rig.update_light()
	check(not e.ssil_enabled, label + " light from the screen that nobody wants")
	var evenly = rig.get_script().new()
	root.add_child(evenly)
	evenly.setup({"even_sky": true})
	check(evenly.environment.sky.process_mode == Sky.PROCESS_MODE_INCREMENTAL and evenly.environment.sky.radiance_size == Sky.RADIANCE_SIZE_128, "Nobody gathers the sky evenly")
	evenly.free()
