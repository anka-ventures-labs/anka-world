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
	# Angstrom exponent: how much more it takes from blue than from red. 0 is
	# grey. City smoke has 1.2 to 1.6, sea salt and dust near 0.3.
	"aerosol_angstrom": 0.0,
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
	# How light that is scattered more than once is found. 1 is one tinted
	# term, good for clear air. 2 follows it off air, haze and ground, however
	# often, which is what whitens a hazy sky. Checked against photons counted
	# one by one at optical depths of 0.1 to 0.8: see README.md.
	"scattering": 1,
	# Reflectance of the land around, for 2.
	"ground": Vector3(0.21, 0.19, 0.16),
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
## Per km at the ground, red, green and blue.
var mie_scatter: Vector3
var mie_extinction: Vector3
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
## For scattering 2: extinction and scattering without the light that haze sends almost straight on, and what reaches air from all sides, by
## height and by the sine of the sun, in rows of HEIGHTS.
var thin_extinction: Vector3
var thin_scatter: Vector3
var again := PackedVector3Array()
const HEIGHTS := [0.0, 0.3, 0.8, 1.6, 3.0, 6.0, 12.0, 25.0, 60.0]
const SINES := 20
## Shallow aerosol layer: extinction per km at the ground, scale height in
## km and single-scatter albedo.
var haze := Vector3(0.0, 0.35, 0.92)


func _init(profile: Dictionary = {}) -> void:
	var p := DEFAULTS.merged(profile, true)
	planet_radius = p.planet_radius
	atmosphere_height = p.atmosphere_height
	rayleigh = p.rayleigh
	rayleigh_height = p.rayleigh_height
	# At 680, 550 and 440 nm, for which the numbers for clear air stand.
	mie_extinction = Vector3(pow(680.0 / 550.0, -p.aerosol_angstrom), 1.0, pow(440.0 / 550.0, -p.aerosol_angstrom)) * (p.aerosol_depth / p.mie_height)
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
	thin_extinction = mie_extinction
	thin_scatter = mie_scatter
	if int(p.scattering) == 2: _scatter_again(p.ground)


# Light that comes to a point from all sides, evenly spread, at each height and for each height of the sun: once scattered or off the land, and all that this
# lights in its turn. The second is a share of the light at every other height, so it is solved for all heights at once.
func _scatter_again(ground: Vector3) -> void:
	# Haze sends most light on within a few degrees. That much is as good as not scattered.
	var straight := 0.9 * mie_anisotropy * mie_anisotropy
	thin_extinction = mie_extinction - mie_scatter * straight
	thin_scatter = mie_scatter * (1.0 - straight)
	const UP := 6
	const ROUND := 4
	var count := HEIGHTS.size()
	# What the land gets of the light at each height.
	var under := PackedVector3Array()
	under.resize(count)
	for i in UP:
		var mu := (i + 0.5) / UP
		var way := _path(0.0, mu)
		for n in way.part.size(): _share(under, 0, way.y[n], way.part[n] * (TAU * mu / UP))
	var shares := PackedVector3Array()
	shares.resize(count * count)
	var ways := []
	for k in count:
		for i in UP:
			var way := _path(HEIGHTS[k], (i + 0.5) / UP * 2.0 - 1.0)
			ways.append(way)
			for n in way.part.size(): _share(shares, k * count, way.y[n], way.part[n] / UP)
			if way.lands:
				for m in count: shares[k * count + m] += way.end * ground * under[m] / (PI * UP)
	var solved := _inverse(shares, count)
	again.resize(count * SINES)
	for q in SINES:
		var s := sine(q)
		var sun := Vector3(sqrt(1.0 - s * s), s, 0.0)
		var land := transmittance(0.0, s, true) * ground * (s / PI) if s > 0.0 else Vector3.ZERO
		var first := PackedVector3Array()
		for k in count:
			var r: float = planet_radius + HEIGHTS[k]
			var sum := Vector3.ZERO
			for i in UP:
				var way: Dictionary = ways[k * UP + i]
				if way.lands: sum += way.end * land * ROUND
				for j in ROUND:
					var cosine: float = cos((j + 0.5) / ROUND * PI) * sqrt(1.0 - way.mu * way.mu) * sun.x + way.mu * s
					for n in way.part.size(): sum += way.part[n] * transmittance(way.y[n], clampf((r * s + way.t[n] * cosine) / (planet_radius + way.y[n]), -1.0, 1.0), true) * 0.0795775
			first.append(sum / (UP * ROUND))
		for k in count:
			var all := Vector3.ZERO
			for m in count: all += solved[k * count + m] * first[m]
			again[k * SINES + q] = all


# Steps along a line through the air: how high, how far, and what share of evenly spread light each sends back to its beginning.
func _path(h: float, mu: float) -> Dictionary:
	const PARTS := 12
	var r := planet_radius + h
	var under := r * r * (mu * mu - 1.0) + planet_radius * planet_radius
	var lands := mu < 0.0 and under > 0.0
	var top := planet_radius + atmosphere_height
	var reach := -r * mu - sqrt(under) if lands else -r * mu + sqrt(maxf(0.0, r * r * (mu * mu - 1.0) + top * top))
	var out := {"mu": mu, "lands": lands, "y": PackedFloat64Array(), "t": PackedFloat64Array(), "part": PackedVector3Array()}
	var optical := Vector3.ZERO
	var previous := 0.0
	for n in PARTS:
		var a := (n + 0.5) / PARTS
		var b := (n + 1.0) / PARTS
		var t := reach * a * a
		var dt := reach * b * b - previous
		previous = reach * b * b
		var y := maxf(0.0, sqrt(r * r + t * t + 2.0 * r * t * mu) - planet_radius)
		var air := rayleigh * exp(-y / rayleigh_height)
		var dust := exp(-y / mie_height)
		var extinction := air + thin_extinction * dust + ozone * maxf(0.0, 1.0 - absf(y - ozone_center) / ozone_width)
		out.y.append(y)
		out.t.append(t)
		out.part.append(_exp3(-(optical + extinction * dt * 0.5)) * (air + thin_scatter * dust) * dt)
		optical += extinction * dt
	out.end = _exp3(-optical)
	return out


# Between which two heights a point lies, and how much of each.
static func _share(to: PackedVector3Array, row: int, y: float, much: Vector3) -> void:
	var i := 0
	while i < HEIGHTS.size() - 2 and y > HEIGHTS[i + 1]: i += 1
	var v := clampf((y - HEIGHTS[i]) / (HEIGHTS[i + 1] - HEIGHTS[i]), 0.0, 1.0)
	to[row + i] += much * (1.0 - v)
	to[row + i + 1] += much * v


# Of one less `of`, for three colours at once. Gauss and Jordan. What is on the diagonal stays the largest, for no height sends back all it gets.
static func _inverse(of: PackedVector3Array, n: int) -> PackedVector3Array:
	var a := PackedVector3Array()
	var out := PackedVector3Array()
	for i in n * n:
		var one := Vector3.ONE if i / n == i % n else Vector3.ZERO
		a.append(one - of[i])
		out.append(one)
	for c in n:
		var by := Vector3.ONE / a[c * n + c]
		for m in n:
			a[c * n + m] *= by
			out[c * n + m] *= by
		for r in n:
			if r == c: continue
			var much := a[r * n + c]
			for m in n:
				a[r * n + m] -= much * a[c * n + m]
				out[r * n + m] -= much * out[c * n + m]
	return out


## Sines of the sun's height in the table: closer together near the horizon.
static func sine(k: int) -> float:
	var u := float(k) / (SINES - 1)
	return -0.2 + 1.2 * u * u


# The table between its places.
func _again(h: float, mu: float) -> Vector3:
	var u := sqrt(clampf((mu + 0.2) / 1.2, 0.0, 1.0)) * (SINES - 1)
	var k := mini(int(u), SINES - 2)
	var i := 0
	while i < HEIGHTS.size() - 2 and h > HEIGHTS[i + 1]: i += 1
	var v := clampf((h - HEIGHTS[i]) / (HEIGHTS[i + 1] - HEIGHTS[i]), 0.0, 1.0)
	var low := again[i * SINES + k].lerp(again[i * SINES + k + 1], u - k)
	return low.lerp(again[(i + 1) * SINES + k].lerp(again[(i + 1) * SINES + k + 1], u - k), v)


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
## to the local zenith is mu. Zero inside the planet's shadow. `thin` counts
## what haze sends almost straight on as light that arrives.
func transmittance(h: float, mu: float, thin := false) -> Vector3:
	var shadow := 1.0
	if mu < 0.0:
		var perigee := (planet_radius + h) * sqrt(maxf(0.0, 1.0 - mu * mu)) - planet_radius
		shadow = smoothstep(-2.0, 0.0, perigee)
		if shadow <= 0.0:
			return Vector3.ZERO
	var depth := rayleigh * _slant(h, mu, rayleigh_height) + (thin_extinction if thin else mie_extinction) * _slant(h, mu, mie_height) \
			+ Vector3.ONE * (haze.x * _slant(h, mu, haze.y)) \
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
	var follows := not again.is_empty()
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
		var extinction := rayleigh * air + thin_extinction * dust + Vector3.ONE * (mist + droplets) + ozone * gas
		var through := _exp3(-(optical + extinction * dt * 0.5))
		var lit := transmittance(h, mu_light, follows)
		var single := rayleigh * air * phase_r \
				+ mie_scatter * (dust * phase_m) + Vector3.ONE * (mist * haze.z * phase_h + droplets * phase_s)
		var diffuse := rayleigh * air + thin_scatter * dust + Vector3.ONE * (mist * haze.z)
		var bounced: Vector3
		if follows: bounced = _again(h, mu_light)
		else:
			diffuse *= 0.0795775 * multiple_scattering
			bounced = (transmittance(h + multiple_height, mu_light) * (1.0 - multiple_far)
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
			+ mie_extinction * exp(-eye_altitude / mie_height) + Vector3.ONE * haze.x
