extends RefCounted
## The time of day at a place. It passes faster than in life, and slower again while the sun is near the horizon, wherever and in whatever season that is.
##
##   var clock := Clock.new(21.03, 11.4)        # latitude and the sun's declination, degrees
##   clock.step(dt)
##   rig.sun_direction = clock.sun()
##
## Hours are solar: at 12 the sun is highest. Clocks on the wall differ by the place's longitude and season.

const Atmosphere := preload("atmosphere.gd")

var latitude: float
var declination: float
var hour := 12.0
## Minutes that a day would last at full pace. The slow hours come on top.
var minutes := 72.0
## Share of that pace while the sun is within `edge` degrees of the horizon.
var slow := 0.33
var edge := 4.5
## The player holds the time.
var held := false


func _init(at := 0.0, sun := 0.0, from := 12.0) -> void:
	latitude = at
	declination = sun
	hour = from


## The sun's declination on a day of the year, 1 to 365.
static func season(day: int) -> float:
	return rad_to_deg(asin(0.39779 * cos(deg_to_rad(0.98565 * (day + 10) + 1.914 * sin(deg_to_rad(0.98565 * (day - 2)))))) * -1.0)


func sun() -> Vector3:
	return Atmosphere.sun_direction(latitude, hour, declination)


func pace() -> float:
	var height := rad_to_deg(asin(clampf(sun().y, -1.0, 1.0)))
	return lerpf(slow, 1.0, smoothstep(edge, edge * 2.4, absf(height)))


func step(dt: float) -> void:
	if held: return
	hour = fposmod(hour + dt * 24.0 / (minutes * 60.0) * pace(), 24.0)


## Hours of sunrise and sunset, or nothing where the sun does neither that day.
func edges() -> PackedFloat32Array:
	var c := -tan(deg_to_rad(latitude)) * tan(deg_to_rad(declination))
	if absf(c) >= 1.0: return PackedFloat32Array()
	var half := rad_to_deg(acos(c)) / 15.0
	return PackedFloat32Array([12.0 - half, 12.0 + half])


## Hours whose light is worth a visit: just after sunrise, morning, noon, low sun, sunset, dusk, night.
func moments() -> PackedFloat32Array:
	var e := edges()
	if e.is_empty(): return PackedFloat32Array([6.0, 9.0, 12.0, 15.0, 18.0, 21.0])
	var out := PackedFloat32Array([e[0] + 0.4, (e[0] + 12.0) * 0.5, 12.0, e[1] - 0.55, e[1] - 0.18, e[1] + 0.33, e[1] + 2.9])
	# On short days and in long nights they may fall over each other or past midnight.
	for i in out.size(): out[i] = fposmod(out[i], 24.0)
	out.sort()
	return out


## On to the next of them.
func next() -> void:
	for at in moments():
		if at > hour + 0.02:
			hour = at
			return
	hour = moments()[0]


func words() -> String:
	var m := roundi(hour * 60.0) % 1440
	return "%02d:%02d" % [m / 60, m % 60]
