extends SceneTree
# Why the picture darkens the way it does after sunset. CPU only: no
# renderer, game data, scripts or saves. Run headless in any project that
# has res://addons/anka_world.
#
# The shared light rig is stepped through one evening for two data-only
# regions, once with each day-to-night hand-over (profile key `twilight`).
# For every hundredth of an hour it records what the rig would hand the
# renderer, then separates three explanations for a fast fall:
#
#   a step     one fine sample holds most of the fall around it;
#   physics    the clear-sky model itself loses the light that quickly;
#   art curve  sky-lit surfaces lose light faster than the sky lighting them.
#
# "Ambient" is the light the Environment puts on a white surface that sees
# only the sky: energy * (contribution * sky + (1 - contribution) * fill).
# The sky here is the model's cloudless mean. Cloud decks, the moon, lamps,
# the tone curve and every region shader are outside this file.
const DIR := "res://addons/anka_world/lighting/"
const STEP := 0.01
const WINDOW := 10
const REGIONS := [
	{
		# Synthetic clear mid-latitude coast at the equinox.
		"name": "coast", "latitude": 34.0, "declination": 0.0,
		"profile": {
			"atmosphere": {"aerosol_depth": 0.085}, "adaptation": 0.5,
			"cloud_height": 1700.0, "haze_extinction": 0.3, "moon_sky": 0.035,
			"overcast_tint": Color(0.74, 0.85, 1.0),
		},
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
# Horizontal illuminance falls about two decades from sunset to the end of
# civil twilight: near 400 lux to near 0.3 footcandle. Neither figure was
# traced to its publisher in this pass, see docs/godot-dusk.md, so the band
# is deliberately wide. It catches a wrong order of magnitude, nothing finer.
const CIVIL_DECADES := Vector2(1.0, 3.5)
var failed := false
var Atmosphere: GDScript
var Rig: GDScript


func check(condition: bool, message: String) -> void:
	print(("ok    " if condition else "FAIL  ") + message)
	if not condition:
		failed = true


func _initialize():
	run.call_deferred()


func track(region: Dictionary, twilight: int) -> Array:
	var rig = Rig.new()
	root.add_child(rig)
	rig.setup((region.profile as Dictionary).merged({"twilight": twilight}))
	var rows := []
	var hour := 12.0
	while hour < 24.0:
		var dir: Vector3 = Atmosphere.sun_direction(region.latitude, hour, region.declination)
		rig.sun_direction = dir
		rig.update_light()
		var env: Environment = rig.environment
		var level: float = rig.profile.sun_gain * rig.gain
		var sky: float = Atmosphere.luminance(rig.skylight) * level
		var share := env.ambient_light_energy * env.ambient_light_sky_contribution
		var colour := env.ambient_light_color.srgb_to_linear()
		var fill := env.ambient_light_energy * (1.0 - env.ambient_light_sky_contribution)
		rows.append({
			"hour": hour, "elevation": rad_to_deg(asin(dir.y)), "s": dir.y,
			"lux": Atmosphere.luminance(rig.skylight) + Atmosphere.luminance(rig.direct) * maxf(dir.y, 0.0),
			"gain": rig.gain, "day": rig.day, "sun": rig.sun_energy, "sky": sky,
			"share": share, "fill": fill,
			"ambient": share * sky + fill * Atmosphere.luminance(Vector3(colour.r, colour.g, colour.b)),
			"exposure": env.tonemap_exposure,
			"moon": Atmosphere.luminance(rig.moon_fill),
			"energy": env.ambient_light_energy, "contribution": env.ambient_light_sky_contribution,
			"tint": env.ambient_light_color, "direct": rig.direct, "skylight": rig.skylight,
		})
		if dir.y < -0.3:
			break
		hour += STEP
	rig.queue_free()
	return rows


## First sample at or after the sun reaches this elevation on its way down.
func index_at(rows: Array, elevation: float) -> int:
	for i in rows.size():
		if rows[i].elevation <= elevation:
			return i
	return rows.size() - 1


func crossing(rows: Array, level: float) -> float:
	for i in range(1, rows.size()):
		if rows[i].day <= level and rows[i - 1].day > level:
			return lerpf(rows[i - 1].elevation, rows[i].elevation,
					(rows[i - 1].day - level) / maxf(rows[i - 1].day - rows[i].day, 1e-9))
	return NAN


func study(rows: Array) -> Dictionary:
	var first := index_at(rows, 0.0)
	var last := index_at(rows, -9.0)
	var out := {"sharpest": 0.0, "at": 0.0, "sky_then": 0.0, "surplus": 0.0, "surplus_at": 0.0,
			"jump": 0.0, "hump": 0.0, "ripple": 0.0}
	for i in range(first, last):
		var j := mini(i + WINDOW, rows.size() - 1)
		var ambient := log(rows[i].ambient / rows[j].ambient)
		var sky := log(rows[i].sky / maxf(rows[j].sky, 1e-12))
		if ambient > out.sharpest:
			out.sharpest = ambient
			out.at = rows[i].elevation
			out.sky_then = sky
		# How much faster the lit surface falls than its light source.
		if sky > 0.2 and ambient / sky > out.surplus:
			out.surplus = ambient / sky
			out.surplus_at = rows[i].elevation
		# A step would put the whole window's fall into one sample.
		if ambient > 0.05:
			for k in range(i, j):
				out.jump = maxf(out.jump, log(rows[k].ambient / rows[k + 1].ambient) / ambient)
		# Unevenness of the model sky, before any hand-over.
		if rows[i].elevation > -6.0 and sky > 0.05:
			for k in range(i, j):
				out.ripple = maxf(out.ripple, log(rows[k].sky / rows[k + 1].sky) / sky * WINDOW)
		out.hump = maxf(out.hump, rows[i].fill)
	out.hump /= maxf(rows[first].fill, rows[rows.size() - 1].fill)
	return out


func run():
	Atmosphere = load(DIR + "atmosphere.gd")
	Rig = load(DIR + "light_rig.gd")
	for region in REGIONS:
		var label: String = region.name
		var old := track(region, 1)
		var new := track(region, 2)
		print("\n# %s · latitude %.2f, declination %.1f" % [label, region.latitude, region.declination])
		print("# one row per tenth of an hour from the last sunlight to full night")
		print("#  hour   sun°   lux/noon  gain    sun    sky  | twilight 1: day  ambient | twilight 2: day  ambient")
		var noon: float = old[0].lux
		for i in range(index_at(old, 3.0) / WINDOW * WINDOW, index_at(old, -11.0) + 1, WINDOW):
			print("  %5.2f %6.2f  %9.6f %6.2f %6.3f %6.3f  |          %6.3f   %6.4f |          %6.3f   %6.4f" % [
				old[i].hour, old[i].elevation, old[i].lux / noon, old[i].gain, old[i].sun, old[i].sky,
				old[i].day, old[i].ambient, new[i].day, new[i].ambient])

		# 1. Physics. Does the model's twilight fall at a believable rate?
		var set_lux: float = old[index_at(old, 0.0)].lux
		var civil_lux: float = old[index_at(old, -6.0)].lux
		var decades := log(set_lux / civil_lux) / log(10.0)
		check(decades > CIVIL_DECADES.x and decades < CIVIL_DECADES.y,
				"%s physics: light on level ground falls %.2f decades from sunset to -6°, reference about 2" % [label, decades])
		var a := index_at(old, -2.5)
		var b := index_at(old, -3.75)
		print("      %s from -2.5° to -3.75°: light x%.2f, shown sky x%.2f after exposure follows it" % [
				label, old[a].lux / old[b].lux, old[a].sky / old[b].sky])

		# 2. A step, or a slope?
		var was := study(old)
		var now := study(new)
		# An even fall puts 10% in each sample and a step nearly all of it.
		check(was.jump < 0.5 and now.jump < 0.5,
				"%s no step: the largest single sample holds %.0f%% (twilight 1) and %.0f%% (twilight 2) of its tenth of an hour" % [
				label, was.jump * 100.0, now.jump * 100.0])
		print("      %s the model sky itself falls unevenly: one sample takes up to %.1f times its neighbours' mean above -6°" % [
				label, was.ripple])

		# 3. The art curve.
		print("      %s twilight 1: ambient falls fastest at %.2f°, x%.2f in a tenth of an hour while the sky falls x%.2f" % [
				label, was.at, exp(was.sharpest), exp(was.sky_then)])
		print("      %s twilight 2: ambient falls fastest at %.2f°, x%.2f in a tenth of an hour while the sky falls x%.2f" % [
				label, now.at, exp(now.sharpest), exp(now.sky_then)])
		check(was.surplus > 1.2,
				"%s twilight 1 darkens sky-lit surfaces %.2f times as fast as the sky, near %.2f°" % [label, was.surplus, was.surplus_at])
		check(now.surplus < was.surplus and now.sharpest < was.sharpest,
				"%s twilight 2 lowers that to %.2f, near %.2f°" % [label, now.surplus, now.surplus_at])
		check(was.hump > 1.5, "%s twilight 1 swells the uniform fill to %.2f times either end on the way" % [label, was.hump])
		check(now.hump < 1.001, "%s twilight 2 never raises the fill above its ends: %.3f" % [label, now.hump])
		var span_old := crossing(old, 0.9) - crossing(old, 0.1)
		var span_new := crossing(new, 0.9) - crossing(new, 0.1)
		print("      %s day runs 0.9 to 0.1 between %.2f° and %.2f° (twilight 1), %.2f° and %.2f° (twilight 2)" % [
				label, crossing(old, 0.9), crossing(old, 0.1), crossing(new, 0.9), crossing(new, 0.1)])
		check(span_new > 1.5 * span_old, "%s the hand-over spans %.2f° of sun, was %.2f°" % [label, span_new, span_old])

		# 4. What must not move: the sunset itself, and both ends.
		var same := true
		var ends := true
		var sane := true
		var between := 0
		for i in old.size():
			var o: Dictionary = old[i]
			var n: Dictionary = new[i]
			same = same and o.gain == n.gain and o.sun == n.sun and o.sky == n.sky \
					and o.direct == n.direct and o.skylight == n.skylight
			if o.day in [0.0, 1.0] or n.day in [0.0, 1.0]:
				if n.day != o.day:
					between += 1
					ends = false
				else:
					ends = ends and is_equal_approx(o.energy, n.energy) and o.tint == n.tint \
							and is_equal_approx(o.contribution, n.contribution) \
							and is_equal_approx(o.exposure, n.exposure) and is_equal_approx(o.moon, n.moon)
			sane = sane and n.ambient > 0.0 and n.energy > 0.0 and n.energy <= 1.0 + 1e-6 \
					and n.contribution >= 0.0 and n.contribution <= 1.0
		check(sane, "%s twilight 2 keeps the ambient settings in range" % label)
		check(same, "%s sun, sky, exposure gain and their colours are identical under both hand-overs" % label)
		check(ends, "%s full day and full night are identical under both hand-overs" % label)
		check(new[0].day == 1.0 and new[new.size() - 1].day == 0.0 and new[index_at(new, 0.0)].day == 1.0,
				"%s twilight 2 is still full day at sunset and full night at the end" % label)
		var fall_old: float = old[index_at(old, 0.0)].ambient / old[old.size() - 1].ambient
		var fall_new: float = new[index_at(new, 0.0)].ambient / new[new.size() - 1].ambient
		check(is_equal_approx(fall_old, fall_new),
				"%s the whole fall from sunset to night is unchanged: x%.2f" % [label, fall_new])
		var monotone := true
		for i in range(index_at(new, -0.5), new.size() - 1):
			monotone = monotone and new[i + 1].ambient <= new[i].ambient + 1e-7 and new[i + 1].day <= new[i].day
		check(monotone, "%s twilight 2 only darkens once the sun is down" % label)
		print("      %s samples with mismatched day or night endpoints: %d of %d" % [
				label, between, old.size()])
	print("\nanka_dusk " + ("FAILED" if failed else "passed"))
	quit(1 if failed else 0)
