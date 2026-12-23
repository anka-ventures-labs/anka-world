extends Node3D
## Lakes, canals and pools of a place, with sloping shores: made by tools/lagoon, dressed by a table of data.
##
##   var lakes := Lagoon.new()
##   add_child(lakes)
##   lakes.open("res://data/shores.glb.bin", kinds, "res://assets/scans")      # see README.md for the kinds
##   lakes.materials["lagoon"].set_shader_parameter("wind", 3.0)

const Paving := preload("../paving/paving.gd")
var materials := {}


func open(path: String, kinds: Dictionary, scans: String) -> bool:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_buffer(FileAccess.get_file_as_bytes(path), "", state) != OK:
		push_error("Unreadable shores " + path)
		return false
	var scene := doc.generate_scene(state)
	var read := {}
	for kind in kinds:
		var row: Dictionary = kinds[kind]
		for name in [row.bed.scan, row.shore.scan]:
			if not read.has(name): read[name] = ImageTexture.create_from_image(Paving.scan(scans.path_join(name + ".scan.bin")))
		var water := ShaderMaterial.new()
		water.shader = preload("still.gdshader")
		water.set_shader_parameter("bed", read[row.bed.scan])
		water.set_shader_parameter("bed_metres", row.bed.metres)
		water.set_shader_parameter("bed_tone", Paving.linear(row.bed.tone))
		water.set_shader_parameter("tiles", row.bed.get("tiles", 0.0))
		water.set_shader_parameter("loss", Vector3(row.loss[0], row.loss[1], row.loss[2]))
		water.set_shader_parameter("body", Paving.linear(row.body))
		water.set_shader_parameter("wind", row.get("wind", 1.6))
		water.set_shader_parameter("lap", row.get("lap", 0.008))
		materials[kind] = water
		var shore := ShaderMaterial.new()
		shore.shader = preload("strand.gdshader")
		shore.set_shader_parameter("scan", read[row.shore.scan])
		shore.set_shader_parameter("metres", row.shore.metres)
		shore.set_shader_parameter("low", Paving.linear(row.shore.low))
		shore.set_shader_parameter("high", Paving.linear(row.shore.high))
		shore.set_shader_parameter("relief", row.shore.get("relief", 1.0))
		shore.set_shader_parameter("patches", row.shore.get("patches", 0.12))
		shore.set_shader_parameter("level", row.level)
		materials[kind + " shore"] = shore
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		for i in node.mesh.get_surface_count():
			node.mesh.surface_set_material(i, materials[node.mesh.surface_get_material(i).resource_name])
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(scene)
	return true
