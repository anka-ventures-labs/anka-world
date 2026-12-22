extends Node3D
## The light that lit rooms give the street.
##
## A lamp-lit room behind glass is a bright rectangle, and what stands in
## front of it is lit by that rectangle: a warm pool on the paving, a glow
## under the soffit above, the inside of a reveal. Each lit stretch of a
## run becomes one light on the glass, facing out, whose strength is the
## radiance the panes themselves show times their area, so glass and
## ground agree. By default that is a spot light with a cosine lobe, which
## carries the same flux as the rectangle and is exact from a few window
## widths away. `kind: "area"` makes it the rectangle itself, right at any
## distance and about ten times the cost per lit pixel.
## See README.md for the `room` a pane carries.

const DEFAULTS := {
	# What a lit pane sends out, by the fraction its record carries: a pane
	# uses the last row whose `above` it reaches, and gives no light below
	# the first. Scene linear units, the glass shader's own.
	"rooms": [{"above": 0.525, "radiance": [0.29, 0.152, 0.063]}],
	"kind": "spot",             # or "area"
	"reach": 8.0,               # metres a light is counted to
	"offset": 0.07,             # in front of the glass, clear of its frame
	"set_back": 0.35,           # a shadowless spot stands this far inside
	"bridge": 0.45,             # widest joint one light spans
	"max_span": 6.5,            # widest stretch one light stands for
	"min_area": 1.2,            # square metres of glass worth a light
	"levels": 2,                # storeys from the ground that light the street
	"screened": 0.4,            # share that passes a screen hung in front
	"specular": 0.5,
	"fade_begin": 45.0,
	"fade_length": 15.0,
	"shadow_range": 0.0,        # lights nearer than this cast shadows; 0 for none
	"dusk": [0.0, 1.0],         # night level where room lamps start, are all on
}

var lights: Array[Light3D] = []
var _base := PackedFloat32Array()
var _style := {}
var _level := -1.0
## Square metres of lit glass the lights stand for.
var glass_area := 0.0


static func profile(style: Dictionary) -> Dictionary:
	return DEFAULTS.merged(style, true)


## What a pane with this room fraction sends out, or black.
static func radiance(room: float, p: Dictionary) -> Color:
	var out := Color(0, 0, 0)
	for row in p.rooms:
		if room >= row.above:
			out = Color(row.radiance[0], row.radiance[1], row.radiance[2])
	return out


## The lit stretches of a run, in its own metres: each a rectangle on the
## glass face (`at`, from the run's origin) and the mean radiance of its
## glass (`radiance`). Neighbouring lit panes of one height share a
## stretch up to `max_span`; a dark pane, a leaf or a wide pier ends it.
static func stretches(run: Dictionary, p: Dictionary) -> Array:
	var out := []
	if int(run.get("level", 0)) >= int(p.levels):
		return out
	var open := {}
	for e in run.elements:
		var glow := Color(0, 0, 0)
		if e.kind == "glass":
			glow = radiance(e.get("room", 0.0), p)
		if glow.r + glow.g + glow.b <= 0.0:
			if not open.is_empty():
				out.append(open)
				open = {}
			continue
		var pane := Rect2(e.u[0], e.v[0], e.u[1] - e.u[0], e.v[1] - e.v[0])
		var area := pane.get_area()
		if not open.is_empty():
			var at: Rect2 = open.at
			if pane.position.x - at.end.x < p.bridge and absf(pane.position.y - at.position.y) < 0.006 \
					and absf(pane.end.y - at.end.y) < 0.006 and pane.end.x - at.position.x <= p.max_span:
				open.at = at.merge(pane)
				open.sum += glow * area
				open.glass += area
				continue
			out.append(open)
		open = {"at": pane, "sum": glow * area, "glass": area}
	if not open.is_empty():
		out.append(open)
	var kept := []
	for s in out:
		if s.glass < p.min_area:
			continue
		# Joints between panes are dark: spread the glass over the stretch.
		var mean: Color = s.sum / s.at.get_area()
		kept.append({"at": s.at, "radiance": mean, "glass": s.glass})
	return kept


## runs: run records whose glass elements carry `room`. Records without it
## give no light, so an older bake draws as it did.
func setup(runs: Array, style: Dictionary) -> void:
	_style = profile(style)
	for run in runs:
		var frame := Transform3D(Basis(Vector3.UP, run.yaw), Vector3(run.at[0], run.at[1], run.at[2]))
		var screened: bool = run.get("screened", false)
		for s in stretches(run, _style):
			var at: Rect2 = s.at
			var glow: Color = s.radiance
			var peak := maxf(glow.r, maxf(glow.g, glow.b))
			var share: float = _style.screened if screened else 1.0
			var shadows: bool = _style.shadow_range > 0.0
			var light: Light3D
			# Clear of the frame where shadows are cast, else set back into
			# the room so that nothing on the wall stands against the source.
			var out: float = _style.offset if shadows else -_style.set_back
			if _style.kind == "area":
				var area := AreaLight3D.new()
				area.area_size = at.size
				area.area_range = _style.reach
				area.area_attenuation = 2.0
				area.area_normalize_energy = false
				light = area
				out = _style.offset
				# The renderer's unit of light is pi units of radiance.
				_base.append(peak / PI * share)
			else:
				# The same flux through a cosine lobe: exact from a few
				# window widths away, and a tenth of the cost.
				var spot := SpotLight3D.new()
				spot.spot_range = _style.reach - minf(out, 0.0)
				spot.spot_attenuation = 2.0
				spot.spot_angle = 89.0
				spot.spot_angle_attenuation = 1.0
				light = spot
				_base.append(peak * at.get_area() / PI * share)
			if screened:
				out = minf(out, 0.012)
			# A light shines along its own -Z; a run faces its +Z.
			light.transform = frame * Transform3D(Basis(Vector3.UP, PI),
				Vector3(at.get_center().x, at.get_center().y, out))
			# Light3D takes sRGB. Keep energy and the measured pane radiance linear.
			light.light_color = Color(glow.r / peak, glow.g / peak, glow.b / peak).linear_to_srgb()
			light.light_energy = 0.0
			light.light_specular = _style.specular
			light.shadow_enabled = shadows
			light.distance_fade_enabled = true
			light.distance_fade_begin = _style.fade_begin
			light.distance_fade_length = _style.fade_length
			light.distance_fade_shadow = _style.shadow_range
			light.visible = false
			add_child(light)
			lights.append(light)
			glass_area += s.glass


## How much of their night strength room lamps give at a night level from
## 0 (day) to 1. Pass the level the glass itself is drawn with: a glass
## shader mixes its lamp-lit room in by that level, so this is a line.
static func burn(night: float, p: Dictionary) -> float:
	return clampf(inverse_lerp(p.dusk[0], p.dusk[1], night), 0.0, 1.0)


func set_night(night: float) -> void:
	if is_equal_approx(night, _level):
		return
	_level = night
	var share := burn(night, _style)
	for i in lights.size():
		lights[i].light_energy = _base[i] * share
		lights[i].visible = share > 0.004


## Lights that are on and in a visible part of the scene.
func lit() -> int:
	var n := 0
	for light in lights:
		if light.visible and light.is_visible_in_tree():
			n += 1
	return n
