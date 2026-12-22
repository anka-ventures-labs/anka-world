extends RefCounted
## Clear-sky model shared by the light rig and its tests. No renderer, scene
## or project data. Y is up. Kilometres inside, like sky_lut.gdshader, which
## must stay in step with this file.
##
## Radiance is returned for unit irradiance outside the atmosphere, times pi.
## A white surface facing an unattenuated light then has radiance one, which
## is how Godot treats a light of energy one.

const STEPS := 24
const LUMA := Vector3(0.2126, 0.7152, 0.0722)

## Versioned defaults. A region overrides only what differs.
const DEFAULTS := {
	"version": 1,
	"planet_radius": 6360.0,
	"atmosphere_height": 100.0,
	"rayleigh": Vector3(0.005802, 0.013558, 0.0331),
	"rayleigh_height": 8.0,
	# Vertical aerosol optical depth near 550 nm, as reported by sun
	# photometers. 0.05 is very clear air and 0.3 a hazy day.
	"aerosol_depth": 0.1,
	"aerosol_albedo": 0.93,
	"mie_height": 1.2,
	"mie_anisotropy": 0.8,
	"ozone": Vector3(0.00065, 0.001881, 0.000085),
	"ozone_center": 25.0,
	"ozone_width": 15.0,
	# Fine droplets some 20 km up: vertical optical depth, height and half
	# thickness in km. Quiet years have 0.005, years after a large eruption
	# 0.1 or more. They catch the reddened sun after it has set, which over
	# blue twilight reads as violet. Left out of transmittance().
	"stratosphere_depth": 0.0,
	"stratosphere_height": 20.0,
	"stratosphere_width": 5.0,
	"multiple_scattering": 0.25,
	# Second-order light comes from air this many km higher, which stays
	# sunlit and less reddened after the ground has lost the sun.
	"multiple_height": 14.0,
	# A small share comes from far higher, and is what keeps the low sky
	# from going black in twilight, when nothing below 20 km sees the sun.
	"multiple_far_height": 36.0,
	"multiple_far": 0.03,
	"eye_altitude": 0.01,
}

var planet_radius: float
var atmosphere_height: float
var rayleigh: Vector3
var rayleigh_height: float
var mie_scatter: float
var mie_extinction: float
var mie_height: float
var mie_anisotropy: float
var ozone: Vector3
var ozone_center: float
var ozone_width: float
var stratosphere_scatter: float
var stratosphere_height: float
var stratosphere_width: float
var multiple_scattering: float
var multiple_height: float
var multiple_far_height: float
var multiple_far: float
var multiple_tint: Vector3
var eye_altitude: float
## Shallow aerosol layer: extinction per km at the ground, scale height in
## km and single-scatter albedo.
var haze := Vector3(0.0, 0.35, 0.92)


func _init(profile: Dictionary = {}) -> void:
	var p := DEFAULTS.merged(profile, true)
	planet_radius = p.planet_radius
	atmosphere_height = p.atmosphere_height
	rayleigh = p.rayleigh
	rayleigh_height = p.rayleigh_height
	mie_extinction = p.aerosol_depth / p.mie_height
	mie_scatter = mie_extinction * p.aerosol_albedo
	mie_height = p.mie_height
	mie_anisotropy = p.mie_anisotropy
	ozone = p.ozone
	ozone_center = p.ozone_center
	ozone_width = p.ozone_width
	stratosphere_height = p.stratosphere_height
	stratosphere_width = p.stratosphere_width
	stratosphere_scatter = p.stratosphere_depth / p.stratosphere_width
	multiple_scattering = p.multiple_scattering
	multiple_height = p.multiple_height
	multiple_far_height = p.multiple_far_height
	multiple_far = p.multiple_far
	multiple_tint = rayleigh / rayleigh.dot(LUMA)
	eye_altitude = p.eye_altitude


## Unit vector to the sun. X east, Y up, Z south. Hour is local solar time.
static func sun_direction(latitude: float, hour: float, declination := 0.0) -> Vector3:
	var h := (hour - 12.0) * PI / 12.0
	var lat := deg_to_rad(latitude)
	var dec := deg_to_rad(declination)
	return Vector3(
		-cos(dec) * sin(h),
		sin(lat) * sin(dec) + cos(lat) * cos(dec) * cos(h),
		sin(lat) * cos(dec) * cos(h) - cos(lat) * sin(dec))


static func luminance(c: Vector3) -> float:
	return c.dot(LUMA)


func _chapman(x: float, mu: float) -> float:
	var c := sqrt(0.5 * PI * x)
	return c / ((c - 1.0) * mu + 1.0)


func _slant(h: float, mu: float, scale: float) -> float:
	var r := planet_radius + h
	var ahead := scale * exp(-h / scale) * _chapman(r / scale, absf(mu))
	if mu >= 0.0:
		return ahead
	var perigee := maxf(r * sqrt(maxf(0.0, 1.0 - mu * mu)) - planet_radius, -2.0)
	var chord := 2.0 * scale * exp(-perigee / scale) \
			* sqrt(0.5 * PI * (planet_radius + perigee) / scale)
	return maxf(0.0, chord - ahead)


func _ozone_path(h: float, mu: float) -> float:
	var s := (planet_radius + h) * sqrt(maxf(0.0, 1.0 - mu * mu)) / (planet_radius + ozone_center)
	if s >= 1.0:
		return 0.0
	var above := 1.0 - smoothstep(ozone_center - ozone_width, ozone_center + ozone_width, h)
	return ozone_width / maxf(sqrt(1.0 - s * s), 0.04) * (above if mu >= 0.0 else 2.0 - above)


static func _exp3(v: Vector3) -> Vector3:
	return Vector3(exp(v.x), exp(v.y), exp(v.z))


## Fraction of light reaching altitude h (km) from a source whose cosine
## to the local zenith is mu. Zero inside the planet's shadow.
func transmittance(h: float, mu: float) -> Vector3:
	var shadow := 1.0
	if mu < 0.0:
		var perigee := (planet_radius + h) * sqrt(maxf(0.0, 1.0 - mu * mu)) - planet_radius
		shadow = smoothstep(-2.0, 0.0, perigee)
		if shadow <= 0.0:
			return Vector3.ZERO
	var grey := mie_extinction * _slant(h, mu, mie_height) + haze.x * _slant(h, mu, haze.y)
	var depth := rayleigh * _slant(h, mu, rayleigh_height) + Vector3.ONE * grey \
			+ ozone * _ozone_path(h, mu)
	return shadow * _exp3(-depth)


## Sky radiance toward the unit vector view for a light at the unit vector
## light. Looking below the horizon returns the horizon value.
func radiance(view: Vector3, light: Vector3) -> Vector3:
	if view.y < 0.0:
		view = Vector3(view.x, 0.0, view.z).normalized()
	var r0 := planet_radius + eye_altitude
	var mu := view.y
	var top := atmosphere_height - eye_altitude
	var reach := -r0 * mu + sqrt(r0 * r0 * mu * mu
			+ top * (2.0 * planet_radius + atmosphere_height + eye_altitude))
	var cosine := view.dot(light)
	var g := mie_anisotropy
	var phase_r := 0.0596831 * (1.0 + cosine * cosine)
	var phase_m := 0.0795775 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * cosine, 1.5)
	var phase_h := 0.0795775 * 0.36 / pow(1.64 - 1.6 * cosine, 1.5)
	var phase_s := 0.0795775 * 0.51 / pow(1.49 - 1.4 * cosine, 1.5)
	var optical := Vector3.ZERO
	var sum := Vector3.ZERO
	var previous := 0.0
	for i in STEPS:
		var a := (i + 0.5) / STEPS
		var b := (i + 1.0) / STEPS
		var t := reach * a * a
		var edge := reach * b * b
		var dt := edge - previous
		previous = edge
		var lift := t * t + 2.0 * r0 * t * mu
		var r := sqrt(r0 * r0 + lift)
		var h := maxf(0.0, (eye_altitude * (2.0 * planet_radius + eye_altitude) + lift)
				/ (r + planet_radius))
		var mu_light := clampf((r0 * light.y + t * cosine) / r, -1.0, 1.0)
		var air := exp(-h / rayleigh_height)
		var dust := exp(-h / mie_height)
		var mist := haze.x * exp(-h / haze.y)
		var gas := maxf(0.0, 1.0 - absf(h - ozone_center) / ozone_width)
		var droplets := stratosphere_scatter * maxf(0.0, 1.0 - absf(h - stratosphere_height) / stratosphere_width)
		var extinction := rayleigh * air + Vector3.ONE * (mie_extinction * dust + mist + droplets) + ozone * gas
		var through := _exp3(-(optical + extinction * dt * 0.5))
		var lit := transmittance(h, mu_light)
		var single := rayleigh * air * phase_r \
				+ Vector3.ONE * (mie_scatter * dust * phase_m + mist * haze.z * phase_h + droplets * phase_s)
		var diffuse := (rayleigh * air + Vector3.ONE * (mie_scatter * dust + mist * haze.z)) \
				* (0.0795775 * multiple_scattering)
		var bounced := (transmittance(h + multiple_height, mu_light) * (1.0 - multiple_far)
				+ transmittance(h + multiple_far_height, mu_light) * multiple_far) * multiple_tint
		sum += through * (lit * single + bounced * diffuse) * dt
		optical += extinction * dt
	return sum * PI


## Light at the observer from a disc of the given angular radius whose
## centre has sine of elevation sin_elevation. The disc sets gradually.
func direct(sin_elevation: float, angular_radius := 0.00465) -> Vector3:
	var above := smoothstep(-angular_radius, angular_radius, sin_elevation)
	return transmittance(eye_altitude, maxf(sin_elevation, 0.0)) * above


## Cosine-weighted mean sky radiance: the light on level ground divided
## by pi. Six directions on one side of the sun's azimuth stand for the
## hemisphere. None can come nearer the sun than about eighteen degrees,
## so the estimate does not jump as the solar aureole passes a sample.
func skylight(light: Vector3) -> Vector3:
	var flat := Vector3(light.x, 0.0, light.z)
	var ahead := flat.normalized() if flat.length_squared() > 1e-8 else Vector3.BACK
	var side := Vector3(ahead.z, 0.0, -ahead.x)
	var sum := Vector3.ZERO
	# Rings of equal cosine-weighted area.
	for up: float in [0.40825, 0.70711, 0.91287]:
		var out := sqrt(1.0 - up * up)
		for turn: float in [PI * 0.25, PI * 0.75]:
			sum += radiance((ahead * cos(turn) + side * sin(turn)) * out + Vector3.UP * up, light)
	return sum / 6.0


## Extinction per km near the ground, for aerial perspective.
func ground_extinction() -> Vector3:
	return rayleigh * exp(-eye_altitude / rayleigh_height) \
			+ Vector3.ONE * (mie_extinction * exp(-eye_altitude / mie_height) + haze.x)
