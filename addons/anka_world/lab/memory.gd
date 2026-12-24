extends RefCounted
## What a game holds: textures and meshes by the node that wears them, and what scripts keep in main memory. For tools/play/cost.gd and whoever hunts for it.
##
##   print(Memory.line())                          # textures, buffers, main memory
##   for row in Memory.worn(root).slice(0, 20): print(Memory.said(row))
##
## A graphics card holds the textures and buffers. The software renderer keeps them in main memory as well, beside tables and screens of its own.
## Numbers of main memory need a debug build, which every editor is.

const MB := 1048576.0
const BITS := {Image.FORMAT_L8: 8, Image.FORMAT_LA8: 16, Image.FORMAT_R8: 8, Image.FORMAT_RG8: 16, Image.FORMAT_RGB8: 32, Image.FORMAT_RGBA8: 32, Image.FORMAT_RF: 32, Image.FORMAT_RGF: 64, Image.FORMAT_RGBF: 128, Image.FORMAT_RGBAF: 128, Image.FORMAT_RH: 16,
	Image.FORMAT_RGH: 32, Image.FORMAT_RGBH: 64, Image.FORMAT_RGBAH: 64, Image.FORMAT_DXT1: 4, Image.FORMAT_DXT3: 8, Image.FORMAT_DXT5: 8, Image.FORMAT_RGTC_R: 4, Image.FORMAT_RGTC_RG: 8, Image.FORMAT_BPTC_RGBA: 8, Image.FORMAT_BPTC_RGBF: 8,
	Image.FORMAT_BPTC_RGBFU: 8, Image.FORMAT_ETC2_RGB8: 4, Image.FORMAT_ETC2_RGBA8: 8, Image.FORMAT_ASTC_4x4: 8, Image.FORMAT_ASTC_8x8: 2}


## Megabytes: what the renderer has given out, and what the program holds besides.
static func now() -> Dictionary:
	var info := func(what: int) -> float: return RenderingServer.get_rendering_info(what) / MB
	return {"textures": info.call(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED), "buffers": info.call(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED), "video": info.call(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED),
		"main": OS.get_static_memory_usage() / MB}


static func line() -> String:
	var one := now()
	return "%.0f MB of textures, %.0f of buffers, %.0f of main memory" % [one.textures, one.buffers, one.main]


## Bytes of one texture on the card, as far as its size and format tell.
static func weight(of: Texture) -> int:
	if of is Texture2DArray or of is Texture3D:
		var deep: int = of.get_layers() if of is Texture2DArray else of.get_depth()
		return int(of.get_width() * of.get_height() * deep * BITS.get(of.get_format(), 32) / 8.0 * (4.0 / 3.0 if of.has_mipmaps() else 1.0))
	if of is Texture2D:
		var format: int = of.get_format() if of is ImageTexture or of is CompressedTexture2D or of is PortableCompressedTexture2D else Image.FORMAT_RGBA8
		return int(of.get_width() * of.get_height() * BITS.get(format, 32) / 8.0 * (4.0 / 3.0 if of is ImageTexture and of.has_mipmaps() else 1.0)) if of.get_width() > 0 else 0
	return 0


# The way to a node by names that a person can read: that of its script where it has no name of its own.
static func _called(node: Node, top: Node) -> String:
	var parts := PackedStringArray()
	while node and node != top:
		var own := String(node.name)
		if own.begins_with("@"): own = node.get_script().resource_path.get_file().get_basename() if node.get_script() else node.get_class()
		parts.insert(0, own)
		node = node.get_parent()
	return "/".join(parts) if parts else "."


## Bytes of one mesh: corners, indices and the simpler forms for far away are told by the renderer itself.
static func mesh_weight(mesh: Mesh) -> int:
	if not mesh is ArrayMesh: return 0
	var out := 0
	for i in mesh.get_surface_count():
		var row := RenderingServer.mesh_get_surface(mesh.get_rid(), i)
		for key in ["vertex_data", "attribute_data", "skin_data", "index_data"]: out += row.get(key, PackedByteArray()).size()
		for lod in row.get("lods", []): out += lod.get("index_data", PackedByteArray()).size()
	return out


## [{"who": the first node that wears it, "what", "bytes", "kind": "texture" or "mesh"}], each once, the largest first.
static func worn(top: Node, with_meshes := true) -> Array:
	var seen := {}
	var out := []
	var texture := func(of, who: String, name: String) -> void:
		if not of is Texture or seen.has(of.get_rid()): return
		seen[of.get_rid()] = true
		var size: int = weight(of)
		if size > 0: out.append({"who": who, "kind": "texture", "bytes": size, "what": "%s %dx%d%s" % [name, of.get_width(), of.get_height(), "x%d" % of.get_layers() if of is Texture2DArray else ""]})
	var material := func(mat: Material, who: String) -> void:
		while mat:
			if seen.has(mat.get_rid()): return
			seen[mat.get_rid()] = true
			if mat is ShaderMaterial and mat.shader:
				for one in mat.shader.get_shader_uniform_list():
					var value = mat.get_shader_parameter(one.name)
					for part in value if value is Array else [value]: texture.call(part, who, one.name)
			elif mat is BaseMaterial3D:
				for k in BaseMaterial3D.TEXTURE_MAX: texture.call(mat.get_texture(k), who, "map %d" % k)
			mat = mat.next_pass
	var shape := func(mesh: Mesh, who: String) -> void:
		if mesh == null or seen.has(mesh.get_rid()): return
		seen[mesh.get_rid()] = true
		for i in mesh.get_surface_count(): material.call(mesh.surface_get_material(i), who)
		var size: int = mesh_weight(mesh) if with_meshes else 0
		if size > 0: out.append({"who": who, "kind": "mesh", "bytes": size, "what": mesh.resource_name})
	for node in [top] + top.find_children("*", "", true, false):
		var who := _called(node, top)
		if node is GeometryInstance3D:
			material.call(node.material_override, who)
			material.call(node.material_overlay, who)
		if node is MeshInstance3D:
			shape.call(node.mesh, who)
			for i in node.get_surface_override_material_count(): material.call(node.get_surface_override_material(i), who)
		elif node is MultiMeshInstance3D and node.multimesh:
			shape.call(node.multimesh.mesh, who)
			var many: MultiMesh = node.multimesh
			if not seen.has(many.get_rid()):
				seen[many.get_rid()] = true
				out.append({"who": who, "kind": "places", "bytes": many.instance_count * (48 + 16 * int(many.use_colors) + 16 * int(many.use_custom_data)), "what": "%d places" % many.instance_count})
		elif node is WorldEnvironment and node.environment and node.environment.sky: material.call(node.environment.sky.sky_material, who)
	out.sort_custom(func(a, b): return a.bytes > b.bytes)
	return out


static func said(row: Dictionary) -> String: return "%7.1f MB  %-8s %s  (%s)" % [row.bytes / MB, row.kind, row.what, row.who]


## Who holds how much, by the node so many steps under `top`: {"path": bytes}. For a list that a person reads.
static func by_holder(top: Node, steps := 2) -> Dictionary:
	var out := {}
	for row in worn(top):
		var key: String = "/".join(row.who.split("/").slice(0, steps))
		out[key] = out.get(key, 0) + row.bytes
	return out


## Megabytes that a screen of that size takes with the anti-aliasing and the effects of `target`: colour, depth, normals and their copies. Nothing need be in sight for it, so hide the
## town before you ask, or the software renderer draws for minutes. `draw` is lab/capture.gd's.
static func screen(target: SubViewport, size: Vector2i, tree: SceneTree, draw: Callable) -> float:
	var was := target.size
	var held := []
	for want in [Vector2i(64, 64), size]:
		target.size = want
		for i in 3: await draw.call(tree)
		held.append(now().textures)
	target.size = was
	for i in 3: await draw.call(tree)
	return held[1] - held[0]


## The lines that tools/play/cost.gd ends with. `budget`: megabytes that the whole game may take on a machine whose memory is shared by processor and graphics.
static func table(top: Node, screen_mb: float, budget := 3000.0) -> String:
	var one := now()
	var out := "MEMORY %.0f MB of %.0f: %.0f on the card (%.0f of textures, %.0f of buffers), %.0f for a screen of 2560 x 1440, %.0f in the program" % [one.video + screen_mb + one.main, budget, one.video, one.textures, one.buffers, screen_mb, one.main]
	if one.video + screen_mb + one.main > budget: out += "\n   OVER THE BUDGET"
	var held := by_holder(top)
	var keys := held.keys()
	keys.sort_custom(func(a, b): return held[a] > held[b])
	for key in keys.slice(0, 10): out += "\n   %6.0f MB  %s" % [held[key] / MB, key]
	out += "\n   one by one:"
	for row in worn(top).slice(0, 8): out += "\n" + said(row)
	return out
