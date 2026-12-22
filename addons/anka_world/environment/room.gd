extends Node3D
## A lit room from one record: the light that bounces in it, the lamps that
## hang in it and how far an eye adapts on stepping inside. The record is
## plain data in the place's own frame, so the same room can stand anywhere,
## turned any way. An adapter adds the meshes, calls build() and then
## update() every frame. See README.md for the record.

const Bounce := preload("bounce.gd")

const DEFAULTS := {
	"version": 1,
	# See bounce.gd DEFAULTS. boxes are required.
	"bounce": {},
	# Metres from the first box at which the room is switched off.
	"reach": 90.0,
	# The enclosed part, and how far inside its edge an eye has adapted.
	"inside": {"low": [-4.0, 0.0, -4.0], "high": [4.0, 3.0, 4.0]},
	"threshold": 1.2,
	# Daylight inside as a share of daylight outside.
	"daylight": 0.1,
	# How quickly an eye adapts, per second.
	"adapt_rate": 2.5,
	# Lamps: at, color, day and night energy, range, and angle for a
	# downlight in degrees from its axis. Without an angle it is a globe.
	"lamps": [],
}

var record: Dictionary
var bounce: Bounce
var lamps: Array[Light3D] = []
## 0 outside, 1 inside.
var share := 0.0
## For light_rig.gd local_level.
var level := 1.0
var active := false


## frame places the record's own axes in the world, rigid, Y up.
func setup(frame: Transform3D, overrides: Dictionary) -> void:
	record = DEFAULTS.merged(overrides, true)
	assert(record.version == 1)
	transform = frame
	bounce = Bounce.new()
	add_child(bounce)
	bounce.setup(record.bounce)
	for row in record.lamps:
		var lamp: Light3D
		if row.has("angle"):
			var spot := SpotLight3D.new()
			spot.rotation.x = -PI / 2
			spot.spot_range = row.range
			spot.spot_angle = row.angle
			spot.spot_angle_attenuation = row.get("edge", 0.8)
			lamp = spot
		else:
			var globe := OmniLight3D.new()
			globe.omni_range = row.range
			lamp = globe
		lamp.position = _vector(row.at)
		lamp.light_color = Color.html(row.color)
		lamp.light_specular = row.get("specular", 0.5)
		lamp.light_energy = 0.0
		add_child(lamp)
		lamps.append(lamp)


## An opaque mesh in world space. See bounce.gd.
func add_mesh(mesh: Mesh, at: Transform3D, albedo: Color, tinted := false) -> void:
	bounce.add_mesh(mesh, transform.affine_inverse() * at, albedo, tinted)


func build() -> bool:
	return bounce.build()


func bind(material: ShaderMaterial) -> void:
	bounce.bind(material, transform)


## How far inside a world point is, 0 to 1.
func inside(point: Vector3) -> float:
	var p := transform.affine_inverse() * point
	var low := _vector(record.inside.low)
	var high := _vector(record.inside.high)
	if p.y < low.y or p.y > high.y:
		return 0.0
	var depth := minf(minf(p.x - low.x, high.x - p.x), minf(p.z - low.z, high.z - p.z))
	return smoothstep(0.0, maxf(record.threshold, 0.01), depth)


## Before the light rig's own update. Returns its local_level. instant skips
## adaptation on a cut.
func adapt(eye: Vector3, delta: float, instant := false) -> float:
	share = inside(eye)
	var target := lerpf(1.0, record.daylight, share)
	# Adapt along brightness ratios, as an eye does.
	level = target if instant else exp(lerpf(log(level), log(target), 1.0 - exp(-delta * float(record.adapt_rate))))
	return level


## After the light rig's update. night runs from 0 in daylight to 1. sun and
## sky are linear light in renderer energy, as light_rig.gd reports them.
## hurry solves in fewer, longer frames, for a cut.
func update(eye: Vector3, night: float, sun_direction: Vector3, sun: Vector3, sky: Vector3, hurry := false) -> void:
	var box: Dictionary = record.bounce.boxes[0]
	var centre := transform * ((_vector(box.low) + _vector(box.high)) * 0.5)
	active = centre.distance_to(eye) < float(record.reach)
	if active != bounce._shown:
		bounce.show_light(active)
	for i in lamps.size():
		var row: Dictionary = record.lamps[i]
		lamps[i].light_energy = lerpf(row.day, row.night, night)
		lamps[i].visible = active and lamps[i].light_energy > 0.0
	if active:
		var lit := []
		for lamp in lamps:
			lit.append(bounce.lamp(lamp))
		bounce.update(transform.basis.inverse() * sun_direction, sun, sky, lit, hurry)


## True while the light on show is not yet for the last update().
func settling() -> bool:
	return active and bounce.settling()


static func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
