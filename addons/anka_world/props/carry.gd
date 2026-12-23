extends RefCounted
## Things small enough to hold, from published packaging sizes. Metres, with
## the origin where the hand closes and +Y towards the mouth of the pack.
const Shapes := preload("res://addons/anka_world/props/shapes.gd")


## Turned shapes run along z, held things along y.
static func _up() -> Transform3D:
	return Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3.ZERO)


static func _plain(rough: float, alpha := 1.0) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.roughness = rough
	if alpha < 1.0:
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.albedo_color.a = alpha
	return mat


## A half-litre PET water bottle, 65 mm across and 205 mm to the mouth. The
## neck finish is the common PCO 1881 thread, 26 mm across. `fill` is 0 to 1.
static func bottle(fill := 1.0, band := Color("1f5f8f")) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var foot := -0.095
	var wall := func(y: float) -> float:
		if y < 0.012: return lerpf(0.024, 0.0315, smoothstep(0.0, 0.012, y))
		if y < 0.135:
			# Six grip rings above and below the label.
			var ring := 0.0 if y > 0.05 and y < 0.1 else 0.0011 * (0.5 - 0.5 * cos(TAU * y / 0.0125))
			return 0.0325 - ring
		return lerpf(0.0325, 0.0122, smoothstep(0.135, 0.187, y))
	var water := Shapes.new()
	var level := 0.006 + 0.165 * clampf(fill, 0.0, 1.0)
	if fill > 0.0:
		var inside := PackedVector2Array([Vector2(0.0, foot + 0.003)])
		for i in 23:
			var y := lerpf(0.003, level, i / 22.0)
			inside.append(Vector2(wall.call(y) - 0.0012, foot + y))
		inside.append(Vector2(0.0, foot + level))
		water.turned(_up(), inside, 28, Color("5f7a82"))
		water.add_to(mesh, _plain(0.03, 0.2))
	var shell := Shapes.new()
	var profile := PackedVector2Array([Vector2(0.0, foot)])
	for i in 65:
		var y := 0.187 * i / 64.0
		profile.append(Vector2(wall.call(y), foot + y))
	for at in [[0.0130, 0.189], [0.0165, 0.190], [0.0165, 0.192], [0.0126, 0.193], [0.0126, 0.205]]:
		profile.append(Vector2(at[0], foot + at[1]))
	shell.turned(_up(), profile, 32, Color("8ea4ab"))
	shell.add_to(mesh, _plain(0.07, 0.16))
	var sleeve := Shapes.new()
	sleeve.turned(_up(), PackedVector2Array([Vector2(0.0327, foot + 0.05), Vector2(0.0329, foot + 0.051), Vector2(0.0329, foot + 0.099), Vector2(0.0327, foot + 0.1)]), 32, band)
	sleeve.turned(_up(), PackedVector2Array([Vector2(0.0331, foot + 0.057), Vector2(0.0331, foot + 0.0595)]), 32, Color("f2f5f4"))
	sleeve.turned(_up(), PackedVector2Array([Vector2(0.0331, foot + 0.0905), Vector2(0.0331, foot + 0.093)]), 32, Color("f2f5f4"))
	sleeve.add_to(mesh, _plain(0.38))
	return mesh


## A single-serve pillow pack of crisps, about 28 g: a film tube crimped at
## the foot and torn open at the top.
static func pouch(film := Color("d9a441"), stripe := Color("f4ead6")) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var pack := Shapes.new()
	var rows := []
	var tints := []
	var sides := 40
	for j in 27:
		var v := j / 26.0
		var y := lerpf(-0.085, 0.075, v)
		# Flat at the crimp, full in the middle, an oval mouth at the top.
		var full := pow(sin(PI * minf(1.0, 0.03 + v * 0.80)), 0.55)
		var thick := lerpf(0.0015, 0.030, full)
		var wide := lerpf(0.049, 0.041, full)
		var ring := PackedVector3Array()
		var tint := PackedColorArray()
		for i in sides + 1:
			var a := TAU * i / sides
			# The film puckers near both ends, where it is gathered.
			var pucker := 0.0016 * sin(a * 13.0 + j * 0.35) * (1.0 - full * 0.75)
			ring.append(Vector3(cos(a) * (wide + pucker), y, sin(a) * (thick + pucker)))
			tint.append(stripe if v > 0.38 and v < 0.62 else film)
		rows.append(ring)
		tints.append(tint)
	pack.skin(rows, film, true, tints, -1.0)
	var mat := _plain(0.3)
	mat.metallic = 0.25
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	pack.add_to(mesh, mat)
	# Curled crisps, heaped to just under the torn edge.
	var heap := Shapes.new()
	var roll := RandomNumberGenerator.new()
	roll.seed = 28
	for i in 26:
		var a := i * 2.39996
		var r := sqrt(i / 26.0)
		var tilt := Basis.from_euler(Vector3(roll.randf_range(-0.8, 0.8), roll.randf() * TAU, roll.randf_range(-0.8, 0.8)))
		var at := Transform3D(tilt, Vector3(cos(a) * r * 0.026, 0.046 + roll.randf_range(-0.012, 0.006), sin(a) * r * 0.017))
		var rings := []
		for j in 4:
			var ring := PackedVector3Array()
			for k in 13:
				var t := TAU * k / 12
				var x := cos(t) * 0.0155 * j / 3.0
				var z := sin(t) * 0.0125 * j / 3.0
				ring.append(at * Vector3(x, 14.0 * (x * x - z * z), z))
			rings.append(ring)
		heap.skin(rings, Color("e0ac4c").lerp(Color("c98a34"), roll.randf()), true)
	var crisp := _plain(0.62)
	crisp.cull_mode = BaseMaterial3D.CULL_DISABLED
	heap.add_to(mesh, crisp)
	return mesh
