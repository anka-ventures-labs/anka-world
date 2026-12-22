extends RefCounted
## Builds a plant in the round from small cards cut out of one atlas plate.
##
## A plate is a picture of a whole plant. Drawn as two crossed quads it reads
## as two crossed quads from every side but one. A kit cuts the plate into
## sprigs (the whole plant, its crown, one branch, one bunch of blades) and
## sets many of them inside a unit dome, each on its own heading, pitch and
## roll, so the plant has an inside, an outline that changes as the eye
## moves round it and leaves that shade one another. The recipe is data and
## belongs to a region. Nothing here knows a species, an atlas or a place.
##
## The mesh stands on the origin, one unit tall and one unit in radius. An
## instance scales it to its plant. plant.gdshader and cover.gdshader read
## CUSTOM0: how open to the sky a point is (0 at the core, 1 at the rim), how
## far it travels in wind, a phase for its card and its height in the dome.
## UV2 is the point's place across the dome (x, z), so a shader can tell
## depth inside the plant along a card wider than the plant's core.

const GOLDEN := 2.39996323
const STRIDE := 4

## recipe:
##   plate   [u0, v0, u1, v1] of the plate in the atlas as it is sampled
##   sprigs  [{root: [x, y], tip: [x, y], width}] in plate coordinates, x
##           right and y down from the plate's top left, 0 to 1
##   layers  [{sprigs: [index...], count, pitch: [low, high] degrees above
##           level, start: [low, high] distance from the axis, lift: [low,
##           high] height of the foot, reach: [low, high] share of the way to
##           the dome, size: [low, high] length in dome units in place of
##           reach, roll: degrees either way, width, droop, rows, scatter,
##           flat, taper: width at the foot as a share of the width at the
##           tip}]
##           A sprig keeps the plate's own scale when an upright card's size
##           is its length on the plate and its width is 2, because the dome
##           is one plate tall and two half-plates wide.
##   seed    whole number; the same recipe and seed build the same mesh
static func build(recipe: Dictionary) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(recipe.get("seed", 1))
	var plate: Array = recipe.plate
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var across_dome := PackedVector2Array()
	var custom := PackedFloat32Array()
	var indices := PackedInt32Array()
	var cards := 0
	for layer: Dictionary in recipe.layers:
		var rows: int = layer.get("rows", 2)
		var choices: Array = layer.sprigs
		var turn: float = rng.randf() * TAU
		for i in int(layer.count):
			var sprig: Dictionary = recipe.sprigs[int(choices[rng.randi() % choices.size()])]
			var heading := turn + i * GOLDEN + (rng.randf() - 0.5) * 0.8
			var out := Vector3(cos(heading), 0.0, sin(heading))
			var pitch := deg_to_rad(lerpf(layer.pitch[0], layer.pitch[1], rng.randf()))
			var dir := (out * cos(pitch) + Vector3.UP * sin(pitch)).normalized()
			# A patch of blades starts anywhere under the dome. A shrub's
			# branches start near its axis and head outward.
			var from := out
			if layer.get("scatter", false):
				var a := rng.randf() * TAU
				from = Vector3(cos(a), 0.0, sin(a))
			var start := from * lerpf(layer.start[0], layer.start[1], sqrt(rng.randf()))
			start.y = lerpf(layer.lift[0], layer.lift[1], rng.randf())
			# Distance along the heading to the unit dome.
			var b := start.dot(dir)
			var c := start.length_squared() - 1.0
			var to_dome := maxf(-b + sqrt(maxf(b * b - c, 0.0)), 0.12)
			var span: Array = layer.get("size", layer.get("reach", [1.0, 1.0]))
			var length := lerpf(span[0], span[1], rng.randf()) * (1.0 if layer.has("size") else to_dome)
			var root := Vector2(sprig.root[0], sprig.root[1])
			var axis := Vector2(sprig.tip[0], sprig.tip[1]) - root
			var across := Vector2(-axis.y, axis.x).normalized() * float(sprig.width)
			var width: float = length * float(sprig.width) / axis.length() * float(layer.get("width", 1.0))
			# The card's own plane turns about its heading, so no two cards
			# of a plant are parallel and none stands exactly on edge to
			# every eye at once.
			var side := Vector3(-sin(heading), 0.0, cos(heading))
			var roll := deg_to_rad(float(layer.get("roll", 0.0))) * (rng.randf() * 2.0 - 1.0)
			side = side.rotated(dir, roll)
			var face := dir.cross(side).normalized()
			if face.dot(out + Vector3.UP * 0.6) < 0.0:
				face = -face
			var droop: float = float(layer.get("droop", 0.0)) * length * (0.6 + 0.8 * rng.randf())
			var flat: float = layer.get("flat", 0.3)
			# Blades and twigs leave one point and spread: the strip of plate
			# is drawn as a fan, so its cut sides slant and never stand as
			# two straight edges.
			var taper: float = layer.get("taper", 0.35)
			var phase := rng.randf()
			var first := points.size()
			for k in rows + 1:
				var t := float(k) / rows
				var centre := start + dir * (length * t) + Vector3.DOWN * (droop * t * t)
				for s in 2:
					var p := centre + side * (width * lerpf(taper, 1.0, sqrt(t)) * (s - 0.5))
					p.y = maxf(p.y, 0.0)
					points.append(p)
					var rounded := (p - Vector3(0.0, 0.25, 0.0)).normalized()
					normals.append((rounded * (1.0 - flat) + face * flat + Vector3.UP * 0.25).normalized())
					var at := root + axis * t + across * (s - 0.5)
					at = at.clamp(Vector2(0.004, 0.004), Vector2(0.996, 0.996))
					uvs.append(Vector2(lerpf(plate[0], plate[2], at.x), lerpf(plate[1], plate[3], at.y)))
					across_dome.append(Vector2(p.x, p.z))
					var open := smoothstep(0.2, 0.9, p.length())
					custom.append(open)
					custom.append(clampf(p.y, 0.0, 1.0) * (0.4 + 0.6 * t))
					custom.append(phase)
					custom.append(clampf(p.y, 0.0, 1.0))
				if k > 0:
					var q := first + (k - 1) * 2
					indices.append_array([q, q + 1, q + 2, q + 1, q + 3, q + 2])
			cards += 1
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_TEX_UV2] = across_dome
	arrays[Mesh.ARRAY_CUSTOM0] = custom
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {},
			Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	mesh.set_meta("cards", cards)
	return mesh


## Problems with a recipe, as text. Empty when it can be built.
static func faults(recipe: Dictionary) -> PackedStringArray:
	var out := PackedStringArray()
	for key in ["plate", "sprigs", "layers"]:
		if not recipe.has(key):
			out.append("missing " + key)
	if not out.is_empty():
		return out
	if recipe.plate.size() != 4 or recipe.plate[0] >= recipe.plate[2] or recipe.plate[1] >= recipe.plate[3]:
		out.append("plate is not [u0, v0, u1, v1]")
	for i in recipe.sprigs.size():
		var sprig: Dictionary = recipe.sprigs[i]
		var root := Vector2(sprig.root[0], sprig.root[1])
		var tip := Vector2(sprig.tip[0], sprig.tip[1])
		if root.distance_to(tip) < 0.05 or float(sprig.width) <= 0.0:
			out.append("sprig %d has no length or width" % i)
		for corner in [root, tip]:
			if corner.x < 0.0 or corner.x > 1.0 or corner.y < 0.0 or corner.y > 1.0:
				out.append("sprig %d leaves its plate" % i)
	for i in recipe.layers.size():
		var layer: Dictionary = recipe.layers[i]
		for key in ["sprigs", "count", "pitch", "start", "lift"]:
			if not layer.has(key):
				out.append("layer %d is missing %s" % [i, key])
		if not layer.has("reach") and not layer.has("size"):
			out.append("layer %d is missing reach or size" % i)
		for index in layer.get("sprigs", []):
			if int(index) < 0 or int(index) >= recipe.sprigs.size():
				out.append("layer %d names sprig %d" % [i, index])
	return out
