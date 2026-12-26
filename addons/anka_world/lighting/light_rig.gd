extends Node3D
## Sun, sky, ambient light and exposure from one clear-sky model.
##
## A region adapter sets sun_direction, cover, haze, sun_access and time,
## calls update_light() every frame and update_sky() when the sky should be
## redrawn. Everything a region tunes is in the profile passed to setup().
## No dependency on a game, its data or its coordinate origin.

const Atmosphere := preload("atmosphere.gd")
const LUT := Vector2i(96, 48)
## Global shader parameter for the drift of the clouds. Shaders that include
## sky.gdshaderinc need it before they compile, so name it in project.godot
## under [shader_globals]. setup() adds it where that was left out.
const CLOCK := "anka_cloud_clock"

const DEFAULTS := {
	"version": 1,
	# Overrides for atmosphere.gd DEFAULTS.
	"atmosphere": {},
	# DirectionalLight3D energy of a sun with no air in the way.
	"sun_gain": 3.1,
	# Exposure follows the light the way an eye or camera does. Zero holds
	# the picture equally bright at any hour. One never adapts.
	"adaptation": 0.55,
	"reference_elevation": 60.0,
	"gain_range": Vector2(0.85, 600.0),
	# How much the meter heeds the sky below a low sun. Zero exposes for the
	# ground alone. One keeps the colour in a sunset, as a camera pointed at
	# it would, and lets the land go darker.
	"glow_meter": 0.0,
	# Darkest metered light, relative to full sun. Sets how far exposure
	# opens at night.
	"night_meter": 2.0e-5,
	# Solar disc radiance relative to a sunlit white surface. The real
	# ratio is near 46,000 and would defeat any glow filter.
	"sun_disc": 60.0,
	"sun_size": 0.00465,
	"min_shadow_elevation": 0.105,
	# Extra extinction per km at full haze, with its scale height in km.
	"haze_extinction": 0.12,
	"haze_height": 0.35,
	"moon_direction": Vector3(-0.8457, 0.3725, 0.3826),
	# Display energy of the moonlit sky and of the moon's disc.
	"moon_sky": 0.05,
	"moon_disc": 2.4,
	"moon_color": Color(0.62, 0.76, 1.0),
	"night_glow": Color(0.0012, 0.0018, 0.0032),
	"star_energy": 0.5,
	# Fair-weather cloud, and the ice or ripple cloud far above it. Metres,
	# share of the photographed cover, wind over the ground in metres per
	# second (x, z), seconds from forming to dissolving, and the bearing the
	# photograph starts from.
	"cloud_height": 1800.0,
	"cloud_amount": 1.0,
	"cloud_wind": Vector2(13.0, 4.0),
	"cloud_life": 110.0,
	"cloud_yaw": 0.0,
	"high_height": 9000.0,
	"high_amount": 0.8,
	"high_wind": Vector2(36.0, 14.0),
	"high_life": 210.0,
	"high_yaw": 0.0,
	"overcast_drift": 0.003,
	# Share of sunlight a full overcast deck passes on.
	"overcast_transmission": 0.14,
	# How much of the air between the eye and what it sees is drawn on
	# everything, from the same haze as the sky. 0 leaves fog to the region.
	# Set `toward` each frame, and things fade into the horizon behind them.
	"distance": 0.0,
	# Exposure under full overcast relative to a clear sky at the same hour.
	"overcast_gain": 1.3,
	"overcast_tint": Color(0.86, 0.93, 1.0),
	# Uniform fill standing in for light bounced off the ground.
	"bounce_day": Color("eeca9e"),
	"bounce_night": Color("a5b7dc"),
	"bounce_energy": Vector2(0.14, 0.2),
	"sky_contribution": Vector2(0.08, 0.86),
	# How the light of the sky is gathered for matt surfaces. False is the
	# renderer's quick way, which gives level ones a fifth too much, upright
	# ones a seventh too little under cloud, and those that face a low sun half
	# as much again. True gathers it evenly, a part of the work each frame, and
	# leaves out the uniform fill under a closed sky, where nothing sunlit
	# stands about.
	"even_sky": false,
	# Linear reflectance of the level land that sky.gdshader draws below the
	# horizon. It is lit by the same sun, sky and moon as everything else.
	"land": Vector3(0.21, 0.19, 0.16),
	# How day hands over to night. 1 moves the Environment's two ambient
	# settings along a linear light meter, as every profile so far has.
	# 2 blends the sky's share and the fill themselves along the logarithm
	# of the meter, so the hand-over spans the twilight it is keyed to.
	# Sun, sky, exposure gain, noon and night are the same either way.
	"twilight": 1,
	"tonemap_mode": Environment.TONE_MAPPER_AGX,
	"tonemap_white": 16.29,
	"tonemap_contrast": 1.35,
	"exposure": Vector2(1.22, 1.0),
}

## See depth(). `thrown`: metres that light and shade reach from one thing to the next on the screen, and how strong. `shade`: metres, how strong, how much of it in fine corners, and how much of the
## sun it takes too. The numbers were found by eye on a coast road. On 18 spots of a yard under a closed sky, against traced light (tests/yard.json), field shade as towns have it was off by 0.26 of the
## open sky on the mean, with `thrown` by 0.11, and `shade` besides changed nothing worth its price.
const DEPTH := {
	"full": {"thrown": [2.6, 1.25]},
	"middle": {"thrown": [2.6, 1.25]},
	"light": {},
	"both": {"thrown": [2.6, 1.25], "shade": [0.65, 1.65, 0.8, 0.24]},
	"none": {},
}

var profile: Dictionary
var _thrown := 0.0
var _aboard := false
var model: Atmosphere
var sun := DirectionalLight3D.new()
var environment := Environment.new()
var sky_material := ShaderMaterial.new()
var lut := SubViewport.new()
var lut_material := ShaderMaterial.new()

## Inputs. World space, Y up.
var sun_direction := Vector3(0.0, 0.8, 0.6)
## Overcast from zero to one.
var cover := 0.0
## Shallow haze such as a marine layer, zero to one.
var haze := 0.0
## Share of the solar disc a region's terrain leaves visible.
var sun_access := 1.0
## Seconds, for cloud drift.
var time := 0.0
## Daylight where the eye is, relative to open ground. Below one, as in a
## room, exposure opens by the same adaptation rule. room.gd supplies it.
var local_level := 1.0

## Where the eye looks, for the colour of the distance.
var toward := Vector3.FORWARD

## Results of update_light(), for adapters and tests.
var day := 1.0
var gain := 1.0
var direct := Vector3.ONE
var skylight := Vector3.ZERO
var sun_energy := 0.0
## Display radiance under a full cloud deck and of a moonlit white surface.
var overcast_light := Vector3.ZERO
var moon_fill := Vector3.ZERO
var lut_updates := 0

# Held loosely: whatever is taken away with its place takes its pictures along.
var _followers: Array[WeakRef] = []
var _static := {}
var _solved := Vector3(-9.0, -9.0, -9.0)
var _drawn := Vector3(-9.0, -9.0, -9.0)
var _cloud_light := PackedVector3Array([Vector3.ONE, Vector3.ONE, Vector3.ONE])
var _high_light := PackedVector3Array([Vector3.ONE, Vector3.ONE, Vector3.ONE])
var _reference := 1.0
# The horizon from under the sun round to the other side.
const ROUND := 7
var _horizon := PackedVector3Array()


func setup(overrides: Dictionary = {}, sky_shader: Shader = null) -> void:
	if not ProjectSettings.has_setting("shader_globals/" + CLOCK) and not StringName(CLOCK) in RenderingServer.global_shader_parameter_get_list():
		RenderingServer.global_shader_parameter_add(CLOCK, RenderingServer.GLOBAL_VAR_TYPE_FLOAT, 0.0)
	profile = DEFAULTS.merged(overrides, true)
	model = Atmosphere.new(profile.atmosphere)
	model.haze.y = profile.haze_height
	var e := deg_to_rad(profile.reference_elevation)
	var reference := Vector3(0.0, sin(e), cos(e))
	_reference = Atmosphere.luminance(model.direct(reference.y)) \
			+ Atmosphere.luminance(model.skylight(reference))
	_reference = _metered(_reference, reference)

	lut.size = Vector2i(LUT.x * 2, LUT.y)
	lut.disable_3d = true
	lut.use_hdr_2d = true
	lut.transparent_bg = false
	lut.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(lut)
	var canvas := ColorRect.new()
	canvas.size = lut.size
	lut_material.shader = preload("sky_lut.gdshader")
	canvas.material = lut_material
	lut.add_child(canvas)
	for key in ["planet_radius", "atmosphere_height", "rayleigh", "rayleigh_height",
			"mie_scatter", "mie_extinction", "mie_height", "mie_anisotropy", "ozone",
			"ozone_center", "ozone_width", "stratosphere_scatter", "stratosphere_height",
			"stratosphere_width", "multiple_scattering", "multiple_height", "multiple_far_height", "multiple_far",
			"multiple_tint", "eye_altitude", "thin_scatter", "thin_extinction"]:
		lut_material.set_shader_parameter(key, model.get(key))
	lut_material.set_shader_parameter("panel_size", Vector2(LUT))
	lut_material.set_shader_parameter("follows", not model.again.is_empty())
	if model.again: lut_material.set_shader_parameter("again", model.again)

	sky_material.shader = sky_shader if sky_shader else load(get_script().resource_path.get_base_dir() + "/sky.gdshader")
	set_static("anka_sky_lut", lut.get_texture())
	set_static("anka_lut_size", Vector2(LUT))
	set_static("anka_sun_size", profile.sun_size)
	set_static("anka_moon_dir", (profile.moon_direction as Vector3).normalized())
	set_static("anka_scale_height", Vector2(model.rayleigh_height, model.mie_height) * 1000.0)
	for deck in ["cloud", "high"]:
		var wind: Vector2 = profile[deck + "_wind"] / float(profile[deck + "_height"])
		set_static("anka_%s_height" % deck, profile[deck + "_height"])
		set_static("anka_%s_wind" % deck, Vector3(wind.x, wind.y, profile[deck + "_life"]))
		set_static("anka_%s_yaw" % deck, profile[deck + "_yaw"])

	add_child(sun)
	environment.background_mode = Environment.BG_SKY
	environment.sky = Sky.new()
	if profile.even_sky:
		# Matt surfaces get the same light from half the edge, and the work of it falls to a quarter.
		environment.sky.radiance_size = Sky.RADIANCE_SIZE_128
		environment.sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	else:
		environment.sky.process_mode = Sky.PROCESS_MODE_REALTIME
	environment.sky.sky_material = sky_material
	# Diffuse and specular both sample the sky the player sees.
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = profile.tonemap_mode
	environment.tonemap_white = profile.tonemap_white
	environment.tonemap_agx_white = profile.tonemap_white
	environment.tonemap_agx_contrast = profile.tonemap_contrast
	# Distant geometry fades into the sky behind it.
	environment.fog_aerial_perspective = 0.0 if profile.distance > 0.0 else 1.0
	environment.fog_sky_affect = 0.0
	environment.fog_enabled = profile.distance > 0.0


## Shade where things meet and light that they throw at each other, out of what is on the screen: under cars and tables, in corners, below balconies. Without it a town is flat, however well its
## walls are lit. "full", "middle", or "light", which has none, and "both" for a second, finer shade besides. Nobody has it unasked: finish.gd asks for its places.
func depth(level: String) -> void:
	if not DEPTH.has(level): push_error("No such depth: " + level)
	var row: Dictionary = DEPTH.get(level, {})
	environment.ssao_enabled = row.has("shade")
	if row.has("shade"):
		environment.ssao_radius = row.shade[0]
		environment.ssao_intensity = row.shade[1]
		environment.ssao_detail = row.shade[2]
		environment.ssao_light_affect = row.shade[3]
	_thrown = row.thrown[1] if row.has("thrown") else 0.0
	if row.has("thrown"): environment.ssil_radius = row.thrown[0]
	_throw()


# It fades with the day and is off in the dark. A street lit by lamps looks the same without, and by night a card has the most to do.
func _throw() -> void:
	var share := smoothstep(0.02, 0.4, day)
	var wanted := _thrown * share if not _aboard else 0.0
	if environment.ssil_enabled != (wanted > 0.0): environment.ssil_enabled = wanted > 0.0
	if wanted > 0.0: environment.ssil_intensity = wanted


## While the eye sits in a car or a room that has light of its own. Light thrown by what is on the screen leaves dark specks there, where a bright pane meets a dim lining.
func aboard(sits: bool) -> void:
	if sits == _aboard: return
	_aboard = sits
	_throw()


## Cloud decks from tools/cloud_deck.py, with mipmaps. Either may be null.
func set_clouds(low: Texture2D, high: Texture2D = null) -> void:
	set_static("anka_cloud_map", low)
	set_static("anka_high_map", high)


## A photographed full deck. Without one an overcast sky is a plain grey, brighter overhead.
func set_overcast(map: Texture2D, frame: Vector3, mean := 0.3) -> void:
	set_static("anka_overcast_map", map)
	set_static("anka_overcast_drawn", map != null)
	set_static("anka_overcast_frame", frame)
	set_static("anka_overcast_mean", mean)


## Set a uniform that does not change with the weather on the sky and on
## every bound material.
func set_static(parameter: String, value: Variant) -> void:
	_static[parameter] = value
	sky_material.set_shader_parameter(parameter, value)
	for material in _still_there():
		material.set_shader_parameter(parameter, value)


func _still_there() -> Array:
	return _followers.map(func(one): return one.get_ref()).filter(func(material): return material != null)


## Keep another material that includes sky.gdshaderinc in step, for as long as somebody else holds it.
func bind(material: ShaderMaterial) -> void:
	_followers = _followers.filter(func(one): return one.get_ref() != null)
	_followers.append(weakref(material))
	for parameter in _static:
		material.set_shader_parameter(parameter, _static[parameter])


# What the meter reads: the light on the land, and the glow eight degrees up
# under the sun. The glow counts for three times the land at the most, so that
# exposure still opens steadily as the last band of it lingers.
func _metered(land: float, light: Vector3) -> float:
	if float(profile.glow_meter) <= 0.0: return land
	var flat := Vector2(light.x, light.z).normalized()
	var ratio := float(profile.glow_meter) / land \
			* Atmosphere.luminance(model.radiance(Vector3(flat.x * 0.9903, 0.1392, flat.y * 0.9903), light))
	return land * (1.0 + ratio / (1.0 + 0.33 * ratio))


func _solve() -> void:
	var s := sun_direction.y
	var state := Vector3(s, haze, cover)
	if absf(s - _solved.x) < 0.0004 and absf(haze - _solved.y) < 0.004 \
			and absf(cover - _solved.z) < 0.004:
		return
	_solved = state
	model.haze.x = haze * profile.haze_extinction
	direct = model.direct(s, profile.sun_size)
	skylight = model.skylight(sun_direction)
	if profile.distance > 0.0:
		var flat := Vector3(sun_direction.x, 0.0, sun_direction.z).normalized()
		_horizon.clear()
		for i in ROUND: _horizon.append(model.radiance((flat if flat else Vector3.BACK).rotated(Vector3.UP, i * PI / (ROUND - 1)) + Vector3.UP * 0.012, sun_direction))
	# Clouds keep the sun for longer than the ground below them, the higher
	# the longer, and what reaches them then has crossed the most air.
	for i in 3:
		var there := sin(asin(clampf(s, -1.0, 1.0)) + (i - 1) * 0.02)
		_cloud_light[i] = model.transmittance(profile.cloud_height * 0.001, there)
		_high_light[i] = model.transmittance(profile.high_height * 0.001, there)
	# Meter the clear sky at this hour, then hold a set exposure under cloud.
	var meter := Atmosphere.luminance(direct) + Atmosphere.luminance(skylight) \
			+ float(profile.night_meter)
	var range: Vector2 = profile.gain_range
	gain = clampf(pow(_metered(meter, sun_direction) / _reference, profile.adaptation - 1.0), range.x, range.y)
	gain *= lerpf(1.0, profile.overcast_gain, cover)
	var dark := float(profile.night_meter) * 2.0
	var bright := float(profile.night_meter) * 400.0
	if int(profile.twilight) == 2 and dark > 0.0:
		# Twilight falls by a near-constant factor per degree of sun.
		day = smoothstep(log(dark), log(bright), log(meter))
	else:
		day = smoothstep(dark, bright, meter)


## Cheap. Call every frame after setting the inputs.
func update_light() -> void:
	_solve()
	RenderingServer.global_shader_parameter_set(CLOCK, time)
	var open := (1.0 - cover) * (1.0 - cover)
	var level: float = profile.sun_gain * gain
	var peak := maxf(direct.x, maxf(direct.y, direct.z))
	sun_energy = level * peak * open * sun_access
	sun.visible = sun_energy > 0.001
	if peak > 0.0:
		var tint := direct / peak
		sun.light_color = Color(tint.x, tint.y, tint.z).linear_to_srgb()
	sun.light_energy = sun_energy
	var aim := Vector3(sun_direction.x, maxf(sun_direction.y, profile.min_shadow_elevation), sun_direction.z)
	if sun.is_inside_tree():
		# In the tropics it stands straight overhead at times.
		sun.look_at(sun.global_position - aim, Vector3.UP if Vector2(aim.x, aim.z).length() > 0.001 * aim.y else Vector3.FORWARD)
	var bounce: Vector2 = profile.bounce_energy
	var share: Vector2 = profile.sky_contribution
	# The sky and the land below it are all there is under cloud.
	if profile.even_sky: share.y = lerpf(1.0, share.y, (1.0 - cover) * (1.0 - cover))
	var exposure: Vector2 = profile.exposure
	if int(profile.twilight) == 2:
		# Ambient light is energy * (contribution * sky + (1 - contribution)
		# * fill). Blending those two settings makes the fill swell to twice
		# either end halfway. Blend the two products instead.
		var from_sky := lerpf(share.x * bounce.x, share.y, day)
		var from_fill := lerpf((1.0 - share.x) * bounce.x, 1.0 - share.y, day)
		environment.ambient_light_energy = from_sky + from_fill
		environment.ambient_light_sky_contribution = from_sky / (from_sky + from_fill) if from_sky + from_fill > 0.0 else share.x
	else:
		environment.ambient_light_sky_contribution = lerpf(share.x, share.y, day)
		environment.ambient_light_energy = lerpf(bounce.x, 1.0, day)
	environment.tonemap_exposure = lerpf(exposure.x, exposure.y, day) \
			* pow(clampf(local_level, 0.01, 1.0), (float(profile.adaptation) - 1.0) * day)
	var moonlight: Color = profile.moon_color
	var tint: Color = profile.overcast_tint
	moon_fill = Vector3(moonlight.r, moonlight.g, moonlight.b) * (float(profile.moon_sky) * 0.35 * (1.0 - day))
	var deck: float = Atmosphere.luminance(_cloud_light[1]) * maxf(sun_direction.y, 0.04) \
			* float(profile.overcast_transmission) + Atmosphere.luminance(skylight) * 0.5
	overcast_light = Vector3(tint.r, tint.g, tint.b) * (deck * level) + moon_fill * 0.6
	# What sunlit surroundings send back goes when clouds take the sun, and turns grey with them.
	var back := (profile.bounce_day as Color).srgb_to_linear()
	if cover > 0.0:
		var fair: float = profile.sun_gain * gain / lerpf(1.0, profile.overcast_gain, cover)
		var low: Vector3 = direct * (sun_access * maxf(sun_direction.y, 0.0))
		var left := Atmosphere.luminance(low * (level * open) + sky_light()) / maxf(Atmosphere.luminance((low + skylight) * fair + moon_fill), 1e-6)
		var dull: Vector3 = (profile.land as Vector3) * overcast_light
		dull *= back.get_luminance() / maxf(Atmosphere.luminance(dull), 1e-6)
		back = back.lerp(Color(dull.x, dull.y, dull.z), 1.0 - open) * left
	if profile.distance > 0.0:
		environment.fog_density = Atmosphere.luminance(model.ground_extinction()) * 0.001 * profile.distance
		var glow: Color = profile.night_glow
		var far := _toward() * level + (moon_fill * 0.9 + Vector3(glow.r, glow.g, glow.b) * 2.6) * (1.0 - day)
		far = far.lerp(overcast_light * 0.43, 1.0 - open)
		environment.fog_light_color = Color(far.x, far.y, far.z).linear_to_srgb()
	environment.ambient_light_color = (profile.bounce_night as Color).lerp(back.linear_to_srgb(), day)
	if _thrown > 0.0: _throw()


# The horizon where the eye looks, a mean over what a picture takes in.
func _toward() -> Vector3:
	var sum := Vector3.ZERO
	var sun_at := atan2(sun_direction.x, sun_direction.z)
	for off: float in [-0.4, 0.0, 0.4]:
		var turn := absf(angle_difference(sun_at, atan2(toward.x, toward.z) + off)) / PI * (ROUND - 1)
		var i := mini(int(turn), ROUND - 2)
		sum += _horizon[i].lerp(_horizon[i + 1], turn - i)
	return sum / 3.0


## What a white surface facing the sun, and a level one under the whole sky,
## would show after update_light(). Linear, in the units of light_energy.
func sun_light() -> Vector3:
	var c := sun.light_color.srgb_to_linear()
	return Vector3(c.r, c.g, c.b) * sun_energy


func sky_light() -> Vector3:
	return (skylight * (float(profile.sun_gain) * gain)).lerp(overcast_light, cover) + moon_fill


static func _scaled(lights: PackedVector3Array, by: float) -> PackedVector3Array:
	return PackedVector3Array([lights[0] * by, lights[1] * by, lights[2] * by])


# Whatever is set anew, the light probe is made again.
func _look_again() -> void:
	sky_material.set_shader_parameter("anka_sky_energy", sky_material.get_shader_parameter("anka_sky_energy"))


## Redraws the sky and its light probe. Call when the picture should
## change, not every frame: each call refreshes the radiance cubemap.
func update_sky() -> void:
	_solve()
	var elevation := asin(clampf(sun_direction.y, -1.0, 1.0))
	if absf(elevation - _drawn.x) > 0.0006 or absf(haze - _drawn.y) > 0.004:
		_drawn = Vector3(elevation, haze, 0.0)
		var moon: Vector3 = (profile.moon_direction as Vector3).normalized()
		lut_material.set_shader_parameter("sun_elevation", elevation)
		lut_material.set_shader_parameter("moon_elevation", asin(moon.y))
		lut_material.set_shader_parameter("haze", model.haze)
		lut.render_target_update_mode = SubViewport.UPDATE_ONCE
		lut_updates += 1
		# The picture may be drawn before the table is. Then shade would stay nearly black where nobody asks again.
		if not RenderingServer.frame_post_draw.is_connected(_look_again): RenderingServer.frame_post_draw.connect(_look_again, CONNECT_ONE_SHOT)
	var open := (1.0 - cover) * (1.0 - cover)
	var level: float = float(profile.sun_gain) * gain
	var night := 1.0 - day
	var moonlight: Color = profile.moon_color
	var glow: Color = profile.night_glow
	var moon_tint := Vector3(moonlight.r, moonlight.g, moonlight.b)
	var dynamic := {
		"anka_sun_dir": sun_direction,
		"anka_sky_energy": level,
		"anka_moon_light": moon_tint * (float(profile.moon_sky) * night * (1.0 - cover)),
		"anka_night": Vector3(glow.r, glow.g, glow.b) * night,
		"anka_sun_radiance": direct * (level * profile.sun_disc * open * sun_access),
		"anka_moon_radiance": moon_tint * (float(profile.moon_disc) * night * open),
		"anka_star_energy": profile.star_energy * night * open,
		"anka_rayleigh": model.rayleigh * 0.001,
		"anka_mie": (model.mie_extinction + Vector3.ONE * model.haze.x) * 0.001,
		"anka_overcast_yaw": time * profile.overcast_drift,
		"anka_cloud_amount": profile.cloud_amount * (1.0 - cover) if _static.get("anka_cloud_map") else 0.0,
		"anka_high_amount": profile.high_amount * (1.0 - cover) if _static.get("anka_high_map") else 0.0,
		"anka_overcast": cover,
		"anka_cloud_sun": _scaled(_cloud_light, level * open),
		"anka_high_sun": _scaled(_high_light, level * open),
		"anka_cloud_ambient": skylight * level + moon_fill,
		"anka_overcast_light": overcast_light,
	}
	var land := direct * (level * open * sun_access * maxf(sun_direction.y, 0.0)) + sky_light()
	sky_material.set_shader_parameter("anka_ground_radiance", (profile.land as Vector3) * land)
	var followers := _still_there()
	for parameter in dynamic:
		sky_material.set_shader_parameter(parameter, dynamic[parameter])
		for material in followers:
			material.set_shader_parameter(parameter, dynamic[parameter])
