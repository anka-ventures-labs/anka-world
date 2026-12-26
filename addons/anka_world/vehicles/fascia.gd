extends RefCounted
## A bumper cover tethered to the surviving wing. These are connected
## triangle ranges (end exclusive) in the shipped Model Y body.glb.bin.
## Measured on that GLB by joining vertices to 0.1 mm, then selecting the
## fascia, air intake, grille bars and undertray islands. A rebuilt pack
## with different counts falls back to the ordinary crush grid.
const Car := preload("car.gd")
const ISLANDS := {
	"paint":[109201, 0,10513],
	"black":[56849, 1753,4107, 50938,52485, 53065,53506],
	"trim":[56678, 0,945, 10972,13337, 52294,52717]
}
const CACHE := &"_anka_fascia"
var side := 0.
var angle := 0.
var swing := 0.
var drop := 0.
var fall := 0.
var contact := false
var point := Vector3.ZERO
var _nodes := []
var _originals := {}


static func prepare(car: Car) -> bool:
	for finish in ISLANDS:
		var part := car.body.node("body", finish)
		var ranges: Array = ISLANDS[finish]
		if not part or part.mesh.surface_get_array_index_len(0) != ranges[0] * 3: return false
		if part.mesh.has_meta(CACHE): continue
		var arrays := part.mesh.surface_get_arrays(0)
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var cover := PackedInt32Array()
		var shell := PackedInt32Array()
		var start := 0
		for i in range(1, ranges.size(), 2):
			shell.append_array(indices.slice(start, ranges[i] * 3))
			start = ranges[i + 1] * 3
			cover.append_array(indices.slice(ranges[i] * 3, start))
		shell.append_array(indices.slice(start))
		var meshes := []
		for selected in [shell, cover]:
			arrays[Mesh.ARRAY_INDEX] = selected
			var mesh := ArrayMesh.new()
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			meshes.append(mesh)
		part.mesh.set_meta(CACHE, meshes)
	return true


func tear(car: Car, corner: float, speed: float) -> void:
	if side != 0. or not prepare(car): return
	side = corner
	swing = minf(3.7, absf(speed) * .16)
	for finish in ISLANDS:
		var part := car.body.node("body", finish)
		var pair: Array = part.mesh.get_meta(CACHE)
		_originals[part] = part.mesh
		part.mesh = pair[0]
		var cover := MeshInstance3D.new()
		cover.name = "Fascia_" + finish
		cover.mesh = pair[1]
		cover.material_override = part.material_override
		cover.cast_shadow = part.cast_shadow
		part.add_child(cover)
		_nodes.append(cover)


func repair() -> void:
	for node in _nodes:
		if is_instance_valid(node): node.queue_free()
	for part in _originals:
		if is_instance_valid(part): part.mesh = _originals[part]
	_nodes.clear()
	_originals.clear()
	side = 0.
	angle = 0.
	swing = 0.
	drop = 0.
	fall = 0.
	contact = false


# Two rotational degrees of freedom. The harness resists yaw while
# gravity pulls the broken end down. A road probe limits the fall.
func step(car: Car, dt: float, speed: float, road: int, ignore: RID) -> void:
	if side == 0.: return
	var hinge := Vector3(-side * .84, .54, -2.02)
	var tip := Vector3(side * .77, .19, -2.12)
	hinge += car.wreck.at(hinge)
	tip += car.wreck.at(tip)
	var wind := clampf(speed * absf(speed) * .00018, -.10, .15)
	swing += ((.26 - wind - angle) * 43. - swing * 4.) * dt
	angle = clampf(angle + swing * dt, 0., .72)
	var yaw := Basis(Vector3.UP, side * angle)
	var reach := yaw * (tip - hinge)
	var start := car._model.to_global(hinge + reach)
	var up := car._model.global_basis.y
	var query := PhysicsRayQueryParameters3D.create(start + up * .45, start - up * .75, road, [ignore])
	var hit := car.get_world_3d().direct_space_state.intersect_ray(query)
	var limit := .36
	if hit and up.dot(hit.normal) > .5:
		limit = clampf((start - hit.position).dot(up) / maxf(absf(reach.x), .4), -.10, .36)
	fall += (8.4 - fall * 2.3) * dt
	drop += fall * dt
	contact = drop >= limit and limit < .36
	if drop >= limit:
		drop = limit
		fall = -maxf(0., fall) * .17
	if contact: point = hit.position
	var basis := Basis(Vector3.BACK, -side * drop) * yaw
	var transform := Transform3D(basis, hinge - basis * hinge)
	for node in _nodes: node.transform = transform
