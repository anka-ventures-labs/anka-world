extends RefCounted
## Small meshes for what a tide leaves: a heap of wrack, a shell, a piece
## of driftwood. About one unit across, lying on the origin with their
## long axis along x, carrying the CUSTOM0 values strand.gdshader
## reads (open to the sky, travel in wind, phase, height). Shapes are data:
## the same recipe and seed build the same mesh. Colours are linear.

## A heap of wrack: flat sheets stacked into a low mound, each to be cut
## out of a picture of tangled grass and kelp (strand.gd add_plate) by its
## alpha. The sheets show the picture turned different ways, so the eye
## sees strands crossing over strands with air between.
## recipe: seed, sheets (1 is a single mat lying flat), pile (height of
## the mound), grid (squares across a sheet), shrink (how much smaller each
## higher sheet is).
static func wrack(recipe: Dictionary = {}) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(recipe.get("seed", 1))
	var sheets: int = recipe.get("sheets", 3)
	var pile: float = recipe.get("pile", 0.1)
	var grid: int = recipe.get("grid", 4)
	var shrink: float = recipe.get("shrink", 0.24)
	var surface := _Surface.new()
	for k in sheets:
		var level := float(k) / maxf(sheets - 1, 1) if sheets > 1 else 0.0
		var across := 1.0 - shrink * k
		var slide := Vector2(rng.randf_range(-0.04, 0.04), rng.randf_range(-0.04, 0.04)) * k
		var sheet := _Surface.new()
		for j in grid + 1:
			for i in grid + 1:
				var u := float(i) / grid
				var v := float(j) / grid
				var out := Vector2(2.0 * u - 1.0, 2.0 * v - 1.0)
				# Domed toward the middle, never quite flat, rim on the sand.
				var dome := maxf(0.0, 1.0 - out.length_squared())
				var lift := 0.004 + 0.008 * k + pile * level * dome + 0.25 * pile * dome * rng.randf_range(0.0, 1.0)
				# Each sheet shows the picture a quarter turn on from the last.
				var uv := Vector2(u, v)
				for turn in k % 4:
					uv = Vector2(1.0 - uv.y, uv.x)
				sheet.add(Vector3((u - 0.5) * across + slide.x, lift, (v - 0.5) * across + slide.y), uv, Color.WHITE,
						[0.55 + 0.45 * level, 0.04 * level * (1.0 - dome), rng.randf(), level])
		for j in grid:
			for i in grid:
				var n := j * (grid + 1) + i
				# Clockwise seen from above, which is the side that is lit.
				sheet.indices.append_array(PackedInt32Array([n, n + 1, n + grid + 1, n + 1, n + grid + 2, n + grid + 1]))
		sheet.smooth()
		surface.append(sheet)
	return surface.commit()


## Half of a clam or scallop shell lying hollow side down.
## recipe: seed, ribs, height (as a share of width), tones.
static func shell(recipe: Dictionary = {}) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(recipe.get("seed", 1))
	var ribs: int = recipe.get("ribs", 9)
	var height: float = recipe.get("height", 0.3)
	var tones: Array = recipe.get("tones", [Color(0.86, 0.82, 0.74), Color(0.74, 0.66, 0.58)])
	# No two shells are one shape: the seed sets how wide and how domed.
	var wide := rng.randf_range(0.56, 0.66)
	var domed := rng.randf_range(0.85, 1.12)
	var surface := _Surface.new()
	# A fan from the hinge at the back: three rings out to the lip.
	var hinge := Vector3(-0.42, 0.0, 0.0)
	var rings := 3
	for ring in rings + 1:
		var out := float(ring) / rings
		for rib in ribs + 1:
			var across := float(rib) / ribs
			var angle := lerpf(-1.25, 1.25, across)
			var span := 0.92 * out * (0.9 + 0.1 * cos(angle * 1.2))
			var p := hinge + Vector3(cos(angle) * span, 0.0, sin(angle) * span * wide)
			# Domed from hinge to lip and from side to side, and fluted.
			var dome := sin(PI * minf(out * 0.62 + 0.1, 1.0)) * (1.0 - 0.75 * pow(absf(2.0 * across - 1.0), 2.2))
			p.y = height * domed * dome * (1.0 if ring < rings else 0.25) + 0.012 * out * (1.0 if rib % 2 == 0 else -0.4)
			surface.points.append(p)
			surface.normals.append(Vector3.UP)
			surface.uvs.append(Vector2(across, out))
			var tone: Color = tones[0].lerp(tones[1], 0.5 + 0.5 * sin(out * 9.0 + rng.randf() * 0.4))
			surface.colors.append((tone * (0.92 if rib % 2 == 0 else 1.06)).srgb_to_linear())
			surface.custom.append_array(PackedFloat32Array([0.6 + 0.4 * dome, 0.0, 0.0, dome]))
	for ring in rings:
		for rib in ribs:
			var i := ring * (ribs + 1) + rib
			var j := i + ribs + 1
			surface.indices.append_array(PackedInt32Array([i, j, i + 1, i + 1, j, j + 1]))
	surface.smooth()
	return surface.commit()


## A piece of driftwood: a bent, tapered, sea-worn branch with a stub.
## recipe: seed, girth (radius as a share of length), bend, tone.
static func driftwood(recipe: Dictionary = {}) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(recipe.get("seed", 1))
	var girth: float = recipe.get("girth", 0.045)
	var bend: float = recipe.get("bend", 0.12)
	var tone: Color = (recipe.get("tone", Color(0.62, 0.58, 0.52)) as Color).srgb_to_linear()
	var surface := _Surface.new()
	var path := PackedVector3Array()
	var phase := rng.randf() * TAU
	for s in 8:
		var t := float(s) / 7.0
		path.append(Vector3(t - 0.5, girth * (1.0 + 0.5 * sin(t * 4.0 + phase)), bend * sin(t * PI + 0.4 * sin(phase + t * 5.0)) - bend * 0.5))
	_tube(surface, path, girth, girth * 0.55, 6, tone, 0.35)
	# One broken side branch.
	var from := path[2 + rng.randi() % 3]
	var side := 1.0 if rng.randf() < 0.5 else -1.0
	_tube(surface, PackedVector3Array([from, from + Vector3(0.07, 0.03, 0.1 * side), from + Vector3(0.12, 0.07, 0.19 * side)]),
			girth * 0.5, girth * 0.3, 5, tone * 0.9, 0.35)
	return surface.commit()


# A tube along a path, round from radius to tip, with closed ends. streak
# darkens alternate sides, as grain and cracks do on bleached wood.
static func _tube(surface: _Surface, path: PackedVector3Array, radius: float, tip: float, sides: int, tone: Color, streak: float) -> void:
	var first := surface.points.size()
	var count := path.size()
	for s in count:
		var t := float(s) / (count - 1)
		var forward := (path[mini(s + 1, count - 1)] - path[maxi(s - 1, 0)]).normalized()
		var right := forward.cross(Vector3.UP)
		right = right.normalized() if right.length() > 0.01 else Vector3.RIGHT
		var up := right.cross(forward)
		var r := lerpf(radius, tip, t) * (0.6 if s == 0 or s == count - 1 else 1.0)
		for n in sides:
			var a := TAU * n / sides
			var out := right * cos(a) + up * sin(a)
			surface.points.append(path[s] + out * r)
			surface.normals.append(out)
			surface.uvs.append(Vector2(t, float(n) / sides))
			surface.colors.append(tone * (1.0 - streak * (0.5 + 0.5 * sin(n * 2.4 + s * 0.7))))
			surface.custom.append_array(PackedFloat32Array([0.55 + 0.45 * maxf(out.y, 0.0), 0.0, 0.0, 0.5 + 0.5 * out.y]))
	for s in count - 1:
		for n in sides:
			var i := first + s * sides + n
			var j := first + s * sides + (n + 1) % sides
			surface.indices.append_array(PackedInt32Array([i, j, i + sides, j, j + sides, i + sides]))
	for cap: int in [0, count - 1]:
		var centre := surface.points.size()
		surface.points.append(path[cap])
		surface.normals.append((path[cap] - path[count - 1 - cap]).normalized())
		surface.uvs.append(Vector2(float(cap) / maxf(count - 1, 1), 0.5))
		surface.colors.append(tone * 0.8)
		surface.custom.append_array(PackedFloat32Array([0.8, 0.0, 0.0, 0.5]))
		for n in sides:
			var i := first + cap * sides + n
			var j := first + cap * sides + (n + 1) % sides
			surface.indices.append_array(PackedInt32Array([centre, j, i] if cap == 0 else [centre, i, j]))


class _Surface:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var custom := PackedFloat32Array()
	var indices := PackedInt32Array()

	func add(point: Vector3, uv: Vector2, color: Color, own: Array, normal := Vector3.UP) -> void:
		points.append(point)
		normals.append(normal)
		uvs.append(uv)
		colors.append(color)
		custom.append_array(PackedFloat32Array(own))

	func append(other: _Surface) -> void:
		var first := points.size()
		points.append_array(other.points)
		normals.append_array(other.normals)
		uvs.append_array(other.uvs)
		colors.append_array(other.colors)
		custom.append_array(other.custom)
		for i in other.indices:
			indices.append(first + i)

	# Normals from the faces round each point, for a shape built as a sheet.
	func smooth() -> void:
		var sum := PackedVector3Array()
		sum.resize(points.size())
		for i in range(0, indices.size(), 3):
			var n := (points[indices[i + 1]] - points[indices[i]]).cross(points[indices[i + 2]] - points[indices[i]])
			for k in 3:
				sum[indices[i + k]] += n
		for i in points.size():
			var n := sum[i].normalized()
			normals[i] = n if n.y >= 0.0 else -n

	func commit() -> ArrayMesh:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_COLOR] = colors
		arrays[Mesh.ARRAY_CUSTOM0] = custom
		arrays[Mesh.ARRAY_INDEX] = indices
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {},
				Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		return mesh
