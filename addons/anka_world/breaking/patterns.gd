extends RefCounted
# Where the pieces of a thing lie, by how its material breaks. Gives the sites and the grain for `cells.gd`. All in the thing's own space.
#
# star   a pane that was hit: a crushed middle, one tight ring, long cracks to the edge. Counted on two photographs, CC0, unrolled about the
#        hole, for measuring only:
#        - a shop window with a bullet hole: 5 long cracks, 5 short ones, a ring at 1.3 to 1.4 times the hole. The hole is 0.15 to 0.2 m wide
#          beside a hand that touches the pane. ESTIMATE, no scale
#          https://pd12m.s3.us-west-2.amazonaws.com/images/7ddc0102-2d81-5503-a14a-5ca1455180b0.jpeg
#        - a cracked glass negative: 14 cracks reach the edge, one of them forked, slightly bent, no second ring
#          https://pd12m.s3.us-west-2.amazonaws.com/images/24b50caf-ced4-58b3-be5a-fa9bf3023d0d.jpeg
#        Two are few. A web of many rings is what games draw, neither shows it.
# grain  wood: long pieces along the longest side. How long is an ESTIMATE: hardly a photograph of broken boards was found
# burst  stone: small pieces where it was hit, larger ones away from it. ESTIMATE, by eye from ruins
# even   pieces of about one size


# `size`: metres of the box. `at`: where it was hit. `piece`: metres of a usual piece. `long`: how many times longer along the grain.
static func sites(kind: String, size: Vector3, at: Vector3, piece: float, rng: RandomNumberGenerator, most := 60) -> PackedVector3Array:
	match kind:
		"star": return _star(size, at, piece, rng, most)
		"grain": return _even(size, piece, rng, most, 5.0, at)
		"burst": return _burst(size, at, piece, rng, most)
	return _even(size, piece, rng, most, 1.0, at)


static func grain(kind: String, size: Vector3, long := 5.0) -> Basis:
	if kind != "grain": return Basis.IDENTITY
	var by := Vector3.ONE
	by[size.max_axis_index()] = long
	return Basis.from_scale(by)


static func _random(size: Vector3, rng: RandomNumberGenerator) -> Vector3:
	return Vector3(rng.randf() - 0.5, rng.randf() - 0.5, rng.randf() - 0.5) * size


static func _even(size: Vector3, piece: float, rng: RandomNumberGenerator, most: int, long: float, at: Vector3) -> PackedVector3Array:
	# As many as fit. What is thinner than a piece is not split across.
	var many := 1.0
	for axis in 3: many *= maxf(size[axis] / (piece * (long if axis == size.max_axis_index() else 1.0)), 1.0)
	var out := PackedVector3Array()
	for i in clampi(roundi(many), 2, most):
		# The best of a few throws keeps them apart.
		var best := _random(size, rng)
		var far := -1.0
		for k in 5:
			var p := _random(size, rng)
			var near := INF
			for q in out: near = minf(near, p.distance_squared_to(q))
			if near > far:
				far = near
				best = p
		out.append(best)
	# One crack passes near where it was hit.
	if out.size() > 1 and at.length() < size.length(): out[0] = at.clamp(-size * 0.49, size * 0.49)
	return out


static func _burst(size: Vector3, at: Vector3, piece: float, rng: RandomNumberGenerator, most: int) -> PackedVector3Array:
	var out := _even(size, piece * 1.6, rng, int(most * 0.6), 1.0, Vector3.INF)
	var spot := at.clamp(-size * 0.499, size * 0.499)
	for i in mini(12, most - out.size()):
		var p := spot + _random(Vector3.ONE, rng).normalized() * piece * 0.9 * rng.randf_range(0.15, 1.0)
		out.append(p.clamp(-size * 0.499, size * 0.499))
	return out


static func _star(size: Vector3, at: Vector3, piece: float, rng: RandomNumberGenerator, most: int) -> PackedVector3Array:
	var thin := size.min_axis_index()
	var u := (thin + 1) % 3
	var v := (thin + 2) % 3
	var out := PackedVector3Array()
	var place := func(angle: float, r: float) -> void:
		var p := Vector3.ZERO
		p[u] = at[u] + cos(angle) * r
		p[v] = at[v] + sin(angle) * r
		if absf(p[u]) < size[u] * 0.5 and absf(p[v]) < size[v] * 0.5: out.append(p)
	var hole := clampf(piece * 0.14, 0.01, 0.05) # what falls out is some nine times as wide
	place.call(0.0, 0.0)
	var rays := rng.randi_range(9, 14)
	var angles := []
	for i in rays: angles.append(TAU * (i + rng.randf_range(-0.3, 0.3)) / rays)
	for a in angles: place.call(a, hole * 2.0 * rng.randf_range(0.7, 1.35)) # so the ring's inner side is the hole and its outer one the ring
	# Far sites in the same directions: the border between two of them is a straight crack that points at the hit.
	for a in angles:
		var r := hole * 7.0 * rng.randf_range(0.9, 1.1)
		place.call(a, r)
		# Long shards break across now and then, far out.
		if rng.randf() < 0.45: place.call(a + rng.randf_range(-0.06, 0.06), r * rng.randf_range(4.0, 7.0))
	# Too small for a star.
	if out.size() < 4: return _even(size, minf(piece, size[size.max_axis_index()] / 3.0), rng, most, 1.0, at)
	return out.slice(0, most)
