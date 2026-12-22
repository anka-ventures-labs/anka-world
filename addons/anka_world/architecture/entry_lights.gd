extends Node3D
## Light fittings over entrance doors, and the light they give after dark.
##
## Each door gets a slim linear fitting on the band above its leaf and one
## omni light a step in front of it, which casts shadows near the viewer
## when the style gives a `shadow_range`. The fittings of a section
## are one mesh; whether a fitting is in use is in its vertex alpha, so a
## house whose people are out stays dark. Lights fade out with distance by
## the engine's own light fade. See README.md for the door record.

const Kit := preload("kit.gd")

const DEFAULTS := {
	"bar": [0.72, 0.045, 0.085],  # width, height, depth of the fitting
	"color": "ffc890",
	"energy": 2.4,                # omni energy at full night
	"reach": 6.0,                 # omni range, metres
	"fade_begin": 85.0,
	"fade_length": 35.0,
	"dusk": [0.25, 0.7],          # night level where lights come on, fully on
	"away": 0.14,                 # share of doors left dark
	"shadow_range": 0.0,          # lights nearer than this cast shadows; 0 for none
}

var lights: Array[OmniLight3D] = []
var _seeds := PackedFloat32Array()
var _style := {}
var _level := -1.0
## Fittings in this node, lit or not.
var fittings := 0


static func profile(style: Dictionary) -> Dictionary:
	return DEFAULTS.merged(style, true)


static func in_use(door: Dictionary, p: Dictionary) -> bool:
	return door.seed >= p.away


## doors: records with at, yaw, width, height, recess and seed.
## material: one fitting.gdshader material shared by every section.
func setup(doors: Array, style: Dictionary, material: Material) -> void:
	_style = profile(style)
	var kit := Kit.new()
	var tint := Color.html(_style.color)
	for door in doors:
		var frame := Transform3D(Basis(Vector3.UP, door.yaw), Vector3(door.at[0], door.at[1], door.at[2]))
		var on := in_use(door, _style)
		var half: float = minf(_style.bar[0], door.width * 0.7) * 0.5
		var foot: float = door.height + 0.015
		var wall: float = -door.recess
		# A dark housing with the lit strip let into its underside.
		kit.block(frame, Vector3(-half, foot, wall), Vector3(half, foot + _style.bar[1], wall + _style.bar[2]), Color(0.05, 0.05, 0.052, 0.0), Kit.LOW_Z)
		kit.block(frame, Vector3(-half + 0.02, foot - 0.006, wall + 0.012), Vector3(half - 0.02, foot, wall + _style.bar[2] - 0.012), Color(1, 1, 1, 1.0 if on else 0.02), Kit.HIGH_Y)
		fittings += 1
		if not on:
			continue
		var light := OmniLight3D.new()
		light.position = frame * Vector3(0.0, door.height - 0.12, 0.42)
		light.omni_range = _style.reach
		light.omni_attenuation = 1.4
		light.light_color = tint
		light.light_energy = 0.0
		light.light_specular = 0.35
		# Without a shadow the light crosses whatever stands beside the door.
		light.shadow_enabled = _style.shadow_range > 0.0
		light.distance_fade_shadow = _style.shadow_range
		light.distance_fade_enabled = true
		light.distance_fade_begin = _style.fade_begin
		light.distance_fade_length = _style.fade_length
		light.visible = false
		add_child(light)
		lights.append(light)
		_seeds.append(door.seed)
	if kit.is_empty():
		return
	var node := MeshInstance3D.new()
	node.name = "Fittings"
	node.mesh = kit.mesh()
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = _style.fade_begin + _style.fade_length + 60.0
	add_child(node)


## How bright a fitting burns at a night level from 0 (day) to 1. Each
## comes on at its own moment in the dusk window, as photocells do.
static func burn(night: float, seed: float, p: Dictionary) -> float:
	var late: float = (p.dusk[1] - p.dusk[0]) * 0.45 * seed
	return smoothstep(p.dusk[0] + late, p.dusk[0] + late + 0.12, night)


func set_night(night: float) -> void:
	if is_equal_approx(night, _level):
		return
	_level = night
	for i in lights.size():
		var share := burn(night, _seeds[i], _style)
		lights[i].light_energy = _style.energy * share
		lights[i].visible = share > 0.001


## Lights that are on and in a visible part of the scene.
func lit() -> int:
	var n := 0
	for light in lights:
		if light.visible and light.is_visible_in_tree():
			n += 1
	return n
