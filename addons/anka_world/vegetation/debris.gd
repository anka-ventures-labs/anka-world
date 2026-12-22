extends RefCounted
## Small meshes for ground cover that needs no picture of a plant: stones
## and patches of fallen litter. About one unit across, standing on the
## origin, with the CUSTOM0 values cover.gdshader reads (open to the sky,
## travel in wind, phase, height). Shapes are data: the same recipe and
## seed build the same mesh.

## A stone. recipe: seed, rough (0 smooth to 1 broken), flat (height as a
## share of width), detail (0: 8 faces, 1: 32 faces).
static func stone(recipe: Dictionary = {}) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(recipe.get("seed", 1))
	var rough: float = recipe.get("rough", 0.5)
	var flat: float = recipe.get("flat", 0.6)
	var corners: Array[Vector3] = [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]
	var faces: Array = [[0, 2, 4], [4, 2, 1], [1, 2, 5], [5, 2, 0], [4, 3, 0], [1, 3, 4], [5, 3, 1], [0, 3, 5]]
	for pass_ in int(recipe.get("detail", 1)):
		var next: Array = []
		var mids := {}
		for face in faces:
			var m := []
			for e in 3:
				var a: int = face[e]
				var b: int = face[(e + 1) % 3]
				var key := Vector2i(mini(a, b), maxi(a, b))
				if not mids.has(key):
					mids[key] = corners.size()
					corners.append(((corners[a] + corners[b]) * 0.5).normalized())
				m.append(mids[key])
			next.append_array([[face[0], m[0], m[2]], [m[0], face[1], m[1]], [m[2], m[1], face[2]], [m[0], m[1], m[2]]])
		faces = next
	# Push each corner in or out, then press the stone onto a flat bed.
	var points := PackedVector3Array()
	for corner in corners:
		var p := corner * (0.5 * (1.0 - 0.5 * rough + rough * rng.randf()))
		p.y = maxf(p.y, -0.12) * flat
		points.append(p)
	var normals := PackedVector3Array()
	normals.resize(points.size())
	for face in faces:
		var n := (points[face[1]] - points[face[0]]).cross(points[face[2]] - points[face[0]])
		for i in face:
			normals[i] += n
	var uvs := PackedVector2Array()
	var custom := PackedFloat32Array()
	var lowest := 0.0
	var highest := 0.0
	for p in points:
		lowest = minf(lowest, p.y)
		highest = maxf(highest, p.y)
	for i in points.size():
		points[i].y -= lowest
		var n := normals[i].normalized()
		# Outward whichever way the faces happened to wind.
		normals[i] = -n if n.dot(points[i] - Vector3(0.0, 0.2, 0.0)) < 0.0 else n
		var p := points[i]
		uvs.append(Vector2(p.x + 0.35 * p.y, p.z - 0.35 * p.y) * 0.9 + Vector2(0.5, 0.5))
		var share := p.y / maxf(highest - lowest, 0.01)
		custom.append_array(PackedFloat32Array([smoothstep(0.0, 0.45, share), 0.0, 0.0, share]))
	var indices := PackedInt32Array()
	for face in faces:
		indices.append_array([face[0], face[2], face[1]])
	return _mesh(points, normals, uvs, PackedColorArray(), custom, indices)


## A patch of fallen litter: small curled leaves and twigs lying within a
## unit disc. recipe: seed, leaves, twigs, leaf (size as a share of the
## patch), tones (display colours a piece is picked from).
static func litter(recipe: Dictionary = {}) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(recipe.get("seed", 1))
	var tones: Array = recipe.get("tones", [Color(0.5, 0.42, 0.3)])
	var leaf: float = recipe.get("leaf", 0.07)
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var custom := PackedFloat32Array()
	var indices := PackedInt32Array()
	for n in int(recipe.get("leaves", 16)):
		var a := rng.randf() * TAU
		var r := 0.5 * sqrt(rng.randf())
		var at := Vector3(cos(a) * r, 0.006 + 0.02 * rng.randf(), sin(a) * r)
		var turn := rng.randf() * TAU
		var long := Vector3(cos(turn), 0.0, sin(turn)) * leaf * (0.6 + 0.8 * rng.randf())
		var wide := Vector3(-sin(turn), 0.0, cos(turn)) * leaf * (0.28 + 0.3 * rng.randf())
		# A dry leaf curls: its tips and one edge lift off the ground.
		var curl := leaf * (0.15 + 0.5 * rng.randf())
		var tone: Color = (tones[rng.randi() % tones.size()] * (0.75 + 0.5 * rng.randf())).srgb_to_linear()
		var first := points.size()
		for corner in [-long + Vector3.UP * curl, -wide, long + Vector3.UP * curl * 0.6, wide + Vector3.UP * curl]:
			points.append(at + corner)
			normals.append((Vector3.UP + corner.normalized() * 0.5).normalized())
			uvs.append(Vector2(0.5, 0.5))
			colors.append(tone)
			custom.append_array(PackedFloat32Array([1.0, 0.0, 0.0, 0.0]))
		indices.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
	for n in int(recipe.get("twigs", 3)):
		var a := rng.randf() * TAU
		var r := 0.42 * sqrt(rng.randf())
		var at := Vector3(cos(a) * r, 0.012 + 0.02 * rng.randf(), sin(a) * r)
		var turn := rng.randf() * TAU
		var half := Vector3(cos(turn), 0.0, sin(turn)) * (0.1 + 0.22 * rng.randf())
		var tip := half + Vector3.UP * (0.01 + 0.05 * rng.randf())
		var thick := 0.004 + 0.004 * rng.randf()
		var side := Vector3(-sin(turn), 0.0, cos(turn)) * thick
		var tone: Color = (Color(0.3, 0.27, 0.23) * (0.7 + 0.6 * rng.randf())).srgb_to_linear()
		# Two crossed slivers, so a twig has width from above and the side.
		for across in [side, Vector3.UP * thick]:
			var first := points.size()
			for corner in [-half - across, -half + across, tip + across * 0.5, tip - across * 0.5]:
				points.append(at + corner)
				normals.append(Vector3.UP)
				uvs.append(Vector2(0.5, 0.5))
				colors.append(tone)
				custom.append_array(PackedFloat32Array([1.0, 0.0, 0.0, 0.0]))
			indices.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
	return _mesh(points, normals, uvs, colors, custom, indices)


static func _mesh(points: PackedVector3Array, normals: PackedVector3Array, uvs: PackedVector2Array,
		colors: PackedColorArray, custom: PackedFloat32Array, indices: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	if not colors.is_empty():
		arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_CUSTOM0] = custom
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {},
			Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return mesh
