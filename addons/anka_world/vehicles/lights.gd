extends Node3D
## What a car's lamps show and throw. Finishes named drl, beam, tail, turn-fl, turn-fr, turn-rl, turn-rr and in-strip are its lamps
## (bodywork.gd). Where there is a `brake` the tail does not brake, `turn-l` and `turn-r` are lamps of a whole side, and `reverse` is white. The sheet's "lights" says where the light starts:
##   beam  {at, reach, low}        between the headlamps, and how far ahead and how high the cut-off meets the road
##   glow  {front, rear}           right-hand corner lamps, for the amber on the road beside them. The left is its mirror image
##   own_turns ["f", "r"]          ends whose indicators are lamps of their own, dark until they blink. Otherwise the daytime or tail lamp blinks
##   saloon ["floor", "seat"]      a bus by night: its finish `saloon` is a lamp then, which lights these finishes
##   day false                     a car from before daytime lamps: drl, and by day the tail lamps, are off

const Surroundings := preload("../surroundings.gd")
const LOW_BEAM := 506.0 / PI
const IN_RAIN := 32.0 / PI
const AMBER := Color(1.0, 0.36, 0.02)
const WHITE := Color(0.96, 0.98, 1.0)
# The picture's tone curve (AgX) turns a pure red lamp orange: 216, 48, 0 on the screen. This much blue brings it back to the red of tail lamps.
const RED := Color(1.0, 0.0, 0.24)
# Lamps over the seats of a bus, and how light a white card is under them.
const SALOON := {"lamp": 3.0, "card": 2.0}
const LINE := Color(1.0, 0.42, 0.16)
# An indicator's beat, and how much of it is lit. The rules allow 60 to 120 a minute.
const BEAT := 0.78
const LIT := 0.425

## Only with `throws` and a `beam` in the sheet.
var beam: SpotLight3D
var bounce: OmniLight3D
var glows := {}
## What the last sync showed, each lamp's power and colour, for tests and for the cabin.
var lit := {}
## True while an indicator is lit, for its tick.
var ticking := false
## Whether it goes backwards. Set it before sync().
var back := false
## Corners whose lamps are broken: "fl", "fr", "rl", "rr".
var out := {}
var _clock := 0.0
var _own := []
var _saloon := []
var _day := true
static var _pattern: ImageTexture


# How a low beam spreads: a sharp cut-off that rises to the kerb side, brightest just under it.
static func pattern() -> Image:
	var image := Image.create(256, 256, false, Image.FORMAT_RGB8)
	for j in 256:
		var y := j / 128.0 - 1.0
		for i in 256:
			var x := i / 128.0 - 1.0
			var cut := smoothstep(-0.033, 0.052, y + 0.058 + 0.05 * x)
			var value := sqrt((0.045 + 0.955 * cut) * (0.47 + 0.53 * exp(-4 * x * x - 7 * y * y)))
			image.set_pixel(i, j, Color(value, value, value))
	image.generate_mipmaps()
	return image


## `kerb` is 1 where people drive on the right. Rows of a crowd of cars leave `throws` off: their lamps shine, but light nothing.
func setup(plan: Dictionary, kerb := 1, throws := true) -> void:
	_own = plan.get("own_turns", [])
	_day = plan.get("day", true)
	_saloon = plan.get("saloon", [])
	if not throws: return
	if plan.has("beam"): _throw(plan.beam, kerb)
	for end in plan.get("glow", {}):
		for side in ["l", "r"]:
			var at: Array = plan.glow[end]
			var glow := OmniLight3D.new()
			glow.light_color = AMBER
			glow.light_energy = 0.06
			# A point's mirror image on the paint is not the lamp's.
			glow.light_specular = 0.0
			glow.omni_range = 2.4
			glow.position = Vector3(-at[0] if side == "l" else at[0], at[1], at[2])
			glow.visible = false
			add_child(glow)
			glows[end.left(1) + side] = glow


func _throw(plan: Dictionary, kerb: int) -> void:
	var from := Vector3(plan.at[0], plan.at[1], plan.at[2])
	beam = SpotLight3D.new()
	add_child(beam)
	beam.position = from
	beam.rotation.x = atan2(plan.low - from.y, plan.reach + from.z)
	beam.spot_angle = rad_to_deg(0.59)
	beam.spot_range = 84.0
	beam.spot_attenuation = 1.24
	beam.spot_angle_attenuation = 2.0
	beam.light_color = Color("f4f8ff")
	if not _pattern: _pattern = ImageTexture.create_from_image(pattern())
	beam.light_projector = _pattern if kerb == 1 else _mirrored()
	beam.shadow_enabled = true
	beam.visible = false
	bounce = OmniLight3D.new()
	add_child(bounce)
	bounce.position = Vector3(0, 1.28, 0)
	bounce.light_specular = 0.3
	bounce.omni_range = 3.2
	bounce.omni_attenuation = 1.0
	bounce.visible = false


static func _mirrored() -> ImageTexture:
	var image := pattern()
	image.clear_mipmaps()
	image.flip_x()
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## `awake` with somebody at the wheel. `turn` is -1 left, 1 right, 2 both, 0 none. `daylight` from 0 at night to 1.
## `mode`: 0 by itself, 1 on, 2 off.
func sync(body, dt: float, awake: bool, slowing: bool, turn: int, daylight: float, rain: float, mode := 0, inside := false) -> void:
	_clock = fmod(_clock + dt, BEAT) if turn else 0.0
	ticking = turn != 0 and _clock < LIT
	var night := 1.0 - daylight
	var power := LOW_BEAM * night + IN_RAIN * rain
	if mode == 1: power = maxf(power, LOW_BEAM * 0.35)
	elif mode == 2: power = 0.0
	var burns := awake and power > 0.001
	var shows := burns or (awake and _day)
	lit = {
		"drl": [2.2 if shows else 0.0, WHITE],
		"beam": [5.0 if burns else 0.0, WHITE],
		"tail": [2.4 if slowing and not body.finishes.has("brake") else (0.6 if shows else 0.0), RED],
		"brake": [2.6 if slowing else 0.0, RED],
		"reverse": [2.4 if back else 0.0, WHITE],
	}
	for side in ["l", "r"]:
		var on := ticking and (turn == 2 or turn == (-1 if side == "l" else 1))
		# The daytime lamp gives way to the indicator while it is signalling.
		lit["turn-f" + side] = [3.0, AMBER] if on else ([0.0, AMBER] if "f" in _own else lit.drl)
		lit["turn-r" + side] = [3.0, AMBER] if on else ([0.0, AMBER] if "r" in _own else lit.tail)
		lit["turn-" + side] = [3.0 if on else 0.0, AMBER]
		for end in ["f", "r"]:
			if glows.has(end + side): glows[end + side].visible = on and not out.has(end + side)
	lit["in-strip"] = [0.9 if awake else 0.0, LINE]
	if _saloon:
		var over := smoothstep(0.05, 0.6, night) if awake else 0.0
		lit.saloon = [SALOON.lamp * over, WHITE]
		body.lamplight(_saloon, Vector3(0.93, 0.97, 1.0) * SALOON.card * over)
	for lamp in lit: body.light(lamp, lit[lamp][0], lit[lamp][1])
	if not beam: return
	var left := (0.0 if out.has("fl") else 0.5) + (0.0 if out.has("fr") else 0.5)
	beam.visible = burns and left > 0.0
	if burns: beam.light_energy = power * left
	# The cabin lights itself, by its line and screen. This is what leaves it.
	bounce.visible = awake and not inside and night > 0.001
	if bounce.visible:
		bounce.light_cull_mask = 1 | Surroundings.LAYER
		bounce.light_color = Color("ffd6bb").lerp(Color("d2e2ff"), daylight)
		bounce.light_energy = 1.4 * night / PI


## What the light line and the screen shed on the cabin. `page` is how light the screen's picture is, 1 for white.
func inside_glow(cabin, awake: bool, daylight: float, page: float) -> void:
	cabin.glow(Vector3(LINE.r, LINE.g, LINE.b) * (lerpf(1.3, 0.25, daylight) if awake else 0.0), Vector3(0.93, 0.97, 1.0) * page)
