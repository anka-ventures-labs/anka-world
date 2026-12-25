extends Node3D
## A town with everything that makes a street look lived in, from what tools/finish worked out and the rules of a finish pack: aged ground, weathered
## fronts with rooms, sky with cloud, trees, lamps, wires, drains, tubs and litter. It only puts together paving/, fronts/, planting/, roadside/,
## vegetation/, environment/ and lighting/. Whoever outgrows one part takes that part over and leaves the others here.
##
##   var finish := Finish.new()
##   add_child(finish)
##   if finish.open("res://data/finish", "res://assets/finish"):
##       finish.dress(town)                          # before town.open()
##       town.open("res://data/town")
##       finish.furnish(town.footing)                # posts, trunks and tubs stop feet and cars
##       finish.sky(rig)
##   finish.light(rig, hour)                         # after every change of the light
##   finish.weather(wet)                             # every frame, weather/wet.gd
##   finish.follow(eye)                              # every frame, or fill(eye) for everything at once

const Folder := preload("../vehicles/folder.gd")
const Paving := preload("../paving/paving.gd")
const Foot := preload("../lighting/foot.gd")
const Grounds := preload("../roadside/grounds.gd")
const Bench := preload("../props/bench.gd")
const Seams := preload("../paving/seams.gd")
const Threads := preload("../threads.gd")
const Fronts := preload("../fronts/fronts.gd")
const Grove := preload("../planting/grove.gd")
const Lawn := preload("../planting/lawn.gd")
const Gather := preload("../roadside/gather.gd")
const Spill := preload("../fronts/spill.gdshader")
const Trade := preload("../roadside/trade.gd")
const Goods := preload("../roadside/goods.gdshader")
const Kit := preload("../roadside/kit.gd")
const Lamps := preload("../roadside/lamps.gd")
const Spread := preload("../roadside/spread.gd")
const Debris := preload("../vegetation/debris.gd")
const Still := preload("../environment/still.gd")
const Surroundings := preload("../surroundings.gd")
const SWEPT := 16.0
const LIGHT := {"shade_trees": 35.0, "near": 14.0, "mid": 60.0, "fronts": 45.0, "shade": 18.0, "lamps": 5, "small": 0.5, "mirror": []}
const FULL := {"shade_trees": 80.0, "near": 28.0, "mid": 100.0, "fronts": 90.0, "shade": 40.0, "lamps": 14, "small": 1.0, "mirror": [22.0, 200.0, 1.2]}
const MIDDLE := {"shade_trees": 55.0, "near": 20.0, "mid": 75.0, "fronts": 62.0, "shade": 28.0, "lamps": 9, "small": 0.75, "mirror": [14.0, 110.0, 5.0]}

## Set it before open(). For weak hardware: one copy of each scan on the ground, geometry of fronts and trees only close by, a few real lamps.
var cheap := false
## The way between: everything is there, and gives way nearer to the eye. Also before open().
var middle := false
## Shade in corners and light thrown from wall to wall, lighting/light_rig.gd depth(): as strong as the two above say, or one of its words, or "own" where a place sees to it itself. Before sky().
var depth := ""
var book := {}
var how := {}
var paving := Paving.new()
var fronts := Fronts.new()
var grove := Grove.new()
var lawn := Lawn.new()
var lamps := Lamps.new()
var still := Still.new()
## What the paint and glass of vehicles near the eye mirror, one picture for all: `life()` hands it on, ride.gd takes it as `mirror` in setup(). None on the light level.
var mirror: ReflectionProbe
var _bright := 1.0
var ware := ShaderMaterial.new()
var counted := {}
var _folder := ""
## Small things near the eye.
var near := Gather.new()
## The dark at the foot of posts and tubs. Trunks and vehicles have their own.
var foot := Foot.new()
## Walls, gates and courts of schools and the like, if the town has any.
var grounds := Grounds.new()
var _spill := ShaderMaterial.new()
var _glows: Array = []
var _trays := ShaderMaterial.new()
var _menus := ShaderMaterial.new()
var _assets := ""
var _things := {}
var _wet := -1.0
var _what_lies: ImageTexture
var _lies := {}
var _heaps: Array[MultiMeshInstance3D] = []
var _swept := 34.0
var _seam: ShaderMaterial
# Their ribbons are cut on another thread while the rest of the town is dressed.
var _ribbons: Array[Dictionary] = []
var _task := -1
var _from := Vector3.INF


# Scans that came packed with the engine, for fronts.gd, which asks for them as it asks environment/scanned.gd.
class Packed extends RefCounted:
	var folder := ""
	func file(name: String, part: String) -> String: return "%s/%s/%s_%s.bin" % [folder, name, name, part]
	func has(name: String) -> bool: return FileAccess.file_exists(file(name, "diff")) and FileAccess.file_exists(file(name, "nor_gl"))
	func _picture(name: String, part: String) -> Texture2D:
		var image := Image.new()
		if image.load_jpg_from_buffer(FileAccess.get_file_as_bytes("%s/%s/%s_%s.bin" % [folder, name, name, part])) != OK: return null
		image.generate_mipmaps()
		return ImageTexture.create_from_image(image)


# What was never put into the scene goes with it.
func _notification(what: int) -> void:
	if what != NOTIFICATION_PREDELETE: return
	for node in [fronts, grove, lamps, lawn, near, grounds]:
		if is_instance_valid(node) and not node.get_parent(): node.free()


static func colour(v: Array) -> Color:
	return Color(v[0], v[1], v[2])


## False if there is no finish in `folder`. Then nothing is changed.
func open(folder: String, assets: String) -> bool:
	if not FileAccess.file_exists(folder.path_join("finish.json")): return false
	var read = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("finish.json")))
	if not read is Dictionary or read.get("version") != 1.0:
		push_error("No finish of version 1 in " + folder)
		return false
	if not FileAccess.file_exists(assets.path_join("common/streaks.bin")):
		push_error("No %s/common. Run: python3 engine.py add ENGINE assets/finish/common" % assets)
		return false
	book = read
	how = read.how
	_folder = folder
	_assets = assets
	still.open(folder.path_join("sky.bin"), book.sky_map)
	_things = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("things.json")))
	return true


## Which numbers nobody has measured for this place.
func stand_ins() -> String: return "%s, %s" % [book.pack, book.stand_in]


## Tells a shader of a place what lies where in the town, water for instance: it includes paving/lies.gdshaderinc and asks anka_lies(at.xz). False, with an error, if the town does not say.
func tell_lies(mat: ShaderMaterial) -> bool:
	if _what_lies == null: _what_lies = Paving.lies(_folder)
	if _what_lies == null: return false
	var town: Array = book.maps.town
	mat.set_shader_parameter("anka_lies_map", _what_lies)
	mat.set_shader_parameter("anka_lies_frame", Vector4(town[0], town[1], town[2], town[3]))
	return true


## What the ground of this town sends back of the light that falls on it, for `land` in the profile of lighting/light_rig.gd: a mean of its tones by the room each of them takes.
## Without what lies where, all kinds count the same. Houses are left out, since who stands in the street does not see their roofs.
func land() -> Vector3:
	var room := {}
	if FileAccess.file_exists(_folder.path_join("lies.bin")):
		if _what_lies == null: _what_lies = Paving.lies(_folder)
		var each := PackedInt32Array()
		each.resize(256)
		var squares := _what_lies.get_image().get_data()
		# Twenty thousand of them say enough. An odd step does not follow the rows.
		for i in range(0, squares.size(), maxi(1, squares.size() / 20000) | 1): each[squares[i]] += 1
		for k in Paving.LIES.size(): room[Paving.LIES[k]] = each[k]
	var sum := Vector3.ZERO
	var all := 0.0
	for name in how.ground.rows:
		var row: Dictionary = how.ground.rows[name]
		var share: float = room.get(name, 0) if room else 1
		sum += (Paving.linear(row.low) + Paving.linear(row.high)) * 0.5 * share
		all += share
	return sum / all if all > 0.0 else Vector3(0.21, 0.19, 0.16)


func dress(town: Node3D) -> void:
	var rule: Dictionary = LIGHT if cheap else MIDDLE if middle else FULL
	if rule.mirror:
		mirror = Surroundings.new()
		mirror.share(rule.mirror[0], rule.mirror[1], rule.mirror[2])
		add_child(mirror)
	var maps := {}
	for key in book.maps: maps[key] = Vector4(book.maps[key][0], book.maps[key][1], book.maps[key][2], book.maps[key][3])
	for pair in [["land", "land"], ["near_", "near"], ["mend", "mend"]]: maps[pair[0]] = Paving.map(_folder.path_join(pair[1] + ".bin"), pair[0] != "near_")
	# Where a lawn is large enough to drift, if the place says so.
	var drifts := _folder.path_join("drifts.bin")
	if FileAccess.file_exists(drifts): maps.drifts = _drifts(drifts)
	maps.pools = true
	maps.lean = cheap
	if not paving.open(_assets.path_join("common"), how.ground.rows, maps, how.ground.broad): return
	var split: Dictionary = how.ground.get("split", {})
	if split: paving.split(split.paved, split.lawn, split.edge, split.metres[0], split.metres[1])
	var finishes := {"ground": [""], "wood": ["leaves"]}
	for finish in ["road", "pavement", "path", "kerb", "grass", "sand"]: finishes[finish] = [finish]
	for finish in how.ground.paint:
		var row: Dictionary = how.ground.paint[finish]
		finishes[finish] = ["road", colour(row.tone), row.left]
	if town.block <= 0.0: town.block = 128.0
	town.together = paving.together(finishes)
	for mat in paving.materials(): still.bind(mat)
	if FileAccess.file_exists(_folder.path_join("seams.bin")):
		_seam = Seams.stuff()
		var lines := FileAccess.get_file_as_bytes(_folder.path_join("seams.bin")).to_float32_array()
		var ribbons: Array[Dictionary] = [{}]
		_ribbons = ribbons
		_task = WorkerThreadPool.add_task(func() -> void: ribbons[0] = Seams.squares(lines))
	# The same outlines keep stopping whoever walks into them.
	for finish in ["wall", "roof"]:
		if not town.without.has(finish): town.without.append(finish)
	add_child(fronts)
	var scans := Packed.new()
	scans.folder = _assets.path_join("common/walls")
	fronts.near = rule.fronts
	fronts.shade = rule.shade
	fronts.together = true
	fronts.plain = cheap
	fronts.setup(how.walls, _folder.path_join("fronts"), scans)
	var streaks := Image.new()
	streaks.load_jpg_from_buffer(FileAccess.get_file_as_bytes(_assets.path_join("common/streaks.bin")))
	streaks.generate_mipmaps()
	fronts.weather(how.walls.weather, ImageTexture.create_from_image(streaks), how.walls.get("mended", -1.0))
	for mat in fronts.materials(): still.bind(mat)
	var over: Dictionary = how.walls.across
	fronts.across(over.far, over.high, Color(over.tone))
	var tones: Array = how.night.get("tones", [0.5, 0.36, 0.14])
	fronts.rooms(how.walls.get("daylight", 1.0), Vector3(tones[0], tones[1], tones[2]), how.night.get("floors", 0.0), how.night.get("homes", 1.0))
	fronts.goods(_assets.get_base_dir().path_join("goods/shops"))
	fronts.signs(how.walls.signs, Fronts.Boards.fonts(_assets.path_join("common/fonts")), how.walls.get("sign_tones", []))
	fronts.signs_by_day(float(how.walls.get("signs_by_day", 0.0)))
	_plant(rule)
	_stand(rule)
	_grounds(rule)
	# Plants and street furniture stand in the shade of the same houses.
	for mat in grove.materials() + [ware, _trays, _menus]: still.bind(mat)
	# Houses past the reach of their own balconies throw the shadow of a box, whoever stands the furniture there.
	if town.footing: fronts.boxes(town.footing.outlines)


func _grounds(rule: Dictionary) -> void:
	if not grounds.open(_folder): return
	add_child(grounds)
	var looks: Dictionary = how.get("grounds", {}).get("looks", {})
	for kind: String in _things:
		if not kind.begins_with("edge "): continue
		var said: Dictionary = looks.get(kind.trim_prefix("edge "), {})
		Spread.lay(self, Grounds.bay(said, how.grounds.get("bay", 3.0)), poses(kind), ware, 420.0 * rule.small, true, [], kind)
		Spread.lay(self, Grounds.pier(said), poses("pier " + kind.trim_prefix("edge ")), ware, 420.0 * rule.small, true, [], "piers")
	var bench := Bench.build(_style("bench"))
	for i in bench.get_surface_count(): bench.surface_set_material(i, ware)
	near.add(Grounds.rack(_style("rack")), poses("rack"))
	near.add(Grounds.stakes(_style("stakes")), poses("stakes"))
	Spread.lay(self, bench, poses("bench"), ware, 160.0 * rule.small, true, [], "benches")
	Spread.lay(self, Grounds.porch(_style("porch")), poses("porch"), ware, 420.0 * rule.small, true, [], "porches")
	Spread.lay(self, Grounds.flagpole(_style("flagpole")), poses("flagpole"), ware, 420.0 * rule.small, true, [], "flags")
	var known := paving.materials().size()
	grounds.build(looks, ware, paving, Fronts.Boards.fonts(_assets.path_join("common/fonts")), 520.0 * rule.small, how.get("grounds", {}).get("together", []))
	for mat in paving.materials().slice(known): still.bind(mat)


func _plant(rule: Dictionary) -> void:
	add_child(grove)
	# A place may bring plants of its own, as tools/planting makes them.
	var from: String = "res://" + how.plants.folder if how.plants.has("folder") else "%s/%s/plants" % [_assets, book.pack]
	if book.plants_at.is_empty(): return
	if not grove.open(from, {"near": rule.near, "mid": rule.mid, "shade": rule.shade_trees}):
		push_error("No plants for this pack. Run: python3 engine.py add ENGINE assets/finish/" + book.pack)
		return
	for name in ["bark_smooth", "bark_rough"]: grove.bark(name, Paving.picture("%s/common/%s.scan.bin" % [_assets, name]))
	var barks: Dictionary = how.plants.get("barks", {})
	for name in barks: grove.bark(name, Paving.picture("res://" + barks[name].scan), barks[name].get("metres", 1.0), barks[name].get("rings", 0.0))
	var rows := FileAccess.get_file_as_bytes(_folder.path_join("plants.bin")).to_float32_array()
	for kind in book.plants_at:
		var part: Array = book.plants_at[kind]
		grove.plant(kind, rows.slice(int(part[0]) * Grove.STRIDE, int(part[0] + part[1]) * Grove.STRIDE))
	grove.finish()


static func pose(row) -> Transform3D:
	var size: Vector3 = Vector3.ONE * float(row[4])
	# What is fitted to a wall has a size along each of its own axes.
	if row.size() > 7: size *= Vector3(row[5], row[6], row[7])
	return Transform3D(Basis(Vector3.UP, row[3]) * Basis.from_scale(size), Vector3(row[0], row[1], row[2]))


func poses(kind: String) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for row in _things.get(kind, []): out.append(pose(row))
	return out


func _style(kind: String) -> Dictionary:
	var said: Dictionary = how.things.get(kind, {}).get("style", {}).duplicate()
	for key in said:
		if said[key] is Array: said[key] = Vector3(said[key][0], said[key][1], said[key][2])
	return said


func _stand(rule: Dictionary) -> void:
	ware.shader = preload("../roadside/ware.gdshader")
	ware.set_shader_parameter("grain", 1.0)
	var small: float = rule.small
	Spread.lay(self, Kit.lamp(_style("lamp")), poses("lamp"), ware, 320.0 * small, true, [], "lamps")
	add_child(near)
	near.look = ware
	near.reach = 75.0 * small
	add_child(foot)
	for kind in [["lamp", Kit.lamp(_style("lamp"))], ["pole", Kit.cable_pole(_style("pole"))], ["bollard", Kit.bollard(_style("bollard"))], ["tub", Kit.tub(_style("tub"))]]: foot.plant(Foot.upright_as(kind[1]), poses(kind[0]))
	near.add(Kit.bin(_style("bin")), poses("bin"))
	near.add(Kit.bollard(_style("bollard")), poses("bollard"))
	near.add(Kit.tub(_style("tub")), poses("tub"))
	near.add(Kit.drain(_style("drain")), poses("drain"), false)
	near.add(Kit.manhole(_style("manhole")), poses("manhole"), false)
	near.add(Kit.pit(_style("pit")), poses("pit"), false)
	Spread.lay(self, Kit.cable_pole(_style("pole")), poses("pole"), ware, 300.0 * small, true, [], "poles")
	_trade(small)
	_wires()
	_litter(small)
	add_child(lamps)
	var heads := []
	var style := _style("lamp")
	var high: float = Kit.LAMP.merged(style, true).height
	for at in poses("lamp"): heads.append([at * Kit.lamp_at(style), high])
	var held: Dictionary = how.things.get("pole", {}).get("lamp", {})
	if held:
		Spread.lay(self, Kit.lamp_arm(held), poses("pole"), ware, 200.0 * small, false, [], "lamps on poles")
		for at in poses("pole"): heads.append([at * Kit.lamp_at(held), float(held.height)])
	if heads:
		lamps.setup(heads, {"tone": how.night.tone, "energy": how.night.energy, "pool": how.night.pool, "head": how.night.head, "spill": how.night.spill, "lights": rule.lamps})
		lamps.reach([ware, _trays, _menus] + fronts.materials() + grove.materials())


# A colour for each copy: what the sheet says of it, or one of `tones` by where it stands.
func _tints(kind: String, tones: Array) -> PackedColorArray:
	var out := PackedColorArray()
	for row in _things.get(kind, []): out.append(Color(row[8] if row.size() > 8 else tones[posmod(hash(Vector2(row[0], row[2])), tones.size())]))
	return out


# What people sell from, sit on and eat at, and what hangs on the walls.
func _trade(small: float) -> void:
	var plastic: Array = how.things.get("company", {}).get("tones", Trade.TONES)
	var on_walls: Array = ["9a978e"]
	for row in [["stool", Trade.stool()], ["high_stool", Trade.stool({"high": 0.46, "wide": 0.32})], ["chair", Trade.chair(_style("chair"))], ["low_table", Trade.table(_style("low_table"))],
			["coffee_table", Trade.table({"high": 0.44, "wide": 0.5, "deep": 0.42, "drinks": true})], ["table", Trade.table({"high": 0.74, "wide": 0.72, "round": true, "tone": "4b4d4f", "top": "d8d3c6", "drinks": true}.merged(_style("table"), true))],
			["cart", Trade.cart(_style("cart"))], ["stand", Trade.stand()], ["crates", Trade.crates()], ["easel", Trade.easel()]]: near.add(row[1], poses(row[0]), true, _tints(row[0], plastic))
	# Large cloths over the tables of cafés are seen from further than the chairs below them.
	if _things.has("sunshade"): Spread.lay(self, Kit.parasol(how.things.get("company", {}).get("sunshade", {})), poses("sunshade"), ware, 160.0 * small, true, PackedColorArray(), "sunshades")
	for row in [["downpipe", Trade.downpipe()], ["spout", Trade.spout()], ["gutter", Trade.gutter()], ["step", Trade.step()], ["gate", Trade.gate(_style("gate"))]]:
		near.add(row[1], poses(row[0]), row[0] == "gate", _tints(row[0], how.things.get(row[0], {}).get("tones", on_walls)))
	near.add(Trade.creeper(), poses("creeper"))
	near.add(Trade.creeper({"bloom": 0.45, "seed": 9}.merged(_style("creeper"), true)), poses("climber"))
	if _things.has("spill"):
		_spill.shader = Spill
		fronts.adopt(_spill)
		var quad := PlaneMesh.new()
		quad.size = Vector2.ONE
		quad.center_offset = Vector3(0, 0, 0.5)
		quad.subdivide_depth = 3
		var custom := PackedColorArray()
		for row in _things.spill: custom.append(Color(row[8], row[9], row[10], row[11]))
		var before := get_child_count()
		Spread.lay(self, quad, poses("spill"), _spill, 110.0 * small, false, custom, "light of shops")
		_glows = get_children().slice(before)
	near.add(Trade.meters(_style("meters")), poses("meters"), false)
	# Fruit and bread on the trays.
	var shop := _assets.get_base_dir().path_join("goods/shops")
	if _things.has("stand") and FileAccess.file_exists(shop.path_join("goods.json")):
		var kinds: Array = JSON.parse_string(FileAccess.get_file_as_string(shop.path_join("goods.json"))).trays
		var image := Image.new()
		image.load_webp_from_buffer(FileAccess.get_file_as_bytes(shop.path_join("trays.bin")))
		image.generate_mipmaps()
		_trays.shader = Goods
		_trays.set_shader_parameter("picture", ImageTexture.create_from_image(image))
		_trays.set_shader_parameter("count", float(kinds.size()))
		var heaps: Array[Transform3D] = []
		var which := PackedColorArray()
		for at in poses("stand"):
			var slots := Trade.slots()
			for k in slots.size():
				heaps.append(at * slots[k])
				which.append(Color(posmod(hash(Vector2i(at.origin.x * 10.0, at.origin.z * 10.0)) / 7 + k * 5, kinds.size()), 0, 0))
		Spread.lay(self, Trade.heap(), heaps, _trays, 60.0 * small, false, which, "heaps")
	var menus: Array = how.things.get("company", {}).get("menus", [])
	if menus and _things.has("easel") and DisplayServer.get_name() != "headless": _write_menus(menus, small)


func _write_menus(menus: Array, small: float) -> void:
	_menus.shader = Goods
	_menus.set_shader_parameter("count", float(menus.size()))
	var which := PackedColorArray()
	for at in poses("easel"): which.append(Color(posmod(hash(Vector2(at.origin.x, at.origin.z)), menus.size()), 0, 0))
	Spread.lay(self, Trade.face(), poses("easel"), _menus, 45.0 * small, false, which, "menus")
	var boards := Fronts.Boards.new()
	add_child(boards)
	var picture: ImageTexture = await boards.menus(menus, Fronts.Boards.fonts(_assets.path_join("common/fonts")))
	if not is_inside_tree(): return
	_menus.set_shader_parameter("picture", picture)
	boards.queue_free()


# Thick bundles that sag from pole to pole, one above the other, each with a slack of its own.
func _wires() -> void:
	var many := int(how.things.get("pole", {}).get("cables", 0))
	if many == 0 or not _things.has("wires"): return
	var high: float = _style("pole").get("high", 8.5)
	var posts := poses("pole")
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var by := {}
	for pair in _things.wires:
		var a: Transform3D = posts[int(pair[0])]
		var b: Transform3D = posts[int(pair[1])]
		var key := Vector2i(floori(a.origin.x / 100.0), floori(a.origin.z / 100.0))
		if not by.has(key): by[key] = [[], []]
		for x in [-0.55, 0.0, 0.55]: by[key][0].append([a * Vector3(x, high - 0.1, 0), b * Vector3(x, high - 0.1, 0)])
		for i in many:
			var drop := Vector3(dice.randf_range(-0.16, 0.16), high - 1.7 - dice.randf() * 1.1, 0.12)
			by[key][1].append([a * drop, b * (drop + Vector3(0, dice.randf_range(-0.15, 0.15), 0))])
	for key in by:
		for i in 2:
			var node := MeshInstance3D.new()
			node.layers = Surroundings.SMALL
			node.mesh = Kit.cables(by[key][i], [0.016, 0.03][i], [0.012, 0.019][i])
			node.material_override = ware
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.visibility_range_end = 260.0
			add_child(node)


# Leaves and paper lie by the hundred thousand and are seen from a few steps only, so just those around the eye are laid.
func _litter(small: float) -> void:
	var row: Dictionary = how.things.get("litter", {})
	if row.is_empty(): return
	var part: Array = book.litter_at
	var all := FileAccess.get_file_as_bytes(_folder.path_join("plants.bin")).to_float32_array().slice(int(part[0]) * 5)
	for i in range(0, all.size(), 5):
		var key := Vector2i(floori(all[i] / SWEPT), floori(all[i + 2] / SWEPT))
		if not _lies.has(key): _lies[key] = PackedFloat32Array()
		_lies[key].append_array(all.slice(i, i + 5))
	_swept = 34.0 * small
	for i in 3:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = Debris.litter({"seed": i + 3, "leaves": int(row.leaves), "twigs": int(row.twigs), "leaf": row.leaf, "tones": row.tones.map(func(t): return colour(t))})
		var node := MultiMeshInstance3D.new()
		node.layers = Surroundings.SMALL
		node.multimesh = many
		node.material_override = ware
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		_heaps.append(node)


func _sweep(eye: Vector3) -> void:
	if _heaps.is_empty() or eye.distance_to(_from) < 6.0: return
	_from = eye
	var by := [[], [], []]
	var n := ceili((_swept + 6.0) / SWEPT)
	var middle := Vector2i(floori(eye.x / SWEPT), floori(eye.z / SWEPT))
	for x in range(-n, n + 1):
		for z in range(-n, n + 1):
			var rows: PackedFloat32Array = _lies.get(middle + Vector2i(x, z), PackedFloat32Array())
			for i in range(0, rows.size(), 5):
				if Vector2(rows[i] - eye.x, rows[i + 2] - eye.z).length() < _swept + 6.0: by[posmod(roundi(rows[i] * 7.0), 3)].append(pose(rows.slice(i, i + 5)))
	for i in 3:
		_heaps[i].multimesh.instance_count = by[i].size()
		for k in by[i].size(): _heaps[i].multimesh.set_instance_transform(k, by[i][k])


## What a lawn.gd of the place's own is told of the drift from place to place. Empty if the folder has no drifts.bin.
func drifting() -> Dictionary:
	var town: Array = book.maps.town
	return {"drifts": paving._shared.drifts, "drifts_town": Vector4(town[0], town[1], town[2], town[3])} if paving._shared.has("drifts") else {}


static func _drifts(path: String) -> ImageTexture:
	var image := Image.new()
	if image.load_webp_from_buffer(FileAccess.get_file_as_bytes(path)) != OK: return null
	image.convert(Image.FORMAT_R8)
	return ImageTexture.create_from_image(image)


## Whatever stands on the ground, for feet and wheels: streets/footing.gd.
func furnish(footing: RefCounted) -> void:
	var rounds := []
	for kind in [["lamp", 0.12], ["pole", 0.2], ["bin", 0.3], ["bollard", 0.12], ["tub", 0.3], ["low_table", 0.3], ["coffee_table", 0.27], ["table", 0.36], ["cart", 0.6], ["stand", 0.7], ["crates", 0.22], ["easel", 0.25], ["flagpole", 0.5], ["rack", 0.6], ["bench", 0.5], ["gate", 0.4]]:
		for row in _things.get(kind[0], []): rounds.append([row[0], row[2], kind[1] * row[4]])
	var rows := FileAccess.get_file_as_bytes(_folder.path_join("plants.bin")).to_float32_array()
	for kind in book.plants_at:
		var part: Array = book.plants_at[kind]
		if grove.book.is_empty() or grove.book.plants[kind].variants[0].height < 3.0: continue
		for i in range(int(part[0]), int(part[0] + part[1])): rounds.append([rows[i * 5], rows[i * 5 + 2], 0.18 * rows[i * 5 + 4]])
	footing.furnish([], rounds)
	if not grounds.book.is_empty(): grounds.furnish(footing, how.get("grounds", {}).get("looks", {}))
	# Blades at one's feet, on level ground.
	if book.get("lawns", false) and not cheap and footing.slope.is_empty():
		var row: Dictionary = how.ground.rows.grass
		var at: Array = book.maps.town_near
		add_child(lawn)
		lawn.setup(Paving.map(_folder.path_join("lawn.bin")), Vector4(at[0], at[1], at[2], at[3]), {"ground": footing.kerb, "low": colour(row.low), "high": colour(row.high), "drift": Paving.drift_of(row)}.merged(drifting()))


## Who is in the streets, for streets/life.gd: what the pack says of it, with the cars, bikes and people that lie in the place's assets. `without`: a car
## that is somebody's own.
func life(camera: Camera3D, assets := "res://assets", without := "") -> Dictionary:
	var said: Dictionary = how.life.duplicate()
	if middle: said.merge({"whole": how.life.get("whole", 18.0) * 0.8, "most": 2, "stands": 70.0, "vehicles": how.life.vehicles * 3 / 4, "walkers": how.life.walkers * 3 / 4, "company": 50.0, "guests": 40}, true)
	if cheap: said.merge({"company": 32.0, "guests": 18}, true)
	if cheap: said.merge({"whole": minf(8.0, how.life.get("whole", 18.0) * 0.6), "most": 1, "stands": 45.0, "vehicles": how.life.vehicles / 2, "walkers": how.life.walkers / 2}, true)
	var out := {"how": said, "camera": camera, "people": assets.path_join("people").path_join(how.life.get("people", "walkers")), "drivers": assets + "/people", "cars": [], "bikes": [],
		"paths": JSON.parse_string(FileAccess.get_file_as_string(_folder.path_join("paths.json"))), "stands": _things.get("scooter", []), "cars_at": _things.get("car", []), "clear": [], "mirror": mirror, "still": still}
	# Nobody parks before the eye of a fixed view, or its picture shows a door handle.
	var fixed := _folder.get_base_dir().path_join("views.json")
	for view in JSON.parse_string(FileAccess.get_file_as_string(fixed)) if FileAccess.file_exists(fixed) else []:
		if not view.has("at") or not view.has("look"): continue
		var eye := Vector3(view.at[0], 0, view.at[2])
		var way := (Vector3(view.look[0], 0, view.look[2]) - eye).normalized()
		for step in [[0.0, 2.2], [2.5, 1.8], [5.0, 1.3]]: out.clear.append([eye + way * step[0], step[1]])
	# Nor before the gate of a school.
	for row in grounds.book.get("gates", []):
		for step in [1.0, 4.5, 8.0]: out.clear.append([Vector3(row.at[0], 0, row.at[2]) + Vector3(sin(row.turn), 0, cos(row.turn)) * step, row.wide * 0.5 + 0.5])
	if FileAccess.file_exists(_folder.path_join("company.json")): out.company = JSON.parse_string(FileAccess.get_file_as_string(_folder.path_join("company.json")))
	# A new place carries what every pack wants until its latitude is known. What only others want stays in the garage.
	var strange := []
	var packs := "res://addons/anka_world/finish/packs"
	for file in DirAccess.get_files_at(packs) if DirAccess.dir_exists_absolute(packs) else PackedStringArray():
		if file.ends_with(".json"): strange.append_array(JSON.parse_string(FileAccess.get_file_as_string(packs.path_join(file))).get("life", {}).get("assets", []))
	strange = strange.filter(func(a): return not a in how.life.get("assets", []))
	# Whoever carries the first seven only gets those.
	if not FileAccess.file_exists(out.people.path_join("crowd.json")): out.people = assets + "/people/walkers"
	for shelf in ["cars", "bikes"]:
		var at: String = assets.path_join(shelf)
		if not DirAccess.dir_exists_absolute(at): continue
		for name in DirAccess.get_directories_at(at):
			if at.path_join(name) != without and not "assets/%s/%s" % [shelf, name] in strange and FileAccess.file_exists(at.path_join(name + "/sheet.json")) and Folder.wrong(at.path_join(name)) == "": out[shelf].append(at.path_join(name))
	for kind in ["lamp", "pole", "bin", "pit", "tub"]:
		for row in _things.get(kind, []): out.clear.append([Vector3(row[0], 0, row[2]), 0.4])
	return out


## Cloud for lighting/light_rig.gd: fair weather decks, if the place carries them. At night the sky over a town is not black, and what lamps and windows
## throw on one side of a street comes back from the other.
func sky(rig: Node3D, decks := "res://assets/skies/decks") -> void:
	rig.profile.cloud_amount = float(how.sky.clouds)
	rig.profile.high_amount = float(how.sky.high)
	# A camera opens up under a grey sky.
	rig.profile.overcast_gain = float(how.sky.overcast)
	# Between day and night the blue of the sky lights a street, not the brown of its walls.
	rig.profile.twilight = 2
	rig.profile.night_glow = colour(how.night.glow)
	rig.profile.bounce_night = Color(how.night.fill[0])
	rig.profile.bounce_energy = Vector2(how.night.fill[1], rig.profile.bounce_energy.y)
	# A place that has set its own keeps it.
	if depth != "own": rig.depth(depth if depth else "light" if cheap else "middle" if middle else "full")
	if ResourceLoader.exists(decks + "/low.webp"): rig.set_clouds(load(decks + "/low.webp"), load(decks + "/high.webp"))


static func between(table: Array, hour: float) -> float:
	for i in table.size() - 1:
		if hour >= table[i][0] and hour <= table[i + 1][0]: return remap(hour, table[i][0], table[i + 1][0], table[i][1], table[i + 1][1])
	return table[-1][1]


func light(rig: Node3D, hour: float) -> void:
	var high: float = rig.sun_direction.y
	var night := smoothstep(0.05, -0.05, high)
	var up := maxf(high, 0.0)
	var day: Vector3 = rig.sky_light() + rig.sun_light() * (0.3 * up + 0.05)
	_bright = day.y + 0.3 * night
	# Lamps indoors are seen at night. By day they are a hundredth of what the sun gives.
	fronts.tell("anka_front_lamp", lerpf(how.night.get("lamp", 0.95), 0.08, smoothstep(-0.1, 0.08, high)))
	fronts.tell("anka_front_dusk", night * how.night.get("dusk", 1.0))
	# What shines on the outside of towers may go out before the street lamps do.
	fronts.light(day, rig.sun_direction, between(how.night.lit, hour), minf(night, between(how.night.show, hour)) if how.night.has("show") else night)
	fronts.open_shops(between(how.night.open, hour), how.walls.bills)
	grove.light(day)
	ware.set_shader_parameter("lit", 6.0 * night)
	for node in _glows: node.visible = night > 0.02
	if lamps.is_inside_tree() and lamps.profile: lamps.night = night


## With weather/wet.gd: puddles on the ground, walls and stone that darken.
func weather(wet: RefCounted) -> void:
	if _wet < 0.0:
		for mat in paving.materials(): wet.adopt(mat)
		if _seam: wet.adopt(_seam)
	if _wet == wet.amount: return
	_wet = wet.amount
	fronts.tell("anka_front_wet", _wet)


func _seams_there() -> void:
	if _task < 0: return
	Threads.finish(_task)
	_task = -1
	Seams.draw(self, _ribbons[0], _seam, 45.0 if cheap else 85.0)
	_ribbons = []


func _exit_tree() -> void:
	if _task >= 0: Threads.finish(_task)
	_task = -1


func follow(eye: Vector3) -> void:
	if _task >= 0 and WorkerThreadPool.is_task_completed(_task): _seams_there()
	fronts.follow(eye)
	grove.update(eye)
	if near.is_inside_tree(): near.follow(eye)
	lamps.update(eye)
	foot.follow(eye)
	if lawn.is_inside_tree(): lawn.update(eye)
	_sweep(eye)
	if mirror: mirror.about(eye, _bright + maxf(_wet, 0.0))


func fill(eye: Vector3) -> void:
	_seams_there()
	fronts.fill(eye)
	grove.update(eye)
	if near.is_inside_tree(): near.fill(eye)
	lamps.update(eye)
	foot.follow(eye)
	if lawn.is_inside_tree(): lawn.update(eye)
	_sweep(eye)
