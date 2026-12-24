extends SceneTree
# Things that break: pieces fill the thing exactly, from a tile to a wall, know their neighbours, and hold together or fall as they
# should. Headless.
const Cells := preload("res://addons/anka_world/breaking/cells.gd")
var failed := false


func check(ok: bool, label: String) -> void:
	if ok: return
	failed = true
	push_error(label)


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	await physics_frame
	filled()
	if not failed: print("ANKA BREAKING OK")
	quit(int(failed))


func scattered(size: Vector3, many: int, seed: int) -> PackedVector3Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var out := PackedVector3Array()
	for i in many: out.append(Vector3(rng.randf() - 0.5, rng.randf() - 0.5, rng.randf() - 0.5) * size)
	return out


func filled() -> void:
	for size in [Vector3(0.1, 0.1, 0.01), Vector3(0.08, 0.25, 0.08), Vector3.ONE * 0.5, Vector3(1.5, 1.0, 0.006), Vector3(2.0, 0.2, 0.025), Vector3(6, 2.5, 0.2)]:
		for grain in [Basis.IDENTITY, Basis.from_scale(Vector3(8, 1, 1)) , Basis(Vector3(0.3, 1, 0.2).normalized(), 0.7) * Basis.from_scale(Vector3(4, 1, 1))]:
			for many in [1, 2, 12, 60]:
				var pieces := Cells.cut(Cells.box(size), scattered(size, many, many + 5), grain)
				var name := "%s in %d" % [size, many]
				check(pieces.size() == many, "%s: %d pieces" % [name, pieces.size()])
				var all := 0.0
				var skin := 0.0
				for i in pieces.size():
					var p := pieces[i]
					all += p.volume
					var closed := Vector3.ZERO
					for f in p.faces:
						closed += f.normal * f.area
						if f.to == -1:
							skin += f.area
							continue
						var other: Array = pieces[f.to].faces.filter(func(g): return g.to == i)
						check(other.size() == 1 and absf(other[0].area - f.area) < f.area * 0.02 + size.length() ** 2 * 1e-6, "%s: %d and %d share one face" % [name, i, f.to])
						check(other.size() == 1 and other[0].normal.dot(f.normal) < -0.99, "%s: back to back" % name)
					check(closed.length() < size.length() ** 2 * 1e-4, "%s: piece %d is not closed" % [name, i])
				check(absf(all / (size.x * size.y * size.z) - 1.0) < 1e-3, "%s: %.4f of it is left" % [name, all / (size.x * size.y * size.z)])
				check(absf(skin / (2.0 * (size.x * size.y + size.y * size.z + size.z * size.x)) - 1.0) < 1e-3, "%s: %.4f of its skin" % [name, skin])
	# Two sites in one place are one piece, and a wedge is cut as well as a box.
	check(Cells.cut(Cells.box(Vector3.ONE), PackedVector3Array([Vector3.ZERO, Vector3.ZERO, Vector3(0.2, 0, 0)])).size() == 2, "two in one place")
	var wedge := Cells.box(Vector3.ONE)
	wedge.append(Plane(Vector3(1, 1, 0).normalized(), 0.0))
	var half := 0.0
	for p in Cells.cut(wedge, scattered(Vector3.ONE * 0.4, 9, 3)): half += p.volume
	check(absf(half - 0.5) < 1e-3, "half a cube: %.4f" % half)
	var t := Time.get_ticks_usec()
	for i in 5: Cells.cut(Cells.box(Vector3(1.5, 1, 0.006)), scattered(Vector3(1.5, 1, 0.006), 40, i))
	var a := (Time.get_ticks_usec() - t) / 5000.0
	t = Time.get_ticks_usec()
	for i in 5: Cells.cut(Cells.box(Vector3.ONE), scattered(Vector3.ONE, 40, i))
	print("40 pieces of a pane %.1f ms, of a block %.1f ms" % [a, (Time.get_ticks_usec() - t) / 5000.0])
